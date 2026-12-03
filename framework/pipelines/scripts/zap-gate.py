#!/usr/bin/env python3
"""G3 — OWASP ZAP (DAST) severity gate (reference implementation, project-agnostic).

Parses a ZAP baseline JSON report and fails on NEW alerts at/above --max-severity. ZAP's riskcode
(0 info · 1 low · 2 medium · 3 high) maps onto the common ladder. Baseline/waiver files (optional)
let the DAST scan run against the whole staging app while blocking only new alerts.

Beyond the severity floor, the gate also (a) honours the conf's FAIL actions — a rule marked FAIL in
zap-baseline.conf blocks regardless of its riskcode (e.g. a missing HSTS header, riskcode 1); and
(b) refuses to report a clean pass when the scan never reached the app (an empty report with no URLs
means the target was down / wrong URL / egress blocked), which would otherwise look green.

Usage:
    python zap-gate.py --max-severity high --report zap-report.json \
        [--conf zap-baseline.conf] [--baseline security-baseline.json] [--waivers waivers.json]

Exit: 0 pass · 1 gate fail · 2 setup error. Writes zap-gate-findings.json.
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import _gatelib as gl

ZAP_RISK = {"0": "low", "1": "low", "2": "medium", "3": "high"}  # 0=info folded into low


def load_conf_fail_ids(path: Path) -> set[str]:
    """Rule ids marked FAIL in a ZAP rule-config file (`zap-baseline.py -c`).

    F28(a): the gate must honour the operator's declared FAIL actions. A rule the conf marks FAIL
    (e.g. HSTS header missing — ZAP riskcode 1, which is BELOW a `high` floor) must still block,
    because the operator declared it gate-failing. The conf is TAB-separated (`ID<TAB>ACTION<TAB>
    comment`); we split on ANY whitespace so a hand-edited space-separated file still parses.
    Missing/unreadable conf = empty set (gate falls back to severity-only, as before)."""
    ids: set[str] = set()
    if not path or not path.is_file():
        return ids
    for raw in path.read_text(encoding="utf-8").splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        parts = ln.split()
        if len(parts) >= 2 and parts[1].upper() == "FAIL":
            ids.add(parts[0].strip())
    return ids


def scan_reached_app(data: object) -> bool:
    """True if the report shows the scan actually reached the target.

    F28(b): a baseline passive scan of any reachable page records the URLs it saw (and almost always
    at least passive header alerts). A report with NO alert-instance URLs means the spider never
    reached the app — target down, wrong STAGING_URL, or egress blocked — and must NOT be reported
    as a clean pass. (A perfectly hardened single page could in theory yield zero alerts; we treat
    that rare case as a setup error to investigate rather than a silent green, which is the safe
    direction for a security gate.)"""
    sites = (data or {}).get("site", []) if isinstance(data, dict) else []
    if isinstance(sites, dict):
        sites = [sites]
    for site in sites:
        for a in site.get("alerts", []) or []:
            for inst in a.get("instances", []) or []:
                if str(inst.get("uri", "")).strip():
                    return True
    return False


def parse_zap(data: object) -> list[dict]:
    out: list[dict] = []
    sites = (data or {}).get("site", []) if isinstance(data, dict) else []
    if isinstance(sites, dict):
        sites = [sites]
    for site in sites:
        for a in site.get("alerts", []) or []:
            out.append({
                "severity": ZAP_RISK.get(str(a.get("riskcode", "0")), "low"),
                "id": a.get("pluginid", a.get("alertRef", "zap")),
                "file": site.get("@name", ""),
                "line": None,
                "title": (a.get("alert", "") or a.get("name", ""))[:200],
            })
    return out


def run_zap_gate(findings: list[dict], fail_ids: set[str], args: argparse.Namespace) -> int:
    """Classify via _gatelib, then layer the conf's FAIL actions on top, write the result, exit.

    Keeps _gatelib's finding schema and precedence: a waiver still wins (a deliberate human
    decision), but a conf FAIL-marked rule blocks even when its severity is below the floor and
    overrides the baseline — the same way _gatelib's own always-block rules override the baseline.
    `block_reason` gains one value, `conf-fail`, so the published findings file explains why."""
    log = logging.getLogger("zap")
    floor = str(args.max_severity).lower()
    result = gl.classify(findings, gl.load_id_list(args.baseline), gl.load_id_list(args.waivers),
                         floor, changed_files=gl.load_lines(getattr(args, "changed_files", None)))
    for f in result["findings"]:
        if str(f.get("id", "")).strip() in fail_ids and f.get("kind") != "waived":
            if not f.get("blocking"):
                f["block_reason"] = "conf-fail"
            f["blocking"] = True
            if f.get("kind") == "baseline":        # conf FAIL overrides pre-existing debt
                f["kind"] = "new"
    result["blocking"] = sum(1 for f in result["findings"] if f.get("blocking"))
    result["baseline"] = sum(1 for f in result["findings"] if f.get("kind") == "baseline")
    result["status"] = "fail" if result["blocking"] else "pass"
    gl.write_result("zap", result, args.findings_out)
    if result["status"] == "fail":
        log.error("ZAP FAILED — %d blocking finding(s) [floor '%s' + conf FAIL actions + always-block rules].",
                  result["blocking"], floor)
        return 1
    log.info("ZAP passed (nothing blocking at/above '%s', conf FAIL, or always-block).", floor)
    return 0


def main(argv: list[str] | None = None) -> int:
    gl.boot()
    log = logging.getLogger("zap")
    p = argparse.ArgumentParser(description="Enforce the ZAP DAST severity gate.")
    p.add_argument("--report", required=True, help="ZAP baseline JSON report.")
    p.add_argument("--conf", default="framework/pipelines/zap-baseline.conf",
                   help="ZAP rule-config file; its FAIL-marked rule ids block regardless of riskcode.")
    gl.common_gate_args(p)
    args = p.parse_args(argv)
    try:
        data = gl.load_json(Path(args.report))
    except gl.GateError as exc:
        print(f"zap-gate could not run: {exc}", file=sys.stderr)
        return 2
    # F28(b): refuse to report a clean pass when the scan never reached the app.
    if not scan_reached_app(data):
        log.error("ZAP gate SETUP ERROR — the report records no URLs reached on the target, so the "
                  "scan never reached the app (target down, wrong STAGING_URL, or blocked egress). "
                  "Refusing to report a clean pass; fix the target/reachability and re-run.")
        return 2
    findings = parse_zap(data)
    fail_ids = load_conf_fail_ids(Path(args.conf))   # F28(a): honour the conf's FAIL actions
    return run_zap_gate(findings, fail_ids, args)


if __name__ == "__main__":
    raise SystemExit(main())
