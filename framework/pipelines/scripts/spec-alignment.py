#!/usr/bin/env python3
"""G2 — spec alignment check (reference implementation, deterministic — no AI, no ADO).

REFERENCE IMPLEMENTATION — adapt to your repo layout if it differs from the pack's.
This is the spec job of the G2 stage in azure-pipelines.g2.yml. It verifies the PR is anchored to
approved specs, per the sdlc-review-code skill "Spec Diff Check" (.claude/skills/sdlc-review-code/SKILL.md):

  1. EVERY commit in the PR range cites a spec id (US-/TS-, a §9.1 TS-*-MAINT id, or an E-/F- id on a
     commit that only changes Epic/Feature spec documents) — the same per-commit rule as G3's
     spec-trace.py, from the same code (_speclib). v1.39.4: this used to resolve ONE id per branch
     (the branch name, else the first commit that had one) and never looked at the other commits.
  2. Each spec those commits (and the branch / --spec) cite exists, and its status is
     design_approved | implemented | merged (or a lite spec's active | graduated | closed). A Task
     rides its parent Story's status (`parent_story`, AGENTS.md "Global rules"): the Story is checked.
     Commits that change only spec documents (`specs/`) are traced but not status-checked — Ada and
     Faye commit specs while they are still drafts, and on a protected branch that is a PR too.
  3. If the commits citing a spec change source behaviour, that spec was updated in the same PR OR
     carries a spec_sync_log entry (no silent divergence from an approved spec).
  4. The §9 Conventional Commits prefix on every commit, and the spec id first after it: a warning,
     or a [block] with --require-conventional-prefix.

It does not check acceptance criteria — G1's ac-coverage-check.py does.

When the PR range cannot be resolved (the target ref was not fetched) it degrades to the branch's
spec alone — presence and status — and says so: the per-commit checks need the range.

It is deterministic on purpose: this catches the "jumped straight to Build with no approved spec"
failure cheaply, without spending an AI call. Run offline for smoke tests with
`--local <scenario.json>`; run in CI with just `--pr-id` (it uses git + the specs/ folder).
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
import sys
from pathlib import Path

import _speclib  # one spec-id resolver, per-commit tracing + the §9.1 exemption (T-6.1 / T-1.6)

log = logging.getLogger("spec-alignment")

# Full-spec approved statuses, plus the brownfield LITE lifecycle (finding 20): a lite spec is
# `active` once discovery graduates it, and `graduated`/`closed` after — all count as "approved to
# build" for the gate, the way design_approved does for a full spec.
APPROVED_STATUSES = {"design_approved", "implemented", "merged", "active", "graduated", "closed"}
# Paths whose changes are "behaviour" for the sync-log check (source, not tests/docs/specs/framework).
NON_BEHAVIOUR_PREFIXES = ("tests/", "test/", "docs/", "specs/", "framework/", ".github/")


class AlignError(RuntimeError):
    """A setup problem (can't find git, can't resolve a spec path) — distinct from a gate failure."""


class SpecGateExempt(Exception):
    """This change is exempt from the spec gate under §9.1 (enablement / hotfix). Announced, then pass."""


def resolve_spec_id(explicit: str | None, branch: str | None, commit_subjects: list[str]) -> str | None:
    """Find the spec id from the explicit path, then the branch name, then commit subjects."""
    return _speclib.resolve_spec_id(explicit, branch, commit_subjects)


def read_status(spec_text: str) -> str | None:
    """One shared, template-aware status parser (finding 8) — handles `- **status**: `x``."""
    return _speclib.read_status(spec_text)


def git(args: list[str], repo_root: Path) -> str:
    try:
        return subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True,
                              check=True).stdout
    except FileNotFoundError as exc:
        raise AlignError("git is not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        raise AlignError(f"git {' '.join(args)} failed: {exc.stderr}") from exc


def current_branch(repo_root: Path) -> str:
    """The source branch. Prefer the CI env (finding 9: ADO checks out a detached HEAD, so
    `git rev-parse --abbrev-ref HEAD` returns 'HEAD' and the branch never resolves a spec); fall back
    to git only outside ADO."""
    return _speclib.ado_branch() or git(["rev-parse", "--abbrev-ref", "HEAD"], repo_root).strip()


def commit_entries(repo_root: Path, merge_base: str) -> list[tuple[str, list[str]]]:
    """(subject, changed files) for each commit in `merge_base..HEAD`, newest first. True merge
    commits are left out, as in spec-trace.py (F43): their changes are traced through their parents,
    and ADO's PR build checks out a merge commit of its own."""
    out = git(["log", "--no-merges", "--format=%x1e%s", "--name-only", f"{merge_base}..HEAD"], repo_root)
    entries = []
    for rec in out.split("\x1e"):
        lines = [ln for ln in rec.splitlines() if ln.strip()]
        if lines:
            entries.append((lines[0], lines[1:]))
    return entries


