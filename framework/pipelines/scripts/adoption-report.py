#!/usr/bin/env python3
"""Framework adoption scorecard — computed, not narrated (reference implementation).

REFERENCE IMPLEMENTATION. Repo scanning is project-agnostic; the optional ADO enrichment is
ADO-coupled — adapt the API calls if you use a different tracker.

WHY THIS EXISTS: teams asked "what do I run to see how far adoption has actually got?" and there was no
answer — adoption health was a narrative a buddy wrote, so two teams could not be compared and nobody
could see movement between sprints. Most of the inputs are already machine-readable, so they should be
measured, not described.

THE ONE DISTINCTION THAT MATTERS MOST: this reports **gate ENFORCEMENT, not gate presence.** A pipeline
that runs but cannot block a merge changes no behaviour. In observed adoptions, whether the gate was
*required* in branch policy was the single clearest predictor of whether the framework actually changed
how a team shipped — so "YAML exists" scores amber, never green.

WHAT IT SCORES (each area RAG'd, then rolled up):
  spec coverage · spec graduation · gate enforcement · G3 tier · platform gate (and its AGE) ·
  waiver health · ADRs · lessons · metrics cadence · brownfield steady-state

Repo-only mode works with no credentials. Pass --org/--project to additionally read branch policies
(the enforcement signal) and open-story counts.

USAGE
    python adoption-report.py --repo-root . --markdown docs/metrics/adoption.md --out docs/metrics/adoption.json
    python adoption-report.py --repo-root . --org <org> --project <proj> --markdown docs/metrics/adoption.md

Exit: 0 ok · 2 setup error.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import logging
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from _speclib import agent_md_field   # F35 — one reader for machine-read §12 fields

log = logging.getLogger("adoption-report")

ADO_RESOURCE_ID = "499b84ac-1321-427f-aa17-267ca6975798"   # ADO's own public id; same in every tenant
API = "7.1"
RAG_SCORE = {"green": 1.0, "amber": 0.5, "red": 0.0, "n/a": None}

# Spec statuses that count as "graduated" past the initial capture — a Story's approvals and after, an
# Epic / Feature / Task `approved` / `done`, and a brownfield lite spec once reviewed (`active`) or
# replaced by its full spec (`graduated`, `closed`). There is no status `lite`.
GRADUATED = {"requirements_approved", "design_approved", "implemented", "merged", "approved", "done",
             "active", "graduated", "closed"}
UNGRADUATED = {"draft", "discovered"}


class AdoptionError(RuntimeError):
    """A setup problem the operator must fix."""


# --------------------------------------------------------------------------- scoring (pure)
def rag(green: bool, amber: bool) -> str:
    return "green" if green else ("amber" if amber else "red")


def score_spec_coverage(specs_covering_open: int, open_items: int) -> tuple[str, str]:
    if not open_items:
        return "n/a", "no open work items to cover"
    pct = 100.0 * specs_covering_open / open_items
    return rag(pct >= 80, pct >= 40), f"{pct:.0f}% of {open_items} open items have a spec"


def score_spec_graduation(by_status: dict) -> tuple[str, str]:
    total = sum(by_status.values())
    if not total:
        return "red", "no specs found"
    grad = sum(v for k, v in by_status.items() if k in GRADUATED)
    pct = 100.0 * grad / total
    return rag(pct >= 70, pct >= 30), f"{grad}/{total} specs past draft/discovered ({pct:.0f}%)"


def score_gate_enforcement(g1g2_present: bool, g1g2_required) -> tuple[str, str]:
    """Presence is NOT adoption — a gate that cannot block a merge changes no behaviour."""
    if not g1g2_present:
        return "red", "no G1/G2 pipeline found"
    if g1g2_required is None:
        return "amber", "G1/G2 pipeline present; branch-policy enforcement UNKNOWN (pass --org/--project)"
    if g1g2_required:
        return "green", "G1/G2 present and REQUIRED in branch policy (can block a merge)"
    return "amber", "G1/G2 present but NOT required — advisory only, so it cannot block a merge"


def score_platform_gate(status: str | None, age_days: int | None,
                        deploy_readiness: str | None = None) -> tuple[str, str]:
    # v1.39.2 — no cloud gate doc is the DESIGNED state while agent.md §12.14 says the project is not
    # deploying (yet): the cloud pre-flight only runs at `deploy_readiness: ready`. Scoring that red
    # would push a team to provision for a deploy nobody asked for. A doc that exists is still scored.
    if status is None and deploy_readiness in ("not_ready", "not_applicable"):
        return "n/a", f"no cloud pre-flight expected (deploy_readiness: {deploy_readiness})"
    if status is None:
        return "red", "no platform-prerequisites gate document found"
    if status.lower() == "go":
        return "green", "platform gate is `go`"
    age = f", unchanged for {age_days} day(s)" if age_days is not None else ""
    return rag(False, (age_days or 0) < 14), f"platform gate is `{status}`{age}"


def score_waivers(active: int, expired: int, expiring: int) -> tuple[str, str]:
    if expired:
        return "red", f"{expired} expired-but-active waiver(s) — the rule is back in force"
    if expiring:
        return "amber", f"{active} active waiver(s), {expiring} expiring soon"
    return "green", f"{active} active waiver(s), none expiring"


def score_count(n: int, green_at: int, amber_at: int, label: str) -> tuple[str, str]:
    return rag(n >= green_at, n >= amber_at), f"{n} {label}"


def score_metrics_cadence(days_since: int | None) -> tuple[str, str]:
    if days_since is None:
        return "red", "no metrics report found — adoption/productivity has never been measured"
    return rag(days_since <= 21, days_since <= 45), f"last metrics report {days_since} day(s) ago"


def score_steady_state(brownfield_mode: bool | None) -> tuple[str, str]:
    if brownfield_mode is None:
        return "n/a", "brownfield_mode not declared"
    return ("amber", "still in brownfield mode — steady state not reached") if brownfield_mode \
        else ("green", "steady state reached (brownfield_mode: false)")


def score_g3_enforcement(facts: dict) -> tuple[str, str]:
    """Can the G3 tier actually block a merge? Presence is not the question.

    This mirrors score_gate_enforcement for G1/G2 and applies the same rule this module's header
    states: "a pipeline that runs but cannot block a merge changes no behaviour". Until v1.37.1
    G3 was scored by counting how often `g3-static` appeared in the YAML, which meant a stage that
    ran post-merge, carried continueOnError, or had been red for months still scored green.
    """
    if not facts.get("g3_wired"):
        return ("red", "no project pipeline references G3 — the tier ships with the framework but "
                       "is not wired here, so nothing runs")

    tiers = facts.get("g3_tiers", 0)
    blockers = facts.get("g3_continue_on_error") or []
    if blockers:
        verb = "carries" if len(blockers) == 1 else "carry"
        noun = "that job" if len(blockers) == 1 else "those jobs"
        return ("amber", f"G3 wired ({tiers} tier(s)) but {', '.join(blockers)} {verb} "
                         f"`continueOnError: true` — {noun} cannot fail the build, so it "
                         f"reports rather than gates")
    if not facts.get("g3_runs_on_pr"):
        return ("amber", f"G3 wired ({tiers} tier(s)) but it excludes PR builds, so it runs after "
                         f"the merge — where blocking is no longer possible. Scope it with the "
                         f"`stageCondition` parameter to run on PRs if you want it to gate")
    if facts.get("g1g2_required") is None:
        return "amber", f"G3 wired ({tiers} tier(s)) and runs on PRs; branch policy not readable"
    if not facts.get("g1g2_required"):
        return ("amber", f"G3 wired ({tiers} tier(s)) and runs on PRs, but the pipeline is not "
                         f"REQUIRED in branch policy — it can be bypassed")
    return "green", f"G3 wired ({tiers} tier(s)), runs on PRs and is REQUIRED (can block a merge)"


def score_container_scan(mode: str | None) -> tuple[str, str]:
    """Image scanning is the one G3 gate that ships OFF by default, so it needs to be visible.

    `containerScanMode` defaults to `not-applicable` because an existing project cannot absorb a
    new gate's pre-existing findings into an already-seeded baseline. That default is defensible,
    but an UNEXAMINED default is the failure mode this whole report exists to catch -- a control
    that is not running while everyone assumes it is. So it is scored, not assumed:
      enforce        -> green, blocking on new CVEs
      warn           -> amber, running and reporting (the adoption step)
      not-applicable -> amber, a legitimate choice IF a platform control covers it
      absent         -> red, nobody has looked at it
    Nothing here is green by omission.
    """
    if not mode:
        return ("red", "containerScanMode not set — OS packages inside the image (openssl, glibc, "
                       "curl, zlib) are covered by NO gate. Set it, even to not-applicable.")
    m = mode.strip().lower()
    if m == "enforce":
        return "green", "image scanning enforced (blocks new CVEs)"
    if m == "warn":
        return "amber", "image scanning runs but does not block — adopt the findings, then enforce"
    if m == "not-applicable":
        return ("amber", "image scanning delegated (containerScanMode: not-applicable) — confirm a "
                         "platform control does it and that §12 records which one")
    return "red", f"containerScanMode: `{mode}` is not a recognised value"


def build_scorecard(facts: dict) -> dict:
    """Turn raw facts into RAG'd areas + an overall %. Transparent and weight-free on purpose."""
    areas = {
        "Spec coverage": score_spec_coverage(facts.get("specs_covering_open", 0),
                                             facts.get("open_items", 0)),
        "Spec graduation": score_spec_graduation(facts.get("specs_by_status", {})),
        "Gate enforcement (G1/G2)": score_gate_enforcement(facts.get("g1g2_present", False),
                                                           facts.get("g1g2_required")),
        "G3 security tier": score_g3_enforcement(facts),
        "Container image scanning": score_container_scan(facts.get("container_scan_mode")),
        "Platform gate": score_platform_gate(facts.get("platform_gate_status"),
                                             facts.get("platform_gate_age_days"),
                                             facts.get("deploy_readiness")),
        "Waiver health": score_waivers(facts.get("waivers_active", 0), facts.get("waivers_expired", 0),
                                       facts.get("waivers_expiring", 0)),
        "Architecture decisions": score_count(facts.get("adrs", 0), 3, 1, "ADR(s)"),
        "Lessons captured": score_count(facts.get("lessons", 0), 3, 1, "project lesson file(s)"),
        "Metrics cadence": score_metrics_cadence(facts.get("days_since_metrics")),
        "Steady state": score_steady_state(facts.get("brownfield_mode")),
    }
    scored = [RAG_SCORE[r] for r, _ in areas.values() if RAG_SCORE[r] is not None]
    overall = round(100.0 * sum(scored) / len(scored)) if scored else 0
    return {"generated": dt.date.today().isoformat(),
            "overall_pct": overall,
            "overall_rag": rag(overall >= 75, overall >= 45),
            "areas": {k: {"rag": v[0], "detail": v[1]} for k, v in areas.items()},
            "facts": facts}


