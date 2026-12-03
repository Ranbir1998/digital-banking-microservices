#!/usr/bin/env python3
"""G2 — Forbidden-Pattern advisory checks for FP-06 and FP-07 (reference implementation).

C7 removed the CI AI review. Most of the FP list has a deterministic home (Ruff/ESLint in G2, the SAST
gate in G3, coverage in G1). The three the pack assigned exclusively to the AI review land here instead
(IMPLEMENTATION-PLAN §1.3):

  FP-07a  untyped Utility signatures        exact       — a Utility function missing a param/return type
  FP-07b  God State                          threshold   — a state class with too many attributes
  FP-07c  monolithic LangGraph               threshold   — one StateGraph with too many add_node calls
  FP-06   inline prompts / operator text     threshold   — a long string literal in an agent-node file

FP-07d (domain logic in the Orchestrator) needs cross-file reasoning and stays with the buddy.

  FP-09   a suppression with no reason       exact       — `# noqa: X` / `# type: ignore[X]` (Python),
                                                           `eslint-disable…` / `@ts-ignore` (JS/TS)

F45 — FP-09 forbids disabling a lint or type error without saying why. Ruff's PGH004 catches a BLANKET
`# noqa` and nothing else, and ESLint's `eslint-comments/require-description` only runs if the project's
own config enables it, so `# noqa: S110` with no explanation passed every gate. A reason is any
explanation after the suppressed codes on the same line (`# noqa: S110 — <why>`, `# reason: <why>`,
`// eslint-disable-next-line no-console -- <why>`, `// @ts-expect-error: <why>`), or a comment mentioning
`reason` on the line above (Python).

These SHIP ADVISORY: the thresholds are heuristics, so the check reports at `suggest` and does NOT fail
the build. Tune the thresholds against real repos, then promote to blocking with the §12.10 advisory
ladder (--fail sets a non-zero exit). A false positive is silenced by a scoped §12.11 waiver, never by
disabling the rule.

Exit: 0 (advisory, default — reports only) · 1 (only with --fail, if a finding is present) · 2 setup.
"""
from __future__ import annotations

import argparse
import ast
import io
import os
import re
import sys
import tokenize
from pathlib import Path

import _gatelib as gl

# Heuristic thresholds — deliberately loose to start; tighten as they are tuned.
DEFAULTS = {
    "prompt_literal_chars": 200,   # FP-06: a string literal longer than this in an agent-node file
    "state_fields": 15,            # FP-07b: attributes on one state class
    "graph_nodes": 8,              # FP-07c: add_node calls in one StateGraph file
}
# Path fragments that mark the agentic surface (FP-06 / FP-07a scope).
AGENT_HINTS = ("agent", "node", "graph", "orchestr")
UTIL_HINTS = ("util", "helper", "tool")
ADD_NODE_RE = re.compile(r"\.add_node\s*\(")

# F45 — FP-09 suppressions. Group 1 = what is suppressed, group 2 = the rest of the comment.
NOQA_RE = re.compile(r"#\s*noqa\s*:\s*([A-Za-z]+\d+(?:\s*,\s*[A-Za-z]+\d+)*)(.*)$")
TYPE_IGNORE_RE = re.compile(r"#\s*type:\s*ignore\[([^\]]+)\](.*)$")
ESLINT_DISABLE_RE = re.compile(r"(eslint-disable(?:-next-line|-line)?)\b(.*?)(?:\*/)?\s*$")
TS_IGNORE_RE = re.compile(r"@(ts-ignore|ts-expect-error)\b(.*?)(?:\*/)?\s*$")
JS_SUFFIXES = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
SKIP_DIRS = {".git", "node_modules", "dist", "build", "coverage", ".next", ".venv", "venv", "__pycache__"}


def _has_reason(rest: str) -> bool:
    """FP-09 — explanatory text: a word of 3+ letters once a bare `reason:` label is dropped."""
    return bool(re.search(r"[A-Za-z]{3,}", re.sub(r"(?i)\breason\s*:", "", rest or "")))


def _fp09(path: str, line: int, what: str) -> dict:
    return {"severity": "low", "id": "FP-09", "file": path, "line": line,
            "title": f"FP-09: `{what}` with no reason — say why on the same line "
                     "(e.g. `… — <why>`; ESLint: `-- <why>`)"}


def scan_suppressions_py(path: str, text: str) -> list[dict]:
    """F45 — FP-09 for Python, on real comment tokens (a `# noqa` inside a string is not one)."""
    try:
        comments = {t.start[0]: t.string for t in tokenize.generate_tokens(io.StringIO(text).readline)
                    if t.type == tokenize.COMMENT}
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return []
    out = []
    for line, c in sorted(comments.items()):
        above = comments.get(line - 1, "").lower()
        for rx, label in ((NOQA_RE, "# noqa: {}"), (TYPE_IGNORE_RE, "# type: ignore[{}]")):
            m = rx.search(c)
            if m and not _has_reason(m.group(2)) and "reason" not in above:
                out.append(_fp09(path, line, label.format(m.group(1).replace(" ", ""))))
    return out


