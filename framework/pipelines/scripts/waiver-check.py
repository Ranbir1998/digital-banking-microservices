#!/usr/bin/env python3
"""Waiver registry enforcement (reference implementation, project-agnostic).

The §12.11 registry already carries the doctrine — time-boxed waivers that auto-lapse at expiry, and a
third renewal meaning "amend the rule, don't extend again". Nothing computed a date, so none of it was
enforced. This runs ONCE, early, and delivers exactly those properties:

  * FAIL on any row that is `active` but past its `Expires` date (an expired-active waiver is a finding).
  * WARN on any active row expiring within --warn-days (default 30).
  * FAIL on any active row with Renewals >= 3 (the rule is mis-framed — open an amendment, §11/§9.1).
  * EXPORT the ids of currently-active, non-expired waivers to a JSON list, which the gate adapters
    read via --waivers (so a waived finding is downgraded, and an expired one blocks again automatically).

The registry is the §12.11 markdown table (each project owns its own copy, preserved across framework
updates). Columns are matched by header name, so extra columns (e.g. Renewals) are fine and order is
flexible. The first cell's id (FP-xx / SEC-xx / a CVE) is what the gates match against.

Markdown stays the format on purpose (human-editable, git-reviewable), but it is VALIDATED before use
(U4): a missing table, a renamed required column, or a row whose cell count drifted would otherwise be
read as "fewer waivers" — silently un-excusing a finding or, worse, letting an expired waiver stop
blocking. `validate_table()` turns all three into a hard exit 2 instead.

Usage:
    python waiver-check.py --registry framework/agent.md --export waivers-active.json
    python waiver-check.py --registry docs/governance/waivers.md --warn-days 30

Exit: 0 ok (warnings allowed) · 1 expired/over-renewed waiver · 2 setup error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import re
import sys
from pathlib import Path

from _gatelib import _norm as norm_path   # F47 — the ONE path normaliser the gates match on

log = logging.getLogger("waiver-check")

SECTION = re.compile(r"§?12\.11")
# F31 — the column is `Rule (ID / §)`: a row may waive a doctrine SECTION (`§5 content-placement
# matrix`) as well as a scanner rule. The old pattern required a leading letter or digit, so `§5`
# became `5` — a meaningless id that --report-unused then flagged as matching nothing.
ID_CELL = re.compile(r"§\s*\d+(?:\.\d+)*|[A-Za-z0-9][A-Za-z0-9._\-]*")


def is_section_waiver(wid: str) -> bool:
    """F31 — a `§N` row suspends a doctrine section, not a scanner rule: no finding ever carries it."""
    return wid.startswith("§")


def find_table(text: str) -> list[str]:
    """Return the markdown table rows under the §12.11 heading (lines starting with '|')."""
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines)
                  if ln.lstrip().startswith("#") and SECTION.search(ln)), None)
    if start is None:
        return []
    rows = []
    for ln in lines[start + 1:]:
        if ln.lstrip().startswith("#") and not ln.lstrip().startswith("#!"):  # next heading ends the section
            if rows:
                break
            continue
        if ln.strip().startswith("|"):
            rows.append(ln.strip())
    return rows


class RegistryFormatError(RuntimeError):
    """The §12.11 table is malformed — refuse to run rather than silently enforce fewer waivers (U4)."""


# Columns this script actually reads (matched as substrings, like col()). If one is renamed, every
# row parses as "not active" and the registry goes quiet — so require them explicitly.
REQUIRED_COLS = (("rule", "id"), ("status",), ("expire",), ("owner",), ("adr",), ("granted",),
                 ("approved",))
# F-G03 — an active waiver is exported only when it names who owns it, the ADR, when it was granted, when it
# expires and who approved it (agent.md §8: "owner + expiry + ADR, with Architect approval"). Before, only
# the id, status and expiry were read, so a row with none of the rest waived a finding.
PLACEHOLDER = re.compile(r"^(<.*>|_.*_|tbd|todo|n/?a|-|—|\?)?$", re.I)


def cells(ln: str) -> list[str]:
    return [c.strip() for c in ln.strip().strip("|").split("|")]


def validate_table(rows: list[str]) -> None:
    """Fail loudly on a malformed §12.11 table instead of silently yielding fewer waivers (U4).

    Covers the three ways this registry goes quiet without anyone noticing: the section/table is
    gone, a required column was renamed, or a row's cell count drifted (parse_rows would skip it,
    dropping a live waiver — so an expired one stops blocking, or an active one stops excusing).
    """
    if not rows:
        raise RegistryFormatError(
            "no §12.11 markdown table found. A missing table silently reads as 'zero waivers', which "
            "looks identical to a clean registry. Restore the §12.11 heading and its table, or point "
            "--registry at the file that holds it."
        )
    if len(rows) < 2:
        raise RegistryFormatError("the §12.11 table has no header + separator rows.")
    headers = [h.lower() for h in cells(rows[0])]
    for group in REQUIRED_COLS:
        if not any(any(name in h for name in group) for h in headers):
            raise RegistryFormatError(
                f"the §12.11 table has no '{'/'.join(group)}' column (headers: {headers}). Without it "
                "every row reads as inactive and the registry is silently disabled."
            )
    for line_no, ln in enumerate(rows[2:], start=3):
        cs = cells(ln)
        if len(cs) != len(headers):
            raise RegistryFormatError(
                f"row {line_no} of the §12.11 table has {len(cs)} cells but the header declares "
                f"{len(headers)} — this row would be SKIPPED, silently dropping a waiver. Row: {ln}"
            )


def parse_rows(rows: list[str]) -> list[dict]:
    if len(rows) < 2:
        return []
    headers = [h.lower() for h in cells(rows[0])]
    out = []
    for ln in rows[2:]:  # skip header + separator
        cs = cells(ln)
        if len(cs) != len(headers):
            continue
        row = dict(zip(headers, cs))
        # Skip the template's example row.
        if any("e.g." in v.lower() or v.startswith("_") for v in cs[:1]):
            continue
        out.append(row)
    return out


def col(row: dict, *names: str) -> str:
    for k, v in row.items():
        if any(n in k for n in names):
            return v
    return ""


def waiver_id(row: dict) -> str:
    """The id a gate adapter matches on: `rule`, or `rule:path` when a Scope is given.

    v1.38.0: this exported the bare rule id only, so the registry could not express "waive this
    rule in this file" even though that is what a waiver almost always means. One row silenced a
    rule repo-wide -- in one real repo, 28 false positives and 3 live credentials together.
    An empty or `*` Scope keeps the old rule-wide meaning, so existing rows are unchanged.
    """
    raw = col(row, "rule", "id")
    m = ID_CELL.search(raw.replace("`", ""))
    if not m:
        return ""
    rule = re.sub(r"\s+", "", m.group(0))            # `§ 5` and `§5` are the same section
    scope = col(row, "scope", "path").replace("`", "").strip()
    if not scope or scope in ("*", "-", "all", "n/a"):
        return rule                                   # deliberate rule-wide waiver
    # F47 — normalise exactly as the gates normalise the finding's path. This used
    # `scope.lstrip('./')`, which strips a CHARACTER SET, so `.env.example` became `env.example`
    # and never matched the finding key `…:.env.example`: a file-scoped waiver on a dotfile was
    # reported active and silently did nothing. `_gatelib._norm` had been fixed for this in v1.38.0.
    return f"{rule}:{norm_path(scope)}"


def to_date(s: str) -> dt.date | None:
    m = re.search(r"\d{4}-\d{2}-\d{2}", s or "")
    return dt.date.fromisoformat(m.group(0)) if m else None


def collect_waived_by(findings_dir: Path) -> set[str]:
    """Every waiver id that actually matched a finding in this run (from `waived_by` in each gate's
    <gate>-gate-findings.json)."""
    used: set[str] = set()
    for fp in findings_dir.rglob("*-findings.json"):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for f in data.get("findings", []) if isinstance(data, dict) else []:
            wb = f.get("waived_by")
            if wb:
                used.add(wb)
    return used


def report_unused(active_ids: list[str], findings_dir: Path) -> list[str]:
    """M-2 — active waivers that matched NOTHING this run. Either the issue was fixed (remove the row)
    or a scanner change invalidated the rule id (finding 26, one layer up): the waiver silently stops
    protecting anything. Advisory — surfaced, never a build failure."""
    used = collect_waived_by(findings_dir)
    # F31 — a section waiver (`§5`) is never matched by a scanner finding, so it is not "unused".
    return sorted(w for w in set(active_ids) - used if not is_section_waiver(w))


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Enforce the §12.11 waiver registry.")
    p.add_argument("--registry", default="framework/agent.md", help="Markdown file holding the §12.11 table.")
    p.add_argument("--export", help="Write active, non-expired waiver ids here (for the gates' --waivers).")
    p.add_argument("--warn-days", type=int, default=30)
    p.add_argument("--report-unused", metavar="FINDINGS_DIR",
                   help="Report active waivers that matched no finding under this directory of "
                        "<gate>-gate-findings.json — likely stale after a scanner change (M-2).")
    args = p.parse_args(argv)

    rpath = Path(args.registry)
    if not rpath.is_file():
        log.error("registry not found: %s", rpath)
        return 2
    table = find_table(rpath.read_text(encoding="utf-8"))
    try:
        validate_table(table)                       # U4 — malformed registry fails loudly, never quietly
    except RegistryFormatError as exc:
        log.error("waiver registry is malformed (refusing to run with a partially-read registry): %s", exc)
        return 2
    rows = parse_rows(table)
    today = dt.date.today()

    active_ids: list[str] = []
    expired: list[str] = []
    over_renewed: list[str] = []
    expiring: list[str] = []

    incomplete: list[str] = []
    for row in rows:
        status = col(row, "status").lower()
        wid = waiver_id(row)
        exp = to_date(col(row, "expire"))
        try:
            renewals = int(re.search(r"\d+", col(row, "renewal") or "0").group(0))
        except (AttributeError, ValueError):
            renewals = 0
        if status != "active":
            continue
        missing = [name for name, val in (("Owner", col(row, "owner")), ("ADR", col(row, "adr")),
                                          ("Approved by", col(row, "approved")))
                   if PLACEHOLDER.match(val.replace("`", "").strip())]
        if not to_date(col(row, "granted")):
            missing.append("Granted date")
        if not exp:
            missing.append("Expires date")
        if missing:
            incomplete.append(f"{wid or '(no rule id)'} (missing: {', '.join(missing)})")
            continue                       # F-G03 — never exported: it waives nothing
        if renewals >= 3:
            over_renewed.append(f"{wid} (renewed {renewals}×)")
            continue                       # F-G03 — reported AND exported before; now it waives nothing
        if exp and exp < today:
            expired.append(f"{wid} (expired {exp.isoformat()})")
        elif exp and (exp - today).days <= args.warn_days:
            expiring.append(f"{wid} (expires {exp.isoformat()})")
            active_ids.append(wid)
        else:
            active_ids.append(wid)

    if args.export:
        Path(args.export).write_text(json.dumps(sorted(set(active_ids)), indent=2), encoding="utf-8")
        log.info("exported %d active waiver id(s) -> %s", len(set(active_ids)), args.export)

    if args.report_unused:
        unused = report_unused(active_ids, Path(args.report_unused))
        if unused:
            log.warning("STALE? %d active waiver(s) matched no finding this run — verify they still "
                        "apply (a scanner change can invalidate a rule id) or remove them:", len(unused))
            for w in unused:
                log.warning("  unused waiver: %s", w)
        else:
            log.info("waiver-check: every active waiver matched at least one finding.")

    for w in expiring:
        log.warning("waiver expiring soon: %s", w)
    log.info("waiver-check: %d active, %d expiring, %d expired, %d over-renewed, %d incomplete.",
             len(set(active_ids)), len(expiring), len(expired), len(over_renewed), len(incomplete))

    fail = False
    for w in incomplete:
        log.error("INCOMPLETE waiver — not applied (every active row needs Owner, ADR, Granted, Expires and "
                  "Approved by): %s", w)
        fail = True
    for w in expired:
        log.error("EXPIRED-ACTIVE waiver (the rule is back in force): %s", w)
        fail = True
    for w in over_renewed:
        log.error("OVER-RENEWED waiver — amend the rule instead (§11/§9.1): %s", w)
        fail = True
    if fail:
        log.error("waiver-check FAILED.")
        return 1
    log.info("waiver-check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
