#!/usr/bin/env python3
"""The framework feedback pack — the project's KPIs for the framework team, with nothing private in it.

Two steps (agent.md §12.17 "Framework feedback"; monthly):

  python framework/scripts/feedback_pack.py sessions
      Anyone, optional. Reads THIS repo's Claude Code sessions of the month on this machine (the session
      folders under ~/.claude/projects whose recorded working directory is the repo) and writes counts
      only — which framework skills loaded, and whether they loaded at their moment — to
      .sdlc/feedback/sessions-<random>.json (git-ignored). Give the file to the Dev Lead.

  python framework/scripts/feedback_pack.py build --adoption <adoption.json> [--current <kpis.json>]
                                                 [--baseline <baseline.json>] [--sessions <files>...]
      The Dev Lead, or the metrics pipeline. Writes framework-feedback-<YYYY-MM>.json for the Dev Lead
      to forward to the framework team (the address is in agent.md §12.17).

WHAT THE PACK CAN CONTAIN — an ALLOW-LIST: counts, rates, booleans, known enums and framework names
(sdlc-* skills, agent.md sections, FP ids, gates). Every other field is dropped, so a field added
upstream stays out until it is added here. Never: a name, an email, a prompt, a path, code, a work-item
id, a tag, the repo / org / project / team, a date finer than the month. Per-person session files are
merged into project totals; no individual file reaches the pack. Before writing, a leak scan refuses a
pack in which any string looks like an email, URL, host, path, GUID, work-item id, or names this repo,
its ADO org / project / team, or the git user.

Stdlib only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import secrets
import subprocess
import sys
import uuid
from pathlib import Path

SCHEMA = 1
NOTICE = ("Framework feedback pack. Counts, rates and framework names only: no names, prompts, code, "
          "work items or project details. Read it before sending.")
ROOT = Path(__file__).resolve().parents[2]        # <repo>/framework/scripts/feedback_pack.py
CLAUDE_PROJECTS = Path.home() / ".claude" / "projects"
ID_FILE = "framework/feedback-id"

# ---------------------------------------------------------------------------------------------- sessions
# The chain checks of tools/buddy-eval/run.py (sequence / chain_checks), so field numbers and eval numbers
# mean the same thing. Keep the two in step.
CORE = {"sdlc-start-session", "sdlc-manage-memory", "sdlc-prepare-deliverable", "sdlc-sync-artifacts",
        "sdlc-hand-off", "sdlc-open-parallel-stream"}
KNOWLEDGE = re.compile(r"^sdlc-(stack-[a-z-]+|devops-guide|architecture-patterns)$")
CODE_FILE = re.compile(r"\.(java|py|tsx?|jsx?|cs|kt|go|xml|gradle|csproj|tf|bicep|sql|ya?ml|properties)$|Dockerfile$")
NOT_DELIVERABLE = re.compile(r"/memory/|/\.sdlc/|/\.claude/memory/|docs/deferred-work\.md$")
SKILL_NAME = re.compile(r"^sdlc-[a-z0-9-]+$")
# The session-start hook's last line (framework/scripts/session_start.py): the status block was in context.
HOOK_MARK = re.compile(r"sdlc-start-session: (not )?needed")
COUNTERS = ("sessions", "status_hook", "start_session_loaded", "task_skill_loaded", "handoff_loaded")
CHECKS = {"chain: readiness": "readiness_before_deliverable",
          "chain: stack": "knowledge_before_code",
          "chain: task skill": "task_before_prepare"}


def encode(path: Path) -> str:
    """Claude Code names a session folder after its cwd, every non-alphanumeric character as '-'."""
    return re.sub(r"[^a-zA-Z0-9]", "-", str(path)).lower()


def read_preloads(repo: Path) -> dict[str, list[str]]:
    """buddy → the skills its .claude/agents/<buddy>.md preloads (injected, so never a tool call)."""
    out = {}
    for f in sorted((repo / ".claude" / "agents").glob("*.md")):
        text = f.read_text(encoding="utf-8", errors="replace")
        m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.DOTALL)
        sk = re.search(r"(?m)^skills:\s*\n((?:\s+- .*\n?)+)", m.group(1) + "\n") if m else None
        if sk:
            out[f.stem] = [ln.strip()[2:].strip().strip("'\"") for ln in sk.group(1).splitlines() if ln.strip()]
    return out


def sequence(calls, preloads) -> list[tuple[str, str]]:
    out = []
    for name, inp in calls:
        if name in ("Agent", "Task") and str(inp.get("subagent_type", "")).lower() in preloads:
            out += [("load", sk) for sk in preloads[str(inp["subagent_type"]).lower()]]
        elif name == "Skill" and inp.get("skill"):
            out.append(("load", str(inp["skill"])))
        elif name == "Read":
            m = re.search(r"\.claude[\\/]+skills[\\/]+([a-z0-9-]+)[\\/]+SKILL\.md", str(inp.get("file_path", "")))
            if m:
                out.append(("load", m.group(1)))
        elif name in ("Edit", "Write", "MultiEdit"):
            out.append(("write", str(inp.get("file_path", "")).replace("\\", "/")))
    return out


def chain_checks(seq) -> dict[str, bool]:
    """Only the checks that apply to the session, each True / False (the same rules as buddy-eval)."""
    res = {}

    def loaded_before(i, ok):
        return any(k == "load" and ok(v) for k, v in seq[:i])

    first_doc = next((i for i, (k, v) in enumerate(seq) if k == "write" and not NOT_DELIVERABLE.search(v)), None)
    if first_doc is not None:
        handoff = "/specs/" in seq[first_doc][1] and loaded_before(first_doc, lambda s: s == "sdlc-hand-off")
        res["readiness_before_deliverable"] = handoff or loaded_before(first_doc, lambda s: s == "sdlc-prepare-deliverable")
    first_code = next((i for i, (k, v) in enumerate(seq) if k == "write" and CODE_FILE.search(v)
                       and not NOT_DELIVERABLE.search(v)), None)
    if first_code is not None:
        res["knowledge_before_code"] = loaded_before(first_code, lambda s: bool(KNOWLEDGE.match(s)))
    loads = [v for k, v in seq if k == "load"]
    task = [s for s in loads if s not in CORE and not KNOWLEDGE.match(s) and SKILL_NAME.match(s)]
    if "sdlc-prepare-deliverable" in loads and task:
        res["task_before_prepare"] = loads.index(task[0]) < loads.index("sdlc-prepare-deliverable")
    return res


def _records(path: Path):
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                yield json.loads(line), line
            except json.JSONDecodeError:
                continue


def _inside(cwd: str, repo: Path) -> bool:
    try:
        Path(cwd).resolve().relative_to(repo)
        return True
    except (ValueError, OSError):
        return False


def find_sessions(repo: Path, claude_dir: Path) -> list[tuple[Path, list[Path]]]:
    """(main transcript, its sub-agent transcripts) for every session run in the repo or a folder in it.
    Claude Code shortens a long folder name, so only a prefix of it is compared; the prefix can also match
    a sibling repo ("app" / "app-v2"): the cwd recorded in the session decides."""
    prefix, out = encode(repo)[:48], []
    if not claude_dir.is_dir():
        return out
    for project in claude_dir.iterdir():
        if not project.is_dir() or not project.name.lower().startswith(prefix):
            continue
        for t in sorted(project.glob("*.jsonl")):
            cwd = next((r.get("cwd") for r, _ in _records(t) if r.get("cwd")), None)
            if cwd and _inside(cwd, repo):
                out.append((t, sorted((project / t.stem / "subagents").glob("*.jsonl"))))
    return out


def session_metrics(main: Path, subs: list[Path], preloads, month: str) -> dict | None:
    """One session's counts, or None when it didn't start in `month` (YYYY-MM) or did nothing."""
    events, started, hook = [], None, False
    for path in [main, *subs]:
        for rec, line in _records(path):
            ts = str(rec.get("timestamp") or "")
            if path == main and ts and started is None:
                started = ts[:7]
            # Only the hook's own record: a file or command that mentions the text is not the hook.
            if (not hook and rec.get("type") == "attachment"
                    and (rec.get("attachment") or {}).get("type") == "hook_additional_context"
                    and HOOK_MARK.search(line)):
                hook = True
            if rec.get("type") != "assistant":
                continue
            for block in (rec.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    events.append((ts, block.get("name"), block.get("input") or {}))
    if started != month or not events:
        return None
    events.sort(key=lambda e: e[0])                 # the sub-agents' calls in the order they happened
    seq = sequence([(n, i) for _, n, i in events], preloads)
    loads = [v for k, v in seq if k == "load"]
    return {"status_hook": hook, "loads": loads, "checks": chain_checks(seq)}


def empty_sessions(month: str) -> dict:
    return {"schema": SCHEMA, "kind": "sessions", "month": month, "tool": "claude",
            **{c: 0 for c in COUNTERS}, "checks": {k: {"pass": 0, "of": 0} for k in CHECKS.values()},
            "skill_loads": {}}


def add_session(acc: dict, m: dict) -> None:
    acc["sessions"] += 1
    acc["status_hook"] += int(m["status_hook"])
    acc["start_session_loaded"] += int("sdlc-start-session" in m["loads"])
    acc["task_skill_loaded"] += int(any(SKILL_NAME.match(s) and s not in CORE and not KNOWLEDGE.match(s)
                                        for s in m["loads"]))
    acc["handoff_loaded"] += int("sdlc-hand-off" in m["loads"])
    for k, ok in m["checks"].items():
        acc["checks"][k]["of"] += 1
        acc["checks"][k]["pass"] += int(ok)
    for s in set(m["loads"]):
        key = s if SKILL_NAME.match(s) else "other"   # an approved external skill is not ours to name
        acc["skill_loads"][key] = acc["skill_loads"].get(key, 0) + 1


def cmd_sessions(args) -> int:
    repo = Path(args.repo_root).resolve()
    month = args.month or dt.date.today().strftime("%Y-%m")
    claude_dir = Path(args.claude_dir).expanduser() if args.claude_dir else CLAUDE_PROJECTS
    preloads = read_preloads(repo)
    acc = empty_sessions(month)
    for main, subs in find_sessions(repo, claude_dir):
        m = session_metrics(main, subs, preloads, month)
        if m:
            add_session(acc, m)
    out = Path(args.out) if args.out else repo / ".sdlc" / "feedback" / f"sessions-{secrets.token_hex(4)}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(acc, indent=2), encoding="utf-8")
    print(f"  {acc['sessions']} session(s) of {month} counted (counts only) -> {out}")
    print("  Give this file to your Dev Lead for the monthly framework feedback pack.")
    return 0


# ---------------------------------------------------------------------------------------------- build
RAGS = {"green", "amber", "red", "grey", "gray", "na", "n/a", None}
ADOPTION_AREAS = ("Spec coverage", "Spec graduation", "Gate enforcement (G1/G2)", "G3 security tier",
                  "Container image scanning", "Platform gate", "Waiver health", "Architecture decisions",
                  "Lessons captured", "Metrics cadence", "Steady state")
ADOPTION_NUMBERS = ("adrs", "days_since_metrics", "g3_tiers", "lessons", "open_items", "platform_gate_age_days",
                    "specs_covering_open", "specs_total", "waivers_active", "waivers_expired", "waivers_expiring")
ADOPTION_BOOLS = ("g1g2_present", "g1g2_required", "g3_continue_on_error", "g3_runs_on_pr", "g3_wired")
ADOPTION_ENUMS = ("brownfield_mode", "container_scan_mode", "deploy_readiness", "platform_gate_status")
SPEC_STATUSES = {"draft", "requirements_approved", "design_approved", "implemented", "merged", "approved",
                 "done", "discovered", "active", "graduated", "closed"}
# (group, field) pairs of baseline-metrics.py compute_baseline() that are numbers
KPIS = (("velocity", "mean"), ("velocity", "stdev"), ("sp_per_fte", "value"),
        ("cycle_time", "median_days"), ("cycle_time", "p90_days"), ("cycle_time", "sample"),
        ("lead_time", "median_days"), ("lead_time", "p90_days"), ("lead_time", "sample"),
        ("bugs", "total"), ("bugs", "escape_rate_pct"), ("bugs", "density_per_story"),
        ("rework", "pct"), ("sprint_completion", "committed"), ("sprint_completion", "done"),
        ("sprint_completion", "pct"), ("pr_merge_time", "median_hours"), ("pr_merge_time", "p90_hours"),
        ("pr_merge_time", "sample"), ("team", "fte"))
COMPUTABLE = ("cycle_time", "lead_time", "velocity / SP-FTE", "bug_escape_rate", "rework_rate", "pr_merge_time")
MIN_TEAM = 5                                     # a smaller head-count could point at people
IMPACT_RE = re.compile(r"(?im)^\s*[-*]?\s*Framework impact:\s*(.+)$")
IDENT_RES = (re.compile(r"\bsdlc-[a-z0-9-]+\b"), re.compile(r"\bagent\.md\s*§\s*\d+(?:\.\d+)?"),
             re.compile(r"\bAGENTS\.md\b"), re.compile(r"\bFP-\d{2}\b"),
             re.compile(r"\bG(?:1|2|3)(?:-(?:Static|Deploy))?\b"), re.compile(r"\bwit_[a-z_]+\b"))


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _enum(v):
    return v if isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", v) else (None if v is None else "other")


def adoption_block(card: dict) -> dict:
    facts = card.get("facts") or {}
    areas = card.get("areas") or {}
    out = {"overall_pct": _num(card.get("overall_pct")),
           "overall_rag": card.get("overall_rag") if card.get("overall_rag") in RAGS else "other",
           "areas": {a: (areas[a].get("rag") if areas[a].get("rag") in RAGS else "other")
                     for a in ADOPTION_AREAS if isinstance(areas.get(a), dict)}}
    out.update({k: _num(facts.get(k)) for k in ADOPTION_NUMBERS})
    out.update({k: facts.get(k) if isinstance(facts.get(k), bool) else None for k in ADOPTION_BOOLS})
    out.update({k: _enum(facts.get(k)) for k in ADOPTION_ENUMS})
    by_status, other = {}, 0
    for status, n in (facts.get("specs_by_status") or {}).items():
        if _num(n) is None:
            continue
        if str(status).lower() in SPEC_STATUSES:
            by_status[str(status).lower()] = by_status.get(str(status).lower(), 0) + n
        else:
            other += n
    out["specs_by_status"] = {**by_status, **({"other": other} if other else {})}
    return out


def kpis(b: dict) -> dict:
    out = {f"{g}.{f}": _num((b.get(g) or {}).get(f)) for g, f in KPIS}
    out["buckets"], out["work_items"] = _num(b.get("buckets")), _num(b.get("work_items"))
    team = _num((b.get("team") or {}).get("distinct_assignees"))
    out["team.distinct_assignees"] = team if team is not None and team >= MIN_TEAM else None
    month = str((b.get("window") or {}).get("until") or "")[:7]
    out["window_month"] = month if re.fullmatch(r"\d{4}-\d{2}", month) else None
    out["computable"] = {k: v for k, v in (b.get("computable") or {}).items() if k in COMPUTABLE and isinstance(v, bool)}
    return out


def productivity_block(baseline: dict | None, current: dict | None) -> dict:
    out = {"baseline": kpis(baseline) if baseline else None, "current": kpis(current) if current else None}
    if baseline and current:
        out["change_pct"] = {k: round((current_v - base_v) / abs(base_v) * 100.0, 1)
                             for k, base_v in out["baseline"].items()
                             if isinstance(base_v, (int, float)) and base_v
                             and isinstance(current_v := out["current"].get(k), (int, float))}
    return out


def impact_block(repo: Path) -> dict:
    count, idents = 0, {}
    for f in sorted((repo / "framework" / "agents" / "memory" / "_lessons").glob("*.md")):
        if f.name.startswith("_") or f.name.lower().startswith("readme"):
            continue                                   # the template and the writing contract: examples
        for m in IMPACT_RE.finditer(f.read_text(encoding="utf-8", errors="replace")):
            if m.group(1).strip().startswith("<"):
                continue                               # a placeholder, not a lesson
            count += 1
            for rx in IDENT_RES:
                for ident in {re.sub(r"\s+", " ", x) for x in rx.findall(m.group(1))}:
                    idents[ident] = idents.get(ident, 0) + 1
    return {"count": count, "names": dict(sorted(idents.items()))}


def merge_sessions(files: list[Path], month: str) -> dict | None:
    if not files:
        return None
    acc = empty_sessions(month)
    acc["people_files"] = 0
    for f in files:
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        if d.get("kind") != "sessions" or d.get("month") != month:
            print(f"  skipped {Path(f).name}: not a sessions file of {month}")
            continue
        acc["people_files"] += 1
        for c in COUNTERS:
            acc[c] += int(_num(d.get(c)) or 0)
        for k in CHECKS.values():
            for part in ("pass", "of"):
                acc["checks"][k][part] += int(_num(((d.get("checks") or {}).get(k) or {}).get(part)) or 0)
        for s, n in (d.get("skill_loads") or {}).items():
            key = s if SKILL_NAME.match(str(s)) else "other"
            acc["skill_loads"][key] = acc["skill_loads"].get(key, 0) + int(_num(n) or 0)
    n = acc["sessions"]
    rates = {c: (round(100.0 * acc[c] / n, 1) if n else None) for c in COUNTERS[1:]}
    rates.update({k: (round(100.0 * v["pass"] / v["of"], 1) if v["of"] else None) for k, v in acc["checks"].items()})
    return {"people_files": acc["people_files"], "sessions": n, "tool": "claude", "rates_pct": rates,
            "checks": acc["checks"], "skill_loads": dict(sorted(acc["skill_loads"].items()))}


# ---------------------------------------------------------------------------------------------- leak scan
def private_names(repo: Path) -> set[str]:
    """What must never appear: the repo, its ADO org / project / team, the git user."""
    names = {repo.name}
    for args in (["config", "user.name"], ["config", "user.email"], ["remote", "get-url", "origin"]):
        try:
            r = subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, timeout=10,
                               stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
            v = r.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            v = ""
        if args[0] == "remote" and v:
            names.update(p for p in re.split(r"[/:@]", re.sub(r"^\w+://", "", v)) if p and p != "_git")
        elif v:
            names.add(v)
    texts = []
    for rel in ("framework/agent.md", ".mcp.json", ".vscode/mcp.json", ".cursor/mcp.json"):
        p = repo / rel
        if p.is_file():
            texts.append(p.read_text(encoding="utf-8", errors="replace"))
    for t in texts:
        names.update(re.findall(r'"ado_mcp_(?:project|team)"\s*:\s*"([^"<>]+)"', t))
        names.update(re.findall(r'"@azure-devops/mcp(?:@[^"]*)?",\s*"([^"<>]+)"', t))
    generic = {"main", "master", "origin", "https", "http", "git", "dev.azure.com", "github.com", "com"}
    return {n.strip() for n in names if len(n.strip()) >= 4 and n.strip().lower() not in generic}


LEAKS = (("an email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
         ("a URL", re.compile(r"(?i)\b(?:https?|ftp|ssh)://")),
         ("a host", re.compile(r"(?i)\b[a-z0-9-]+\.(?:com|net|org|io|local|internal|corp|cloud|azure|windows)\b")),
         ("a path", re.compile(r"[A-Za-z]:\\|(?:^|[\s(])[\w.-]+[\\/][\w.\\/-]*\.\w{1,6}\b|^/")),
         ("a work-item id", re.compile(r"\b(?:US|TS|E|F|PBI|BUG)-\d+\b|#\d{2,}")),
         ("a GUID", re.compile(r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")))


def leaks(pack: dict, names: set[str], own_id: str) -> list[str]:
    found = []

    def walk(v, where):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(k, f"{where} (key)")
                walk(x, f"{where}.{k}")
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{where}[{i}]")
        elif isinstance(v, str) and v != own_id and v != NOTICE:
            for what, rx in LEAKS:
                if rx.search(v):
                    found.append(f"{where}: looks like {what}: {v[:60]!r}")
            for n in names:
                if re.search(rf"(?i)(?<![\w-]){re.escape(n)}(?![\w-])", v):
                    found.append(f"{where}: names this project or its people ({n[:2]}…)")
    walk(pack, "pack")
    return found


def project_id(repo: Path) -> str:
    f = repo / ID_FILE
    if f.is_file() and re.fullmatch(r"[0-9a-f-]{36}", f.read_text(encoding="utf-8").strip()):
        return f.read_text(encoding="utf-8").strip()
    pid = str(uuid.uuid4())
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(pid + "\n", encoding="utf-8")
    print(f"  created {ID_FILE} (a random id, so the framework team can follow this project's trend "
          f"without knowing which project it is) — commit it.")
    return pid


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else None


def cmd_build(args) -> int:
    repo = Path(args.repo_root).resolve()
    month = args.month or dt.date.today().strftime("%Y-%m")
    vf = repo / "framework" / "VERSION"
    pid = project_id(repo)
    pack = {"pack": {"schema": SCHEMA, "notice": NOTICE, "month": month, "project_id": pid,
                     "framework_version": vf.read_text(encoding="utf-8").strip() if vf.is_file() else None},
            "adoption": adoption_block(_load(args.adoption)) if args.adoption else None,
            "productivity": productivity_block(_load(args.baseline), _load(args.current))
            if (args.baseline or args.current) else None,
            "framework_impact": impact_block(repo),
            "sessions": merge_sessions([Path(f) for f in args.sessions or []], month)}
    fv = pack["pack"]["framework_version"]
    if fv is not None and not re.fullmatch(r"\d+\.\d+\.\d+", fv):
        pack["pack"]["framework_version"] = "other"
    problems = leaks(pack, private_names(repo), pid)
    if problems:
        print("  REFUSED — the pack would carry private data (nothing written):")
        for p in problems:
            print(f"    - {p}")
        return 1
    out = Path(args.out) if args.out else repo / f"framework-feedback-{month}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Framework feedback pack -> {out}")
    print("  Read it, then send it to the address in framework/agent.md §12.17 (Framework feedback).")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sessions", help="count this repo's Claude Code sessions of the month (counts only)")
    s.add_argument("--repo-root", default=str(ROOT))
    s.add_argument("--month", help="YYYY-MM (default: this month)")
    s.add_argument("--claude-dir", help="Claude Code's projects folder (default: ~/.claude/projects)")
    s.add_argument("--out")
    b = sub.add_parser("build", help="build the monthly framework feedback pack")
    b.add_argument("--repo-root", default=str(ROOT))
    b.add_argument("--month", help="YYYY-MM (default: this month)")
    b.add_argument("--adoption", help="adoption-report.py --out JSON")
    b.add_argument("--current", help="baseline-metrics.py --out JSON of the current window")
    b.add_argument("--baseline", help="the pinned baseline (docs/metrics/baseline.json)")
    b.add_argument("--sessions", nargs="*", help="sessions-*.json files from the team")
    b.add_argument("--out")
    args = ap.parse_args(argv)
    if args.month and not re.fullmatch(r"\d{4}-\d{2}", args.month):
        ap.error("--month is YYYY-MM")
    return cmd_sessions(args) if args.cmd == "sessions" else cmd_build(args)


if __name__ == "__main__":
    sys.exit(main())
