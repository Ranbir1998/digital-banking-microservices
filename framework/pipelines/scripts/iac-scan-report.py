#!/usr/bin/env python3
"""IaC misconfiguration report — Trivy `config` (G3-Static, OPTIONAL, ADVISORY in v1.39.3).

The security step missing from the guidelines/devops.md §1.2 IaC ladder (V1 syntax → V2 lint →
V3 validate → V4 what-if checks that infrastructure code DEPLOYS, never that it is SAFE). This reads
the Trivy `config` JSON reports and lists every failed check — Terraform, ARM, Bicep (compiled to ARM
by the job first; Trivy does not read Bicep), CloudFormation, Kubernetes, Helm, Dockerfiles.

It NEVER blocks: findings, an unreadable report, or no report at all end the step as "succeeded with
issues" (yellow), never red. Blocking (with baseline + waivers, like the other gates) comes once this
has been proven on real repositories.

Usage:
    python iac-scan-report.py --reports iac-trivy-*.json [--arm-root <dir>] [--exclude-paths "a b"]
Exit: always 0. Writes iac-findings.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"]


def _warn(msg: str) -> None:
    print(f"##vso[task.logissue type=warning]{msg}")


def _yellow() -> None:
    print("##vso[task.complete result=SucceededWithIssues;]IaC scan is advisory")


def source_path(target: str, arm_report: bool) -> str:
    """A target in the compiled-ARM report maps back to its .bicep source."""
    target = target.replace("\\", "/")
    if arm_report and target.endswith(".bicep.json"):
        return target[: -len(".json")]
    return target


def collect(reports: list[Path], arm_names: set[str], excluded: list[str]) -> tuple[list[dict], list[str], set]:
    findings, problems, scanned = [], [], set()
    for path in reports:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            problems.append(f"{path.name}: unreadable Trivy report ({exc})")
            continue
        if not isinstance(data, dict):
            problems.append(f"{path.name}: not a Trivy JSON report")
            continue
        arm = path.name in arm_names
        for result in data.get("Results") or []:
            src = source_path(str(result.get("Target") or ""), arm)
            if any(src == e or src.startswith(e.rstrip("/") + "/") for e in excluded):
                continue
            name = src.rsplit("/", 1)[-1]
            if ("." in name or name.startswith("Dockerfile")) and (
                    result.get("MisconfSummary") is not None or result.get("Misconfigurations")):
                scanned.add(src)        # a file; Trivy also reports a per-folder Terraform module summary
            for m in result.get("Misconfigurations") or []:
                if str(m.get("Status", "FAIL")).upper() != "FAIL":
                    continue
                line = (m.get("CauseMetadata") or {}).get("StartLine")
                findings.append({
                    "id": m.get("ID") or m.get("AVDID") or "unknown",
                    "severity": str(m.get("Severity") or "UNKNOWN").upper(),
                    "title": m.get("Title") or "",
                    "path": src,
                    # a line in a compiled ARM file is not a line in the .bicep source
                    "line": None if arm else line,
                    "resolution": m.get("Resolution") or "",
                    "url": m.get("PrimaryURL") or "",
                })
    return findings, problems, scanned


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--reports", nargs="*", default=[], help="Trivy `config` JSON reports.")
    p.add_argument("--arm-reports", nargs="*", default=[],
                   help="Reports of Bicep compiled to ARM (targets map back to the .bicep file).")
    p.add_argument("--exclude-paths", default="", help="Space-separated paths another team owns (F50).")
    p.add_argument("--findings-out", default="iac-findings.json")
    a = p.parse_args(argv)

    reports = [Path(r) for r in a.reports + a.arm_reports if r]
    existing = [r for r in reports if r.is_file()]
    findings, problems, scanned = collect(existing, {Path(r).name for r in a.arm_reports}, a.exclude_paths.split())
    problems += [f"{r.name}: no report written (the scan did not run)" for r in reports if not r.is_file()]
    if not reports:
        problems.append("no Trivy report given — the scan did not run")

    Path(a.findings_out).write_text(json.dumps(findings, indent=2), encoding="utf-8")
    counts = {s: sum(f["severity"] == s for f in findings) for s in SEVERITY_ORDER}
    print("IaC misconfiguration scan (Trivy config) — ADVISORY, never blocks the pipeline.")
    print(f"  {len(scanned)} file(s) scanned" + (": " + ", ".join(sorted(scanned)[:20]) if scanned else
          " — no infrastructure code or Dockerfile found in the scan paths"))
    print("  " + "  ".join(f"{s.lower()}: {n}" for s, n in counts.items() if n) if findings
          else "  no failed checks")
    for f in sorted(findings, key=lambda f: (SEVERITY_ORDER.index(f["severity"])
                                             if f["severity"] in SEVERITY_ORDER else 9, f["path"], f["id"])):
        where = f"{f['path']}:{f['line']}" if f["line"] else f["path"]
        print(f"  [{f['severity']}] {f['id']} {where} — {f['title']}")
    for msg in problems:
        _warn(f"IaC scan: {msg}")
    if findings:
        _warn(f"IaC scan: {len(findings)} misconfiguration(s) — see the log and the iac-reports artifact. "
              "Advisory only in this version: nothing is blocked.")
    if findings or problems:
        _yellow()
    return 0


if __name__ == "__main__":
    sys.exit(main())
