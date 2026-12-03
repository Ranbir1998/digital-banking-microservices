#!/usr/bin/env python3
"""G1 — gitleaks secret-scan gate (reference implementation, the free fallback for §8).

The supported free alternative to ADO Advanced Security secret scanning. Runs on the PR diff (C6 moved
it from G3 to G1 so a committed credential is caught on the pull request) and blocks on any finding — a
detected secret is always blocking (severity treated as critical), unless --mode warn (onboarding) is
set, in which case findings are reported but do not block. Same normalised
output + baseline/waiver mechanism as the other gate adapters, so g3-post-comments.py and release-note.py
pick it up unchanged.

Produce the input first:  gitleaks detect --report-format json --report-path gitleaks.json --no-git
(or `--source . --log-opts=...` for the PR diff). Then gate it:

    python gitleaks-gate.py --report gitleaks.json [--baseline security-baseline.json] [--waivers waivers-active.json]

Exit: 0 pass · 1 gate fail · 2 setup error. Writes gitleaks-gate-findings.json.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import _gatelib as gl


def parse_gitleaks(data: object) -> list[dict]:
    # gitleaks JSON is a flat array of findings.
    rows = data if isinstance(data, list) else (data or {}).get("findings", [])
    out = []
    for r in rows:
        out.append({
            "severity": "critical",                       # a leaked secret always blocks
            "is_secret": True,                            # → _gatelib always-block rule (never baselined)
            "id": r.get("RuleID", r.get("rule", "gitleaks")),
            "file": r.get("File", r.get("file", "")),
            "line": r.get("StartLine", r.get("startLine")),
            "title": (r.get("Description", r.get("description", "secret detected")) or "")[:200],
        })
    return out


def main(argv: list[str] | None = None) -> int:
    gl.boot()
    p = argparse.ArgumentParser(description="Enforce the gitleaks secret-scan gate (free §8 fallback).")
    p.add_argument("--report", required=True, help="gitleaks JSON report.")
    gl.common_gate_args(p)
    # Secrets block at 'critical'; override only with great care.
    p.set_defaults(max_severity="critical")
    args = p.parse_args(argv)
    try:
        findings = parse_gitleaks(gl.load_json(Path(args.report)))
    except gl.GateError as exc:
        print(f"gitleaks-gate could not run: {exc}", file=sys.stderr)
        return 2
    return gl.run_gate("gitleaks", findings, args)


if __name__ == "__main__":
    raise SystemExit(main())