def scan_suppressions_js(path: str, text: str) -> list[dict]:
    """F45 — FP-09 for JS/TS: ESLint's own `-- description` syntax, and a reason after `@ts-…`."""
    out = []
    for n, line in enumerate(text.splitlines(), start=1):
        m = ESLINT_DISABLE_RE.search(line)
        if m and not re.search(r"\s--\s*\S*[A-Za-z]{3,}", m.group(2)):
            out.append(_fp09(path, n, f"{m.group(1)}{m.group(2).split(' --')[0].rstrip()}".strip()))
        m = TS_IGNORE_RE.search(line)
        if m and not _has_reason(m.group(2)):
            out.append(_fp09(path, n, f"@{m.group(1)}"))
    return out


def _in(path: str, hints) -> bool:
    p = path.replace("\\", "/").lower()
    return any(h in p for h in hints)


def scan_source(path: str, text: str, thresholds: dict) -> list[dict]:
    """Return advisory findings for one Python file. Pure — no I/O — so it is easy to test."""
    out: list[dict] = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return out   # a file that doesn't parse is not this check's problem

    agentish = _in(path, AGENT_HINTS)
    utilish = _in(path, UTIL_HINTS)

    for node in ast.walk(tree):
        # FP-06 — a long inline string literal in an agent-node file (a likely inlined prompt/template).
        if agentish and isinstance(node, ast.Constant) and isinstance(node.value, str):
            if len(node.value) >= thresholds["prompt_literal_chars"]:
                out.append({"severity": "low", "id": "FP-06", "file": path,
                            "line": getattr(node, "lineno", None),
                            "title": f"FP-06: inline string literal of {len(node.value)} chars in an "
                                     "agent-node file — move prompts/operator text to config/LangFuse"})

        # FP-07a — an untyped Utility signature (exact): a param or the return lacks an annotation.
        if utilish and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            positional = list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs)
            untyped = [a.arg for a in positional if a.annotation is None and a.arg not in ("self", "cls")]
            if untyped or node.returns is None:
                bits = []
                if untyped:
                    bits.append("params " + ", ".join(untyped))
                if node.returns is None:
                    bits.append("return")
                out.append({"severity": "low", "id": "FP-07a", "file": path, "line": node.lineno,
                            "title": f"FP-07a: Utility `{node.name}` has an untyped signature "
                                     f"({'; '.join(bits)}) — Utilities must be fully typed"})

        # FP-07b — a God State: a class carrying more than the threshold of attributes.
        if isinstance(node, ast.ClassDef):
            attrs = 0
            for b in node.body:
                if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name):
                    attrs += 1
                elif isinstance(b, ast.Assign):
                    attrs += len([t for t in b.targets if isinstance(t, ast.Name)])
            if attrs > thresholds["state_fields"]:
                out.append({"severity": "low", "id": "FP-07b", "file": path, "line": node.lineno,
                            "title": f"FP-07b: class `{node.name}` has {attrs} attributes — a possible "
                                     "God State; split domain state from orchestration state"})

    # FP-07c — a monolithic graph: too many add_node calls in one file (regex; robust across styles).
    if agentish:
        nodes = len(ADD_NODE_RE.findall(text))
        if nodes > thresholds["graph_nodes"]:
            out.append({"severity": "low", "id": "FP-07c", "file": path, "line": None,
                        "title": f"FP-07c: {nodes} add_node calls in one file — a possible monolithic "
                                 "StateGraph; split orchestration from domain reasoning"})
    return out


def collect(root: Path, thresholds: dict) -> list[dict]:
    findings: list[dict] = []
    # F45 — os.walk with pruning: the JS/TS scan must never descend into node_modules or build output.
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            f = Path(dirpath) / name
            rel = f.relative_to(root).as_posix()
            if rel.startswith(("framework/", "tests/", "test/")):
                continue
            if not (name.endswith(".py") or name.endswith(JS_SUFFIXES)):
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if name.endswith(".py"):
                findings += scan_source(rel, text, thresholds)
                findings += scan_suppressions_py(rel, text)
            else:
                findings += scan_suppressions_js(rel, text)
    return findings


def main(argv: list[str] | None = None) -> int:
    log = gl.boot()
    p = argparse.ArgumentParser(description="FP-06/07/09 advisory checks (non-blocking by default).")
    p.add_argument("--root", default=".", help="Repo root to scan.")
    p.add_argument("--fail", action="store_true",
                   help="Promote from advisory to blocking (exit 1 on any finding) — §12.10 ladder.")
    p.add_argument("--findings-out", help="Where to write fp-check-findings.json.")
    for key, val in DEFAULTS.items():
        p.add_argument(f"--{key.replace('_', '-')}", type=int, default=val)
    args = p.parse_args(argv)

    thresholds = {k: getattr(args, k) for k in DEFAULTS}
    try:
        findings = collect(Path(args.root).resolve(), thresholds)
    except OSError as exc:
        print(f"fp-check could not run: {exc}", file=sys.stderr)
        return 2

    gl.write_result("fp", {"status": "advisory", "advisory": len(findings), "findings": findings},
                    args.findings_out)
    if findings:
        log.info("fp-check: %d advisory finding(s) (FP-06/07/09). Not blocking%s.",
                 len(findings), " — but --fail is set, so failing" if args.fail else "")
        for f in findings:
            log.info("  [%s] %s:%s %s", f["id"], f["file"], f.get("line"), f["title"])
    else:
        log.info("fp-check: no FP-06/07/09 advisory findings.")
    return 1 if (findings and args.fail) else 0


if __name__ == "__main__":
    raise SystemExit(main())
