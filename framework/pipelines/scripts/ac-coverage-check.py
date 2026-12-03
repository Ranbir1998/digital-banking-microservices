#!/usr/bin/env python3
"""G1 — acceptance-criteria coverage check (reference implementation, deterministic — no AI, no ADO).

REFERENCE IMPLEMENTATION — adapt to your repo layout if it differs from the pack's.
This makes real the claim in the sdlc-write-tests skill ("Coverage Gate") that G1 "fails if any AC
is unmapped": it parses the active Story/Task spec and enforces, deterministically, that the spec's
own `test_preview` table maps
**every** acceptance criterion and **every** edge case to at least one test row.

What it checks (per the sdlc-review-code skill "Spec Diff Check" + the story template):
  1. Every `AC-<n>` declared in the `acceptance_criteria` section appears as a Source in `test_preview`.
  2. Every `EC-<n>` declared in the `edge_cases` section appears as a Source in `test_preview`
     (the template requires each edge case to map to at least one negative test).
  A change that touches only documents (specs, docs, shared lessons) implements no AC yet: exempt,
  announced. A Task spec (`TS-####`) has no ACs of its own: the AC / EC ids in its `contributes_to` must
  be mapped in its parent Story's `test_preview` (`parent_story`).
  A brownfield LITE spec (`specs/US-####-lite.md`) has no `test_preview` / `edge_cases`: its
  `test_mapping` table maps each AC to an existing test, and an AC counts as covered when its row names
  a test (a row that says "No test exists" is the gap to close before the change merges).

F-G11 — with `--junit-dir`, a MAPPING is not enough: each AC / edge case passes only when a test that
carries one of its `test_preview` Test IDs (in its name, as the runner conventions require — pytest
function name, JUnit @DisplayName, .NET method / DisplayName, Jest test title) RAN AND PASSED in G1's
results (JUnit XML: pytest, Surefire, Gradle, jest-junit, Vitest; .trx: dotnet test). Rows whose layer
runs after deployment (E2E, load / perf, DAST) are G3's evidence and are reported, not required here.
A lite spec's `test_mapping` test must have run and passed too.

It is deliberately deterministic. It does NOT judge whether a mapped test
actually exercises happy AND negative paths; that QUALITY check is the AI judge/actor loop in
the sdlc-write-tests skill ("Coverage Gate"). Belt (this script) and suspenders (the judge).

Parsing approach mirrors `spec-alignment.py`: resolve the spec from --spec / branch / commit subjects,
read the section bodies, and pull ids with stable regexes. Run offline with `--local <scenario.json>`;
run in CI with `--spec specs/US-1234.md` (or let it resolve from the branch).

Exit: 0 all ACs/ECs mapped · 1 coverage gap (gate fails) · 2 setup error (no spec found/parse).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

import _speclib  # one spec-id resolver + the §9.1 exemption (T-6.1 / T-1.6)

log = logging.getLogger("ac-coverage-check")

# Finding 23 — tolerant id shapes. Lettered ACs (`AC-1a`), and edge-case ids numbered with the story
# (`EC-18723-01`) which `EC-\d+\b` collapsed into one. The old `\bAC-\d+\b` missed `AC-1a` and
# `\bEC-\d+\b` deduped `EC-18723-01..04` to a single `EC-18723`, reporting covered stories as uncovered.
AC_RE = re.compile(r"\bAC-\d+[a-z]?\b")
EC_RE = re.compile(r"\bEC-\d+(?:-\d+)?\b")


G3_LAYERS = ("e2e", "load", "perf", "dast", "smoke")   # run after deployment, not in G1


def _norm_id(s: str) -> str:
    """`US-1234.AC-3`, `test_us_1234_ac_3_cancel`, `us1234Ac3CancelsOrder` → `.us.1234.ac.3.…` (letters and digits
    are separate tokens, so a Java / C# method name matches the Test ID as well as a pytest name does)."""
    return "." + ".".join(re.findall(r"[a-z]+|[0-9]+", str(s).lower())) + "."


def passed_tests(results_dir: Path) -> tuple[set[str], int]:
    """(normalised names of the tests that PASSED, number of result files read). A skipped, failed or errored
    test is not evidence. JUnit XML (testcase/failure|error|skipped) and .trx (UnitTestResult/@outcome)."""
    from xml.etree import ElementTree as ET
    passed: set[str] = set()
    files = 0
    for f in sorted(list(results_dir.rglob("*.xml")) + list(results_dir.rglob("*.trx"))):
        try:
            data = f.read_bytes()
            if b"<!DOCTYPE" in data[:2048].upper():
                raise CoverageError(f"{f}: a test report with a DOCTYPE is refused (possible XXE)")
            root = ET.fromstring(data)
        except ET.ParseError as exc:
            raise CoverageError(f"{f}: unreadable test report ({exc}) — evidence can't be judged") from exc
        tag = root.tag.split("}")[-1]
        if tag in ("testsuites", "testsuite"):
            files += 1
            for case in root.iter("testcase"):
                if any(case.find(k) is not None for k in ("failure", "error", "skipped")):
                    continue
                passed.add(_norm_id(f"{case.get('classname', '')} {case.get('name', '')}"))
        elif tag == "TestRun":
            files += 1
            for r in root.iter():
                if r.tag.split("}")[-1] == "UnitTestResult" and r.get("outcome", "").lower() == "passed":
                    passed.add(_norm_id(r.get("testName", "")))
    return passed, files


def ran(test_id: str, passed: set[str]) -> bool:
    key = _norm_id(test_id)
    return key != ".." and any(key in name for name in passed)


def test_preview_rows(text: str) -> list[tuple[set[str], str, str]]:
    """[(AC/EC ids in Source, Test ID, Layer)] of the `test_preview` table, columns found by header."""
    rows: list[tuple[set[str], str, str]] = []
    cols = None
    for line in section_body(text, "test_preview").splitlines():
        st = line.strip()
        if not st.startswith("|"):
            continue
        cells = [c.strip() for c in st.strip("|").split("|")]
        if set("".join(cells)) <= {"-", ":", " "}:
            continue
        if cols is None:
            low = [c.lower() for c in cells]
            cols = (next((i for i, c in enumerate(low) if c == "source"), 0),
                    next((i for i, c in enumerate(low) if "test" in c), 1),
                    next((i for i, c in enumerate(low) if c == "layer"), None))
            continue
        get = lambda i: cells[i] if i is not None and i < len(cells) else ""
        src = get(cols[0])
        rows.append((set(AC_RE.findall(src)) | set(EC_RE.findall(src)), get(cols[1]).strip("` "),
                     get(cols[2]).lower()))
    return rows


def evidence_failures(ids: set[str], rows: list[tuple[set[str], str, str]], passed: set[str],
                      where: str = "test_preview") -> list[str]:
    """F-G11 — every id needs a G1-layer row whose test ran and passed; G3-layer-only ids are reported."""
    out: list[str] = []
    for i in sorted(ids, key=_natural):
        mine = [(tid, layer) for srcs, tid, layer in rows if i in srcs and tid]
        g1 = [(tid, layer) for tid, layer in mine if not any(layer.startswith(g) for g in G3_LAYERS)]
        if mine and not g1:
            log.info("ac-coverage: %s is tested at %s only — G3's evidence, not G1's.", i,
                     ", ".join(sorted({layer for _, layer in mine})))
            continue
        if g1 and not any(ran(tid, passed) for tid, _ in g1):
            out.append(f"[block] {i} is mapped to {', '.join(t for t, _ in g1)} in `{where}`, but no test carrying "
                       f"that Test ID ran and passed in G1 — write it (with the Test ID in its name), or fix it.")
    return out


class CoverageError(RuntimeError):
    """A setup problem (no spec found, unreadable) — distinct from a coverage gate failure."""


class SpecGateExempt(Exception):
    """This change is exempt from the spec gate under §9.1 (enablement / hotfix). Announced, then pass."""


def section_body(text: str, heading: str) -> str:
    """Return the body under a `### <heading>` up to the next `##`/`###` heading (empty if absent).

    Matched case-insensitively on the heading word, so `### acceptance_criteria` /
    `### Acceptance Criteria` both resolve.
    """
    pattern = re.compile(rf"^#{{2,4}}\s*{re.escape(heading)}\b.*?$", re.IGNORECASE | re.MULTILINE)
    m = pattern.search(text)
    if not m:
        return ""
    start = m.end()
    nxt = re.search(r"^#{2,4}\s+\S", text[start:], re.MULTILINE)
    return text[start:start + nxt.start()] if nxt else text[start:]


def declared_ids(body: str, id_re: re.Pattern) -> set[str]:
    """All ids matching id_re in a section body, minus the template's own `####` placeholder rows."""
    return {m.group(0) for m in id_re.finditer(body)}


def test_preview_sources(text: str) -> set[str]:
    """AC-/EC- ids that appear in the Source column of the `test_preview` markdown table.

    Finding 23: the Source column is found BY ITS HEADER, not assumed to be column 1 — a table whose
    Test ID comes first no longer reads as zero-coverage. Only the Source column is read, so an id in
    the Test ID column (e.g. `US-1234.AC-1`) never counts as coverage.
    """
    body = section_body(text, "test_preview")
    sources: set[str] = set()
    src_col = 0            # default: first column, if we can't find a header
    header_seen = False
    for line in body.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if set("".join(cells)) <= {"-", ":", " "}:
            continue  # separator row
        if not header_seen:
            header_seen = True
            for i, c in enumerate(cells):
                if c.lower() == "source":
                    src_col = i
                    break
            continue  # the header row itself carries no ids
        cell = cells[src_col] if src_col < len(cells) else (cells[0] if cells else "")
        sources.update(AC_RE.findall(cell))
        sources.update(EC_RE.findall(cell))
    return sources


_NO_TEST = {"", "—", "–", "-", "n/a", "none"}


def test_mapping_sources(text: str) -> set[str]:
    """AC ids of a LITE spec's `test_mapping` rows that name an existing test (columns found by header:
    `AC` and `Existing test`; a dash or an empty cell is no test)."""
    body = section_body(text, "test_mapping")
    covered: set[str] = set()
    ac_col, test_col, header_seen = 0, 1, False
    for line in body.splitlines():
        st = line.strip()
        if not st.startswith("|"):
            continue
        cells = [c.strip() for c in st.strip("|").split("|")]
        if set("".join(cells)) <= {"-", ":", " "}:
            continue
        if not header_seen:
            header_seen = True
            low = [c.lower() for c in cells]
            ac_col = next((i for i, c in enumerate(low) if c == "ac"), 0)
            test_col = next((i for i, c in enumerate(low) if "test" in c), 1)
            continue
        test = cells[test_col].strip("`*_ ").lower() if test_col < len(cells) else ""
        if test in _NO_TEST or "no test" in test:
            continue
        covered.update(AC_RE.findall(cells[ac_col] if ac_col < len(cells) else ""))
    return covered


def is_lite(text: str, name: str = "") -> bool:
    """A brownfield lite spec: named `*-lite.md`, or a `test_mapping` table and no `test_preview`."""
    return name.endswith("-lite.md") or (bool(section_body(text, "test_mapping").strip())
                                         and not section_body(text, "test_preview").strip())


def evaluate(*, acs: set[str], ecs: set[str], covered: set[str], table: str = "test_preview") -> list[str]:
    """Return failure messages (empty = pass). Pure function — easy to test."""
    failures: list[str] = []
    if not acs:
        failures.append("[block] No acceptance criteria (AC-n) found in the spec — a Story needs at "
                        "least one testable AC (story template `acceptance_criteria`).")
    for ac in sorted(acs - covered, key=_natural):
        if table == "test_mapping":
            failures.append(f"[block] {ac} has no existing test in `test_mapping` (lite spec) — add the test "
                            "and name it in its row (the sdlc-write-tests skill), or the AC is untested.")
        else:
            failures.append(f"[block] {ac} has no test row in `test_preview` — map it to at least one test "
                            "(the sdlc-write-tests skill), or the AC is untested.")
    for ec in sorted(ecs - covered, key=_natural):
        failures.append(f"[fix] {ec} (edge case) has no test row in `test_preview` — each edge case must "
                        "map to at least one negative test (story template `edge_cases`).")
    return failures


def _natural(tid: str) -> tuple[str, int]:
    prefix, _, num = tid.partition("-")
    return prefix, int(num) if num.isdigit() else 0


def run_local(scenario_path: Path) -> list[str]:
    """Offline evaluation from a scenario JSON (for smoke tests)."""
    data = json.loads(scenario_path.read_text(encoding="utf-8"))
    return evaluate(acs=set(data.get("acs", [])), ecs=set(data.get("ecs", [])),
                    covered=set(data.get("covered", [])))


def git(args: list[str], repo_root: Path) -> str:
    try:
        return subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True,
                              check=True).stdout
    except FileNotFoundError as exc:
        raise CoverageError("git is not on PATH") from exc
    except subprocess.CalledProcessError:
        return ""  # best-effort resolution; absence of git history is not a gate failure here


