"""One spec-id resolver and the §9.1 enablement exemption, shared by the gate scripts.

T-6.1 — four scripts (ac-coverage-check, spec-alignment, g2-review, spec-trace) each re-implemented
spec-id resolution with its own regex, and the four already disagreed on which prefixes and which
maintenance forms counted. This is the single source of truth.

T-1.6 — the §9.1 enablement exemption. Enablement / platform work — CI/CD wiring, IaC, pipeline
scaffolding, spikes, urgent hotfixes — is tracked against a synthetic maintenance item
(`TS-<WORD>-MAINT`, e.g. TS-DEPS-MAINT) or a `hotfix/<slug>` branch, and needs no product User Story
(agent.md §9.1, §5 branch naming). Without the exemption the spec gate blocks the very pull request
that wires the gate — Rex cannot land the pipeline because the pipeline rejects it.

The exemption is checked BEFORE resolution and ANNOUNCED by the caller, never applied as a silent
skip: a gate that quietly passes is indistinguishable from a broken one.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

# A real spec-file id: E/F/US/TS-<number>. The negative lookahead stops it from matching the prefix
# of a synthetic maintenance id (a would-be `TS-77-MAINT`). The doctrine's MAINT ids are word-based
# (TS-DEPS-MAINT), so this is belt-and-braces — but it makes resolution and the MAINT test agree
# regardless of which form a project uses.
SPEC_ID_RE = re.compile(r"\b((?:E|F|US|TS)-\d+)\b(?!-MAINT)", re.IGNORECASE)

# Status line in a spec. Tolerant of the shapes the pack's OWN templates write — bulleted and bold
# (`- **status**: `design_approved``) as well as plain front-matter (`status: design_approved`). The
# old spec-alignment regex (`^\s*status\s*:`) read a status in only 12 of 82 real specs and blocked
# every correctly-written one (finding 8). Scoped to the HEADER (before the first `##` section) so it
# cannot pick up an unrelated `status: enum[...]` line in a data-model section.
STATUS_RE = re.compile(r"^\s*[-*]?\s*\**status\**\s*[:=]\s*`?([A-Za-z_]+)`?", re.IGNORECASE | re.MULTILINE)


def read_status(spec_text: str) -> str | None:
    """The spec's status, read from the header. One shared parser for every gate (finding 8)."""
    header = re.split(r"(?m)^##\s", spec_text, maxsplit=1)[0]
    m = STATUS_RE.search(header) or STATUS_RE.search(spec_text)   # header first, then anywhere
    return m.group(1).strip() if m else None


def agent_md_field(text: str, name: str, value: str = r"[^\s`|*]+") -> str | None:
    """F35 — one machine-read `agent.md §12` field, in every shape the pack itself writes it.

    In order: setup's marker (`- **Current value: `name: value`** — …`, set_agent_marker), then a
    filled-in template line — bulleted, bold or backticked (`- `name`: `value``) as well as plain
    (`name: value`). `value` is the regex a real value must match (a date, `true|false`, …).

    A line that lists the CHOICES (`- `gate_onboarding_mode`: `true` | `false` (default `false`)`, the
    template before anyone fills it) is not a value and is skipped. The old parsers got both cases
    wrong: preflight's `^\\s*advisory_until:` missed the template's own backticked line, and
    `gate_onboarding_mode\\W+(true|false)` read the untouched template as `true`, so preflight failed
    every greenfield project for a missing `advisory_until` and the adoption report called every
    greenfield project brownfield.
    """
    marker = re.search(rf"Current value:\s*`{re.escape(name)}\s*[:=]\s*({value})`", text, re.IGNORECASE)
    if marker:
        return marker.group(1)
    line = re.compile(rf"^\s*[-*]?\s*\**`?{re.escape(name)}`?\**\s*[:=]\s*\**`?({value})`?\**(.*)$",
                      re.IGNORECASE | re.MULTILINE)
    for m in line.finditer(text):
        if m.group(2).lstrip().startswith("|"):
            continue                     # the template's list of choices, not a chosen value
        return m.group(1)
    return None


