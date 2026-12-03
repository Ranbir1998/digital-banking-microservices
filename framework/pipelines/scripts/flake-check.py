#!/usr/bin/env python3
"""G1 — flake-quarantine age gate (reference DEFAULT; expect to adapt to your test-result format).

agent.md §6: flake-quarantined tests block merge after 24h. This ships as a thin default so G1 stops
failing on "file not found"; the exact quarantine metadata is project-specific, so treat this as the
JUnit-XML/ledger default and override it if your runner records quarantine differently.

Two inputs (either or both):
  * a ledger JSON — the canonical form: [{"test": "...", "quarantined_at": "YYYY-MM-DD"}, ...]
  * JUnit XML — skipped tests whose message/type carries `quarantined:YYYY-MM-DD`.

NOTE: "flake-quarantine" (this, §6, blocks after 24h) is NOT the brownfield "CI-deferred" set
(tests excluded from the CI-safe marker set during onboarding — see azure-pipelines.g1.yml). Distinct
concepts, distinct names — don't conflate them.

Usage:
    python flake-check.py --max-age-hours 24 [--ledger flake-quarantine.json] [--junit "**/junit*.xml"]

Exit: 0 pass · 1 gate fail (something quarantined too long) · 2 setup error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import logging
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

# v1.37.1: JUnit XML from a CI run is not trusted input, and the pack's own SAST gate flags a
# plain xml.etree parse (B314 / XXE). Prefer defusedxml when the environment has it; otherwise
# parse with a parser that REFUSES doctype declarations, which is what an XXE payload needs to
# get in. Stays stdlib-only either way -- no new hard dependency for a gate adapter.
try:                                    # pragma: no cover - environment dependent
    from defusedxml.ElementTree import parse as _safe_parse
except ImportError:                     # pragma: no cover - the stdlib path
    class _NoDoctype(ET.XMLParser):
        """An XMLParser that rejects any document carrying a DTD."""

        def doctype(self, name, pubid, system):  # noqa: D102 - expat callback
            raise ET.ParseError(
                "refusing a JUnit report with a DOCTYPE declaration (possible XXE payload)")

    def _safe_parse(source):
        return ET.parse(source, parser=_NoDoctype())

log = logging.getLogger("flake-check")
# F-G13 — a date, or a date and time (`2026-10-27T14:30Z`) for an exact 24 h.
QTAG = re.compile(r"quarantined:(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?)")


def parse_stamp(s: str) -> dt.datetime:
    """A quarantine stamp as a UTC datetime: an ISO date-time (naive = UTC), or a date counted from its
    start (00:00 UTC) — so a date-only stamp can only make the limit shorter, never longer."""
    s = str(s).strip().replace("Z", "+00:00")
    if len(s) <= 10:
        d = dt.date.fromisoformat(s[:10])
        return dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc)
    t = dt.datetime.fromisoformat(s.replace(" ", "T"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def from_ledger(path: str) -> list[tuple[str, dt.date]]:
    p = Path(path)
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"flake-check: {p} is not valid JSON: {exc}")
    out = []
    for row in data if isinstance(data, list) else data.get("quarantined", []):
        when = row.get("quarantined_at") or row.get("since")
        if when:
            out.append((row.get("test", "?"), parse_stamp(when)))
    return out


def from_junit(pattern: str) -> tuple[list[tuple[str, dt.date]], list[str]]:
    """Returns (quarantine entries, files that could not be parsed).

    v1.37.1: an unparseable JUnit report used to be skipped silently, so a report that failed to
    parse looked identical to one with nothing quarantined -- the same silent-pass shape as the
    baseline verifier. Unparseable files are now returned and the caller fails on them. A report
    carrying a DOCTYPE lands here too (see the parser guard above): refused, and reported.
    """
    out: list[tuple[str, dt.date]] = []
    bad: list[str] = []
    for f in glob.glob(pattern, recursive=True):
        try:
            root = _safe_parse(f).getroot()
        except Exception as exc:        # noqa: BLE001 - any parse failure must be reported, not skipped
            bad.append(f"{f} ({exc.__class__.__name__}: {exc})")
            continue
        for case in root.iter("testcase"):
            for skip in case.iter("skipped"):
                blob = f"{skip.get('message','')} {skip.get('type','')} {skip.text or ''}"
                m = QTAG.search(blob)
                if m:
                    name = f"{case.get('classname','')}::{case.get('name','')}".strip(":")
                    out.append((name, parse_stamp(m.group(1))))
    return out, bad


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Fail if any test has been flake-quarantined too long.")
    p.add_argument("--max-age-hours", type=float, default=24.0)
    p.add_argument("--ledger", default="flake-quarantine.json")
    p.add_argument("--junit", default="", help="Glob for JUnit XML files (optional).")
    args = p.parse_args(argv)

    entries = from_ledger(args.ledger)
    if args.junit:
        junit_entries, unparseable = from_junit(args.junit)
        entries += junit_entries
        if unparseable:
            for b in unparseable:
                log.error("UNREADABLE JUnit report: %s", b)
            log.error("flake-check cannot run: a JUnit report was present but could not be parsed, "
                      "so quarantined tests in it would go undetected. Reachability error = exit 2, "
                      "never a silent pass.")
            return 2

    if not entries:
        log.info("flake-check: nothing quarantined. (ledger=%s)", args.ledger)
        return 0

    # F-G13 — the age in HOURS. Whole days (`(today - d).days > 1`) let a test stay quarantined up to 48 h.
    now = dt.datetime.now(dt.timezone.utc)
    aged = [(t, d, (now - d).total_seconds() / 3600.0) for t, d in entries]
    stale = [(t, d, h) for t, d, h in aged if h > args.max_age_hours]
    log.info("flake-check: %d quarantined; %d over %.0fh.", len(entries), len(stale), args.max_age_hours)
    if stale:
        for t, d, age in stale:
            log.error("  %s quarantined %s (%.0f h ago) — exceeds the %.0f h limit.", t,
                      d.isoformat(timespec="minutes"), age, args.max_age_hours)
        log.error("flake-check FAILED — quarantined tests block merge after %.0fh (§6).", args.max_age_hours)
        return 1
    log.info("flake-check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