def _pr_bounded_subjects(repo_root: Path) -> list[str]:
    """Commit subjects for THIS change only. On a PR, bound to `origin/<target>..HEAD` so the base
    branch's history — and any §9.1 `TS-*-MAINT` commit already merged there — cannot leak in and
    exempt an unrelated PR (finding 38 / 6).

    F61 — off a PR, the change is the pushed commit: `HEAD~1..HEAD`, the window spec-alignment and the
    changed-lines gates already use there (F24). This used to read the last 20 commits, which was
    harmless while a maintenance subject exempted first; once resolution came first (previous-38), a
    push of a `TS-FRAMEWORK-MAINT` commit resolved a story from an OLDER, unrelated commit and was
    checked against it — on a real repo the update commit failed G1 on another story's edge cases."""
    tb = os.environ.get("SYSTEM_PULLREQUEST_TARGETBRANCH", "").strip()
    if tb:
        base = "origin/" + re.sub(r"^refs/heads/", "", tb)
        bounded = [s for s in git(["log", "--format=%s", f"{base}..HEAD"], repo_root).splitlines() if s]
        if bounded:
            return bounded
    if git(["rev-parse", "--verify", "-q", "HEAD~1"], repo_root).strip():
        own = [s for s in git(["log", "--format=%s", "HEAD~1..HEAD"], repo_root).splitlines() if s]
        if own:
            return own
    return [s for s in git(["log", "--format=%s", "-1"], repo_root).splitlines() if s]


