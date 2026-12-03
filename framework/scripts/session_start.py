#!/usr/bin/env python3
"""Session status for the AI buddies — run by the AI tool's session-start hook.

WHY THIS EXISTS: the buddies' session start (pull, framework version check, knowledge-skills check,
first-session detection) was a skill the model had to remember to load after its greeting. Real
sessions skipped it — every refusal answered in one go, 8 of 8 (buddy-eval, v1.40.0). A hook runs every
time, so this script does the deterministic part and prints the facts; the buddy reads them in its
context and loads `sdlc-start-session` only when they say something needs it.

    python framework/scripts/session_start.py [--tool auto|claude|copilot|cursor] [--project <dir>] [--text]

ONE hook entry serves every tool: setup writes it to Claude Code's `.claude/settings.local.json`, which
GitHub Copilot (VS Code) and Cursor read too. `--tool auto` (the default) tells the calling tool from
the JSON the hook gets on stdin — Cursor sends `cursor_version` / `workspace_roots` (and sets
`CURSOR_PROJECT_DIR`), Claude Code sends `transcript_path`, anything else is Copilot — and picks that
tool's memory path and generated buddy file. The output is ONE JSON object every tool reads:
`hookSpecificOutput.additionalContext` (Claude Code; Cursor and VS Code's Local harness for Claude-format
hooks) and a top-level `additionalContext` (GitHub Copilot: "Only additionalContext is consumed").

Read-only except one `git fetch` and, v1.42.0, a FAST-FORWARD-ONLY update when that is safe: the
working tree is clean, the branch tracks its remote, is behind it and not ahead (so nothing to merge or
rebase). A fast-forward moves the branch to commits the team already pushed and touches no local work.
Why: the buddy's pull was a step the model had to take, and Haiku-class models loaded sdlc-start-session
and skipped it (buddy-eval: 0 of 24 sessions pulled, with git allowed). In every other case — local
changes, local commits, a diverged branch, a failed fetch — it pulls nothing and says why; the pull then
stays the buddy's action, with the user. `SDLC_SESSION_PULL=0` turns the fast-forward off.
Prints at most 40 lines, under the hooks' 10,000-character cap, as plain facts: hook output phrased as
instructions can trip the tools' prompt-injection defences. Time budget (the hook times out at 30 s):
the fetch ≤ 8 s, the knowledge check ≤ 15 s and only when a guideline or pattern changed locally.
Never fails the session: any error becomes a line of the status, and the exit code is always 0.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MAX_CHARS = 9_000
MEMORY_FILE = ".sdlc/memory/{b}-memory.md"     # v1.42.0 — in the repo, git-ignored, one per buddy, every tool
# Before v1.42.0, per tool in the home folder: still read until setup (update) copies it to MEMORY_FILE.
LEGACY_MEMORY = {"claude": "~/.claude/memory/{b}-memory.md", "cursor": "~/.cursor/memory/{b}-memory.md",
                 "copilot": "~/.github/copilot-memory/{b}.md"}
FETCH_TIMEOUT, KNOWLEDGE_TIMEOUT = 8, 15
STATUS_TIMEOUT = 15   # a cold copy's first `git status` took 7.8 s on Windows
# The whole status must fit the hook's timeout (setup writes 30 s; Copilot timed out at 30 s in 30 of 84
# sessions when the steps' own limits added up): each step gets what is left of this budget.
BUDGET = 20
_T0 = time.monotonic()


def left() -> float:
    return BUDGET - (time.monotonic() - _T0)


def git(args: list[str], cwd: Path, timeout: int = 10) -> tuple[int, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    timeout = max(1.0, min(timeout, left()))
    try:
        r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=env, encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or r.stderr).strip("\n")
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except OSError as e:
        return 127, str(e)


def detect_tool(payload: dict) -> str:
    """Which AI tool ran the hook, from its stdin payload (and Cursor's env var)."""
    if "cursor_version" in payload or "workspace_roots" in payload or os.environ.get("CURSOR_PROJECT_DIR"):
        return "cursor"
    if "transcript_path" in payload:
        return "claude"
    return "copilot" if payload else "claude"


def read_payload() -> dict:
    """The hook's JSON input on stdin ({} when run by hand: a terminal, or nothing piped)."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        data = json.loads(sys.stdin.read() or "{}")
        return data if isinstance(data, dict) else {}
    except (ValueError, OSError):
        return {}


def marker(agent_md: str, key: str) -> str | None:
    """A `- **Current value: `key: value`**` marker from agent.md §12 (what setup writes)."""
    m = re.search(rf"Current value:\s*`{re.escape(key)}\s*:\s*([^`]*)`", agent_md)
    v = m.group(1).strip() if m else None
    return None if not v or v.startswith("<") else v


def default_branch(agent_md: str) -> str | None:
    m = re.search(r"\*\*Default branch\*\*:\s*`([^`]+)`", agent_md)
    return m.group(1).strip() if m and not m.group(1).startswith("<") else None


def primary_buddy(root: Path, tool: str) -> str | None:
    """The person's primary buddy, from the file setup generated for the tool."""
    if tool == "cursor":
        for f in sorted((root / ".cursor" / "rules").glob("*.mdc")):
            head = f.read_text(encoding="utf-8", errors="replace")[:400]
            if re.search(r"(?m)^alwaysApply:\s*true", head):
                return f.stem
        return None
    # A team's own CLAUDE.md / copilot-instructions.md stays theirs; setup then writes the buddy to the
    # personal file the tool also reads (setup-project.py PERSONAL_RULES_FILES).
    names = ([".github/copilot-instructions.md", ".github/instructions/sdlc-buddy.instructions.md"]
             if tool == "copilot" else ["CLAUDE.md", "CLAUDE.local.md"])
    for rel in names:
        generated = root / rel
        if generated.is_file():
            m = re.search(r"(?m)^## Active buddy — (\w+)", generated.read_text(encoding="utf-8", errors="replace"))
            if m:
                return m.group(1).lower()
    return None


def git_status(root: Path) -> tuple[int, dict, list[str]]:
    """`git status --porcelain=v2 --branch -z`: (rc, branch headers, changed paths). NUL-separated, so a
    path with spaces or a rename (two paths) parses right."""
    rc, out = git(["status", "--porcelain=v2", "--branch", "-z"], root, timeout=STATUS_TIMEOUT)
    head, paths = {}, []
    if rc != 0:
        return rc, head, paths
    fields = out.split("\0")
    i = 0
    while i < len(fields):
        f = fields[i]
        if f.startswith("# ") and " " in f[2:]:
            k, v = f[2:].split(" ", 1)
            head[k] = v
        elif f[:2] == "1 ":
            paths.append(f.split(" ", 8)[-1])
        elif f[:2] == "2 ":
            paths.append(f.split(" ", 9)[-1])
            i += 1                                   # the rename's original path
        elif f[:2] == "u ":
            paths.append(f.split(" ", 10)[-1])
        elif f[:2] == "? ":
            paths.append(f[2:])
        i += 1
    return rc, head, paths


def fetch_head(root: Path) -> Path | None:
    """FETCH_HEAD — in `.git/`, or (a worktree, where `.git` is a file) where git says it is."""
    if (root / ".git").is_dir():
        return root / ".git" / "FETCH_HEAD"
    rc, p = git(["rev-parse", "--git-path", "FETCH_HEAD"], root)
    if rc != 0 or not p:
        return None
    path = Path(p.strip())
    return path if path.is_absolute() else root / path


def fast_forward(root: Path, rc_fetch: int, ahead: str, behind: str, changed: list) -> bool | str | None:
    """True when the branch was fast-forwarded to its upstream; a reason (str) when a pull is due but was
    not safe to do here; None when nothing is due. Only a fast-forward: never a merge, a rebase or a reset."""
    if behind in ("0", "?"):
        return None
    if os.environ.get("SDLC_SESSION_PULL", "").strip() == "0":
        return "SDLC_SESSION_PULL=0"
    if rc_fetch != 0:
        return "the fetch failed"
    if changed:
        return "the working tree has local changes"
    if ahead not in ("0",):
        return "the branch has local commits (it would need a merge)"
    if left() < 4:
        return "out of time"
    rc, msg = git(["merge", "--ff-only", "--quiet", "@{upstream}"], root, timeout=8)
    return True if rc == 0 else f"the fast-forward failed ({msg.strip()[:100]})"


def status(root: Path, tool: str) -> list[str]:
    out = ["SDLC session status — facts gathered by framework/scripts/session_start.py when this session "
           "started (the session-start checks of the sdlc-start-session skill):"]
    agent_md_p = root / "framework" / "agent.md"
    agent_md = agent_md_p.read_text(encoding="utf-8", errors="replace") if agent_md_p.is_file() else ""
    reasons = []

    # Branch, remote position, working tree — one `git status` (each git call costs ~0.5 s on Windows)
    rc, head, changed = git_status(root)
    if rc == 124:
        out.append(f"- Git: `git status` timed out after {STATUS_TIMEOUT} s — run the branch check and the "
                   "pull yourself (sdlc-start-session).")
        reasons.append("git status timed out")
    elif rc != 0:
        out.append("- Git: not a git checkout here, or git is not available — no pull is possible.")
        reasons.append("git unavailable")
    else:
        branch, upstream = head.get("branch.head", "?"), head.get("branch.upstream")
        default = default_branch(agent_md)
        line = f"- Branch: {branch}" + (f" (project default branch: {default})" if default else "")
        if default and branch != default:
            line += " — not the default branch; shared artifacts live on " + default
        out.append(line)
        if not upstream:
            out.append("- Remote: the branch has no upstream — nothing to pull from.")
        else:
            # A fetch costs seconds (network, credentials); a restart within 10 minutes reuses the last one.
            fh = fetch_head(root)
            age = time.time() - fh.stat().st_mtime if fh is not None and fh.is_file() else None
            if age is not None and age < 600:
                rc_f, msg, note = 0, "", f"last fetched {int(age // 60)} min ago"
            elif left() < FETCH_TIMEOUT + 3:
                rc_f, msg, note = 1, "skipped: out of time", ""
            else:
                rc_f, msg = git(["fetch", "--quiet", "--no-tags", upstream.split("/", 1)[0]], root,
                                timeout=FETCH_TIMEOUT)
                note = "fetched just now"
                if rc_f == 0:
                    rc, head, changed = git_status(root)
            m = re.match(r"\+(\d+) -(\d+)", head.get("branch.ab", ""))
            ahead, behind = m.groups() if m else ("?", "?")
            fetched = note if rc_f == 0 else f"fetch failed ({msg.strip()[:120]}) — counts are from the last fetch"
            pulled = fast_forward(root, rc_f, ahead, behind, changed)
            if pulled is True:
                n_files = len(git(["diff", "--name-only", "HEAD@{1}", "HEAD"], root)[1].splitlines())
                out.append(f"- Remote {upstream}: was {behind} commit(s) behind ({fetched}) — fast-forwarded now "
                           f"({n_files} file(s) updated; no local work touched). Up to date.")
                behind = "0"
            else:
                due = "A pull is due" + (f" — not done automatically: {pulled}." if pulled else ".")
                out.append(f"- Remote {upstream}: {behind} commit(s) behind, {ahead} ahead ({fetched}). "
                           + (due if behind not in ("0", "?") else "No pull is needed."))
            if rc_f != 0:
                reasons.append("the fetch failed")
        out.append(f"- Working tree: {'clean' if not changed else f'{len(changed)} changed file(s)'}.")

    # Framework version, against the buddy's memory
    vf = root / "framework" / "VERSION"
    version = vf.read_text(encoding="utf-8").strip() if vf.is_file() else None
    buddy = primary_buddy(root, tool)
    mem_path = root / MEMORY_FILE.format(b=buddy or "<buddy>")
    legacy = Path(os.path.expanduser(LEGACY_MEMORY.get(tool, LEGACY_MEMORY["claude"]).format(b=buddy or "<buddy>")))
    if buddy and not mem_path.is_file() and legacy.is_file():
        out.append(f"- Personal memory is still at the pre-v1.42 path {legacy.as_posix()}: read it from there; "
                   f"setup (update) copies it to {MEMORY_FILE.format(b=buddy)}.")
        mem_path = legacy
    if buddy:
        if mem_path.is_file():
            mem = mem_path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"last_framework_version:\s*v?([\d.]+)", mem)
            last = m.group(1) if m else None
            shown = mem_path.relative_to(root).as_posix() if mem_path.is_relative_to(root) else mem_path.as_posix()
            out.append(f"- Primary buddy: {buddy}; personal memory file {shown}: found "
                       f"(not a first session).")
            if version and last and last != version:
                out.append(f"- Framework: v{version} (framework/VERSION); your memory records v{last} — "
                           f"the framework changed since your last session.")
                reasons.append("the framework version changed")
            else:
                out.append(f"- Framework: v{version or 'unknown'} (framework/VERSION)"
                           + ("; same as your memory records." if last else "; your memory records no version."))
        else:
            out.append(f"- Primary buddy: {buddy}; personal memory file {MEMORY_FILE.format(b=buddy)}: not found — "
                       f"this is the person's first session with {buddy}.")
            out.append(f"- Framework: v{version or 'unknown'} (framework/VERSION).")
            reasons.append("first session")
    else:
        out.append(f"- Framework: v{version or 'unknown'} (framework/VERSION). Primary buddy: not found in "
                   f"the generated files (setup not run for this tool?).")

    # Knowledge skills — checked when their sources changed locally or the team customised one (G2 checks
    # every committed change), as the sdlc-start-session skill says; the check costs a few seconds.
    ks = root / "framework" / "scripts" / "knowledge_skills.py"
    custom = root / ".framework-customized"
    src = re.compile(r"^(framework/(guidelines|patterns)/|\.claude/skills/sdlc-(stack-|devops-guide|architecture-patterns))")
    touched = any(src.match(f) for f in changed) or (
        custom.is_file() and re.search(r"(?m)^framework/(guidelines|patterns)/", custom.read_text(encoding="utf-8-sig", errors="replace")))
    if ks.is_file() and not touched:
        out.append("- Knowledge skills: no local change to framework/guidelines/ or framework/patterns/ "
                   "(G2 checks every committed one).")
    elif ks.is_file() and left() < 5:
        out.append("- Knowledge skills: not checked (out of time) — sdlc-start-session checks them.")
        reasons.append("the knowledge check didn't fit the time")
    elif ks.is_file():
        try:
            r = subprocess.run([sys.executable, "-B", str(ks), "--check"], cwd=str(root), capture_output=True,
                               text=True, timeout=max(1.0, min(KNOWLEDGE_TIMEOUT, left() - 1)),
                               stdin=subprocess.DEVNULL,
                               encoding="utf-8", errors="replace")
            if r.returncode == 0:
                out.append("- Knowledge skills: they match framework/guidelines/ and framework/patterns/.")
            else:
                stale = " ".join((r.stdout + " " + r.stderr).split())[:300]
                out.append(f"- Knowledge skills: STALE — {stale}")
                reasons.append("stale knowledge skills")
        except (OSError, subprocess.TimeoutExpired) as e:
            out.append(f"- Knowledge skills: the check could not run ({type(e).__name__}).")

    # v1.42.0 (lessons review §2, 3.7) — proposals the person hasn't answered yet, and the curation cadence
    pending = root / ".sdlc" / "memory" / "_pending.md"
    n_pending = len(re.findall(r"(?m)^- ", pending.read_text(encoding="utf-8", errors="replace"))) if pending.is_file() else 0
    if n_pending:
        out.append(f"- Pending memory proposals: {n_pending} in .sdlc/memory/_pending.md, not yet approved — offer "
                   f"them to the person now (sdlc-manage-memory, \"Pending proposals\").")
    lessons_dir = root / "framework" / "agents" / "memory" / "_lessons"
    if lessons_dir.is_dir() and left() > 2:
        rc, last = git(["log", "-1", "--format=%cs", "--grep=curate lessons", "-i", "--",
                        "framework/agents/memory/_lessons"], root, timeout=5)
        if rc == 0 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", last.strip()):
            import datetime as _dt
            days = (_dt.date.today() - _dt.date.fromisoformat(last.strip())).days
            out.append(f"- Lessons last curated {last.strip()} ({days} day(s) ago)"
                       + (" — a curation is due (weekly): suggest \"Lex, curate lessons\" to the Dev Lead." if days > 7 else "."))
        elif rc == 0:
            out.append("- Lessons: never curated — suggest \"Lex, curate lessons\" to the Dev Lead once there are entries.")

    # Stack and project mode
    stack = marker(agent_md, "stack")
    if stack:
        names = [f"sdlc-stack-{s.strip()}" for s in stack.split(",") if s.strip()]
        out.append(f"- Stack (agent.md §12.2): {stack} — knowledge skill(s) for code, tests and reviews: "
                   f"{', '.join(names)}; LangGraph / LangChain / agent code: sdlc-stack-agentic-ai.")
    else:
        out.append("- Stack (agent.md §12.2): not set — infer it from the files a change touches and confirm it.")
    bf = marker(agent_md, "brownfield_mode")
    if bf == "true":
        out.append(f"- Brownfield mode: on; assessment status: {marker(agent_md, 'assessment_status') or 'not set'}.")

    out.append("- sdlc-start-session: " + (f"needed — {', '.join(reasons)}." if reasons else
               "not needed — this status covers its checks (load it when asked to re-check setup)."))
    return out[:40]


