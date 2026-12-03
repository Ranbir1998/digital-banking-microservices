#!/usr/bin/env python3
"""Shared helpers for the G3 gate adapters (reference implementations).

Project-agnostic: no app knowledge, no repo/org names. The G3 stage templates fix each scanner's
output filename and severity flag, so these adapters only have to (1) parse a scanner's JSON, (2)
normalise findings to one schema, (3) subtract the baseline + registry waivers, and (4) fail on
what's left. Kept in one tiny module so every gate emits an identical findings file that
`g3-post-comments.py` and `release-note.py` can read without special-casing each scanner.

Normalised finding schema (one dict per finding):
    { "severity": "critical|high|medium|low", "id": "<rule/CVE id>",
      "file": "<path or ''>", "line": <int or null>, "title": "<one line>",
      "kind": "new" | "baseline" | "waived" }

Gate result file (`<gate>-gate-findings.json`) written by each adapter:
    { "gate": "<name>", "status": "pass|fail",
      "blocking": <int>, "baseline": <int>, "waived": <int>, "findings": [ ... ] }
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import logging
import os
import re
import sys
from pathlib import Path

# F48 — the agent's checkout root, as scanners that report ABSOLUTE paths print it (osv-scanner gives
# `/home/vsts/work/1/s/<manifest>`). Stripped so a path-scoped baseline entry or waiver is the same key
# on every agent and every run. Hosted Linux / Windows, container jobs.
_AGENT_ROOT = re.compile(r"^(?:/home/vsts/work/\d+/s/|[a-z]:/a/\d+/s/|/__w/\d+/s/)", re.I)

# Common severity ladder — every scanner's scale is mapped onto this.
LADDER = ["low", "medium", "high", "critical"]
RANK = {s: i for i, s in enumerate(LADDER)}


class GateError(RuntimeError):
    """A setup problem the operator must fix (missing/unreadable input). Exit code 2."""


def load_json(path: Path) -> object:
    if not path.is_file():
        raise GateError(f"input not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise GateError(f"{path} is not valid JSON: {exc}") from exc


def at_or_above(severity: str, floor: str) -> bool:
    # F-G09 — an unknown floor is an error (run_gate refuses it), never a silent `high`.
    if floor not in RANK:
        raise GateError(f"unknown severity floor {floor!r} — use one of {', '.join(LADDER)}")
    return RANK.get(severity, 0) >= RANK[floor]


def load_id_list(path: str | None) -> set[str]:
    """Read a baseline/waiver file: a JSON list of ids, or {"ids":[...]}, or one id per line."""
    if not path:
        return set()
    p = Path(path)
    if not p.is_file():
        logging.getLogger("gatelib").warning("list file not found (treated as empty): %s", p)
        return set()
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        return set()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("ids", [])
        return {str(x).strip() for x in data if str(x).strip()}
    except json.JSONDecodeError:
        return {ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")}


def _norm(path: str) -> str:
    """Repo-relative, forward-slashed, lower-cased — the one path shape every gate compares on.

    v1.38.0: this used to end `.lstrip("./")`, which strips a CHARACTER SET rather than a prefix,
    so `.env` became `env` and every dotfile lost its leading dot. Both sides were deformed
    identically so nothing broke, but a finding in `env/` and a changed file `.env` collided.
    Also strips a container mount prefix: gitleaks runs in Docker with the repo at /repo, so it
    reports `/repo/.env.example` where every other adapter reports `.env.example`.
    """
    s = str(path or "").replace("\\", "/")
    root = os.environ.get("BUILD_SOURCESDIRECTORY", "").replace("\\", "/").rstrip("/")
    if root and s.lower().startswith(root.lower() + "/"):   # F48 — the agent's own checkout root
        s = s[len(root) + 1:]
    else:
        s = _AGENT_ROOT.sub("", s, count=1)
    for prefix in ("/repo/", "/src/", "/workspace/"):      # common container mount points
        if s.startswith(prefix):
            s = s[len(prefix):]
            break
    while s.startswith("./"):
        s = s[2:]
    return s.lstrip("/").lower()


def finding_keys(f: dict) -> list[str]:
    """Every key a waiver or baseline entry could legitimately use to name this finding.

    Ordered widest-last so the caller can report which precision matched. A bare rule id is kept
    deliberately: sometimes a rule genuinely is wrong everywhere, and saying so must stay possible.
    What v1.38.0 changes is that it is no longer the ONLY thing expressible.
    """
    fid = str(f.get("id", "")).strip()
    if not fid:
        return []
    path = _norm(f.get("file", ""))
    line = f.get("line")
    keys = []
    # F39 — a finding may carry `aliases`: other ids for the SAME issue (osv-gate.py reports one
    # vulnerability once, under one advisory id, and lists its PYSEC/GHSA/CVE aliases). A baseline or
    # waiver written against any alias must keep matching, or regrouping would silently un-waive it.
    for i in [fid] + [str(a).strip() for a in (f.get("aliases") or []) if str(a).strip()]:
        if path and line not in (None, ""):
            keys.append(f"{i}:{path}:{line}")
        if path:
            keys.append(f"{i}:{path}")
        keys.append(i)                                      # rule-wide wildcard
    return keys


def _match(f: dict, entries: set[str]) -> str | None:
    """The most precise entry in `entries` that names this finding, or None."""
    if not entries:
        return None
    normalised = {str(e).strip().lower() for e in entries}
    for key in finding_keys(f):
        if key.lower() in normalised:
            return key
    return None


def scoped_only(entries: set[str]) -> set[str]:
    """F-G02 — the waiver entries that name a file (`rule:path[:line]`); a bare rule id is rule-wide.
    A `§N` section waiver has no colon either, and never excuses a scanner finding."""
    return {e for e in entries if ":" in str(e)}


def always_block_reason(f: dict, changed: set[str], always_severities) -> str | None:
    """The three scoped always-block rules (agent.md §12.10 / §12.11). Return the reason, or None.

    Scoped from the doctrine's wording to what CI can decide safely: (1) a secret-scanner finding
    (`is_secret`) always blocks — we never validate liveness; (2) a `critical`-severity finding always
    blocks regardless of the baseline; (3) a finding in a file the PR touches always blocks. These
    override the BASELINE (pre-existing debt) — but NOT an active §12.11 waiver (a deliberate human
    decision), which is applied before this is consulted."""
    if f.get("is_secret"):
        return "secret"
    if str(f.get("severity", "low")).lower() in always_severities:
        return "critical-severity"
    ff = _norm(f.get("file", ""))
    if ff and changed and ff in changed:
        return "changed-file"
    return None


def classify(findings: list[dict], baseline_ids: set[str], waived_ids: set[str], floor: str,
             changed_files=None, always_severities=("critical",)) -> dict:
    """Tag each finding new/baseline/waived, apply the always-block rules, and decide the gate.

    Order of precedence per finding:
      1. an active §12.11 **waiver** wins (kind=waived, non-blocking) — even over an always-block rule;
      2. else an **always-block** rule (secret / critical / touched-by-this-PR) → blocks, overriding
         the baseline (see `always_block_reason`);
      3. else a **baseline** id → pre-existing debt (reported, non-blocking);
      4. else **new** → blocks iff severity >= `floor`.
    Each finding carries `kind`, `blocking` (bool), and `block_reason` (severity | secret |
    critical-severity | changed-file | None). Original `severity` is preserved throughout.
    `changed_files` is the PR's changed-file set (enables rule 3); empty disables only that rule."""
    changed = {_norm(p) for p in (changed_files or [])}
    always_severities = tuple(s.lower() for s in always_severities)
    blocking = 0
    for f in findings:
        reason = always_block_reason(f, changed, always_severities)
        # v1.38.0: matched on the composite rather than the bare rule id. Before this, waiving one
        # false positive waived every occurrence of that rule -- including live credentials, since
        # this branch is tested before the always-block one below.
        # F-G02 — a SECRET is excused only by a waiver naming its file (`rule:path` or `rule:path:line`).
        # A rule-wide (`*` scope / bare id) waiver was applied before the secret always-block, so one
        # row silenced every live credential that rule ever finds.
        waived = _match(f, scoped_only(waived_ids)) if f.get("is_secret") else _match(f, waived_ids)
        if waived:
            f["kind"], f["blocking"], f["block_reason"] = "waived", False, None
            f["waived_by"] = waived
        elif reason:
            f["kind"], f["blocking"], f["block_reason"] = "new", True, reason
            blocking += 1
        elif _match(f, baseline_ids):
            f["kind"], f["blocking"], f["block_reason"] = "baseline", False, None
        else:
            f["kind"] = "new"
            b = at_or_above(f.get("severity", "low"), floor)
            f["blocking"], f["block_reason"] = b, ("severity" if b else None)
            blocking += 1 if b else 0
    findings.sort(key=lambda f: (-RANK.get(f.get("severity", "low"), 0), f.get("kind", "")))
    return {
        "status": "fail" if blocking else "pass",
        "blocking": blocking,
        "baseline": sum(1 for f in findings if f["kind"] == "baseline"),
        "waived": sum(1 for f in findings if f["kind"] == "waived"),
        "always_block": sum(1 for f in findings if f.get("block_reason") in
                            ("secret", "critical-severity", "changed-file")),
        "findings": findings,
    }