DOC_ONLY_PREFIXES = _speclib.DOC_ONLY_PREFIXES


def _changed_files(repo_root: Path) -> list[str]:
    """Files THIS change touches — the same window as `_pr_bounded_subjects`."""
    tb = os.environ.get("SYSTEM_PULLREQUEST_TARGETBRANCH", "").strip()
    if tb:
        base = "origin/" + re.sub(r"^refs/heads/", "", tb)
        files = [f for f in git(["diff", "--name-only", f"{base}...HEAD"], repo_root).splitlines() if f]
        if files:
            return files
    if git(["rev-parse", "--verify", "-q", "HEAD~1"], repo_root).strip():
        return [f for f in git(["diff", "--name-only", "HEAD~1", "HEAD"], repo_root).splitlines() if f]
    return []


def resolve_spec_path(args: argparse.Namespace, repo_root: Path) -> Path:
    # Branch from the CI env (finding 9: ADO's detached HEAD makes `rev-parse --abbrev-ref` return
    # 'HEAD'), falling back to git only outside ADO.
    branch = _speclib.ado_branch() or git(["rev-parse", "--abbrev-ref", "HEAD"], repo_root).strip()
    subjects = _pr_bounded_subjects(repo_root)

    # §9.1 exemption FIRST (T-1.6) — but only what the BRANCH (or an explicit maintenance --spec)
    # says: a hotfix branch or a TS-*-MAINT branch is enablement work with no product spec. An
    # explicit --spec naming a REAL spec still wins.
    if not args.spec or _speclib.MAINT_SPEC_RE.search(args.spec):
        reason = _speclib.enablement_exemption(branch=branch, explicit_spec=args.spec,
                                               repo_root=repo_root)
        if reason:
            raise SpecGateExempt(reason)
    # A spec, design or docs change made before the code (Ada's Phase 01, Aldo's Phase 02, Faye's ux:
    # block) implements no AC yet — G2 traces it; there is nothing for G1 to map.
    changed = _changed_files(repo_root)
    if not args.spec and _speclib.docs_only(changed):     # F-G06: not docs/api/ nor the platform gate file
        raise SpecGateExempt("this change touches only documents (specs, docs, lessons) — no AC is "
                             "implemented yet")

    if args.spec:
        p = Path(args.spec)
        return p if p.is_absolute() else repo_root / p
    spec_id = _speclib.resolve_spec_id(branch=branch, subjects=subjects)
    if spec_id:
        # specs/<id>.md, then the brownfield lite spec specs/<id>-lite.md (finding 20).
        found = next((p for p in _speclib.spec_candidate_paths(repo_root, spec_id) if p.is_file()), None)
        return found or _speclib.spec_candidate_paths(repo_root, spec_id)[0]
    # previous-38 — only now, when NOTHING names a product spec, may a TS-*-MAINT commit subject exempt
    # the change. Checking subjects before resolving let one maintenance commit switch AC coverage off
    # for a whole product PR whose branch named its story (PR 7897: `US-19799` in the branch, one
    # `TS-FRAMEWORK-MAINT` commit → EXEMPT), while spec alignment on the same PR checked the spec. Same
    # order as spec-alignment.py now.
    reason = _speclib.enablement_exemption(branch=branch, subjects=subjects, explicit_spec=args.spec,
                                               repo_root=repo_root)
    if reason:
        raise SpecGateExempt(reason)
    raise CoverageError("no spec id found from --spec, branch name, or recent commit subjects.")


