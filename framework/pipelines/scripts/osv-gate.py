#!/usr/bin/env python3
"""G3 (static) — SCA + OSS licence gate over an osv-scanner report (reference implementation).

Replaces the Dependency-Check + regex `license-gate.py` pair (C4). osv-scanner is lockfile-native, so
`requirements.txt` / `package-lock.json` / etc. are read directly (Dependency-Check needed
`--enableExperimental` and never read them on a bare checkout). Two kinds of finding come out of one
report:

  * vulnerabilities — one per advisory id, severity from the OSV record;
  * licence policy   — the four SPDX classes below. The old logic put every copyleft licence in one
                       bucket and, worse, passed GPL whenever the evidence blob also contained "MIT".

Licence classes (agent.md §8 / BoM §1.4):
  network copyleft  AGPL, SSPL                    -> BLOCK
  strong copyleft   GPL-2.0/3.0, EUPL             -> BLOCK (legal review; record via §12.11 + ADR)
  weak/file-level   LGPL, MPL-2.0, CDDL, EPL      -> allow (notice obligation -> THIRD-PARTY-NOTICES)
  permissive        MIT, Apache-2.0, BSD-*, ISC…  -> allow
  unknown/absent/proprietary                       -> BLOCK  (was `medium`, below the floor — never blocked)
  review            osv-scanner's `non-standard`   -> REPORT at medium (below the default floor)

F40 — `non-standard` is what osv-scanner (deps.dev) reports when a licence WAS found but is not a
single SPDX id — numpy, pandas, jinja2, scikit-learn, colorama… (all BSD/MIT). Classed as `unknown`,
it blocked the most common permissive Python libraries on every Python repo. It is a "read the licence
file" item, not an absent licence, so it is reported for review and blocks only under a stricter floor.
A package with no name (osv-scanner's entry for the scanned repository itself, `source.type: git`) is
not a dependency and gets no licence finding.

An SPDX expression is honoured: `A OR B` is satisfiable by its most permissive operand (dual licence),
`A AND B` (or a multi-entry list) takes the worst. That is what stops a real "MIT OR GPL" from being
mistaken for plain GPL — and stops a bare "MIT" in a blob from excusing a real GPL.

Findings flow through _gatelib exactly like every other gate: same schema, baseline, scoped §12.11
waivers, always-block rules. Exit: 0 pass · 1 gate fail · 2 setup error.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import _gatelib as gl

# --- SPDX classification. Order matters: AGPL and LGPL both contain "GPL", so they are matched first.
_NETWORK = re.compile(r"^(AGPL|SSPL)", re.I)
_STRONG = re.compile(r"^(GPL|EUPL|CC-BY-SA)", re.I)
_WEAK = re.compile(r"^(LGPL|MPL|CDDL|EPL|MS-RL)", re.I)
_PERMISSIVE = re.compile(
    r"^(MIT|MIT-0|Apache-2\.0|Apache|BSD|0BSD|ISC|CC0-1\.0|Artistic-2\.0|PSF-2\.0|Python-2\.0|"
    r"BlueOak-1\.0\.0|Unlicense|Zlib|WTFPL|BSL-1\.0|Boost)", re.I)

# Risk order, worst first — used to pick the operand that decides an AND / multi-licence package.
_RANK = {"network": 5, "strong": 4, "unknown": 3, "review": 2, "weak": 1, "permissive": 0}
# Classes that produce a finding. `review` (F40) is reported at medium: below the default `high` floor.
_BLOCKING_CLASSES = {"network", "strong", "unknown", "review"}
_CLASS_SEVERITY = {"network": "high", "strong": "high", "unknown": "high", "review": "medium"}


def classify_license_id(spdx: str) -> str:
    """One SPDX id (no operators) -> class."""
    s = (spdx or "").strip()
    # Drop a `WITH <exception>` suffix and any `-or-later` / `+` — they don't change the class.
    s = re.split(r"\s+WITH\s+", s, flags=re.I)[0].strip()
    if not s or s.upper() in ("UNKNOWN", "NONE", "NOASSERTION", "PROPRIETARY"):
        return "unknown"
    if s.lower() == "non-standard":   # F40 — a licence was found, just not as one SPDX id
        return "review"
    if _NETWORK.match(s):
        return "network"
    if _WEAK.match(s):        # LGPL/MPL before the GPL/... check below
        return "weak"
    if _STRONG.match(s):
        return "strong"
    if _PERMISSIVE.match(s):
        return "permissive"
    return "unknown"


def classify_license_expr(expr: str) -> str:
    """An SPDX expression -> class. `OR` = best (most permissive) operand; `AND`/single = worst."""
    expr = (expr or "").strip().strip("()")
    if not expr:
        return "unknown"
    if re.search(r"\bOR\b", expr, re.I):
        parts = re.split(r"\bOR\b", expr, flags=re.I)
        return min((classify_license_expr(p) for p in parts), key=lambda c: _RANK[c])
    if re.search(r"\bAND\b", expr, re.I):
        parts = re.split(r"\bAND\b", expr, flags=re.I)
        return max((classify_license_expr(p) for p in parts), key=lambda c: _RANK[c])
    return classify_license_id(expr)


def classify_license_list(licenses: list[str]) -> str:
    """osv-scanner reports a package's licences as a list. Multiple entries = all apply -> worst."""
    if not licenses:
        return "unknown"
    return max((classify_license_expr(x) for x in licenses), key=lambda c: _RANK[c])


