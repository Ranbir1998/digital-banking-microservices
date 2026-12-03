#!/usr/bin/env python3
"""Generate THIRD-PARTY-NOTICES from an SBOM (T-6.2, reference implementation).

Apache-2.0 §4(d) and the BSD variants require third-party notices to travel WITH a deliverable. The
pipeline already produces the component + licence inventory as an SBOM (osv-scanner source SBOM, Trivy
image SBOM) — this turns that inventory into the attribution file, so a client deliverable carries the
notices its dependencies' licences require. See framework/TOOLING-BOM.md §9.

Reads CycloneDX JSON (preferred — the sbom job emits `sbom.cdx.json`) or SPDX JSON. Deterministic
output (sorted) so re-runs do not churn. It is a generator, not a gate: it always writes a file (an
empty inventory yields a minimal notice) and only exits non-zero when the input cannot be read or the
format is unrecognised.

Exit: 0 wrote the file · 2 setup error (missing / unreadable / unrecognised SBOM).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


class NoticesError(RuntimeError):
    """The SBOM could not be read or its format is unrecognised."""


def _cdx_licenses(comp: dict) -> list[str]:
    out: list[str] = []
    for entry in comp.get("licenses", []) or []:
        lic = entry.get("license") or {}
        val = lic.get("id") or lic.get("name") or entry.get("expression")
        if val:
            out.append(str(val).strip())
    return out


def parse_cyclonedx(data: dict) -> list[dict]:
    out = []
    for c in data.get("components", []) or []:
        name = c.get("name")
        if not name:
            continue
        out.append({
            "name": name,
            "version": c.get("version", ""),
            "licenses": _cdx_licenses(c),
            "copyright": (c.get("copyright") or "").strip(),
        })
    return out


def parse_spdx(data: dict) -> list[dict]:
    out = []
    for p in data.get("packages", []) or []:
        name = p.get("name")
        if not name:
            continue
        licenses = []
        for key in ("licenseConcluded", "licenseDeclared"):
            v = p.get(key)
            if v and v not in ("NOASSERTION", "NONE"):
                licenses.append(v)
                break
        out.append({
            "name": name,
            "version": p.get("versionInfo", ""),
            "licenses": licenses,
            "copyright": (p.get("copyrightText") or "").strip()
                         if p.get("copyrightText") not in ("NOASSERTION", "NONE") else "",
        })
    return out


def parse_sbom(data: object) -> list[dict]:
    if not isinstance(data, dict):
        raise NoticesError("SBOM is not a JSON object.")
    if data.get("bomFormat") == "CycloneDX" or "components" in data:
        return parse_cyclonedx(data)
    if str(data.get("spdxVersion", "")).startswith("SPDX") or "packages" in data:
        return parse_spdx(data)
    raise NoticesError("unrecognised SBOM format — expected CycloneDX or SPDX JSON.")


def render(components: list[dict], source: str) -> str:
    """A deterministic THIRD-PARTY-NOTICES document (Markdown)."""
    # De-duplicate on name@version; sort for stable output.
    seen: dict[tuple[str, str], dict] = {}
    for c in components:
        seen[(c["name"].lower(), c["version"])] = c
    items = sorted(seen.values(), key=lambda c: (c["name"].lower(), c["version"]))

    lines = [
        "# THIRD-PARTY NOTICES",
        "",
        "This deliverable includes third-party open-source components listed below, each under its own",
        "licence. This file is generated from the project's SBOM to satisfy the notice-retention",
        "requirements of those licences (e.g. Apache-2.0 §4(d), the BSD variants). It is regenerated on",
        f"each run; do not edit by hand. Source SBOM: `{source}`.",
        "",
        f"**{len(items)} component(s).**",
        "",
    ]
    if not items:
        lines += ["_No third-party components were found in the SBOM._", ""]
        return "\n".join(lines)

    # Licence summary.
    counts: dict[str, int] = {}
    for c in items:
        for lic in (c["licenses"] or ["UNKNOWN"]):
            counts[lic] = counts.get(lic, 0) + 1
    lines.append("## Licences in this deliverable")
    lines.append("")
    for lic, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"- {lic}: {n}")
    lines.append("")

    lines.append("## Components")
    lines.append("")
    for c in items:
        ver = f"@{c['version']}" if c["version"] else ""
        lic = ", ".join(c["licenses"]) if c["licenses"] else "UNKNOWN — verify before distribution"
        lines.append(f"### {c['name']}{ver}")
        lines.append(f"- Licence: {lic}")
        if c["copyright"]:
            lines.append(f"- {c['copyright']}")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate THIRD-PARTY-NOTICES from an SBOM (T-6.2).")
    p.add_argument("--sbom", required=True, help="CycloneDX or SPDX JSON SBOM (e.g. sbom.cdx.json).")
    p.add_argument("--out", default="THIRD-PARTY-NOTICES.md", help="Output file.")
    args = p.parse_args(argv)

    path = Path(args.sbom)
    if not path.is_file():
        print(f"third-party-notices: SBOM not found: {path}", file=sys.stderr)
        return 2
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        components = parse_sbom(data)
    except (json.JSONDecodeError, NoticesError) as exc:
        print(f"third-party-notices: cannot read SBOM: {exc}", file=sys.stderr)
        return 2

    Path(args.out).write_text(render(components, path.name), encoding="utf-8")
    print(f"third-party-notices: wrote {args.out} ({len(components)} component(s)) from {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