def run_repo(args: argparse.Namespace, repo_root: Path) -> list[str]:
    spec_path = resolve_spec_path(args, repo_root)
    if not spec_path.is_file():
        raise CoverageError(f"spec not found: {spec_path.as_posix()}")
    text = spec_path.read_text(encoding="utf-8")
    if spec_path.name.upper().startswith("TS-"):
        return _check_task(text, spec_path, repo_root, args)
    acs = declared_ids(section_body(text, "acceptance_criteria"), AC_RE)
    passed = _evidence(args)
    if is_lite(text, spec_path.name):
        covered = test_mapping_sources(text)
        log.info("ac-coverage: lite spec %s — %d ACs, %d with an existing test in test_mapping.",
                 spec_path.name, len(acs), len(covered & acs))
        fails = evaluate(acs=acs, ecs=set(), covered=covered, table="test_mapping")
        if passed is not None:
            fails += evidence_failures(acs & covered, test_mapping_rows(text), passed, "test_mapping")
        return fails
    ecs = declared_ids(section_body(text, "edge_cases"), EC_RE)
    covered = test_preview_sources(text)
    log.info("ac-coverage: spec %s — %d ACs, %d edge cases, %d mapped in test_preview.",
             spec_path.name, len(acs), len(ecs), len(covered & (acs | ecs)))
    fails = evaluate(acs=acs, ecs=ecs, covered=covered)
    if passed is not None:
        fails += evidence_failures((acs | ecs) & covered, test_preview_rows(text), passed)
    return fails