def _osv_severity(vuln: dict, group_max: float | None) -> str:
    """Map an OSV vulnerability's severity to low|medium|high|critical, tolerant of shapes."""
    db = ((vuln.get("database_specific") or {}).get("severity") or "").upper()
    if db in ("CRITICAL",):
        return "critical"
    if db in ("HIGH",):
        return "high"
    if db in ("MODERATE", "MEDIUM"):
        return "medium"
    if db in ("LOW",):
        return "low"
    if group_max is not None:
        if group_max >= 9.0:
            return "critical"
        if group_max >= 7.0:
            return "high"
        if group_max >= 4.0:
            return "medium"
        return "low"
    return "medium"


_SEV_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _score(raw) -> float | None:
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _representative(ids: list[str]) -> str:
    """The id one grouped vulnerability is reported (and baselined, and waived) under. Deterministic:
    the GHSA id when there is one (it carries the severity data), else the first id in sorted order.
    Every alias still matches a baseline or a waiver — see `aliases` and _gatelib.finding_keys."""
    ghsa = sorted(i for i in ids if i.upper().startswith("GHSA-"))
    return ghsa[0] if ghsa else sorted(ids)[0]


def _group_severity(group: dict, members: list[dict]) -> str:
    """F39 — the severity of ONE vulnerability: its own group's max_severity and its own records'
    database_specific severity, whichever is worse. Never another vulnerability's score."""
    candidates = [_osv_severity(m, _score(group.get("max_severity"))) for m in members] or \
                 [_osv_severity({}, _score(group.get("max_severity")))]
    return max(candidates, key=lambda s: _SEV_RANK.get(s, 1))


def parse_osv(data: object) -> list[dict]:
    """osv-scanner JSON -> findings. Raises if the top-level shape is unrecognised (never report a
    silent zero from a schema we don't understand — same stance as container-gate.py)."""
    if not isinstance(data, dict) or "results" not in data:
        raise gl.GateError("osv-scanner report has no `results` key — unrecognised schema, refusing "
                           "to report zero findings.")
    out: list[dict] = []
    for result in data.get("results") or []:
        source = ((result or {}).get("source") or {}).get("path", "")
        for pkg in (result or {}).get("packages", []) or []:
            info = pkg.get("package", {}) or {}
            name = info.get("name", "dependency")
            version = info.get("version", "")
            label = f"{name}@{version}" if version else name

            # F39 — one finding per osv-scanner GROUP (the advisory ids that name the same
            # vulnerability, e.g. a PYSEC and a GHSA), scored with THAT group's severity. Before, each
            # advisory id was its own finding (one vulnerability counted twice), and an advisory with no
            # severity of its own took the WORST score of every group in its package: on a real repo
            # 124 of 155 "critical" findings were high, and critical always blocks — it cannot be
            # baselined, only waived one by one.
            vulns = {v.get("id", "VULN"): v for v in pkg.get("vulnerabilities", []) or []}
            grouped: set[str] = set()
            for group in pkg.get("groups", []) or []:
                ids = [i for i in (group.get("ids") or []) if i in vulns]
                if not ids:
                    continue
                grouped.update(ids)
                members = [vulns[i] for i in ids]
                rep = _representative(ids)
                aliases = sorted((set(ids) | set(group.get("aliases") or [])) - {rep})
                summary = next((m.get("summary") for m in members if m.get("summary")), rep)
                out.append({
                    "severity": _group_severity(group, members),
                    "id": rep,
                    "aliases": aliases,
                    "file": source,
                    "line": None,
                    "title": f"{label}: {summary[:160]}" + (f" (also {', '.join(aliases)})"
                                                             if aliases else ""),
                })
            for vid, vuln in vulns.items():
                if vid in grouped:
                    continue
                # Not in any group (a report without `groups`): its own severity, never a neighbour's.
                out.append({
                    "severity": _osv_severity(vuln, None),
                    "id": vid,
                    "file": source,
                    "line": None,
                    "title": f"{label}: {(vuln.get('summary') or vid)[:160]}",
                })

            # Only judge a licence when the report actually carries the `licenses` key. If licence
            # scanning was not enabled the key is absent for every package — treating that as
            # "unknown" would blank-block the whole dependency tree, which is worse than not checking.
            # F40 — a package with no name is osv-scanner's entry for the scanned repository itself
            # (`source.type: git`), not a dependency: judging its licence produced `license:unknown:`.
            if "licenses" in pkg and info.get("name"):
                cls = classify_license_list(pkg.get("licenses") or [])
                if cls in _BLOCKING_CLASSES:
                    lictxt = ", ".join(pkg.get("licenses") or []) or "unknown/absent"
                    verdict = ("needs licence review (not a single SPDX id)" if cls == "review"
                               else "blocks per §8 licence policy")
                    out.append({
                        "severity": _CLASS_SEVERITY[cls],
                        "id": f"license:{cls}:{name}",
                        "file": source,
                        "line": None,
                        "title": f"{label}: {cls} licence ({lictxt}) — {verdict}",
                    })
    return out


def main(argv: list[str] | None = None) -> int:
    gl.boot()
    p = argparse.ArgumentParser(description="SCA + OSS licence gate over an osv-scanner report.")
    p.add_argument("--report", required=True, help="osv-scanner --format json report.")
    gl.common_gate_args(p)
    args = p.parse_args(argv)
    try:
        findings = parse_osv(gl.load_json(Path(args.report)))
    except gl.GateError as exc:
        print(f"osv-gate could not run: {exc}", file=sys.stderr)
        return 2
    return gl.run_gate("osv", findings, args)


if __name__ == "__main__":
    raise SystemExit(main())