def write_result(gate: str, result: dict, out: str | None) -> None:
    result = {"gate": gate, **result}
    path = Path(out or f"{gate}-gate-findings.json")
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")


def common_gate_args(p: argparse.ArgumentParser) -> None:
    """Flags every gate adapter shares (baseline + waivers are optional; empty = strict)."""
    p.add_argument("--max-severity", default="high",
                   help="Findings at/above this severity block (low|medium|high|critical).")
    p.add_argument("--baseline", help="File of pre-existing finding ids to treat as non-blocking debt.")
    p.add_argument("--waivers", help="File of waived rule/CVE ids (from the §12.11 registry export).")
    p.add_argument("--changed-files", help="File listing the PR's changed paths (one per line). Enables "
                                           "the always-block rule for findings in a touched file.")
    p.add_argument("--findings-out", help="Where to write <gate>-gate-findings.json.")
    # enforce (default, today's behaviour) | warn (onboarding: classify and report, never block) |
    # not-applicable (the gate is intentionally off — record a pass). Matches secretScanMode / the
    # ado-advanced-security-check.py three-state idiom so a warn pipeline warns everywhere, not just
    # on the ADS path. (F10 — gitleaks ignored the mode and always blocked.)
    p.add_argument("--mode", choices=["enforce", "warn", "not-applicable"], default="enforce",
                   help="enforce blocks; warn reports without blocking; not-applicable records a pass.")
    p.add_argument("--exclude-paths", default="",
                   help="F50 — comma/space-separated repo paths (prefixes or globs) outside this "
                        "pipeline's scope, e.g. another team's directory in a shared repository. Their "
                        "findings are recorded as `excluded` and never block.")