# --------------------------------------------------------------------------- repo scanning
STATUS_RE = re.compile(r"^\s*[-*]?\s*\**status\**\s*[:=]\s*`?([A-Za-z_]+)`?", re.IGNORECASE | re.MULTILINE)


def _spec_status(text: str) -> str:
    m = STATUS_RE.search(text)
    return m.group(1).strip().lower() if m else "unknown"


def scan_repo(root: Path) -> dict:
    facts: dict = {}

    specs_dir = root / "specs"
    by_status: dict[str, int] = {}
    if specs_dir.is_dir():
        for f in specs_dir.glob("*.md"):
            if f.name.startswith("_TEMPLATE"):
                continue
            s = _spec_status(f.read_text(encoding="utf-8", errors="replace"))
            by_status[s] = by_status.get(s, 0) + 1
    facts["specs_by_status"] = by_status
    facts["specs_total"] = sum(by_status.values())

    # Pipelines come in two kinds and conflating them is what produced a false green.
    #
    #   PROJECT pipelines  — the root azure-pipelines.yml and friends. These are what the team
    #                        actually wired, so they are the only evidence that a gate RUNS here.
    #   FRAMEWORK templates — framework/pipelines/*.yml, shipped identically to every project.
    #                        Useful for resolving parameter DEFAULTS, and useless as evidence of
    #                        anything, because their presence says only "setup was run".
    #
    # v1.37.1 added the framework templates to a single combined blob, so `g3-static` matched in
    # every project whether or not G3 was wired — the exact "presence scores green" failure this
    # report's own header forbids. They stay separate now.
    def _read(patterns, cap=40):
        seen: set[Path] = set()
        text = ""
        for pattern in patterns:
            for f in sorted(root.glob(pattern)):
                if f in seen or len(seen) >= cap:
                    continue
                seen.add(f)
                text += f.read_text(encoding="utf-8", errors="replace")
        return text

    project_text = _read(("azure-pipelines*.yml", ".azure-pipelines*.yml", "*.yml",
                          ".azuredevops/**/*.yml", "pipelines/*.yml", ".pipelines/*.yml"))
    framework_text = _read(("framework/pipelines/azure-pipelines*.yml",))
    pipeline_text = project_text + framework_text      # defaults may legitimately come from either

    facts["g1g2_present"] = bool(re.search(r"g1|G1\b", project_text)
                                 and re.search(r"g2|G2\b", project_text))
    # Evidence of WIRING comes from the project's own pipelines only.
    facts["g3_tiers"] = len(set(re.findall(r"g3-(static|deploy)", project_text)))
    facts["g3_wired"] = facts["g3_tiers"] > 0 or bool(
        re.search(r"runG3\s*:\s*true|azure-pipelines\.g3", project_text))

    # Can G3 block? A stage that excludes PR builds runs AFTER the merge, where blocking is
    # impossible — so the condition text is the evidence, not the stage's existence.
    g3_block = re.search(r"(?s)(?:G3_Static|G3_Deploy|azure-pipelines\.g3).{0,2000}", project_text)
    scope = g3_block.group(0) if g3_block else ""
    facts["g3_runs_on_pr"] = bool(scope) and not re.search(
        r"ne\(\s*variables\[['\"]Build\.Reason['\"]\]\s*,\s*['\"]PullRequest['\"]", scope)
    # A job that cannot fail the build cannot gate it.
    facts["g3_continue_on_error"] = sorted(set(
        re.findall(r"(?m)^\s*-?\s*job:\s*(\S+)(?=(?:.(?!^\s*-?\s*job:))*?continueOnError:\s*true)",
                   scope, re.DOTALL))) if scope else []
    if not facts["g3_continue_on_error"] and re.search(r"continueOnError:\s*true", scope):
        facts["g3_continue_on_error"] = ["(a G3 job)"]

    # containerScanMode: the project's own value wins; otherwise the shipped default.
    m = re.search(r"containerScanMode\s*:\s*'?\"?([a-zA-Z-]+)", project_text)
    if not m:
        m = re.search(r"name:\s*containerScanMode.*?default:\s*'?\"?([a-zA-Z-]+)",
                      pipeline_text, re.DOTALL)
    facts["container_scan_mode"] = m.group(1) if m else None

    # Platform gate: status + how long it has been in that state.
    gate_status, age = None, None
    ops = root / "docs" / "ops"
    if ops.is_dir():
        for f in sorted(ops.glob("platform-prerequisites-*.md")):
            text = f.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"(?mi)^\s*gate_status:\s*([A-Za-z_]+)", text)
            if m:
                gate_status = m.group(1)
                d = re.search(r"(?mi)^\s*last_updated:\s*(\d{4}-\d{2}-\d{2})", text)
                if d:
                    age = (dt.date.today() - dt.date.fromisoformat(d.group(1))).days
                if gate_status.lower() != "go":
                    break            # report the worst gate, not the first
    facts["platform_gate_status"], facts["platform_gate_age_days"] = gate_status, age

    # Waivers (§12.11) — reuse the same table shape waiver-check.py enforces.
    active = expired = expiring = 0
    agent_md = root / "framework" / "agent.md"
    if agent_md.is_file():
        text = agent_md.read_text(encoding="utf-8", errors="replace")
        today = dt.date.today()
        for line in text.splitlines():
            s = line.strip()
            if not s.startswith("|") or "e.g." in s.lower():
                continue
            if "active" not in s.lower():
                continue
            active += 1
            d = re.search(r"\d{4}-\d{2}-\d{2}", s)
            if d:
                exp = dt.date.fromisoformat(d.group(0))
                if exp < today:
                    expired += 1
                elif (exp - today).days <= 30:
                    expiring += 1
    facts["waivers_active"], facts["waivers_expired"], facts["waivers_expiring"] = active, expired, expiring

    adr_dir = root / "docs" / "adr"
    facts["adrs"] = len([f for f in adr_dir.glob("*.md")
                         if not f.name.lower().startswith("readme")]) if adr_dir.is_dir() else 0

    # Lessons: count only the project's OWN lessons — the shipped starters don't prove a learning loop.
    lessons_dir = root / "framework" / "agents" / "memory" / "_lessons"
    lessons = 0
    if lessons_dir.is_dir():
        for f in lessons_dir.glob("*.md"):
            if f.name.startswith("_") or f.name.lower().startswith("readme"):
                continue
            if "STARTER LESSON" in f.read_text(encoding="utf-8", errors="replace"):
                continue
            lessons += 1
    facts["lessons"] = lessons

    metrics_dir = root / "docs" / "metrics"
    newest = None
    if metrics_dir.is_dir():
        stamps = [f.stat().st_mtime for f in metrics_dir.glob("*.md")]
        if stamps:
            newest = (dt.datetime.now() - dt.datetime.fromtimestamp(max(stamps))).days
    facts["days_since_metrics"] = newest

    bf = None
    if agent_md.is_file():
        # F35 — the shared reader: `brownfield_mode\W+(true|false)` read the untouched template line
        # (`true` | `false`) as `true`, so every greenfield project was reported as still brownfield.
        v = agent_md_field(agent_md.read_text(encoding="utf-8", errors="replace"),
                           "brownfield_mode", "true|false")
        if v:
            bf = v.lower() == "true"
    facts["brownfield_mode"] = bf

    readiness = None
    if agent_md.is_file():
        # The shared reader (F35): a regex matched the template's CHOICE line (`ready` | `not_ready` | …)
        # as the value, so a greenfield project read as deploy-ready and its platform gate showed red.
        readiness = agent_md_field(agent_md.read_text(encoding="utf-8", errors="replace"),
                                   "deploy_readiness", "ready|not_ready|not_applicable")
    facts["deploy_readiness"] = readiness
    return facts


