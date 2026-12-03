#!/usr/bin/env python3
"""Knowledge skills — the project's guidelines and patterns as Agent Skills, one topic file per section.

Setup installs them; this script keeps them in step with the project's own copies, so a team's change to
a guideline or pattern reaches every buddy without re-running setup:

    python framework/scripts/knowledge_skills.py           # rebuild .claude/skills/sdlc-stack-* etc.
    python framework/scripts/knowledge_skills.py --check   # exit 1 + the stale skills (G2, --doctor)

Built from `framework/guidelines/` and `framework/patterns/` in the project, for the stacks in
`agent.md §12.2` (`stack`; unset = every stack) plus `sdlc-stack-agentic-ai` (always). setup-project.py
loads this same file from the framework pack, so setup and this script generate identical skills.
No dependencies beyond the Python standard library.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

SKILLS_DST = ".claude/skills"
SKILLS_MANIFEST = ".claude/skills/.sdlc-manifest.json"
SKILL_LICENSE = "Proprietary — see framework/NOTICE.md"


STACKS = {
    "python":              ("framework/guidelines/python.md", "Python (FastAPI / Flask)"),
    "java":                ("framework/guidelines/java.md", "Java (Spring Boot)"),
    "dotnet":              ("framework/guidelines/dotnet.md", "C# / .NET (ASP.NET Core)"),
    "typescript-backend":  ("framework/guidelines/typescript-backend.md",
                            "TypeScript backend (Node.js / NestJS / Express)"),
    "typescript-frontend": ("framework/guidelines/typescript-frontend.md",
                            "TypeScript frontend (Angular / React)"),
    "agentic-ai":          ("framework/guidelines/agentic-ai.md", "Agentic AI (LangGraph agents)"),
}
PATTERN_SOURCES = ["framework/patterns/reliability.md", "framework/patterns/security.md",
                   "framework/patterns/cost-optimization.md",
                   "framework/patterns/operational-excellence.md",
                   "framework/patterns/performance-efficiency.md"]
KNOWLEDGE_SKILLS = {
    # name: (sources, buddies, title, description)
    "sdlc-devops-guide": (
        ["framework/guidelines/devops.md"], "rex, lex, aldo", "DevOps & infrastructure guidelines",
        "DevOps and IaC guidelines: the V1–V4 IaC validation gate, cloud modules and naming, containers. "
        "Use when writing, reviewing or deploying IaC, pipelines or environments."),
    "sdlc-architecture-patterns": (
        PATTERN_SOURCES, "aldo, cody, rex, lex", "Architecture patterns (five quality pillars)",
        "Architecture patterns by quality pillar (reliability, security, cost, operations, performance). "
        "Use when drafting an ADR, filling Phase 02 design fields or reviewing a design."),
}
KNOWLEDGE_SPLIT_BYTES = 10_000           # a `##` section larger than this is split at `###`
# Installed whatever `stack` says: the agent-code rules (FP-06/07, the LLM / agentic checks) apply to
# any change that touches LangGraph / LangChain / agent code, and such code turns up in projects whose
# `stack` names only their main language.
AGENTIC_STACK = "agentic-ai"


def stack_skill_name(stack: str) -> str:
    return f"sdlc-stack-{stack}"


def _file_digest(p: Path) -> str:
    """16-hex sha256 of a file with line endings normalised (a CRLF checkout is not an edit)."""
    import hashlib
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def framework_version(root: Path) -> str:
    v = root / "framework" / "VERSION"
    return v.read_text(encoding="utf-8").strip() if v.is_file() else "0.0.0"


def source_digest(sources: list[str], pack: Path, project: Path | None) -> str:
    """16-hex digest of the source files a knowledge skill is built from (line endings normalised)."""
    h = hashlib.sha256()
    for rel in sources:
        f = knowledge_source(rel, pack, project)
        h.update(rel.encode("utf-8") + b"\0")
        if f.is_file():
            h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def parse_stack_value(value: str | None) -> list[str]:
    """`java, typescript-frontend` → ['java', 'typescript-frontend'] (unknown ids dropped; the
    `<replace — e.g. …>` placeholder is not a value)."""
    if not value or value.strip().startswith("<"):
        return []
    ids = [s.strip().lower() for s in re.split(r"[,\s]+", value) if s.strip()]
    return [s for s in STACKS if s in ids]


def project_stacks(project: Path) -> list[str]:
    """`stack` from agent.md §12.2 (the marker setup writes); [] when unset."""
    agent = project / "framework" / "agent.md"
    if not agent.is_file():
        return []
    m = re.search(r"Current value:\s*`stack\s*[:=]\s*([^`]*)`", agent.read_text(encoding="utf-8", errors="replace"))
    return parse_stack_value(m.group(1)) if m else []


# --- knowledge skills (generated from guidelines / patterns) ----------------------------------

def _slug(text: str, limit: int = 28) -> str:
    """File-name slug, cut at a word boundary. Short on purpose: topic files sit four folders deep in
    the project (.claude/skills/<skill>/references/), and Windows' 260-character path limit applies to
    every clone of a repository that commits them."""
    s = re.sub(r"[`*_]", "", text.lower())
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > limit:
        cut = s[:limit + 1]
        s = cut[:cut.rfind("-")] if "-" in cut[1:] else s[:limit]
    return s.strip("-") or "section"


def _split_sections(lines: list[str], level: int) -> list[tuple[str, list[str]]]:
    """Split markdown lines at headings of exactly `level` (fence-aware). The first item is the
    preamble ('' title) — the text before the first such heading."""
    out: list[tuple[str, list[str]]] = [("", [])]
    fence = None
    prefix = "#" * level + " "
    for ln in lines:
        f = re.match(r"^\s*(`{3,}|~{3,})", ln)
        if f:
            tok = f.group(1)
            if fence is None:
                fence = tok
            elif tok[0] == fence[0] and len(tok) >= len(fence) and not ln.strip()[len(tok):].strip():
                fence = None
        if fence is None and ln.startswith(prefix):
            out.append((ln[len(prefix):].strip(), [ln]))
        else:
            out[-1][1].append(ln)
    return out


def knowledge_topics(source_rel: str, text: str) -> tuple[str, list[dict]]:
    """Split a guideline / pattern file into topics: every `##` section, and a `##` section larger
    than KNOWLEDGE_SPLIT_BYTES into its `###` subsections. Returns (preamble, topics) — each topic is
    {path: [h2, h3?], text}."""
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    sections = _split_sections(lines, 2)
    preamble = "\n".join(sections[0][1]).strip()
    topics = []
    for h2, body in sections[1:]:
        chunk = "\n".join(body).strip()
        if len(chunk.encode("utf-8")) <= KNOWLEDGE_SPLIT_BYTES:
            topics.append({"path": [h2], "text": chunk})
            continue
        subs = _split_sections(body[1:], 3)
        intro = "\n".join(subs[0][1]).strip()
        heading = body[0].strip()                 # the `## …` line itself — kept with the first topic
        if intro:
            topics.append({"path": [h2, "Overview"], "text": f"{heading}\n\n{intro}"})
            heading = ""
        for h3, sbody in subs[1:]:
            text = "\n".join(sbody).strip()
            topics.append({"path": [h2, h3], "text": f"{heading}\n\n{text}" if heading else text})
            heading = ""
    return preamble, topics


def _subheadings(text: str, limit: int = 14) -> str:
    """The ### / #### headings inside a topic (fence-aware), for the index's "Covers" column — so a
    rule that lives inside a topic (e.g. "Content Externalization") is findable from the index."""
    out, fence = [], None
    for ln in text.split("\n")[1:]:
        f = re.match(r"^\s*(`{3,}|~{3,})", ln)
        if f:
            fence = None if fence and f.group(1)[0] == fence[0] else (fence or f.group(1))
            continue
        m = re.match(r"^#{3,4} (.+)$", ln) if fence is None else None
        if m:
            out.append(re.sub(r"[`*|]", "", m.group(1)).strip())
    return "; ".join(out[:limit]) + (" …" if len(out) > limit else "")


def knowledge_source(src_rel: str, pack: Path, project: Path | None) -> Path:
    """The guideline / pattern file a knowledge skill is built from: the PROJECT's copy when it has one
    (a team customisation registered in .framework-customized then reaches the buddies), else the
    pack's."""
    if project is not None and (project / src_rel).is_file():
        return project / src_rel
    return pack / src_rel