def hook_json(text: str) -> str:
    """One object for every tool: Claude Code (and Cursor / VS Code reading Claude-format hooks) read
    hookSpecificOutput.additionalContext; GitHub Copilot reads only a top-level additionalContext."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text},
                       "additionalContext": text}, ensure_ascii=False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tool", choices=["auto", "claude", "cursor", "copilot"], default="auto")
    ap.add_argument("--project", default="")
    ap.add_argument("--text", action="store_true", help="print the plain status (no hook JSON)")
    args = ap.parse_args(argv)
    payload = read_payload() if args.tool == "auto" else {}
    tool = detect_tool(payload) if args.tool == "auto" else args.tool
    # The session's own folder first (a worktree), then what the tool says the project is.
    start = Path(args.project) if args.project else Path(str(payload.get("cwd") or "") or os.getcwd())
    for env_dir in ("CURSOR_PROJECT_DIR", "CLAUDE_PROJECT_DIR"):
        if not (start / "framework").is_dir() and os.environ.get(env_dir):
            start = Path(os.environ[env_dir])
    try:
        root = start
        if not (start / "framework").is_dir():
            rc, top = git(["rev-parse", "--show-toplevel"], start)
            root = Path(top.strip()) if rc == 0 and top.strip() else start
        text = "\n".join(status(root, tool))
    except Exception as e:  # never break the session start
        text = f"SDLC session status: the status script failed ({type(e).__name__}: {e}). Load sdlc-start-session."
    text = text[:MAX_CHARS]
    print(text if args.text else hook_json(text))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    raise SystemExit(main())