def ado_branch() -> str | None:
    """The source branch name from the CI environment, stripped of `refs/heads/`.

    Finding 9: Azure DevOps checks out a detached HEAD, so `git rev-parse --abbrev-ref HEAD` returns
    the literal 'HEAD' and the branch never resolves a spec (nor fires the §9.1 hotfix exemption). ADO
    exposes the real ref in these env vars; prefer them, and let the caller fall back to git only
    outside ADO."""
    for var in ("SYSTEM_PULLREQUEST_SOURCEBRANCH", "BUILD_SOURCEBRANCH"):
        val = os.environ.get(var, "").strip()
        if val and val != "HEAD":
            return re.sub(r"^refs/heads/", "", val)
    return None


def spec_candidate_paths(repo_root: Path, spec_id: str) -> list[Path]:
    """Where a spec for `spec_id` may live: the full spec, then a brownfield LITE spec (finding 20).
    the sdlc-assess-brownfield skill prescribes `specs/<id>-lite.md`; the gates only tried `<id>.md`."""
    return [repo_root / "specs" / f"{spec_id}.md",
            repo_root / "specs" / f"{spec_id}-lite.md"]

# A synthetic maintenance item (agent.md §9.1): TS-FRAMEWORK-MAINT, TS-DEPS-MAINT, TS-LINT-MAINT, ...
MAINT_SPEC_RE = re.compile(r"\b(?:US|TS)-[A-Za-z0-9]+-MAINT\b", re.IGNORECASE)

# An urgent or small-change branch (agent.md §5): hotfix/<slug>, lite/<slug> — exempt only when lite (M2).
EXEMPT_BRANCH_RE = re.compile(r"^(?:refs/heads/)?(?:hotfix|lite)/\S", re.IGNORECASE)


def resolve_spec_id(explicit: str | None = None, branch: str | None = None,
                    subjects: list[str] | None = None) -> str | None:
    """The spec id from the explicit path/id, then the branch, then commit subjects — or None.

    Never returns the numeric prefix of a maintenance id (see SPEC_ID_RE)."""
    for source in (explicit, branch, *(subjects or [])):
        if not source:
            continue
        m = SPEC_ID_RE.search(source)
        if m:
            return m.group(1)
    return None


# --------------------------------------------------------------------------- per-commit tracing
# Shared by spec-trace.py (G3, the release range) and spec-alignment.py (G2, the PR range), so the two
# gates can never disagree on what a traced commit is. v1.39.4: G2 resolved ONE spec id per branch and
# never looked at the other commits, so a PR whose later commits cited no spec — or an unapproved one —
# passed G2 and was only caught at G3, after merge.

# Commits reference stories/tasks, not epics/features — so this is US/TS-only by design, narrower than
# SPEC_ID_RE (which also matches E/F for spec-file resolution).
US_TS_ID = re.compile(r"\b(?:US|TS)-\d+\b(?!-MAINT)")
# The one place an Epic/Feature id is enough: a commit that touches ONLY Epic/Feature spec documents
# (Ada writes them, often before any story exists).
EF_ID = re.compile(r"\b(?:E|F)-\d+\b")
EF_SPEC_DOC = re.compile(r"specs/[EF]-\d+\.md")
# §9.1 exempt subjects: tool-authored merge commits (real user work always carries a spec id).
EXEMPT_SUBJECT = re.compile(r"^(Merge branch |Merge pull request |Merge remote-tracking branch )")


def spec_ref(subject: str) -> str | None:
    """The story/task id or §9.1 maintenance id a commit subject references, or None."""
    m = US_TS_ID.search(subject) or MAINT_SPEC_RE.search(subject)
    return m.group(0) if m else None


def epic_feature_doc_only(subject: str, files: list[str]) -> str | None:
    """The E-/F- id of a commit that touches nothing but Epic/Feature spec documents, else None."""
    m = EF_ID.search(subject)
    if m and files and all(EF_SPEC_DOC.fullmatch(f.replace("\\", "/")) for f in files):
        return m.group(0)
    return None