def build_knowledge_skill(pack: Path, dst: Path, name: str, sources: list[str], buddies: str,
                          title: str, description: str, project: Path | None = None,
                          version: str | None = None) -> None:
    """Generate one knowledge skill: SKILL.md (front matter + how-to-use + topic index) and one
    references/ file per topic. Generated — the source guideline stays the one place to edit."""
    if dst.exists():
        shutil.rmtree(dst)
    (dst / "references").mkdir(parents=True)
    rows, intros = [], []
    multi = len(sources) > 1
    has_secure_topic = False
    structure_topic = pitfalls_topic = ""
    n = 0
    for src_rel in sources:
        src = knowledge_source(src_rel, pack, project)
        if not src.is_file():
            continue
        text = src.read_text(encoding="utf-8")
        h1 = next((ln[2:].strip() for ln in text.split("\n") if ln.startswith("# ")), src.stem)
        preamble, topics = knowledge_topics(src_rel, text)
        if preamble:
            if len(preamble.encode("utf-8")) <= 3000 and not multi:
                intros.append(preamble)
            else:
                topics.insert(0, {"path": ["About this guide"], "text": preamble})
        for t in topics:
            n += 1
            stem = (src.stem.split("-")[0] + "-") if multi else ""   # reliability-, cost-, operational-…
            # A sub-topic is named by its own heading ("recipe-new-endpoint", "secure-coding-approach");
            # the number keeps the source order and the names unique.
            label = t["path"][-1] if len(t["path"]) > 1 and t["path"][-1] != "Overview" \
                else " ".join(re.sub(r"^\d+(\.\d+)*\.?\s*", "", p) for p in t["path"])
            fname = f"{stem}{n:02d}-{_slug(label)}.md"
            crumbs = " › ".join(t["path"])
            body = (f"# {h1} — {crumbs}\n\n"
                    f"> Topic file of the `{name}` skill, generated by setup from `{src_rel}`. "
                    f"Edit the source, not this file.\n\n{t['text']}\n")
            (dst / "references" / fname).write_text(body, encoding="utf-8", newline="\n")
            kb = max(1, round(len(body.encode("utf-8")) / 1024))
            covers = _subheadings(t["text"])
            has_secure_topic |= "secure coding approach" in crumbs.lower()
            if "folder structure" in crumbs.lower() and not structure_topic:
                structure_topic = crumbs
            if "pitfall" in crumbs.lower() and not pitfalls_topic:
                pitfalls_topic = crumbs
            rows.append(f"| {crumbs} | {covers} | [references/{fname}](references/{fname}) | {kb} KB |"
                        if not multi else
                        f"| {h1} | {crumbs} | {covers} | [references/{fname}](references/{fname}) | {kb} KB |")
    head = ("| Source | Topic | Covers | File | Size |\n|---|---|---|---|---|" if multi else
            "| Topic | Covers | File | Size |\n|---|---|---|---|")
    fm = ("---\n"
          f"name: {name}\n"
          "description: >-\n  " + "\n  ".join(_wrap(description)) + "\n"
          f"license: {SKILL_LICENSE}\n"
          "metadata:\n"
          "  type: knowledge\n"
          f"  buddies: \"{buddies}\"\n"
          "  phase: \"any\"\n"
          "  source: sdlc-pack\n"
          f"  version: \"{version or framework_version(pack)}\"\n"
          f"  generated-from: \"{', '.join(sources)}\"\n"
          f"  source-digest: \"{source_digest(sources, pack, project)}\"\n"
          "---\n")
    security = ("3. Code that handles external input, auth, data or secrets: always read the "
                "**Security-sensitive patterns › Secure coding approach** topic and the topics for the "
                "risks involved.\n" if has_secure_topic else
                "3. Code that handles external input, auth, data, secrets, prompts or tool calls: also "
                "load the `sdlc-review-security` skill (OWASP Top 10, LLM Top 10, Agentic Top 10) and "
                "the security topics of this guide listed below.\n")
    example = ("a new endpoint: the endpoint recipe, its error handling and the security topics it touches"
               if name.startswith("sdlc-stack-") else
               "an IaC change: the validation gate and the cloud section it touches")
    steps = ["Read this index — not the topic files — to find what the change needs (the *Covers* "
             "column lists the sections inside each topic).",
             f"Open **only** the topic files the change touches ({example} — not the whole guide)."]
    if name.startswith("sdlc-stack-"):
        steps.append(security.split(". ", 1)[1].rstrip("\n"))
        if structure_topic:
            steps.append(f"Adding files or folders: also read **{structure_topic}**.")
        if pitfalls_topic:
            steps.append(f"Before you hand the change over (self-review): read **{pitfalls_topic}**.")
    steps.append("Follow the recipe's structure; don't invent a new pattern where one exists here.")
    how = "## How to use this skill\n\n" + "".join(f"{i}. {t}\n" for i, t in enumerate(steps, 1))
    if multi:
        how = ("## How to use this skill\n\n"
               "1. Read this index to find the patterns relevant to the decision.\n"
               "2. Open **only** those pattern files; cite the pattern in the ADR or design field.\n")
    intro = ("\n" + "\n\n".join(intros) + "\n") if intros else ""
    skill = (fm + f"\n# {name} — {title}\n\n"
             f"> Generated from {', '.join(f'`{s}`' for s in sources)} — do not edit here. To change it: "
             "edit the source, list it in `.framework-customized`, run `python framework/scripts/"
             "knowledge_skills.py` and commit both.\n" + intro + "\n" + how +
             "\n## Topics\n\n" + head + "\n" + "\n".join(rows) + "\n")
    (dst / "SKILL.md").write_text(skill, encoding="utf-8", newline="\n")