def gather(repo_root: Path, target_ref: str
           ) -> tuple[str, list[str], list[str], list[tuple[str, list[str]]] | None]:
    """(branch, commit_subjects, changed_files, entries) for the current PR branch.

    The range needs `merge-base <target_ref> HEAD`, which requires the target ref to be fetched. When
    it is not (a non-PR build, or a repo with no `origin/HEAD`) that is a REACHABILITY limit, not a
    reason to abort the spec gate: the spec still resolves from the branch name and its status is
    still checkable. So we degrade — entries None, no diff, subjects from recent local history —
    rather than exiting 2 and running nothing. Per-commit tracing and drift detection (which genuinely
    need the range) are skipped, and that is said out loud.
    """
    branch = current_branch(repo_root)
    try:
        merge_base = git(["merge-base", target_ref, "HEAD"], repo_root).strip()
    except AlignError as exc:
        log.warning("spec-alignment: cannot diff against %s (%s). Checking the branch's spec "
                    "presence/status only; per-commit tracing and drift detection need the base "
                    "branch fetched.", target_ref, exc)
        subjects = [s for s in git(["log", "--format=%s", "-20"], repo_root).splitlines() if s]
        return branch, subjects, [], None
    entries = commit_entries(repo_root, merge_base)
    changed = [f for f in git(["diff", "--name-only", f"{merge_base}...HEAD"], repo_root).splitlines() if f]
    return branch, [s for s, _ in entries], changed, entries


def gather_from_git(repo_root: Path, target_ref: str) -> tuple[str, list[str], list[str]]:
    """Return (branch, commit_subjects, changed_files) — `gather` without the per-commit entries."""
    branch, subjects, changed, _ = gather(repo_root, target_ref)
    return branch, subjects, changed


def evaluate(*, spec_id: str | None, spec_status: str | None, code_changed: bool,
             spec_touched: bool, has_sync_log: bool) -> list[str]:
    """Return a list of failure messages (empty = pass). Pure function — easy to test."""
    failures: list[str] = []
    if not spec_id:
        return ["[block] No spec id found (branch/commits/--spec). Product code needs an approved "
                "spec — route to Ada first (the sdlc-review-code skill, Spec Diff Check)."]
    if spec_status is None:
        failures.append(f"[block] Spec {spec_id} has no `status:` field.")
    elif spec_status not in APPROVED_STATUSES:
        failures.append(f"[block] Spec {spec_id} status is '{spec_status}' — needs one of "
                        f"{sorted(APPROVED_STATUSES)} before code merges.")
    if code_changed and not spec_touched and not has_sync_log:
        failures.append(f"[fix] Source behaviour changed but spec {spec_id} was not updated and has "
                        "no spec_sync_log entry — record the change in the same PR (no silent drift).")
    return failures


