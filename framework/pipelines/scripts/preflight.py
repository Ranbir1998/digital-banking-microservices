#!/usr/bin/env python3
"""CI preflight — fail fast if a gate can't possibly run (reference implementation, project-agnostic).

The gate templates reference scripts and pipeline variables. When a script is missing or a required
variable is unset, the failure today is an obscure mid-run "file not found" or a silent skip. This
runs FIRST and turns that into one clear message up front: which scripts are missing, which variables
are unset. It is the machine half of "the gates can actually run" — pair it with the checklist item
and Rex's pre-handoff row.

Scripts checked are the ones the G1/G3 templates invoke. Variables are the ones the templates read;
none of these were documented anywhere before — this file is now their canonical list. `--secret`
variables are only checked for *presence* (never printed). HasPython/HasNode are detected at runtime
by G1 (T-0), so preflight no longer expects them; everything else here is a hard failure.

Usage (from repo root):
    python framework/pipelines/scripts/preflight.py

Exit: 0 all good · 1 something missing.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import sys
from pathlib import Path

from _speclib import agent_md_field   # F35 — one reader for machine-read §12 fields

log = logging.getLogger("preflight")

# Scripts the G1/G3 templates invoke. ALL of these SHIP with the pack (only smoke-test.py is
# project-owned). This preflight catches the case where one was deleted/not delivered before a gate is
# made required — i.e. "required gate, missing script".
REQUIRED_SCRIPTS = [
    "framework/pipelines/scripts/flake-check.py",
    "framework/pipelines/scripts/sast-gate.py",
    "framework/pipelines/scripts/osv-gate.py",
    "framework/pipelines/scripts/zap-gate.py",
    "framework/pipelines/scripts/container-gate.py",
    "framework/pipelines/scripts/spec-trace.py",
    "framework/pipelines/scripts/release-note.py",
    "framework/pipelines/scripts/g3-post-comments.py",
    # smoke-test.py is intentionally project-owned (needs the app's routes) — not checked here.
]

# Secret detection (§8): the capability is mandatory but the tool is a choice — require ONE of the two
# adapters to exist (ADO Advanced Security default, or the free gitleaks fallback recorded in §12).
SECRET_SCAN_ONE_OF = [
    "framework/pipelines/scripts/ado-advanced-security-check.py",
    "framework/pipelines/scripts/gitleaks-gate.py",
]

# Pipeline variables the templates read. Secrets are presence-only.
#
# v1.39.0 (finding 2): G2 no longer needs ANY secret. The AI review (`g2-review.py`, the only consumer
# of `aiApiKey`) was removed in C7 — CI G2 is Ruff/ESLint/mypy/tsc + spec-alignment + fp-check, none of
# which calls out. Demanding `aiApiKey` for the g2 stage was the FIFTH day-one blocker of this class, in
# the same file: a team without an AI key stopped at setup on a key nothing reads. The g2 entry is gone.
# The one broadly-needed secret is `adoPat` (posting gate summaries to the PR).
SECRETS_BY_STAGE = {
    "g3_static": ["adoPat"],   # the G3 PR-summary comment + optional ADO Advanced Security. G1 and G2
                               # need no secret on the default stack (gitleaks needs no key; no LLM in CI).
}


def required_secrets() -> list[str]:
    """Which secrets this pipeline actually needs, from what it says it composes.

    `requiredSecrets` (or `stages`) is supplied by the composing pipeline. With nothing declared we
    fall back to every secret, so an existing project that has not been updated keeps today's
    behaviour rather than silently losing a check.
    """
    declared = env("requiredSecrets") or env("stages")
    if not declared:
        return sorted({s for group in SECRETS_BY_STAGE.values() for s in group})
    wanted = {x.strip().lower().replace("-", "_") for x in declared.replace(",", " ").split()}
    out: list[str] = []
    for stage, secrets in SECRETS_BY_STAGE.items():
        if stage in wanted or stage.replace("_", "") in wanted:
            out += secrets
    return sorted(set(out))

# v1.37.1 BUGFIX (was unconditional): these are needed only by the G3 DEPLOY tier, which builds a
# container, pushes it and scans a running app. The STATIC tier needs none of them -- its own
# header says so -- and `release.yml` with runDeployTier:false is the documented day-one entry
# point. Requiring them always meant a day-one adopter had to invent three infrastructure values
# before any gate could run. `dependencyCheckVersion` left this list entirely: it is a template
# parameter with a default, like the other three scanner versions.
DEPLOY_TIER_VARS = ["stagingUrl", "containerRegistry", "imageName",
                    "dockerRegistryServiceConnection"]

# Variables that ENABLE a deploy-tier job. Unset means the job silently skips and the stage still
# reports green -- so when the deploy tier is in play these must be set explicitly, to `true` or
# to `false`. "Not configured because I did not know it existed" and "deliberately disabled" must
# not be the same state, and must not both be green. This mirrors secretScanMode, which already
# makes an opt-out an explicit, recorded choice.
#   var -> the job it gates
DEPLOY_TIER_TOGGLES = {
    "HasUI": "e2e_tests (Playwright against staging)",
    "HasPerfSLO": "perf_tests (JMeter load/perf)",
    "HasRunningApp": "dast_zap (OWASP ZAP baseline scan) -- a DAST scan that never ran",
}

# Stack-detection hints. T-0: HasPython/HasNode are now DETECTED at runtime by the G1 `detect_stack`
# job (and a set pipeline variable overrides that), so their being unset before a run is the normal,
# correct state — warning about it would be noise. Left empty deliberately; the mechanism stays for
# any future flag that genuinely is a pre-run configuration hint rather than an auto-detected one.
ADVISORY_VARS: list[str] = []


def deploy_tier_active() -> bool:
    """Is the G3 deploy tier part of this run?

    Tier-agnostic and project-agnostic: it asks the pipeline, never the project layout. Explicit
    `runDeployTier` wins; otherwise presence of any deploy-tier variable implies the tier. When
    nothing indicates the tier, the deploy-tier checks do not apply.
    """
    explicit = env("runDeployTier").lower()
    if explicit in ("true", "1", "yes"):
        return True
    if explicit in ("false", "0", "no"):
        return False
    return any(env(v) for v in DEPLOY_TIER_VARS)


def env(name: str) -> str:
    # ADO exposes pipeline variables to scripts uppercased with dots→underscores; check both.
    val = os.environ.get(name) or os.environ.get(name.upper()) or ""
    # An UNDEFINED ADO variable is left as the literal macro `$(name)` — treat that as unset.
    return "" if val.startswith("$(") else val


def check_platform_gate(root: Path) -> list[str]:
    """B1: enforce the platform gate BEFORE the CI gates run — so a pipeline can't go green while the
    environment's gate document says `blocked` or lists an unreachable/unknown endpoint. Reads
    docs/ops/platform-prerequisites-{targetEnv}.md and returns error strings if the doc is missing,
    `gate_status` isn't `go`, or the recorded `ci_identity` doesn't match the pipeline's `ciIdentity`.
    Skipped when `targetEnv` is unset AND the deploy tier is off. Item 3 (v1.39.3): with the deploy tier
    on, the gate doc is always required — `targetEnv` defaults to `dev` — because a real brownfield run
    switched G3-Deploy on with "platform pre-flight passed" in a commit message and no gate doc at all.
    This is the shipped implementation of the guard the sdlc-check-platform-prerequisites skill describes."""
    target = env("targetEnv")
    if not target and deploy_tier_active():
        target = "dev"
        log.info("Platform gate: the deploy tier is on and `targetEnv` is unset — checking env 'dev'.")
    if not target:
        log.info("Platform gate: deploy tier off and no `targetEnv` set — gate-document enforcement skipped.")
        return []
    doc = root / "docs" / "ops" / f"platform-prerequisites-{target}.md"
    if not doc.is_file():
        return [f"platform gate doc missing for env '{target}' ({doc.as_posix()}) — run the "
                f"platform-prerequisites pre-flight (the sdlc-check-platform-prerequisites skill) first; it writes "
                f"this file. G3-Deploy cannot be switched on before the gate doc exists and is `go`."]
    text = doc.read_text(encoding="utf-8")
    errors: list[str] = []
    m = re.search(r"(?mi)^\s*gate_status:\s*([A-Za-z_]+)", text)
    status = m.group(1).lower() if m else ""
    if status != "go":
        # A blocked gate must be owned and dated — see check_blocked_gate_accountability.
        errors.extend(check_blocked_gate_accountability(text, f"env '{target}' gate doc"))
        errors.append(f"env '{target}' is `gate_status: {status or 'unset'}` (not `go`) — resolve "
                      f"blocked/unreachable/unknown items before the gates run ({doc.as_posix()}).")
    expected_id = env("ciIdentity")
    m2 = re.search(r"(?mi)^\s*ci_identity:\s*(\S+)", text)
    recorded_id = m2.group(1) if m2 else ""
    if expected_id and recorded_id and not recorded_id.startswith("<") and expected_id != recorded_id:
        errors.append(f"CI identity mismatch for env '{target}': the pipeline runs as '{expected_id}' "
                      f"but the gate doc verified '{recorded_id}' — a different identity than discovery checked.")
    return errors


WAIVER_SECTION = re.compile(r"§?12\.11")

# How long an overdue commitment is tolerated before it fails the build rather than warning.
OVERDUE_GRACE_DAYS = 14


def _date_field(text: str, name: str):
    # F35 — the shared reader accepts the template's own `- `advisory_until`: `YYYY-MM-DD`` line as
    # well as the plain front-matter form; this used to require the plain form only.
    raw = agent_md_field(text, name, r"\d{4}-\d{2}-\d{2}")
    if not raw:
        return None
    try:
        return dt.date.fromisoformat(raw)
    except ValueError:
        return None


def check_blocked_gate_accountability(text: str, doc_label: str) -> list[str]:
    """A blocked platform gate must be someone's job, with a date (P1).

    Left unowned, `gate_status: blocked` simply persists — one adoption carried a blocked gate for
    seven weeks with no owner and no date, silently holding the entire deploy path. So while the gate
    is not `go` we require an owner and a target date, warn once that date passes, and fail once it is
    more than OVERDUE_GRACE_DAYS overdue.
    """
    errors: list[str] = []
    owner = re.search(r"(?mi)^\s*blocked_owner:\s*(\S+)", text)
    owner_name = owner.group(1) if owner else ""
    target = _date_field(text, "blocked_target_date")

    if not owner_name or owner_name.startswith("<"):
        errors.append(f"{doc_label}: gate is not `go` but `blocked_owner:` is missing — a blocked gate "
                      "needs a named person, not a team, or nobody clears it.")
    if target is None:
        errors.append(f"{doc_label}: gate is not `go` but `blocked_target_date:` is missing or unparseable "
                      "(YYYY-MM-DD) — without a date this state never gets chased.")
        return errors

    overdue = (dt.date.today() - target).days
    if overdue > OVERDUE_GRACE_DAYS:
        errors.append(f"{doc_label}: blocked gate is {overdue} days past its target date "
                      f"({target.isoformat()}, owner {owner_name or 'unnamed'}) — more than the "
                      f"{OVERDUE_GRACE_DAYS}-day grace. Clear it, or move the date deliberately with a reason.")
    elif overdue > 0:
        log.warning("PLATFORM GATE: %s is %d day(s) past its target date (%s, owner %s). It fails the "
                    "build once %d days overdue.", doc_label, overdue, target.isoformat(),
                    owner_name or "unnamed", OVERDUE_GRACE_DAYS)
    return errors


def check_scanner_pins(root: Path) -> list[str]:
    """Findings 27 + 30 — a pin that is never revisited silently loses detections.

    v1.37.1 pinned the scanners, correctly: an unpinned scanner can change its JSON schema on any
    run and break the gate everywhere at once. What pinning does NOT do is stay right. One pinned
    version predated a rule that had been catching a plaintext credential, so the gate stopped
    seeing it — same bytes, same command, only the tag changed. An older ruleset is also a looser
    one, which inflates false positives and pushes teams towards the blanket waivers that the
    waiver-scoping work was about.

    So this does not check WHICH version is pinned — that is a project and vendor question. It
    checks that somebody has LOOKED, recently. Same shape as the §12.11 waiver expiry and the
    §12.10 advisory ladder: warn as the date approaches, fail once it is well past.
    """
    manifest = root / "framework" / "pipelines" / "scanner-pins.json"
    if not manifest.is_file():
        return []                      # not every project carries the pipelines tree
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"scanner-pins.json is unreadable ({exc}). It records when each scanner pin was "
                f"last reviewed; a malformed file means nothing is tracking that."]

    every = int(data.get("review_every_days", 180))
    grace = int(data.get("grace_days", 90))
    today = dt.date.today()
    errors: list[str] = []
    for s in data.get("scanners", []):
        name = s.get("name", "?")
        reviewed = s.get("reviewed", "")
        try:
            when = dt.date.fromisoformat(reviewed)
        except ValueError:
            errors.append(f"scanner pin `{name}` has no valid `reviewed` date ({reviewed!r}).")
            continue
        age = (today - when).days
        if age > every + grace:
            errors.append(
                f"scanner pin `{name}` ({s.get('version')}) was last reviewed {age} days ago, "
                f"more than {every} + {grace} grace. Check the vendor's releases: a pin this old "
                f"may be missing detections the newer ruleset has. Bump it or re-date it "
                f"deliberately in framework/pipelines/scanner-pins.json.")
        elif age > every:
            log.warning("SCANNER PIN: `%s` (%s) last reviewed %d days ago (review every %d). "
                        "This fails the build once %d days overdue.",
                        name, s.get("version"), age, every, grace)
        if not s.get("verified_by"):
            log.warning("SCANNER PIN: `%s` (%s) is not marked verified — %s",
                        name, s.get("version"), s.get("note", "confirm it detects what you expect"))
    return errors


def check_bom_staleness(root: Path) -> list[str]:
    """T-6.8 — the tooling BoM records `last_verified`; a BoM never re-read misses the next licence
    change (two vendors changed their content licence in a month in late 2024). Same date idiom as the
    scanner pins: warn at 11 months, fail past 13.
    """
    bom = root / "framework" / "TOOLING-BOM.md"
    if not bom.is_file():
        return []
    # The BoM writes the field inside backticks (`last_verified: YYYY-MM-DD`), so match it anywhere on
    # the line rather than anchored like the front-matter fields _date_field handles.
    m = re.search(r"last_verified:\s*(\d{4}-\d{2}-\d{2})", bom.read_text(encoding="utf-8"))
    when = None
    if m:
        try:
            when = dt.date.fromisoformat(m.group(1))
        except ValueError:
            when = None
    if when is None:
        return ["TOOLING-BOM.md has no valid `last_verified:` date — nothing tracks when the tool set, "
                "licences and telemetry were last re-checked."]
    age = (dt.date.today() - when).days
    if age > 395:
        return [f"TOOLING-BOM.md was last verified {age} days ago (>13 months). Re-check every entry's "
                f"engine/content licence and telemetry, then update `last_verified`."]
    if age > 330:
        log.warning("TOOLING BoM: last verified %d days ago (>11 months). Fails the build past 13 "
                    "months — re-verify licences/telemetry and re-date framework/TOOLING-BOM.md.", age)
    return []


IMAGE_NAME = re.compile(r"^[a-z0-9]+(?:[._-][a-z0-9]+)*(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)*$")


def check_additional_images(root: Path) -> list[str]:
    """Each G3-Deploy additional image must be buildable as declared (item 2, v1.39.3).

    The pipeline passes the list as JSON (`deployAdditionalImages`). Checked: a valid lowercase repository
    name, unique and not the primary `imageName`; a `dockerfile` that exists; a `buildContext` folder that
    exists; a `containerPort` in 1..65535. Skipped when the pipeline does not pass it or it is empty.
    """
    raw = env("deployAdditionalImages").strip()
    if not raw or raw == "[]":
        return []
    try:
        images = json.loads(raw)
    except ValueError:
        return [f"additionalImages is not a list of images (got {raw[:80]!r})."]
    if not isinstance(images, list):
        return ["additionalImages must be a list — one entry per image (name, dockerfile, ...)."]
    errors, seen = [], {env("imageName").strip().lower()} - {""}
    for i, img in enumerate(images, 1):
        if not isinstance(img, dict):
            errors.append(f"additionalImages #{i} is not a mapping (name, dockerfile, ...).")
            continue
        name = str(img.get("name") or "").strip()
        label = f"additionalImages #{i} ({name or 'no name'})"
        if not IMAGE_NAME.match(name):
            errors.append(f"{label}: `name` must be a lowercase repository name (e.g. myapp-web).")
        elif name in seen:
            errors.append(f"{label}: the name is already used (by the primary imageName or another entry) "
                          "— the push would overwrite that image.")
        seen.add(name)
        dockerfile = str(img.get("dockerfile") or "").strip()
        if not dockerfile:
            errors.append(f"{label}: `dockerfile` is required.")
        elif not (root / dockerfile).is_file():
            errors.append(f"{label}: dockerfile '{dockerfile}' does not exist in the repository.")
        context = str(img.get("buildContext") or "").strip()
        if context and not (root / context).is_dir():
            errors.append(f"{label}: buildContext '{context}' is not a folder in the repository.")
        port = img.get("containerPort")
        if port not in (None, ""):
            try:
                ok = 1 <= int(port) <= 65535
            except (TypeError, ValueError):
                ok = False
            if not ok:
                errors.append(f"{label}: containerPort must be a number from 1 to 65535 (got {port!r}).")
    return errors


def warn_framework_edits(root: Path) -> list[str]:
    """Warn — never block — about framework pipeline files that differ from what setup shipped (B).

    framework/pipelines/* is framework-owned (agent.md §2.1): the next setup update overwrites it, so a
    local edit there is lost without a word. setup writes framework/pipelines/.shipped-hashes.json; a
    file listed in .framework-customized is backed up by setup first, so it is only noted. Returns the
    edited files (for tests); nothing here fails the run."""
    import hashlib

    record = root / "framework" / "pipelines" / ".shipped-hashes.json"
    if not record.is_file():
        return []
    try:
        shipped = json.loads(record.read_text(encoding="utf-8")).get("files", {})
    except ValueError:
        return []
    custom_file = root / ".framework-customized"
    customized = ({ln.strip() for ln in custom_file.read_text(encoding="utf-8-sig").splitlines()
                   if ln.strip() and not ln.strip().startswith("#")} if custom_file.is_file() else set())
    edited = []
    for rel, digest in sorted(shipped.items()):
        p = root / rel
        if not p.is_file():
            continue
        if hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest:
            continue
        edited.append(rel)
        if rel in customized:
            log.info("Framework file edited locally (listed in .framework-customized — setup backs it up "
                     "before an update): %s", rel)
        else:
            log.warning("FRAMEWORK FILE EDITED: %s differs from what setup shipped, and the next update "
                        "OVERWRITES it. Prefer a parameter of the root pipeline (azure-pipelines.yml) or a "
                        "project file outside framework/; if the edit must stay, list the path in "
                        ".framework-customized so setup backs it up first.", rel)
    return edited


def check_onboarding_mirror(root: Path) -> list[str]:
    """The pipeline's onboardingMode must mirror agent.md §12.10 gate_onboarding_mode (item 1, v1.39.3).

    A brownfield pipeline was created with onboardingMode false while §12.10 said true, so it stopped at
    G1 for no reason. The other direction is worse: a pipeline that is permissive while §12.10 says false
    has no advisory_until deadline behind it (the ladder check reads §12.10). So: §12.10 true but the
    pipeline false -> warning; the pipeline true but §12.10 not -> error. Skipped when the pipeline does
    not pass onboardingMode (e.g. the release pipeline).
    """
    piped = env("onboardingMode").strip().lower()
    if piped not in ("true", "false"):
        return []
    agent_md = root / "framework" / "agent.md"
    text = agent_md.read_text(encoding="utf-8", errors="replace") if agent_md.is_file() else ""
    declared = (agent_md_field(text, "gate_onboarding_mode", "true|false") or "false").lower()
    if piped == declared:
        return []
    if declared == "true":
        log.warning("ONBOARDING MODE: agent.md §12.10 says gate_onboarding_mode: true but the pipeline "
                    "passes onboardingMode false — G2 and G3-Static will stop on a red G1. Set "
                    "onboardingMode: true (docs/ops/gate-config.md lists it).")
        return []
    return ["the pipeline passes onboardingMode: true but agent.md §12.10 does not say "
            "gate_onboarding_mode: true — the gates are permissive with no advisory_until deadline behind "
            "them. Set it in §12.10 with a deadline, or set onboardingMode: false."]


def check_advisory_ladder(root: Path) -> list[str]:
    """Gates must be promoted from advisory to blocking on a date the team committed to (P1).

    `gate_onboarding_mode` lets a team start with non-blocking gates — sensible while onboarding, and
    the single strongest predictor of whether adoption sticks is whether that mode is ever left. Without
    a deadline it simply never is: an advisory gate changes no behaviour, so the framework looks adopted
    while nothing has changed. `advisory_until:` is that deadline.
    """
    agent_md = root / "framework" / "agent.md"
    if not agent_md.is_file():
        return []
    text = agent_md.read_text(encoding="utf-8", errors="replace")
    # F35 — read with the shared reader: the old `gate_onboarding_mode\W+(true|false)` matched the
    # untouched template line (`true` | `false`) as `true`, failing every greenfield project here.
    onboarding = agent_md_field(text, "gate_onboarding_mode", "true|false")
    if not onboarding or onboarding.lower() != "true":
        return []                                   # not in advisory mode — nothing to promote
    until = _date_field(text, "advisory_until")
    if until is None:
        # T-6.5 — §12.10 makes `advisory_until` REQUIRED under onboarding mode. A warning let a team
        # stay advisory forever (no deadline = never promoted), which is exactly the failure the date
        # exists to prevent. So this fails preflight, not just warns.
        return ["`gate_onboarding_mode: true` with no `advisory_until:` date — §12.10 requires a "
                "promotion deadline. Advisory gates that never get promoted change no behaviour. Set "
                "`advisory_until:` in §12.10, or turn onboarding mode off."]
    overdue = (dt.date.today() - until).days
    if overdue > OVERDUE_GRACE_DAYS:
        return [f"gates are still advisory {overdue} days past `advisory_until: {until.isoformat()}` — "
                "promote them to required in branch policy, or move the date deliberately. An advisory "
                "gate cannot block a merge, so it changes nothing."]
    if overdue > 0:
        log.warning("GATE LADDER: gates still advisory %d day(s) past `advisory_until: %s`. This fails "
                    "the build once %d days overdue.", overdue, until.isoformat(), OVERDUE_GRACE_DAYS)
    return []


def _table_rows(text: str, section: re.Pattern | None = None) -> list[str]:
    """The markdown table rows ('|' lines) in `text` — optionally only those under a given heading."""
    lines = text.splitlines()
    if section is None:
        return [ln.strip() for ln in lines if ln.strip().startswith("|")]
    start = next((i for i, ln in enumerate(lines)
                  if ln.lstrip().startswith("#") and section.search(ln)), None)
    if start is None:
        return []
    rows: list[str] = []
    for ln in lines[start + 1:]:
        # v1.37.1 BUGFIX: this used to be `and rows`, so a section with NO table did not stop at
        # the next heading -- the scan spilled into the following section and validated ITS table
        # as if it were this one. A project whose §12.11 had no waiver table yet was told its
        # §12.12 model-override columns were malformed waiver columns.
        if ln.lstrip().startswith("#"):
            break                                   # next heading ends the section, table or not
        if ln.strip().startswith("|"):
            rows.append(ln.strip())
    return rows


def _validate_md_table(rows: list[str], required: tuple, label: str) -> list[str]:
    """U4 — structural check of a markdown registry table. Returns error strings (empty = fine).

    These registries are regex-scraped, so a missing table, a renamed column, or a row whose cell
    count drifted all read as "fewer rows" — a waiver silently un-applied, or a deferred test silently
    dropped. Cheaper to catch here, once, than to debug a gate that quietly enforced the wrong set.
    """
    if not rows:
        return [f"{label}: no markdown table found — an empty parse reads as 'no rows', which looks "
                "identical to a clean registry."]
    if len(rows) < 2:
        return [f"{label}: the table has no header + separator rows."]
    headers = [c.strip().lower() for c in rows[0].strip("|").split("|")]
    errors: list[str] = []
    for group in required:
        if not any(any(name in h for name in group) for h in headers):
            errors.append(f"{label}: missing a '{'/'.join(group)}' column (headers: {headers}) — rows "
                          "would be misread and the registry silently disabled.")
    for line_no, ln in enumerate(rows[2:], start=3):
        cells = [c.strip() for c in ln.strip("|").split("|")]
        joined = "".join(cells)
        if not joined.strip() or set(joined) <= {"-", ":", " "}:
            continue                                # separator / blank row
        if len(cells) != len(headers):
            errors.append(f"{label}: row {line_no} has {len(cells)} cells but the header declares "
                          f"{len(headers)} — it would be SKIPPED, silently shrinking the registry.")
    return errors


def check_registries(root: Path) -> list[str]:
    """U4 — validate the markdown registries up front so a malformed one fails loudly, not quietly."""
    errors: list[str] = []
    agent_md = root / "framework" / "agent.md"
    if agent_md.is_file():
        errors += _validate_md_table(
            _table_rows(agent_md.read_text(encoding="utf-8"), WAIVER_SECTION),
            (("rule", "id"), ("status",), ("expire",)),
            "§12.11 waiver registry (framework/agent.md)",
        )
    deferred = env("excludedTestsFile")
    if deferred:
        path = root / deferred
        if not path.is_file():
            errors.append(f"excludedTestsFile is set to '{deferred}' but that file does not exist.")
        else:
            errors += _validate_md_table(
                _table_rows(path.read_text(encoding="utf-8")),
                (("test id",), ("owner",), ("expiry",)),
                f"CI-deferred test registry ({deferred})",
            )
    return errors


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    root = Path(os.environ.get("BUILD_SOURCESDIRECTORY", ".")).resolve()

    missing_scripts = [s for s in REQUIRED_SCRIPTS if not (root / s).is_file()]
    if not any((root / s).is_file() for s in SECRET_SCAN_ONE_OF):
        missing_scripts.append(" or ".join(SECRET_SCAN_ONE_OF) + " (§8 secret detection — need one)")
    needed_secrets = required_secrets()
    missing_secrets = [v for v in needed_secrets if not env(v)]
    deploy_tier = deploy_tier_active()
    missing_vars = [v for v in DEPLOY_TIER_VARS if not env(v)] if deploy_tier else []
    unset_toggles = ([v for v in DEPLOY_TIER_TOGGLES if not env(v)] if deploy_tier else [])
    advisory = [v for v in ADVISORY_VARS if not env(v)]
    gate_errors = check_platform_gate(root) + check_additional_images(root)
    registry_errors = check_registries(root)
    ladder_errors = check_advisory_ladder(root) + check_onboarding_mirror(root)
    pin_errors = check_scanner_pins(root)
    bom_errors = check_bom_staleness(root)
    warn_framework_edits(root)          # B — warnings only

    for s in missing_scripts:
        log.error("MISSING SCRIPT: %s — the gate that calls it will fail on 'file not found'. "
                  "This ships with the pack; restore it (re-run setup / copy from framework, see "
                  "scripts/README.md) before making that gate required.", s)
    for v in missing_secrets:
        consumer = next((s for s, names in SECRETS_BY_STAGE.items() if v in names), "a gate")
        log.error("UNSET SECRET VAR: %s — required by the %s stage; map it in the pipeline's "
                  "secret store + YAML env. If this pipeline does not compose that stage, declare "
                  "what it does compose (e.g. requiredSecrets: g3_static) and this check will "
                  "scope itself.", v, consumer)
    for v in missing_vars:
        log.error("UNSET VAR: %s — required by the G3 DEPLOY tier; set it as a pipeline variable "
                  "(agent.md §12.9). The STATIC tier does not need it: if you are starting with "
                  "release.yml and runDeployTier:false, set runDeployTier=false explicitly.", v)
    for v in unset_toggles:
        log.error("UNSET GATE TOGGLE: %s — it gates %s. Unset means that job SKIPS and the stage "
                  "still reports GREEN, so the gate would pass with nothing behind it. Set it to "
                  "'true' to run the job, or to 'false' to record that it does not apply to this "
                  "project. Both are fine; leaving it unset is not.",
                  v, DEPLOY_TIER_TOGGLES[v])
    if advisory:
        log.warning("Advisory (unset stack flags, fine if not applicable): %s", ", ".join(advisory))
    for e in gate_errors:
        log.error("PLATFORM GATE (G-7): %s", e)
    for e in registry_errors:
        log.error("MALFORMED REGISTRY: %s", e)
    for e in ladder_errors:
        log.error("GATE LADDER: %s", e)
    for e in pin_errors:
        log.error("SCANNER PIN: %s", e)
    for e in bom_errors:
        log.error("TOOLING BoM: %s", e)

    if (missing_scripts or missing_secrets or missing_vars or unset_toggles or gate_errors
            or registry_errors or ladder_errors or pin_errors or bom_errors):
        log.error("PREFLIGHT FAILED — fix the above before the gates can run. This is by design: a "
                  "required gate with a missing script/var, a blocked platform gate, or a malformed "
                  "registry would otherwise let the pipeline go green while protecting nothing.")
        return 1
    log.info("preflight passed — scripts present, required variables set, platform gate clear, "
             "registries well-formed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