# --------------------------------------------------------------------------- optional ADO enrichment
def _auth_header(pat: str | None, tenant: str | None) -> str:
    if pat:
        return "Basic " + base64.b64encode(f":{pat}".encode()).decode()
    # v1.37.1: was shell=True, which the pack's own SAST gate blocks (B602) -- and it was never
    # needed: every argument is known here, so pass a list and use no shell at all.
    cmd = ["az", "account", "get-access-token", "--resource", ADO_RESOURCE_ID]
    if tenant:
        cmd += ["--tenant", tenant]
    cmd += ["--query", "accessToken", "-o", "tsv"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    except OSError as exc:
        raise AdoptionError(f"could not run the Azure CLI: {exc}") from exc
    if out.returncode != 0 or not out.stdout.strip():
        raise AdoptionError("no ADO credentials (use --pat/$ADO_PAT or `az login`).")
    return f"Bearer {out.stdout.strip()}"


def _get(url: str, auth: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": auth, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:        # noqa: S310 — fixed https host
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise AdoptionError(f"ADO returned {exc.code} for {url}") from exc
    except urllib.error.URLError as exc:
        raise AdoptionError(f"could not reach ADO ({exc.reason})") from exc


def enrich_from_ado(facts: dict, org: str, project: str, auth: str, tags: str | None) -> dict:
    """Add the two signals the repo cannot show: open-item count and branch-policy ENFORCEMENT."""
    base = f"https://dev.azure.com/{org}/{project}/_apis"
    try:
        pol = _get(f"{base}/policy/configurations?api-version={API}", auth)
        build_policies = [p for p in pol.get("value", [])
                          if "build" in str(p.get("type", {}).get("displayName", "")).lower()
                          and p.get("isEnabled")]
        facts["g1g2_required"] = any(p.get("isBlocking") for p in build_policies) if build_policies else False
    except AdoptionError as exc:
        log.warning("branch-policy enforcement unreadable (%s) — scoring it as UNKNOWN.", exc)
        facts["g1g2_required"] = None

    try:
        clauses = [f"[System.TeamProject] = '{project}'", "[System.WorkItemType] = 'User Story'",
                   "[System.State] NOT IN ('Done','Closed','Removed')"]
        if tags:
            clauses += [f"[System.Tags] CONTAINS '{t.strip()}'" for t in tags.split(",") if t.strip()]
        req = urllib.request.Request(
            f"{base}/wit/wiql?api-version={API}",
            data=json.dumps({"query": "SELECT [System.Id] FROM WorkItems WHERE " + " AND ".join(clauses)}).encode(),
            headers={"Authorization": auth, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:        # noqa: S310
            open_items = len(json.loads(r.read().decode("utf-8")).get("workItems", []))
        facts["open_items"] = open_items
        # Approximation: a spec file per covered item. Refine if your spec ids differ from work-item ids.
        facts["specs_covering_open"] = min(facts.get("specs_total", 0), open_items)
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as exc:
        log.warning("open-item count unavailable (%s) — spec coverage will score n/a.", exc)
    return facts


# --------------------------------------------------------------------------- rendering
BADGE = {"green": "🟢", "amber": "🟡", "red": "🔴", "n/a": "⚪"}


def to_markdown(card: dict) -> str:
    rows = "\n".join(f"| {BADGE[v['rag']]} {name} | {v['rag']} | {v['detail']} |"
                     for name, v in card["areas"].items())
    reds = [n for n, v in card["areas"].items() if v["rag"] == "red"]
    nxt = (f"**Next action:** clear the red area(s) first — {', '.join(reds)}."
           if reds else "**Next action:** hold the line; move ambers to green.")
    return (
        f"# Framework adoption scorecard — {card['generated']}\n\n"
        f"## Overall: {BADGE[card['overall_rag']]} **{card['overall_pct']}%**\n\n"
        "| Area | RAG | Detail |\n|---|---|---|\n" + rows + "\n\n"
        "> **Gate enforcement is scored on whether a gate can BLOCK a merge, not on whether the YAML\n"
        "> exists.** A pipeline that runs but cannot block changes no behaviour — presence scores amber.\n\n"
        f"{nxt}\n"
    )


# --------------------------------------------------------------------------- entry point
def parse_args(argv):
    p = argparse.ArgumentParser(description="Framework adoption scorecard (computed).")
    p.add_argument("--repo-root", default=".", help="Project root to scan.")
    p.add_argument("--org", help="ADO organisation (optional — enables the enforcement signal).")
    p.add_argument("--project", help="ADO project (optional).")
    p.add_argument("--tags", help="Comma-separated tags scoping the team (optional).")
    p.add_argument("--pat", help="ADO PAT (else $ADO_PAT, else an Azure CLI token).")
    p.add_argument("--tenant", help="Entra tenant id, if the ADO org differs from your default az login.")
    p.add_argument("--out", help="Where to write the JSON scorecard.")
    p.add_argument("--markdown", help="Where to write the markdown scorecard.")
    return p.parse_args(argv)


def _force_utf8_stdout() -> None:
    """Windows consoles default to cp1252, which cannot encode the RAG badges — force UTF-8."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    _force_utf8_stdout()
    args = parse_args(argv)
    root = Path(args.repo_root).resolve()
    if not root.is_dir():
        log.error("adoption-report could not run: --repo-root not found: %s", root)
        return 2

    facts = scan_repo(root)
    if args.org and args.project:
        try:
            facts = enrich_from_ado(facts, args.org, args.project,
                                    _auth_header(args.pat or os.environ.get("ADO_PAT"), args.tenant),
                                    args.tags)
        except AdoptionError as exc:
            log.warning("ADO enrichment skipped (%s) — reporting repo-only signals.", exc)
    else:
        log.info("repo-only mode: pass --org/--project to also score branch-policy ENFORCEMENT.")

    card = build_scorecard(facts)
    report = to_markdown(card)
    if args.out:
        Path(args.out).write_text(json.dumps(card, indent=2), encoding="utf-8")
        log.info("adoption JSON -> %s", args.out)
    if args.markdown:
        Path(args.markdown).write_text(report, encoding="utf-8")
        log.info("markdown -> %s", args.markdown)
    if not args.out and not args.markdown:
        print(report)
    log.info("adoption: %s%% (%s)", card["overall_pct"], card["overall_rag"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