def run_local(scenario_path: Path) -> list[str]:
    """Offline evaluation from a scenario JSON (for smoke tests)."""
    data = json.loads(scenario_path.read_text(encoding="utf-8"))
    return evaluate(
        spec_id=data.get("spec_id"), spec_status=data.get("spec_status"),
        code_changed=bool(data.get("code_changed")), spec_touched=bool(data.get("spec_touched")),
        has_sync_log=bool(data.get("has_sync_log")),
    )


PARENT_STORY_RE = re.compile(r"^\s*[-*]?\s*\**parent_story\**\s*[:=]\s*`?(US-\d+)\b", re.IGNORECASE | re.MULTILINE)


def parent_story(spec_text: str) -> str | None:
    """The `parent_story` of a Task spec (header), or None when it is missing or a placeholder."""
    header = re.split(r"(?m)^##\s(?!id\b)", spec_text, maxsplit=1)[0]
    m = PARENT_STORY_RE.search(header) or PARENT_STORY_RE.search(spec_text)
    return m.group(1).upper() if m else None


DOC_ONLY_PREFIXES = _speclib.DOC_ONLY_PREFIXES


_DATED = re.compile(r"^\s*[-*|]?\s*`?\d{4}-\d{2}-\d{2}\b")
_SYNC_HEAD = re.compile(r"^\s*(#+\s*)?`?spec_sync_log`?\s*:?\s*$", re.IGNORECASE)


def _sync_lines(text: str) -> list[str]:
    """The dated lines of a spec's `spec_sync_log` section (a `## spec_sync_log` heading or a
    `spec_sync_log:` key), up to the next heading."""
    out, inside = [], False
    for ln in text.splitlines():
        if _SYNC_HEAD.match(ln):
            inside = True
            continue
        if inside and re.match(r"^\s*#{1,6}\s", ln):
            break
        if inside and _DATED.match(ln):
            out.append(ln.strip().strip("`|-* ").strip())
    return out


def sync_log_entries(spec_text: str, repo_root: Path) -> list[str]:
    """The project's own `spec_sync_log` entries — the template's example lines don't count (the drift
    check used to accept any bullet after the word spec_sync_log, so a spec copied from the template
    always looked synced)."""
    examples: set[str] = set()
    for name in ("_TEMPLATE_story.md", "_TEMPLATE_story_lite.md", "_TEMPLATE_task.md", "_TEMPLATE.md"):
        t = repo_root / "framework" / "specs" / name
        if t.is_file():
            examples.update(_sync_lines(t.read_text(encoding="utf-8", errors="replace")))
    return [ln for ln in _sync_lines(spec_text) if ln not in examples]


def _spec_docs_only(files: list[str]) -> bool:
    """True when a commit changes only documents — specs, docs (ADRs, release notes) or shared lessons — so a
    spec-and-design commit made before approval is traced, not blocked. F-G06: never the API contract
    (docs/api/) or the platform gate file (docs/ops/platform-prerequisites-*.md)."""
    return _speclib.docs_only(files)


def _behaviour(files: list[str]) -> bool:
    """True when any of `files` is source behaviour (not tests/docs/specs/framework)."""
    return any(not f.replace("\\", "/").startswith(NON_BEHAVIOUR_PREFIXES) for f in files)


def _spec_path(repo_root: Path, spec_id: str, explicit: str | None) -> Path:
    """The file for `spec_id`: the explicit --spec when it names this id, else specs/<id>.md, then
    the brownfield lite spec specs/<id>-lite.md (finding 20)."""
    if explicit and (resolve_spec_id(explicit, None, []) or "").upper() == spec_id.upper():
        path = Path(explicit)
        return path if path.is_absolute() else repo_root / path
    candidates = _speclib.spec_candidate_paths(repo_root, spec_id)
    return next((c for c in candidates if c.is_file()), candidates[0])