def untraced(entries: list[tuple[str, list[str]]]) -> list[str]:
    """Subjects of the commits that cite no spec id and are not exempt (§9.1)."""
    return [s for s, files in entries
            if not EXEMPT_SUBJECT.match(s) and not spec_ref(s) and not epic_feature_doc_only(s, files)]


# §9 commit format: Conventional Commits, `<type>(<scope>)!: <subject>` — `feat(orders): US-1234 add …`.
# `spec` is the pack's own type for Ada's spec-document commits (`spec(F-1200): Phase 01 approved`).
CONVENTIONAL_TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci",
                      "chore", "revert", "spec")
CONVENTIONAL_RE = re.compile(rf"^(?:{'|'.join(CONVENTIONAL_TYPES)})(?:\([^()\r\n]+\))?!?: \S",
                             re.IGNORECASE)
# ADO's squash-merge subject wraps the PR title (`Merged PR 123: feat(x): US-1 …`): the wrapped title is
# what carries the format, so it is the part checked. `git revert` writes `Revert "<subject>"`.
ADO_MERGED_PR = re.compile(r"^Merged PR \d+:\s*")
GIT_REVERT = re.compile(r'^Revert "')


def has_conventional_prefix(subject: str) -> bool:
    """True when the subject (unwrapped from an ADO `Merged PR n:`) starts with a Conventional Commits
    type from CONVENTIONAL_TYPES, or is git's own revert subject."""
    s = ADO_MERGED_PR.sub("", subject.strip(), count=1)
    return bool(CONVENTIONAL_RE.match(s) or GIT_REVERT.match(s))


def missing_conventional_prefix(subjects: list[str]) -> list[str]:
    """Subjects without a Conventional Commits prefix (tool-authored merge subjects are exempt)."""
    return [s for s in subjects if not EXEMPT_SUBJECT.match(s) and not has_conventional_prefix(s)]


# The id right after the prefix (`feat(orders): US-1234 add …`), or in the scope (`spec(F-1200): …`).
_ID_FIRST = re.compile(r"^(?:(?:US|TS|E|F)-\d+\b|(?:US|TS)-[A-Za-z0-9]+-MAINT\b)", re.IGNORECASE)
_PREFIX = re.compile(r"^[A-Za-z]+(?:\(([^()\r\n]+)\))?!?: ")


def spec_id_not_first(subjects: list[str]) -> list[str]:
    """Subjects that carry a Conventional Commits prefix and cite a spec id, but not first after the
    prefix (§9: `<type>(<scope>): <SPEC-ID> <subject>`). A subject with no prefix or no id is reported
    by the checks above; git's revert subjects and merge subjects are exempt."""
    out = []
    for subject in subjects:
        s = ADO_MERGED_PR.sub("", subject.strip(), count=1)
        if EXEMPT_SUBJECT.match(s) or GIT_REVERT.match(s) or not CONVENTIONAL_RE.match(s):
            continue
        if not (spec_ref(s) or EF_ID.search(s)):
            continue
        m = _PREFIX.match(s)
        scope = (m.group(1) or "") if m else ""
        if _ID_FIRST.match(scope) or _ID_FIRST.match(s[m.end():] if m else s):
            continue
        out.append(subject)
    return out


# ------------------------------------------------------------------------------------------------------------
# M2 (BMAD F-G05 / F-G06) — no self-declared exemption: what a change may skip is computed from its diff.
#
# F-G05 — `hotfix/<anything>` and ANY invented `TS-<word>-MAINT` exempted product code from the spec gates.
#   * the maintenance ids are an ALLOW-LIST (agent.md §9.1 names three), and each covers only its own files;
#   * a `hotfix/` branch — and the new `lite/` route — is exempt only when the diff is a LITE change, which CI
#     computes here: <= LITE_MAX_LINES changed product-code lines in <= LITE_MAX_FILES files, a test changed
#     with them, and nothing on the never-lite list (an endpoint, a dependency / build file, a migration, the
#     framework, a pipeline, security code). Never the model's own estimate.
# F-G06 — "docs only" covered all of `docs/`: the API contract (docs/api/) and the platform gate file Preflight
#   reads (docs/ops/platform-prerequisites-*.md) are not documents for this purpose.