def _wrap(text: str, width: int = 98) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur:
        lines.append(cur)
    return lines


def stack_skill_spec(stack: str, pack: Path) -> tuple[list[str], str, str, str]:
    """(sources, buddies, title, description) of the knowledge skill for one stack."""
    src_rel, label = STACKS[stack]
    # The short name ("Java", not "Java (Spring Boot)") in "Use when": the listing budget is shared by every
    # skill (Claude Code: ~1% of the context window); "read the index first" is in the core and the index.
    what = ("code touching LangGraph, LangChain, prompts or agent tools (any stack)"
            if stack == AGENTIC_STACK else f"{label.split(' (')[0]} code")
    desc = (f"{label} guidelines: structure, recipes, secure coding, pitfalls. Use when writing, "
            f"reviewing or testing {what}.")
    return [src_rel], "cody, tess, aldo, rex", f"{label} guidelines", desc


# --- build / check ------------------------------------------------------------------------------

def knowledge_specs(stacks: list[str] | None, pack: Path) -> dict:
    """{skill name: (sources, buddies, title, description)} for the project's stacks (all when unset),
    the always-installed agentic-AI guide, the DevOps guide and the patterns."""
    wanted = list(stacks or STACKS)
    if AGENTIC_STACK not in wanted:
        wanted.append(AGENTIC_STACK)
    specs = {stack_skill_name(s): stack_skill_spec(s, pack) for s in wanted}
    specs.update(KNOWLEDGE_SKILLS)
    return specs


