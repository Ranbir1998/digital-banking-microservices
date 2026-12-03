#!/usr/bin/env python3
"""G3 — SAST severity gate (reference implementation, project-agnostic).

Parses Bandit and/or Semgrep JSON and fails on NEW findings at/above --max-severity. The G3 template
fixes the filenames and flags (`bandit -f json -o sast-bandit.json -ll`, `semgrep --json`), so this
adapter only normalises + gates. Baseline/waiver files (optional) let G3 scan the whole repo while
blocking only new issues — see agent.md §8, §12.10 (baseline), §12.11 (waivers).

Usage:
    python sast-gate.py --max-severity high --inputs sast-bandit.json sast-semgrep.json \
        [--baseline security-baseline.json] [--waivers waivers.json]

Exit: 0 pass · 1 gate fail · 2 setup error. Writes sast-gate-findings.json.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import _gatelib as gl

# Bandit reports LOW/MEDIUM/HIGH; Semgrep INFO/WARNING/ERROR. Map both onto the common ladder.
BANDIT_SEV = {"LOW": "low", "MEDIUM": "medium", "HIGH": "high"}
SEMGREP_SEV = {"INFO": "low", "WARNING": "medium", "ERROR": "high"}


def parse_bandit(data: object) -> list[dict]:
    out = []
    for r in (data or {}).get("results", []) if isinstance(data, dict) else []:
        out.append({
            "severity": BANDIT_SEV.get(str(r.get("issue_severity", "")).upper(), "low"),
            "id": r.get("test_id", "bandit"),
            "file": r.get("filename", ""),
            "line": r.get("line_number"),
            "title": r.get("issue_text", "")[:200],
        })
    return out


def scanner_errors(data: object) -> list[str]:
    """F-G04 — Semgrep / Opengrep list problems in `errors`. A `level: error` one (an invalid rule, a crash,
    a timeout) means the scan did not run as configured: `results: []` with such an error used to pass as
    "SAST passed". `warn`-level entries (one file that didn't parse) are partial and only logged."""
    errs = (data or {}).get("errors", []) if isinstance(data, dict) else []
    fatal = []
    for e in errs if isinstance(errs, list) else []:
        level = str((e or {}).get("level", "error")).lower() if isinstance(e, dict) else "error"
        if level in ("error", "fatal"):
            msg = (e.get("message") or e.get("type") or "") if isinstance(e, dict) else str(e)
            fatal.append(str(msg).strip().splitlines()[0][:200] if str(msg).strip() else "unnamed error")
    return fatal


def parse_semgrep(data: object) -> list[dict]:
    fatal = scanner_errors(data)
    if fatal:
        raise gl.GateError(f"the scanner reported {len(fatal)} error(s) — the scan did not complete, so an "
                           f"empty result is not a pass: {'; '.join(fatal[:5])}")
    out = []
    for r in (data or {}).get("results", []) if isinstance(data, dict) else []:
        extra = r.get("extra", {}) or {}
        rule = str(r.get("check_id", "semgrep"))
        finding = {
            "severity": SEMGREP_SEV.get(str(extra.get("severity", "")).upper(), "low"),
            "id": rule,
            "file": r.get("path", ""),
            "line": (r.get("start", {}) or {}).get("line"),
            "title": (extra.get("message", "") or "")[:200],
        }
        # F-G07 — an FP-05 finding is a credential: it always blocks and can't be baselined (only a
        # waiver naming its file excuses it). Before, it was an ordinary SAST finding and could be.
        if rule.rsplit(".", 1)[-1].startswith("fp-05-"):
            finding["is_secret"] = True
        out.append(finding)
    return out


def collect(inputs: list[str]) -> list[dict]:
    findings: list[dict] = []
    for path in inputs:
        data = gl.load_json(Path(path))
        name = Path(path).name.lower()
        if "bandit" in name:
            findings += parse_bandit(data)
        elif "semgrep" in name or "opengrep" in name:
            # Opengrep is a Semgrep fork with an identical JSON schema — same parser (C5).
            findings += parse_semgrep(data)
        else:  # fall back to shape sniffing
            findings += parse_semgrep(data) if isinstance(data, dict) and data.get("results") \
                and isinstance(data["results"][0], dict) and "extra" in data["results"][0] \
                else parse_bandit(data)
    return findings


def main(argv: list[str] | None = None) -> int:
    gl.boot()
    p = argparse.ArgumentParser(description="Enforce the SAST severity gate.")
    p.add_argument("--inputs", nargs="+", required=True, help="Bandit/Semgrep JSON report files.")
    gl.common_gate_args(p)
    args = p.parse_args(argv)
    try:
        findings = collect(args.inputs)
    except gl.GateError as exc:
        print(f"sast-gate could not run: {exc}", file=sys.stderr)
        return 2
    return gl.run_gate("sast", findings, args)


if __name__ == "__main__":
    raise SystemExit(main())
