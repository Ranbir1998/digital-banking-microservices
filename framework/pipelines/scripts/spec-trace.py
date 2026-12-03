#!/usr/bin/env python3
"""G3 — spec traceability + ADO linkage (reference implementation, project-agnostic).

Named as an enforcement mechanism in agent.md §9.1. Deterministic and network-free by default: every
commit since the last release must reference a spec id (US-#### / TS-####), honouring the §9.1
exemptions (plain git merge commits) and synthetic maintenance ids (TS-*-MAINT). A commit without a §9
Conventional Commits prefix is reported as a warning, or fails with `--require-conventional-prefix`.
`--check-ado-linkage`
adds an optional pass that resolves each id against ADO work items — it needs ADO_PAT and DEGRADES to
a warning (never a false block) when the API isn't reachable, so a deny-by-default tenant can't turn a
green build red on connectivity alone (see the reachability guidance, agent.md §8 / G-9).

Usage:
    python spec-trace.py --commits-since-last-release [--check-ado-linkage] [--require-conventional-prefix]
    python spec-trace.py --range <gitrange> [--local "subject1|subject2|..."]   # offline test

Exit: 0 pass · 1 gate fail · 2 setup error.
"""
from __future__ import annotations

import argparse
import logging
import os
import re
import subprocess
import sys

import _speclib  # shared §9.1 maintenance-id definition (T-6.1)

log = logging.getLogger("spec-trace")

# Bound used when a repo has neither a release tag nor a configured baseline commit. Large
# enough to cover real adoption windows, small enough that it cannot reach pre-framework history.
DEFAULT_MAX_COMMITS = 200

# The per-commit definitions live in _speclib, shared with G2's spec-alignment.py (v1.39.4), so the PR
# gate and the release gate can never disagree on what a traced commit is (T-6.1). The names below are
# kept for callers and tests that read them from this module.
US_TS_ID = _speclib.US_TS_ID
EF_ID = _speclib.EF_ID
EF_SPEC_DOC = _speclib.EF_SPEC_DOC
EXEMPT = _speclib.EXEMPT_SUBJECT
_spec_ref = _speclib.spec_ref
_epic_feature_doc_only = _speclib.epic_feature_doc_only


class TraceError(RuntimeError):
    """Setup problem (not a git repo, bad range). Exit code 2."""


def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], text=True, stderr=subprocess.DEVNULL).strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise TraceError(f"git {' '.join(args)} failed: {exc}") from exc


