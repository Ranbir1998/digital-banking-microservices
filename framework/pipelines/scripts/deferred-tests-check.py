#!/usr/bin/env python3
"""G1 — CI-deferred test registry enforcement (reference implementation, project-agnostic).

Brownfield inherited tests that can't run in CI yet are recorded in `§12.10 excluded_tests_file` — a
registry whose invariant is **it may only shrink**. G1 previously printed a bare count from
`pytest --collect-only`, which cannot enforce that. This does: it reconciles the **currently-deferred**
tests (collected) against the **committed** registry two ways and fails on uncontrolled growth or an
expired row.

Registry format — a markdown table (human-editable, like §12.11), columns:
    | Test ID | Owner | Expiry | Reason |
`Test ID` is the stable pytest node id (e.g. `tests/test_x.py::TestC::test_y`), or a PATH — a test file
or a directory (`tests/maf/`) — which covers every deferred test under it. JS/TS is a documented
extension (a project maps its runner's stable ids the same way); this reference enforces pytest ids.

F38 — the deferred set is not only the node ids outside the CI-safe markers. Two more kinds of test do
not run in G1, and both used to go uncounted:
  * paths G1 passes to `pytest --ignore` (`pytestIgnorePaths`, `--ignored`) — the only way to keep a
    test file that fails at import out of the run, because a marker cannot reach a file that never
    yields a test;
  * test files that fail at import (`--collection-errors`, from the `ERROR <path>` lines of
    `pytest --collect-only`). They produce no node id, so they were invisible to the count — and they
    stop the whole G1 run at collection, whatever the marker filter.
Each must be covered by a registry row like any deferred test.

Reconciliation (both directions):
  * **Growth** — a collected deferred test NOT in the registry → FAIL (defer it deliberately with an
    owner + expiry, or make it CI-safe; never silently). This is the shrink-only guard.
  * **Expired** — a registry row past its `Expiry` → FAIL (the test must come back or be re-owned).
  * **Stale** — a registry row whose test is no longer deferred → reported to TRIM (registry may only
    shrink); not a failure.

`--compare-branch <ref>` reads the registry from that ref (the PR **target** branch) instead of the
working tree, so a PR can't grow the registry in the same change to match its new deferrals.

Usage:
    python deferred-tests-check.py --registry ci-deferred-tests.md --collected collected.txt \
        [--compare-branch origin/main]

`collected.txt`: one deferred pytest node id per line (from
`pytest --collect-only -q -m "not (<ci-safe markers>)"`).

Exit: 0 ok · 1 growth/expired (invariant violated) · 2 setup error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import logging
import re
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("deferred-tests-check")


class RegistryFormatError(RuntimeError):
    """The registry table is malformed — refuse to run rather than enforce against fewer rows (U4)."""


# Columns this script reads positionally (Test ID, Owner, Expiry). A rename or a reordered/short row
# would be skipped or misread silently — so the shape is validated before anything is parsed.
REQUIRED_COLS = ("test id", "owner", "expiry")


def validate_table(text: str) -> None:
    """Fail loudly on a malformed registry table instead of silently enforcing against fewer rows (U4).

    Without this, a reformatted table quietly shrinks the registry: rows with a drifted cell count are
    skipped (so a deferred test looks unregistered → false failure, or an expired row stops failing),
    and a renamed header row is parsed as if it were data.
    """
    table = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
    if not table:
        raise RegistryFormatError(
            "no markdown table found in the registry. An empty parse reads as 'nothing deferred', "
            "which silently disables the shrink-only invariant. Restore the "
            "`| Test ID | Owner | Expiry | Reason |` table."
        )
    headers = [c.strip().lower() for c in table[0].strip("|").split("|")]
    missing = [c for c in REQUIRED_COLS if not any(c in h for h in headers)]
    if missing:
        raise RegistryFormatError(
            f"the registry table is missing required column(s) {missing} (headers: {headers}). "
            "These are read positionally, so a rename silently misreads every row."
        )
    for line_no, ln in enumerate(table[1:], start=2):
        cs = [c.strip() for c in ln.strip("|").split("|")]
        joined = "".join(cs)
        if not joined.strip() or set(joined) <= {"-", ":", " "}:
            continue                                   # separator row
        if len(cs) != len(headers):
            raise RegistryFormatError(
                f"row {line_no} has {len(cs)} cells but the header declares {len(headers)} — this row "
                f"would be SKIPPED, silently shrinking the registry. Row: {ln}"
            )


def parse_registry(text: str) -> dict:
    """Markdown table → {test_id: {'owner':..., 'expiry': date|None}}. Header/separator/example skipped.

    Validates the table shape first (U4) — a malformed registry raises rather than parsing short.
    """
    validate_table(text)
    rows = {}
    for ln in text.splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        tid = cells[0].strip("`").strip()
        low = tid.lower()
        if not tid or low in ("test id", "---") or set(tid) <= {"-", ":"} or "e.g." in low or tid.startswith("<"):
            continue
        m = re.search(r"\d{4}-\d{2}-\d{2}", cells[2])
        rows[tid] = {"owner": cells[1], "expiry": dt.date.fromisoformat(m.group(0)) if m else None}
    return rows


def norm_path(p: str) -> str:
    """F38 — `./tests\\maf/` and `tests/maf` are the same path."""
    s = p.strip().strip("`").strip().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    return s.rstrip("/")


def covers(entry: str, item: str) -> bool:
    """F38 — does registry row `entry` cover deferred `item` (a node id, an ignored path, or a file that
    fails at import)? The same id; or a path row naming the item's file, a parent directory of it, or —
    with `*`, `?` or `[` — a glob over it."""
    if entry == item:
        return True
    if "::" in entry:
        return False                       # a node-id row covers that test only
    e = norm_path(entry)
    path = norm_path(item.split("::", 1)[0])
    if not e:
        return False
    if path == e or path.startswith(e + "/"):
        return True
    return any(c in e for c in "*?[") and fnmatch.fnmatchcase(path, e)


def _read_lines(path: str | None) -> list[str]:
    if not path:
        return []
    p = Path(path)
    if not p.is_file():
        return []
    return [norm_path(ln) for ln in p.read_text(encoding="utf-8").splitlines() if norm_path(ln)]


class RegistryReadError(RuntimeError):
    """The comparison branch itself could not be read (not the same as 'registry absent'). Exit 2."""


def read_registry(path: str, compare_branch: str | None) -> dict:
    if compare_branch:
        # CRITICAL: distinguish "the target branch could not be read" (an ERROR — e.g. the base wasn't
        # fetched / no credentials) from "the registry file is absent on the target branch" (legitimate
        # first adoption). Conflating them silently disabled shrink-only enforcement (E2). Verify the ref
        # resolves first; only THEN treat a missing file as first-adoption.
        try:
            subprocess.check_output(["git", "rev-parse", "--verify", "--quiet", f"{compare_branch}^{{commit}}"],
                                    text=True, stderr=subprocess.DEVNULL)
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            raise RegistryReadError(
                f"could not read the target branch '{compare_branch}' — fetch it before this gate "
                f"(checkout persistCredentials + `git fetch`); refusing to silently disable enforcement."
            ) from exc
        try:
            text = subprocess.check_output(["git", "show", f"{compare_branch}:{path}"],
                                           text=True, stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            log.info("registry absent on %s (first adoption — no prior rows to compare against).", compare_branch)
            return {}
        return parse_registry(text)
    p = Path(path)
    return parse_registry(p.read_text(encoding="utf-8")) if p.is_file() else {}


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Enforce the CI-deferred test registry (shrink-only).")
    p.add_argument("--registry", required=True, help="§12.10 excluded_tests_file (markdown table).")
    p.add_argument("--collected", required=True, help="File of currently-deferred pytest node ids.")
    p.add_argument("--compare-branch", help="Read the registry from this ref (PR target branch).")
    p.add_argument("--ignored", help="F38 — file of the paths G1 passes to `pytest --ignore` "
                                     "(pytestIgnorePaths), one per line.")
    p.add_argument("--collection-errors", help="F38 — file of test files that fail at import "
                                               "(`ERROR <path>` from pytest --collect-only), one per line.")
    args = p.parse_args(argv)

    cfile = Path(args.collected)
    if not cfile.is_file():
        log.error("collected file not found: %s", cfile)
        return 2
    collected = {ln.strip() for ln in cfile.read_text(encoding="utf-8").splitlines()
                 if ln.strip() and "::" in ln}
    # F38 — every test G1 does not run, by kind: deselected by marker, ignored by path, or failing at import.
    deferred: dict[str, str] = {t: "test" for t in collected}
    for path in _read_lines(args.ignored):
        deferred.setdefault(path, "ignored path")
    for path in _read_lines(args.collection_errors):
        deferred.setdefault(path, "fails at import")
    try:
        registry = read_registry(args.registry, args.compare_branch)
    except RegistryFormatError as exc:
        log.error("deferred-tests registry is malformed (refusing to enforce against a partially-read "
                  "registry): %s", exc)
        return 2
    except RegistryReadError as exc:
        log.error("deferred-tests-check could not run: %s", exc)
        return 2
    reg_ids = set(registry)
    today = dt.date.today()

    # deferred but not covered by any row → not allowed; a row covering nothing deferred → trim
    growth = sorted(t for t in deferred if not any(covers(e, t) for e in reg_ids))
    stale = sorted(e for e in reg_ids if not any(covers(e, t) for t in deferred))
    expired = sorted(t for t, r in registry.items() if r["expiry"] and r["expiry"] < today)

    kinds = {k: sum(1 for v in deferred.values() if v == k) for k in ("test", "ignored path", "fails at import")}
    log.info("deferred-tests: %d collected, %d ignored path(s), %d file(s) failing at import; %d registered, "
             "%d unregistered, %d expired, %d to-trim.", kinds["test"], kinds["ignored path"],
             kinds["fails at import"], len(reg_ids), len(growth), len(expired), len(stale))
    if stale:
        log.info("registry may only shrink — trim these resolved rows: %s", ", ".join(stale))
    fail = False
    for t in growth:
        hint = {"ignored path": " (passed to pytest --ignore)",
                "fails at import": " (fails at import: it also stops the G1 run at collection — add it "
                                   "to pytestIgnorePaths too)"}.get(deferred[t], "")
        log.error("  DEFERRED but not in the registry: %s%s — register it (owner + expiry) or make it "
                  "CI-safe; the list must not grow silently.", t, hint)
        fail = True
    for t in expired:
        log.error("  EXPIRED registry row: %s — the test must return or be re-owned.", t)
        fail = True
    if fail:
        log.error("deferred-tests-check FAILED (§12.10 shrink-only invariant).")
        return 1
    log.info("deferred-tests-check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