LITE_MAX_LINES = 50          # agreed with the Dev Lead (2026-10-28)
LITE_MAX_FILES = 5

_CODE_EXT = {"py", "js", "mjs", "cjs", "ts", "tsx", "jsx", "java", "kt", "kts", "scala", "groovy", "cs", "vb", "fs",
             "go", "rb", "php", "rs", "swift", "c", "h", "cc", "cpp", "hpp", "m", "vue", "svelte", "html", "sql"}
_TEST_RE = re.compile(r"(^|/)(tests?|__tests__|e2e)/|(^|/)src/test/|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$|"
                      r"(^|/)test_[^/]*\.py$|(Tests?|IT)\.(java|kt|cs)$", re.IGNORECASE)
_BUILD_FILES = {"pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts",
                "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "npm-shrinkwrap.json",
                "pyproject.toml", "poetry.lock", "pipfile", "pipfile.lock", "setup.py", "setup.cfg", "go.mod",
                "go.sum", "gemfile", "gemfile.lock", "cargo.toml", "cargo.lock", "packages.lock.json",
                "directory.packages.props", "directory.build.props", "nuget.config", "gradle.lockfile"}
_SECURITY_RE = re.compile(r"auth|security|oauth|identity|crypt|secret|permission|acl\b|jwt|token", re.IGNORECASE)
_MIGRATION_RE = re.compile(r"(^|/)(migrations?|db/migration|db/changelog|alembic|flyway|liquibase)/|"
                           r"(^|/)V\d+(_\d+)*__[^/]+\.sql$", re.IGNORECASE)
_PIPELINE_RE = re.compile(r"(^|/)azure-pipelines[^/]*\.ya?ml$|^\.github/workflows/|^\.gitlab-ci\.yml$|"
                          r"(^|/)jenkinsfile$|\.(bicep|tf)$", re.IGNORECASE)
_ENDPOINT_RE = re.compile(r"@(Get|Post|Put|Delete|Patch|Request)Mapping\b|@(app|router|bp|api|blueprint)\."
                          r"(get|post|put|delete|patch|route)\(|\[(Http(Get|Post|Put|Delete|Patch)|Route)\b|"
                          r"\b(router|app)\.(get|post|put|delete|patch)\(\s*['\"]|@(Get|Post|Put|Delete|Patch)\(|"
                          r"\bMap(Get|Post|Put|Delete|Patch)\(")


def _base(path: str) -> str:
    return path.rsplit("/", 1)[-1].lower()


def is_build_file(path: str) -> bool:
    b = _base(path)
    return b in _BUILD_FILES or b.endswith((".csproj", ".fsproj", ".vbproj", ".sln")) or \
        bool(re.fullmatch(r"requirements[^/]*\.txt", b))


def never_lite(path: str) -> str | None:
    """Why a changed file always needs the full route (None = it may be part of a lite change)."""
    p = path.replace("\\", "/")
    if p.startswith("docs/api/"):
        return "the API contract (docs/api/)"
    if is_build_file(p):
        return "a dependency / build file"
    if _MIGRATION_RE.search(p):
        return "a database migration"
    if p.startswith(("framework/", ".claude/")) or p == "AGENTS.md":
        return "the framework"
    if _PIPELINE_RE.search(p):
        return "a pipeline or IaC file"
    if _SECURITY_RE.search(p) and not _TEST_RE.search(p):
        return "security-sensitive code"
    return None


def is_test(path: str) -> bool:
    return bool(_TEST_RE.search(path.replace("\\", "/")))


def is_product_code(path: str) -> bool:
    p = path.replace("\\", "/")
    return "." in _base(p) and _base(p).rsplit(".", 1)[-1] in _CODE_EXT and not is_test(p)