def _is_ancestor(older: str, newer: str) -> bool:
    """True when `older` is an ancestor of `newer` (so `newer` is the more recent lower bound)."""
    try:
        return subprocess.run(["git", "merge-base", "--is-ancestor", older, newer],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0
    except FileNotFoundError:
        return False


def _log_bounds(range_expr: str | None, since_last_release: bool,
                baseline_commit: str | None = None,
                max_commits: int = DEFAULT_MAX_COMMITS) -> tuple[str, list[str]]:
    """The git range (and optional -n limit) of commits to check for a spec id.

    v1.37.1: `--commits-since-last-release` used to fall back to bare `HEAD` when the repo had no
    tag, which walked the ENTIRE history and demanded a spec id on commits predating the
    framework. A brownfield adopter without tags could never pass. Traceability needs a lower
    bound in the same way findings do (§12.10's security baseline) -- so it gets one:

        1. an explicit range (--range) wins;
        2. else the last release tag, if the repo has one — unless a --baseline-commit is set and is
           NEWER than that tag (v1.39.2: the later of the two bounds wins);
        3. else an explicit --baseline-commit the project chose;
        4. else the most recent `max_commits` commits, with a loud warning.

    Step 4 is a bound, not a guess: it never claims history before it was checked.
    """
    limit: list[str] = []
    if range_expr:
        rng = range_expr
    elif since_last_release:
        last = ""
        try:
            last = git("describe", "--tags", "--abbrev=0")
        except TraceError:
            last = ""
        if last and baseline_commit and _is_ancestor(last, baseline_commit):
            # v1.39.2: a brownfield repo usually has release tags from BEFORE adoption. The tag used
            # to win outright, so the baseline was ignored and every commit since the old tag —
            # pre-framework work, setup and the whole Phase 0 assessment — was checked. Use the
            # LATER of the two bounds: the baseline when it is newer than the last tag.
            rng = f"{baseline_commit}..HEAD"
            log.info("Baseline commit %s is newer than the last release tag %s; using the baseline.",
                     baseline_commit, last)
        elif last:
            rng = f"{last}..HEAD"
        elif baseline_commit:
            rng = f"{baseline_commit}..HEAD"
            log.info("No release tag found; using the configured traceability baseline commit %s.",
                     baseline_commit)
        else:
            rng = "HEAD"
            limit = ["-n", str(max_commits)]
            log.warning(
                "No release tag and no --baseline-commit, so spec traceability is checked over the "
                "last %d commit(s) only. Without a lower bound this would demand a spec id on the "
                "repo's entire history, including commits from before the framework was adopted. "
                "Set --baseline-commit to the commit where adoption started (the commit equivalent "
                "of the §12.10 security baseline), or tag a release.", max_commits)
    else:
        rng = "HEAD"
    return rng, limit


def commit_subjects(range_expr: str | None, since_last_release: bool,
                    baseline_commit: str | None = None,
                    max_commits: int = DEFAULT_MAX_COMMITS) -> list[str]:
    """Subjects of the commits in the traceability range (see _log_bounds for the range).

    F43 — `--no-merges`: a true merge commit (two or more parents) carries no change of its own; its
    content is traced through the parent commits, which are in the range. Matching merges by SUBJECT
    exempted Git's and GitHub's wording but not Azure Repos' (`Merged PR NNNN: <title>`): 21 of 57
    offenders on one ADO repo were the server's own merge commits. A SQUASH merge has one parent and
    is still checked — it is the only record of that PR, so its title must carry the id."""
    rng, limit = _log_bounds(range_expr, since_last_release, baseline_commit, max_commits)
    out = git("log", "--no-merges", "--format=%s", *limit, rng)
    return [ln for ln in out.splitlines() if ln.strip()]


def commit_entries(range_expr: str | None, since_last_release: bool,
                   baseline_commit: str | None = None,
                   max_commits: int = DEFAULT_MAX_COMMITS) -> list[tuple[str, list[str]]]:
    """(subject, changed files) for each commit in the traceability range, newest first.
    True merge commits are left out (F43 — see commit_subjects)."""
    rng, limit = _log_bounds(range_expr, since_last_release, baseline_commit, max_commits)
    out = git("log", "--no-merges", "--format=%x1e%s", "--name-only", *limit, rng)
    entries = []
    for rec in out.split("\x1e"):
        lines = [ln for ln in rec.splitlines() if ln.strip()]
        if lines:
            entries.append((lines[0], lines[1:]))
    return entries


def check_ids(subjects: list[str]) -> list[str]:
    """Return the list of offending subjects (no spec id and not exempt)."""
    return [s for s in subjects if not EXEMPT.match(s) and not _spec_ref(s)]


def check_entries(entries: list[tuple[str, list[str]]]) -> list[str]:
    """Like check_ids, with each commit's changed files: an E-/F- id is accepted only for a commit
    that changes Epic/Feature spec documents and nothing else."""
    return _speclib.untraced(entries)


def check_ado_linkage(ids: set[str]) -> list[str]:
    """Resolve each numeric spec id against ADO. Returns the ids ADO says do NOT exist (HTTP 404).

    F43 — a 404 is a definitive answer, not a connectivity problem, so it now FAILS the check (the
    caller returns 1); before, it was logged and the job still passed, so a commit citing a work item
    that does not exist was traced. Anything else that is not a clean answer (auth, 5xx, no network,
    no `requests`) still degrades to a warning: reachability never turns a build red (§8 / G-9).
    `TS-*-MAINT` ids are §9.1 synthetic items with no work item behind them by design; they are
    counted and said out loud, not looked up."""
    pat = os.environ.get("ADO_PAT")
    org = os.environ.get("ADO_ORG_URL") or os.environ.get("SYSTEM_COLLECTIONURI")
    project = os.environ.get("ADO_PROJECT") or os.environ.get("SYSTEM_TEAMPROJECT")
    numeric = sorted({m for m in ids if m.split("-")[1].isdigit()})
    synthetic = sorted(set(ids) - set(numeric))
    if synthetic:
        log.info("ADO linkage: %d §9.1 maintenance id(s) not looked up (synthetic by design): %s",
                 len(synthetic), ", ".join(synthetic))
    if not (pat and org and project):
        log.warning("ADO linkage check skipped — ADO_PAT/ADO_ORG_URL/ADO_PROJECT not all set.")
        return []
    missing: list[str] = []
    resolved = 0
    try:
        import base64
        import requests  # noqa: PLC0415 — optional dep
        token = base64.b64encode(f":{pat}".encode()).decode()
        for wid in numeric:
            num = wid.split("-")[1]
            url = f"{org.rstrip('/')}/{project}/_apis/wit/workitems/{num}?api-version=7.1"
            r = requests.get(url, headers={"Authorization": f"Basic {token}"}, timeout=20)
            if r.status_code == 404:
                log.error("spec id %s does not resolve to an ADO work item.", wid)
                missing.append(wid)
            elif r.status_code >= 300:
                log.warning("ADO linkage for %s inconclusive (HTTP %s) — not blocking.", wid, r.status_code)
            else:
                resolved += 1
    except Exception as exc:  # noqa: BLE001 — degrade, never false-block on reachability
        log.warning("ADO linkage check could not run (%s) — not blocking.", exc)
        return missing
    log.info("ADO linkage: %d of %d spec id(s) resolved to a work item.", resolved, len(numeric))
    return missing


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Verify commit → spec traceability.")
    p.add_argument("--commits-since-last-release", action="store_true")
    p.add_argument("--baseline-commit",
                   help="Lower bound for traceability when the repo has no release tag: the "
                        "commit where framework adoption started. The commit-side equivalent "
                        "of the \u00a712.10 security baseline.")
    p.add_argument("--max-commits", type=int, default=DEFAULT_MAX_COMMITS,
                   help="Safety bound used only when there is neither a tag nor a "
                        "--baseline-commit (default: %(default)s).")
    p.add_argument("--range", help="Explicit git range, e.g. v1.2.0..HEAD.")
    p.add_argument("--check-ado-linkage", action="store_true")
    p.add_argument("--require-conventional-prefix", action="store_true",
                   help="Fail (not warn) on a commit whose subject has no Conventional Commits prefix "
                        "(agent.md §9: `feat(scope): US-1234 ...`).")
    p.add_argument("--local", help="Pipe-separated commit subjects for offline testing.")
    args = p.parse_args(argv)

    try:
        if args.local is not None:
            entries = [(s, []) for s in args.local.split("|") if s.strip()]
        else:
            entries = commit_entries(args.range, args.commits_since_last_release,
                                     args.baseline_commit, args.max_commits)
    except TraceError as exc:
        log.error("spec-trace could not run: %s", exc)
        return 2

    subjects = [s for s, _ in entries]
    offenders = check_entries(entries)
    ids = {r for s, files in entries if (r := _spec_ref(s) or _epic_feature_doc_only(s, files))}
    missing = check_ado_linkage(ids) if (args.check_ado_linkage and ids) else []
    unprefixed = _speclib.missing_conventional_prefix(subjects)

    log.info("spec-trace: %d commit(s), %d spec id(s), %d offender(s).",
             len(subjects), len(ids), len(offenders))
    failed = False
    if offenders:
        for s in offenders:
            log.error("  no spec id: %s", s)
        log.error("spec-trace FAILED — every commit must reference a spec id (§9.1).")
        failed = True
    if missing:
        log.error("spec-trace FAILED — %d spec id(s) cite a work item ADO does not have: %s",
                  len(missing), ", ".join(missing))
        failed = True
    if unprefixed:
        report = log.error if args.require_conventional_prefix else log.warning
        for s in unprefixed:
            report("  no Conventional Commits prefix: %s", s)
        if args.require_conventional_prefix:
            log.error("spec-trace FAILED — %d commit(s) without a Conventional Commits prefix "
                      "(§9: `<type>(<scope>): <SPEC-ID> <subject>`).", len(unprefixed))
            failed = True
        else:
            log.warning("%d commit(s) without a Conventional Commits prefix — a warning; "
                        "--require-conventional-prefix makes it a failure (§9.1).", len(unprefixed))
    if failed:
        return 1
    log.info("spec-trace passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