def check_spec(repo_root: Path, spec_id: str, explicit: str | None, code_changed: bool,
               changed: list[str]) -> list[str]:
    """Presence, status and drift for one spec id."""
    spec_path = _spec_path(repo_root, spec_id, explicit)
    if not spec_path.is_file():
        return [f"[block] Spec {spec_id} referenced but neither specs/{spec_id}.md nor "
                f"specs/{spec_id}-lite.md was found in the repo."]
    spec_text = spec_path.read_text(encoding="utf-8")
    status = read_status(spec_text)
    if spec_id.upper().startswith("TS-"):
        # A Task has no design phase of its own: it rides its parent Story's status (the Task's own
        # draft → approved → done tracks the work, not the approval to build).
        parent = parent_story(spec_text)
        if not parent:
            return [f"[block] Task {spec_id} names no `parent_story` — a Task rides its parent Story's "
                    "approval; set parent_story to the Story it belongs to."]
        parent_path = next((c for c in _speclib.spec_candidate_paths(repo_root, parent) if c.is_file()), None)
        if parent_path is None:
            return [f"[block] Task {spec_id}: its parent Story {parent} has no spec in specs/ "
                    f"({parent}.md or {parent}-lite.md)."]
        status = read_status(parent_path.read_text(encoding="utf-8"))
        if status not in APPROVED_STATUSES:
            return [f"[block] Task {spec_id}: its parent Story {parent} is at '{status}' — needs one of "
                    f"{sorted(APPROVED_STATUSES)} before code merges."]
    # A behaviour change must be matched by an update to the spec — either the full spec or the
    # brownfield lite spec (finding 20). Matching only specs/<id>.md falsely flagged a repo that
    # correctly updated its specs/<id>-lite.md.
    _spec_names = tuple(f"specs/{p.name}" for p in _speclib.spec_candidate_paths(repo_root, spec_id))
    spec_touched = any(f.replace("\\", "/").endswith(_spec_names) for f in changed)
    has_sync_log = bool(sync_log_entries(spec_text, repo_root))
    return evaluate(spec_id=spec_id, spec_status=status, code_changed=code_changed,
                    spec_touched=spec_touched, has_sync_log=has_sync_log)


def _run_single(args: argparse.Namespace, repo_root: Path, branch: str, subjects: list[str],
                changed: list[str]) -> list[str]:
    """One spec — the explicit --spec, else the branch, else the first commit subject with an id.
    Used only when the PR range is unknown or empty, so there are no commits to check one by one."""
    spec_id = resolve_spec_id(args.spec, branch, subjects)
    if not spec_id:
        # Subjects are only available once git has been read, so the subject-based half of the
        # exemption is re-checked here (a MAINT id in a commit but not the branch name).
        reason = _speclib.enablement_exemption(branch=branch, subjects=subjects, explicit_spec=args.spec,
                                               repo_root=repo_root, base=args.target_ref)
        if reason:
            raise SpecGateExempt(reason)
        return evaluate(spec_id=None, spec_status=None, code_changed=False, spec_touched=False,
                        has_sync_log=False)
    return check_spec(repo_root, spec_id, args.spec, _behaviour(changed), changed)


