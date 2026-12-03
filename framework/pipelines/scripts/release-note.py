#!/usr/bin/env python3
"""G3 — release note / manifest generator (reference implementation, project-agnostic).

Assembles a release note from the spec ids merged since the last release tag (git only — no external
tool, no entitlement) and, with --include-scan-results, folds in the G3 gate outcomes so the
"G3 gate results" table (the sdlc-write-release-note skill, "Scan results") is filled instead of empty. It reads the
normalised <gate>-gate-findings.json files the gate adapters write, so it needs no scanner-specific
parsing of its own.

Usage:
    python release-note.py --output docs/releases/<build>.md [--include-scan-results] \
        [--findings-dir .] [--range v1.2.0..HEAD]

Exit: 0 always (a release note is a report, not a gate) · 2 setup error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import logging
import re
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("release-note")
SPEC_ID = re.compile(r"\b(?:US|TS)-(?:\d+|[A-Z]+-MAINT)\b")


def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], text=True, stderr=subprocess.DEVNULL).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def merged_specs(range_expr: str | None) -> list[str]:
    if not range_expr:
        last = git("describe", "--tags", "--abbrev=0")
        range_expr = f"{last}..HEAD" if last else "HEAD"
    subjects = git("log", "--format=%s", range_expr).splitlines()
    ids: list[str] = []
    for s in subjects:
        for m in SPEC_ID.findall(s):
            if m not in ids:
                ids.append(m)
    return ids


def scan_table(findings_dir: str) -> str:
    rows = ["| Gate | Result | New | Baseline | Waived |", "|---|---|---|---|---|"]
    found = False
    for path in sorted(glob.glob(str(Path(findings_dir) / "**" / "*-gate-findings.json"), recursive=True)):
        found = True
        try:
            d = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        verdict = "✅ pass" if d.get("status") == "pass" else "❌ FAIL"
        rows.append(f"| {d.get('gate','?')} | {verdict} | {d.get('blocking',0)} | "
                    f"{d.get('baseline',0)} | {d.get('waived',0)} |")
    if not found:
        return "_No G3 gate findings files found (gates may not have run)._"
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Generate the release note from merged spec ids.")
    p.add_argument("--output", required=True, help="Markdown file to write.")
    p.add_argument("--include-scan-results", action="store_true")
    p.add_argument("--findings-dir", default=".", help="Where the *-gate-findings.json files are.")
    p.add_argument("--range", help="Explicit git range (default: since last tag).")
    args = p.parse_args(argv)

    ids = merged_specs(args.range)
    today = dt.date.today().isoformat()
    lines = [f"# Release note — {today}", "",
             "## Included work items", ""]
    lines += [f"- {i}" for i in ids] or ["- _(no spec ids found in range)_"]
    if args.include_scan_results:
        lines += ["", "## G3 gate results", "", scan_table(args.findings_dir)]
    lines += ["", "## Risk & rollback", "", "_<summarise risk and the rollback plan — agent.md §9>_", ""]

    out = Path(args.output)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines), encoding="utf-8")
    except OSError as exc:
        log.error("release-note could not write %s: %s", out, exc)
        return 2
    log.info("release note written: %s (%d spec id(s))", out, len(ids))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
