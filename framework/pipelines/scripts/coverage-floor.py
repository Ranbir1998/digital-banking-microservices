#!/usr/bin/env python3
"""G1 — whole-repository line-coverage floor for JaCoCo and Cobertura reports (coverageScope=all).

The changed-lines gate (the default, coverageScope=changed) is diff-cover, which reads JaCoCo and
Cobertura XML directly. diff-cover has no whole-repo mode, so `coverageScope: all` needs something
that adds the reports up: this. Python uses `coverage report --fail-under`; JS uses Jest's own
coverageThreshold; the Java (JaCoCo) and .NET (coverlet, Cobertura) jobs use this script.

    python coverage-floor.py --fail-under 80 target/site/jacoco/jacoco.xml other/jacoco.xml
    python coverage-floor.py --fail-under 80 TestResults/*/coverage.cobertura.xml

Line counts are SUMMED across the reports (one per Maven/Gradle module or per test project), so the
floor applies to the repository, not to each module's own percentage.

    python coverage-floor.py --policy --threshold 70 --waivers waivers-active.json

F-G12 — `--policy`: the floor itself. agent.md §6 sets 80 %; "lowering it is a §12.11 waiver" was prose
only, and any number passed. A threshold below DEFAULT_FLOOR now needs an active, complete §12.11 waiver
for rule `COVERAGE-FLOOR` (waiver-check.py exports only complete, unexpired rows).

Exit: 0 at/above the floor · 1 below it · 2 setup error (no report, unreadable, no lines measured).
"""
from __future__ import annotations

import argparse
import logging
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

log = logging.getLogger("coverage-floor")

DEFAULT_FLOOR = 80.0               # agent.md §6 — the framework's floor; raising it is always fine
FLOOR_WAIVER = "COVERAGE-FLOOR"    # the §12.11 rule id that records a lower floor


def policy(threshold: float, waivers_file: str | None) -> int:
    """F-G12 — 0 when the threshold is at/above the framework's floor or a waiver records it, else 1."""
    if threshold >= DEFAULT_FLOOR:
        log.info("Coverage floor %g%% (framework default %g%%) — no waiver needed.", threshold, DEFAULT_FLOOR)
        return 0
    active: set[str] = set()
    if waivers_file and Path(waivers_file).is_file():
        import json
        active = {str(w).split(":", 1)[0].strip().upper() for w in json.loads(Path(waivers_file).read_text(encoding="utf-8"))}
    if FLOOR_WAIVER in active:
        log.warning("Coverage floor LOWERED to %g%% (framework %g%%) under the §12.11 waiver %s.", threshold,
                    DEFAULT_FLOOR, FLOOR_WAIVER)
        return 0
    log.error("Coverage floor %g%% is below the framework's %g%% with no active §12.11 waiver %s — the floor "
              "only goes up (agent.md §6). Restore coverageThreshold, or record the waiver (Owner, ADR, "
              "Approved by, Granted, Expires).", threshold, DEFAULT_FLOOR, FLOOR_WAIVER)
    return 1


class CoverageError(RuntimeError):
    """A report that cannot be read — a setup problem, never a pass."""


def line_counts(path: Path) -> tuple[int, int]:
    """(covered, total) lines in one JaCoCo or Cobertura XML report."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise CoverageError(f"{path}: not a readable XML coverage report ({exc})") from exc
    if root.tag == "report":                                   # JaCoCo: the report-level counters
        for counter in root.findall("counter"):
            if counter.get("type") == "LINE":
                covered, missed = int(counter.get("covered", 0)), int(counter.get("missed", 0))
                return covered, covered + missed
        return 0, 0                                            # a module with no classes
    if root.tag == "coverage":                                 # Cobertura (coverlet, coverage.py, …)
        return int(root.get("lines-covered", 0)), int(root.get("lines-valid", 0))
    raise CoverageError(f"{path}: root element <{root.tag}> is neither JaCoCo <report> nor "
                        f"Cobertura <coverage>")


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Whole-repo line-coverage floor (JaCoCo / Cobertura).")
    p.add_argument("--fail-under", type=float, help="Minimum line coverage, percent.")
    p.add_argument("reports", nargs="*", help="JaCoCo or Cobertura XML report(s).")
    p.add_argument("--policy", action="store_true", help="F-G12: check the floor itself, not coverage.")
    p.add_argument("--threshold", type=float, help="With --policy: the pipeline's coverageThreshold.")
    p.add_argument("--waivers", help="With --policy: the active-waiver export of waiver-check.py.")
    args = p.parse_args(argv)
    if args.policy:
        if args.threshold is None:
            log.error("coverage-floor --policy needs --threshold.")
            return 2
        return policy(args.threshold, args.waivers)
    if args.fail_under is None:
        log.error("coverage-floor: --fail-under is required.")
        return 2

    if not args.reports:
        log.error("coverage-floor: no coverage report given — the tests produced none, so nothing "
                  "was measured. A gate that measured nothing must not pass.")
        return 2
    covered = total = 0
    try:
        for name in args.reports:
            c, t = line_counts(Path(name))
            log.info("  %s: %d/%d lines", name, c, t)
            covered, total = covered + c, total + t
    except CoverageError as exc:
        log.error("coverage-floor could not run: %s", exc)
        return 2
    if total == 0:
        log.error("coverage-floor: the reports measured 0 lines — check the coverage tool ran "
                  "against the production code.")
        return 2
    pct = 100.0 * covered / total
    log.info("Whole-repository line coverage: %.1f%% (%d/%d lines), floor %g%%.",
             pct, covered, total, args.fail_under)
    if pct < args.fail_under:
        log.error("Coverage gate FAILED — %.1f%% is below %g%%.", pct, args.fail_under)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