def _evidence(args: argparse.Namespace) -> set[str] | None:
    """The passed tests under --junit-dir (None = mapping-only, as before). A results folder with no report
    in it means the tests did not run: not evidence of anything."""
    if not getattr(args, "junit_dir", ""):
        return None
    passed, files = passed_tests(Path(args.junit_dir))
    if not files:
        raise CoverageError(f"no test result (JUnit XML / .trx) under {args.junit_dir} — the tests did not run "
                            f"in G1, so no AC has evidence")
    log.info("ac-coverage: %d passed test(s) in %d result file(s) under %s.", len(passed), files, args.junit_dir)
    return passed


def test_mapping_rows(text: str) -> list[tuple[set[str], str, str]]:
    """A lite spec's `test_mapping` as rows: (AC ids, the existing test, layer — none)."""
    rows: list[tuple[set[str], str, str]] = []
    cols = None
    for line in section_body(text, "test_mapping").splitlines():
        st = line.strip()
        if not st.startswith("|"):
            continue
        cells = [c.strip() for c in st.strip("|").split("|")]
        if set("".join(cells)) <= {"-", ":", " "}:
            continue
        if cols is None:
            low = [c.lower() for c in cells]
            cols = (next((i for i, c in enumerate(low) if c == "ac"), 0),
                    next((i for i, c in enumerate(low) if "test" in c), 1))
            continue
        test = cells[cols[1]] if cols[1] < len(cells) else ""
        # `tests/test_x.py::test_y` / `OrderServiceTest#cancels` — the test's own name is the last part
        name = re.split(r"::|#|\s", test.strip("`*_ "))[-1] if test.strip("`*_ ") else ""
        rows.append((set(AC_RE.findall(cells[cols[0]] if cols[0] < len(cells) else "")), name, ""))
    return rows