def run_repo(args: argparse.Namespace, repo_root: Path) -> list[str]:
    # §9.1 exemption FIRST (T-1.6), before gather touches `merge-base` (which needs the base ref
    # fetched): a hotfix branch or a TS-*-MAINT item is enablement work with no product spec. An
    # explicit --spec naming a real spec still wins; one naming a maintenance item is itself exempt.
    branch = current_branch(repo_root)
    if not args.spec or _speclib.MAINT_SPEC_RE.search(args.spec):
        reason = _speclib.enablement_exemption(branch=branch, explicit_spec=args.spec,
                                               repo_root=repo_root, base=args.target_ref)
        if reason:
            raise SpecGateExempt(reason)

    branch, subjects, changed, entries = gather(repo_root, args.target_ref)
    if not entries:
        return _run_single(args, repo_root, branch, subjects, changed)

    failures = [f"[block] Commit cites no spec id (§9.1): {s}" for s in _speclib.untraced(entries)]

    for subject in _speclib.missing_conventional_prefix(subjects):
        if args.require_conventional_prefix:
            failures.append(f"[block] Commit has no Conventional Commits prefix (§9): {subject}")
        else:
            log.warning("spec-alignment: no Conventional Commits prefix (§9 — a warning; "
                        "--require-conventional-prefix makes it a failure): %s", subject)
    for subject in _speclib.spec_id_not_first(subjects):
        if args.require_conventional_prefix:
            failures.append(f"[block] The spec id is not first after the prefix (§9 "
                            f"`<type>(<scope>): <SPEC-ID> <subject>`): {subject}")
        else:
            log.warning("spec-alignment: the spec id is not first after the prefix (§9 "
                        "`<type>(<scope>): <SPEC-ID> <subject>` — a warning; "
                        "--require-conventional-prefix makes it a failure): %s", subject)

    # Every story/task id the commits cite, with the files those commits changed (for drift), plus the
    # branch's / --spec's own id. Ids on commits that change only spec documents are traced but not
    # status-checked — Epic/Feature ids always were; a Story spec is committed while it is still a
    # draft too (Ada's Phase 01, Faye's ux: block), and on a protected branch that commit is a PR.
    cited: dict[str, list[str]] = {}
    spec_docs_pr = all(_spec_docs_only(files) for _, files in entries)
    for subject, files in entries:
        if _spec_docs_only(files):
            continue
        for sid in _speclib.US_TS_ID.findall(subject):
            cited.setdefault(sid.upper(), []).extend(files)
    anchor = resolve_spec_id(args.spec, branch, [])
    if anchor and not spec_docs_pr:
        cited.setdefault(anchor.upper(), [])
    if spec_docs_pr:
        log.info("Spec alignment: this PR changes only spec documents — traced, status not checked.")
    log.info("Spec alignment: %d commit(s) in the PR range; spec id(s) cited: %s.",
             len(entries), ", ".join(sorted(cited)) or "none")

    if not cited and not failures:
        # Every commit cites a §9.1 maintenance item or only changes Epic/Feature spec documents.
        reason = _speclib.enablement_exemption(branch=branch, subjects=subjects, explicit_spec=args.spec,
                                               repo_root=repo_root, base=args.target_ref)
        if reason:
            raise SpecGateExempt(reason)
        return []
    for sid in sorted(cited):
        failures += check_spec(repo_root, sid, args.spec, _behaviour(cited[sid]), changed)
    return failures


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="G2 spec-alignment check (deterministic).")
    p.add_argument("--pr-id", help="ADO PR id (recorded only; the check uses git + specs/).")
    p.add_argument("--spec", help="Explicit path to the linked Story/Task spec (optional).")
    p.add_argument("--target-ref", default="origin/HEAD", help="Ref the PR targets (for git diff).")
    p.add_argument("--repo-root", default=".", help="Repo root holding specs/ and framework/.")
    p.add_argument("--local", help="Evaluate an offline scenario JSON instead of git (smoke tests).")
    p.add_argument("--require-conventional-prefix", action="store_true",
                   help="Fail (not warn) on a PR commit with no Conventional Commits prefix, or "
                        "whose spec id is not first after it (§9).")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    args = parse_args(argv)
    try:
        failures = run_local(Path(args.local)) if args.local else run_repo(args, Path(args.repo_root).resolve())
    except SpecGateExempt as exc:
        log.info("Spec alignment: EXEMPT (§9.1) — %s. Enablement work needs no product spec.", exc)
        return 0
    except AlignError as exc:
        log.error("spec-alignment could not run: %s", exc)
        return 2

    if not failures:
        log.info("Spec alignment: OK.")
        return 0
    log.error("Spec alignment: %d issue(s):", len(failures))
    for line in failures:
        log.error("  %s", line)
    # Any [block] fails hard; [fix]-only also fails G2 by default (sdlc-review-code gate semantics).
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
