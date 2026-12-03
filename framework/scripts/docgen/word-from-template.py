#!/usr/bin/env python3
"""Generate a Word (.docx) deliverable aligned to an architect-provided template.

Reference implementation, project-agnostic. Two ways to "align to a template" — the script auto-picks
based on the inputs, or you force it with --mode:

  * placeholders — the architect's .docx contains `{{TOKENS}}` in the exact corporate section skeleton.
                   We fill each token from a JSON mapping, preserving the template's styles/structure.
                   (Run-split tokens are handled — Word often splits `{{X}}` across runs.)
  * styling      — the template supplies Word STYLES only (fonts, headings, headers/footers). We convert
                   a Markdown master to .docx with pandoc `--reference-doc=<template>`, so generated
                   content inherits the org look. Needs pandoc on PATH.

The Markdown master stays the source of truth (agent.md §10); the .docx is a derived deliverable.
Template location is a project setting — see agent.md §12.6 `word_template`.

Usage:
  # placeholder fill (needs python-docx):
  python word-from-template.py --template arch-template.docx --values values.json --out out.docx
  # styling only (needs pandoc):
  python word-from-template.py --template arch-template.docx --markdown architecture-document.md --out out.docx

values.json: { "PROJECT_NAME": "Orders", "EXEC_SUMMARY": "line1\nline2", ... }  (keys match {{TOKENS}})

Exit: 0 ok · 2 setup error (missing dep / file / no usable inputs).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TOKEN = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


def _fail(msg: str) -> int:
    print(f"word-from-template: {msg}", file=sys.stderr)
    return 2


def _fill_paragraph(paragraph, values: dict, missing: set) -> None:
    """Replace {{TOKENS}} in one paragraph, joining runs so split tokens still match.

    Rewrites the joined, substituted text into the first run and blanks the rest — this keeps the
    paragraph's style (the run properties of run[0]) while replacing the text.
    """
    if "{{" not in paragraph.text:
        return
    full = "".join(r.text for r in paragraph.runs)

    def repl(m):
        key = m.group(1)
        if key not in values:
            missing.add(key)
            return m.group(0)
        return str(values[key])

    new = TOKEN.sub(repl, full)
    if new == full:
        return
    if paragraph.runs:
        paragraph.runs[0].text = new
        for r in paragraph.runs[1:]:
            r.text = ""
    else:
        paragraph.add_run(new)


def fill_placeholders(template: Path, values: dict, out: Path) -> int:
    try:
        import docx  # noqa: PLC0415 — optional dep
    except ImportError:
        return _fail("python-docx not installed (`pip install python-docx`).")
    doc = docx.Document(str(template))
    missing: set = set()
    for p in doc.paragraphs:
        _fill_paragraph(p, values, missing)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    _fill_paragraph(p, values, missing)
    for section in doc.sections:
        for part in (section.header, section.footer):
            for p in part.paragraphs:
                _fill_paragraph(p, values, missing)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    leftover = TOKEN.findall("\n".join(p.text for p in doc.paragraphs))
    print(f"filled {len(values)} value(s) -> {out}")
    if missing:
        print(f"  WARNING: template tokens with no value (left as-is): {', '.join(sorted(missing))}",
              file=sys.stderr)
    if leftover:
        print(f"  NOTE: {len(leftover)} token(s) still present in body.", file=sys.stderr)
    return 0


def style_from_markdown(template: Path, markdown: Path, out: Path) -> int:
    if not markdown.is_file():
        return _fail(f"markdown not found: {markdown}")
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["pandoc", str(markdown), "-o", str(out), "--from", "markdown", "--to", "docx",
           "--toc", "--toc-depth=2", f"--reference-doc={template}",
           f"--resource-path={markdown.parent}"]
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError:
        return _fail("pandoc not on PATH (`pip install pandoc` or install the pandoc binary). "
                     "For diagram images add `--filter mermaid-filter` (npm i -g mermaid-filter).")
    except subprocess.CalledProcessError as exc:
        return _fail(f"pandoc failed ({exc.returncode}).")
    print(f"styled {markdown.name} with {template.name} -> {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Generate a .docx deliverable from an architect template.")
    p.add_argument("--template", required=True, help="Architect-provided .docx template.")
    p.add_argument("--values", help="JSON mapping {token: text} for placeholder fill.")
    p.add_argument("--markdown", help="Markdown master to convert (styling mode).")
    p.add_argument("--out", required=True, help="Output .docx path.")
    p.add_argument("--mode", choices=["auto", "placeholders", "styling"], default="auto")
    args = p.parse_args(argv)

    template, out = Path(args.template), Path(args.out)
    if not template.is_file():
        return _fail(f"template not found: {template}")

    mode = args.mode
    if mode == "auto":
        mode = "placeholders" if args.values else "styling" if args.markdown else "none"
    if mode == "placeholders":
        if not args.values:
            return _fail("placeholders mode needs --values.")
        try:
            values = json.loads(Path(args.values).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return _fail(f"cannot read --values: {exc}")
        return fill_placeholders(template, values, out)
    if mode == "styling":
        if not args.markdown:
            return _fail("styling mode needs --markdown.")
        return style_from_markdown(template, Path(args.markdown), out)
    return _fail("nothing to do — pass --values (placeholders) or --markdown (styling).")


if __name__ == "__main__":
    raise SystemExit(main())