PARENT_RE = re.compile(r"^\s*[-*]?\s*\**parent_story\**\s*[:=]\s*`?(US-\d+)\b", re.IGNORECASE | re.MULTILINE)


def _check_task(text: str, spec_path: Path, repo_root: Path, args: argparse.Namespace | None = None) -> list[str]:
    """A Task has no ACs of its own: the ids in its `contributes_to` must be mapped in the parent
    Story's `test_preview` (or a lite parent's `test_mapping`)."""
    m = PARENT_RE.search(text)
    if not m:
        return [f"[block] Task {spec_path.stem} names no `parent_story` — set it to the Story it belongs to."]
    parent = next((c for c in _speclib.spec_candidate_paths(repo_root, m.group(1).upper()) if c.is_file()), None)
    if parent is None:
        return [f"[block] Task {spec_path.stem}: its parent Story {m.group(1)} has no spec in specs/."]
    ids = declared_ids(section_body(text, "contributes_to"), AC_RE) | declared_ids(section_body(text, "contributes_to"), EC_RE)
    if not ids:
        return [f"[block] Task {spec_path.stem} lists no AC / EC ids in `contributes_to` — name the parent "
                f"Story's criteria this Task helps satisfy."]
    ptext = parent.read_text(encoding="utf-8")
    lite = is_lite(ptext, parent.name)
    covered = test_mapping_sources(ptext) if lite else test_preview_sources(ptext)
    table = "test_mapping" if lite else "test_preview"
    log.info("ac-coverage: Task %s — %d id(s) in contributes_to, checked in %s's %s.",
             spec_path.stem, len(ids), parent.stem, table)
    fails = [f"[block] {i} (Task {spec_path.stem} contributes to it) has no test row in {parent.stem}'s "
             f"`{table}` — map it to a test." for i in sorted(ids - covered, key=_natural)]
    passed = _evidence(args) if args is not None else None
    if passed is not None:
        rows = test_mapping_rows(ptext) if lite else test_preview_rows(ptext)
        fails += evidence_failures(ids & covered, rows, passed, table)
    return fails


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="G1 acceptance-criteria coverage check (deterministic).")
    p.add_argument("--spec", help="Path to the active Story/Task spec (else resolved from git).")
    p.add_argument("--repo-root", default=".", help="Repo root holding specs/.")
    p.add_argument("--local", help="Evaluate an offline scenario JSON instead of a spec file (smoke tests).")
    p.add_argument("--junit-dir", default="",
                   help="F-G11: a folder of G1 test results (JUnit XML / .trx). Each mapped AC then needs a test "
                        "carrying its Test ID that ran and passed.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    args = parse_args(argv)
    try:
        failures = run_local(Path(args.local)) if args.local else run_repo(args, Path(args.repo_root).resolve())
    except SpecGateExempt as exc:
        log.info("AC coverage: EXEMPT (§9.1) — %s. Enablement work needs no product spec.", exc)
        return 0
    except CoverageError as exc:
        log.error("ac-coverage-check could not run: %s", exc)
        return 2

    if not failures:
        log.info("AC coverage: OK — every acceptance criterion and edge case is mapped in test_preview.")
        return 0
    log.error("AC coverage: %d gap(s):", len(failures))
    for line in failures:
        log.error("  %s", line)
    # Any [block] (unmapped AC) or [fix] (unmapped edge case) fails G1 — the spec claims a test it doesn't have.
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