def parse_paths(raw: str | None) -> list[str]:
    """F50 — a `--exclude-paths` value -> normalised path prefixes / globs."""
    out = []
    for part in re.split(r"[,\s]+", raw or ""):
        p = _norm(part).rstrip("/")
        if p and p != ".":
            out.append(p)
    return out


def excluded_by(f: dict, excludes: list[str]) -> str | None:
    """F50 — the `--exclude-paths` entry that puts this finding outside the scan scope, or None.
    A plain entry is a directory/file prefix (`algo_library` covers `algo_library/x.txt`, not
    `algo_library2/`); an entry with `*`, `?` or `[` is a glob over the normalised path."""
    path = _norm(f.get("file", ""))
    if not path:
        return None
    for ex in excludes:
        if any(c in ex for c in "*?["):
            if fnmatch.fnmatchcase(path, ex):
                return ex
        elif path == ex or path.startswith(ex + "/"):
            return ex
    return None


def load_lines(path) -> set[str]:
    """Read a plain path-per-line file (the PR changed-file list). Empty/absent = empty set."""
    if not path:
        return set()
    p = Path(path)
    if not p.is_file():
        return set()
    return {ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()}


def run_gate(gate: str, findings: list[dict], args: argparse.Namespace) -> int:
    """Classify → write result → log → return exit code (0 pass, 1 gate fail)."""
    log = logging.getLogger(gate)
    floor = str(args.max_severity).strip().lower()
    mode = str(getattr(args, "mode", "enforce")).lower()
    if floor not in RANK:
        # F-G09 — a typo (`hihg`, `severe`) used to fall back to `high` without a word.
        log.error("%s: unknown --max-severity %r — use one of %s.", gate.upper(), args.max_severity, ", ".join(LADDER))
        return 2
    if mode == "not-applicable":
        write_result(gate, {"findings": [], "blocking": 0, "baseline": 0, "waived": 0,
                            "status": "pass", "mode": mode}, args.findings_out)
        log.info("%s not-applicable — gate intentionally off, recorded as a pass.", gate.upper())
        return 0
    # F50 — findings under --exclude-paths are outside this pipeline's scope (another team's directory
    # in a shared repository). They are not judged at all — no always-block rule applies to them — but
    # they stay in the findings file as `kind: excluded`, so the PR summary can show them and
    # seed-baseline.py does not mistake them for resolved debt.
    excludes = parse_paths(getattr(args, "exclude_paths", ""))
    in_scope, excluded = [], []
    for f in findings:
        ex = excluded_by(f, excludes) if excludes else None
        if ex:
            f["kind"], f["blocking"], f["block_reason"], f["excluded_by"] = "excluded", False, None, ex
            excluded.append(f)
        else:
            in_scope.append(f)
    result = classify(in_scope, load_id_list(args.baseline), load_id_list(args.waivers), floor,
                      changed_files=load_lines(getattr(args, "changed_files", None)))
    result["findings"] = result["findings"] + excluded
    result["excluded"] = len(excluded)
    result["mode"] = mode
    write_result(gate, result, args.findings_out)
    log.info("%s: %d blocking (%d always-block), %d baseline, %d waived, %d excluded (floor=%s, mode=%s)",
             gate, result["blocking"], result.get("always_block", 0),
             result["baseline"], result["waived"], len(excluded), floor, mode)
    if excluded:
        by_path: dict[str, int] = {}
        for f in excluded:
            by_path[f["excluded_by"]] = by_path.get(f["excluded_by"], 0) + 1
        log.info("%s: %d finding(s) outside the scan scope, not judged (--exclude-paths): %s", gate,
                 len(excluded), ", ".join(f"{p} ({n})" for p, n in sorted(by_path.items())))
    if result["status"] == "fail":
        if mode == "warn":
            # Onboarding: surface everything, block nothing. The finding stays in the published
            # report (status still 'fail' there) so the team sees exactly what enforce would block.
            log.warning("%s WARN — %d finding(s) would block in enforce mode [floor '%s']. "
                        "Advisory only (secretScanMode: warn).", gate.upper(), result["blocking"], floor)
            return 0
        log.error("%s FAILED — %d blocking finding(s) [floor '%s' + always-block rules].",
                  gate.upper(), result["blocking"], floor)
        return 1
    log.info("%s passed (nothing blocking at/above '%s' or always-block).", gate.upper(), floor)
    return 0


def boot() -> logging.Logger:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    return logging.getLogger("gatelib")