def lite_reasons(changes: list[tuple[str, int, int]], added: dict[str, list[str]] | None = None) -> list[str]:
    """Why this diff is NOT a lite change (empty = it is). `changes` = [(path, added lines, deleted lines)]
    from `git diff --numstat` (a binary file counts as too large); `added` = the added lines per file."""
    reasons = []
    for path, _, _ in changes:
        why = never_lite(path)
        if why:
            reasons.append(f"{path}: {why}")
    for path, lines in (added or {}).items():
        if is_product_code(path) and any(_ENDPOINT_RE.search(ln) for ln in lines):
            reasons.append(f"{path}: adds an endpoint")
    product = [(p, a + d) for p, a, d in changes if is_product_code(p)]
    lines = sum(n for _, n in product)
    if len(product) > LITE_MAX_FILES:
        reasons.append(f"{len(product)} product-code files changed (lite: at most {LITE_MAX_FILES})")
    if lines > LITE_MAX_LINES:
        reasons.append(f"{lines} product-code lines changed (lite: at most {LITE_MAX_LINES})")
    if product and not any(is_test(p) for p, _, _ in changes):
        reasons.append("product code changed without a test (FP-11: code and its tests ship together)")
    return reasons


def _git(repo_root: Path, *args: str) -> tuple[int, str]:
    import subprocess
    try:
        r = subprocess.run(["git", *args], cwd=str(repo_root), capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout
    except OSError:
        return 127, ""


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def change_window(repo_root: Path, base: str | None = None
                  ) -> tuple[list[tuple[str, int, int]], dict[str, list[str]]] | None:
    """The change being judged, as the other gates see it: the PR (`origin/<target>...HEAD`, or `base...HEAD`
    when the caller names the ref it targets), else the pushed commit (`HEAD~1..HEAD`), else a first commit.
    None when git can't tell — never "no change"."""
    tb = os.environ.get("SYSTEM_PULLREQUEST_TARGETBRANCH", "").strip()
    if tb:
        rng = [f"origin/{re.sub(r'^refs/heads/', '', tb)}...HEAD"]
    elif base and _git(repo_root, "rev-parse", "--verify", "-q", f"{base}^{{commit}}")[0] == 0:
        rng = [f"{base}...HEAD"]
    elif _git(repo_root, "rev-parse", "--verify", "-q", "HEAD~1")[0] == 0:
        rng = ["HEAD~1", "HEAD"]
    else:
        rng = [EMPTY_TREE, "HEAD"]
    rc, num = _git(repo_root, "diff", "--numstat", *rng)
    if rc != 0:
        return None
    changes = []
    for ln in num.splitlines():
        parts = ln.split("\t")
        if len(parts) == 3:
            a, d, path = parts
            changes.append((path.strip(), int(a) if a.isdigit() else 10_000, int(d) if d.isdigit() else 10_000))
    rc, patch = _git(repo_root, "diff", "-U0", *rng)
    added: dict[str, list[str]] = {}
    cur = None
    for ln in patch.splitlines() if rc == 0 else []:
        if ln.startswith("+++ "):
            cur = ln[6:] if ln.startswith("+++ b/") else None
        elif cur and ln.startswith("+") and not ln.startswith("+++"):
            added.setdefault(cur, []).append(ln[1:])
    return changes, added


DOC_ONLY_PREFIXES = ("specs/", "docs/", "framework/agents/memory/_lessons/")
_NOT_DOCS = re.compile(r"^docs/api/|^docs/ops/platform-prerequisites[^/]*\.md$", re.IGNORECASE)


def docs_only(files: list[str]) -> bool:
    """F-G06 — a change of documents only (specs, docs, shared lessons) — but never the API contract or the
    platform gate file Preflight reads: those change what the system does, or whether it deploys."""
    norm = [f.replace("\\", "/") for f in files]
    return bool(norm) and all(f.startswith(DOC_ONLY_PREFIXES) and not _NOT_DOCS.search(f) for f in norm)


# The maintenance items that exist (agent.md §9.1) — each with the files it may change.
_LINT_FILES = re.compile(r"(^|/)(\.eslintrc[^/]*|eslint\.config\.[a-z]+|\.prettierrc[^/]*|prettier\.config\.[a-z]+|"
                         r"\.?ruff\.toml|\.flake8|mypy\.ini|\.pylintrc|\.editorconfig|\.stylelintrc[^/]*|"
                         r"checkstyle[^/]*\.xml|\.globalconfig|\.markdownlint[^/]*)$", re.IGNORECASE)
MAINT_SCOPES = {
    "TS-FRAMEWORK-MAINT": lambda p: p.startswith(("framework/", ".claude/skills/", ".framework-backup/", "_site/"))
    or p in ("AGENTS.md", ".framework-customized", ".gitignore", ".gitattributes", ".cursorindexingignore",
             "azure-pipelines.yml"),
    "TS-DEPS-MAINT": is_build_file,
    "TS-LINT-MAINT": lambda p: bool(_LINT_FILES.search(p)),
}


def enablement_exemption(branch: str | None = None, subjects: list[str] | None = None,
                         explicit_spec: str | None = None, repo_root: Path | None = None,
                         window=None, base: str | None = None) -> str | None:
    """Why this change is exempt from the spec gate under §9.1, or None.

    M2 — exemption is EARNED by the diff, never declared: a maintenance id counts only when it is one of the
    three §9.1 ids and every changed file is within its scope; a `hotfix/` or `lite/` branch counts only when the
    diff is a lite change (lite_reasons). Without the diff (`repo_root` / `window`) nothing is exempt.

    Callers check this BEFORE resolution: a maintenance id or a hotfix branch must not be run through spec
    resolution, which would look for a product spec that does not exist. An explicit --spec that names a real
    spec is a deliberate instruction and is handled by the caller (it wins over the exemption)."""
    import logging
    log = logging.getLogger("speclib")
    if window is None and repo_root is not None:
        window = change_window(Path(repo_root), base)
    if window is None:
        return None
    changes, added = window
    files = [p for p, _, _ in changes]

    def maint(ids: list[str], where: str) -> str | None:
        ids = sorted({i.upper() for i in ids})
        unknown = [i for i in ids if i not in MAINT_SCOPES]
        if unknown:
            log.warning("spec gate: %s is not a §9.1 maintenance item (only %s exist) — no exemption.",
                        ", ".join(unknown), ", ".join(MAINT_SCOPES))
            return None
        outside = [f for f in files if not any(MAINT_SCOPES[i](f.replace("\\", "/")) for i in ids)]
        if outside:
            log.warning("spec gate: %s covers only its own files — %s %s outside it, so no exemption: %s",
                        "/".join(ids), len(outside), "is" if len(outside) == 1 else "are",
                        ", ".join(outside[:10]))
            return None
        return f"§9.1 maintenance item {'/'.join(ids)} in {where}, every changed file within its scope"

    if explicit_spec and MAINT_SPEC_RE.search(explicit_spec):
        return maint(MAINT_SPEC_RE.findall(explicit_spec), f"explicit spec '{explicit_spec.strip()}'")
    b = (branch or "").strip()
    if EXEMPT_BRANCH_RE.match(b):
        why = lite_reasons(changes, added)
        if why:
            log.warning("spec gate: branch '%s' is not a lite change, so the spec gate applies: %s", b, "; ".join(why))
            return None
        return (f"lite change on '{b}' ({sum(a + d for p, a, d in changes if is_product_code(p))} product-code "
                f"lines, a test with them, nothing on the never-lite list) — computed from the diff")
    if b and MAINT_SPEC_RE.search(b):
        return maint(MAINT_SPEC_RE.findall(b), f"branch '{b}'")
    cited = [m for s in (subjects or []) if s for m in MAINT_SPEC_RE.findall(s)]
    if cited:
        return maint(cited, "the commit subjects")
    return None
