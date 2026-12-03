#!/usr/bin/env python3
"""G3 — container image vulnerability gate (reference implementation, project-agnostic).

WHY THIS EXISTS: `guidelines/devops.md §5.2` requires scanning images before pushing to a
registry, and until v1.37.1 nothing in the pack implemented it. The coverage map had a hole:

    first-party code      -> Opengrep (Bandit optional for Python depth)
    application libraries -> osv-scanner (SCA + licence)
    running application   -> ZAP
    OS packages in the image (openssl, glibc, curl, zlib, bash) -> NOTHING

That last layer historically carries a large share of exploitable CVEs, and no other gate looks
at it.

Parses Grype JSON and fails on NEW vulnerabilities at/above --max-severity. Grype reads either an
image reference or a CycloneDX/SPDX SBOM (the pack's image SBOM comes from grype/Trivy; the source
SBOM comes from osv-scanner). Baseline/waiver files let the scan cover the whole image while
blocking only new problems -- the same contract as every other adapter, which is what makes
adoption on an existing image realistic.

Usage:
    python container-gate.py --max-severity high --report grype.json \
        [--baseline security-baseline.json] [--waivers waivers-active.json]

Exit: 0 pass · 1 gate fail · 2 setup error. Writes container-gate-findings.json.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import _gatelib as gl

# Grype severities onto the pack's common ladder. "Negligible" and "Unknown" fold into low:
# an unrated CVE must not silently outrank or underrank a rated one.
GRYPE_SEVERITY = {
    "critical": "critical",
    "high": "high",
    "medium": "medium",
    "low": "low",
    "negligible": "low",
    "unknown": "low",
}


def parse_grype(data: object) -> list[dict]:
    """Normalise Grype's JSON into the common findings schema.

    Defensive in the same way parse_gitleaks is: the pass/fail decision must not depend on a
    field name Grype might rename. Every lookup has a fallback, and an unrecognised severity
    becomes `low` rather than vanishing.
    """
    if not isinstance(data, dict):
        raise gl.GateError("Grype report is not a JSON object — cannot be trusted as empty")
    if "matches" not in data:
        # A present-but-reshaped report must not parse cleanly to zero findings. That is the
        # silent-pass shape this pack is built against.
        raise gl.GateError(
            "Grype report has no `matches` key — the schema is not what this gate parses. "
            "Refusing to report zero findings from a report it does not understand.")

    out: list[dict] = []
    for m in data.get("matches") or []:
        vuln = m.get("vulnerability", {}) or {}
        artifact = m.get("artifact", {}) or {}
        sev = str(vuln.get("severity", "unknown")).strip().lower()
        cve = vuln.get("id", "unknown-vuln")
        name = artifact.get("name", "")
        version = artifact.get("version", "")
        out.append({
            "severity": GRYPE_SEVERITY.get(sev, "low"),
            # id is what the baseline and the waiver registry key on, so it must be stable across
            # runs and specific enough that waiving one CVE does not waive another package's.
            "id": f"{cve}:{name}" if name else str(cve),
            "file": f"{name}@{version}" if name else "",
            "line": None,
            "title": (f"{cve} in {name} {version}".strip()
                      + (f" — fixed in {', '.join(vuln.get('fix', {}).get('versions', []))}"
                         if (vuln.get("fix") or {}).get("versions") else ""))[:200],
        })
    return out


def main(argv: list[str] | None = None) -> int:
    gl.boot()
    p = argparse.ArgumentParser(description="Enforce the container image vulnerability gate.")
    p.add_argument("--report", required=True, help="Grype JSON report.")
    gl.common_gate_args(p)
    args = p.parse_args(argv)
    try:
        findings = parse_grype(gl.load_json(Path(args.report)))
    except gl.GateError as exc:
        print(f"container-gate could not run: {exc}", file=sys.stderr)
        return 2
    return gl.run_gate("container", findings, args)


if __name__ == "__main__":
    raise SystemExit(main())