def tree_digest(d: Path) -> dict:
    return {str(f.relative_to(d)).replace("\\", "/"): _file_digest(f) for f in sorted(d.rglob("*")) if f.is_file()}


def stale(project: Path, pack: Path | None = None, stacks: list[str] | None = None,
          skip: set[str] | None = None) -> list[str]:
    """The knowledge skills whose installed copy differs from what the project's sources build now
    ("<name>" — or "<name> (missing)")."""
    pack = pack or project
    stacks = project_stacks(project) if stacks is None else stacks
    out = []
    skip = set(skip or ())
    with tempfile.TemporaryDirectory() as tmp:
        for name, (sources, buddies, title, desc) in knowledge_specs(stacks, pack).items():
            if skip and name in skip:
                continue
            installed = project / SKILLS_DST / name
            if not installed.is_dir():
                out.append(f"{name} (missing)")
                continue
            fresh = Path(tmp) / name
            build_knowledge_skill(pack, fresh, name, sources, buddies, title, desc, project=project)
            if tree_digest(fresh) != tree_digest(installed):
                out.append(name)
    return out


def rebuild(project: Path, pack: Path | None = None, stacks: list[str] | None = None) -> list[str]:
    """Rebuild every knowledge skill of the project and record it in setup's manifest. Returns the names."""
    pack = pack or project
    stacks = project_stacks(project) if stacks is None else stacks
    built = []
    mpath = project / SKILLS_MANIFEST
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.is_file() else {}
    except (OSError, ValueError):
        manifest = {}
    skills = manifest.setdefault("skills", {})
    for name, (sources, buddies, title, desc) in knowledge_specs(stacks, pack).items():
        dst = project / SKILLS_DST / name
        build_knowledge_skill(pack, dst, name, sources, buddies, title, desc, project=project)
        skills[name] = {"type": "knowledge", "files": tree_digest(dst)}
        built.append(name)
    if mpath.parent.is_dir():
        mpath.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return built


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Rebuild or check the project's knowledge skills.")
    p.add_argument("--check", action="store_true", help="report stale knowledge skills; exit 1 if any")
    p.add_argument("--project", default=".", help="project root (default: the current folder)")
    args = p.parse_args(argv)
    project = Path(args.project).resolve()
    if not (project / SKILLS_DST).is_dir():
        print("knowledge_skills: no .claude/skills/ in this project (framework older than v1.40) — nothing to do.")
        return 0
    if args.check:
        bad = stale(project)
        if bad:
            print("Knowledge skills out of date with the project's guidelines / patterns: " + ", ".join(bad))
            if any(b.endswith("(missing)") for b in bad):
                print("A missing skill (e.g. a stack just added to agent.md §12.2): the Dev Lead runs setup "
                      "(update) — it installs the skill and adds it to every buddy's capability index.")
            if any(not b.endswith("(missing)") for b in bad):
                print("Stale: python framework/scripts/knowledge_skills.py   (then commit .claude/skills/ "
                      "with the change)")
            return 1
        print("Knowledge skills are up to date with framework/guidelines/ and framework/patterns/.")
        return 0
    try:
        names = rebuild(project)
    except OSError as e:
        print(f"knowledge_skills: could not write a skill ({e}). On Windows a very long project path is the "
              "usual cause: move the project to a shorter path or enable long paths.")
        return 2
    print("Rebuilt: " + ", ".join(names) + ". Commit .claude/skills/ together with the guideline / pattern change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
