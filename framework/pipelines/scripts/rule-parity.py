#!/usr/bin/env python3
"""Rule parity — prove a context-size reduction removed no RULE (reference implementation).

WHY THIS EXISTS: the always-on context (the generated `CLAUDE.md`, the Cursor rules file, the Copilot
instructions) has grown to a size where not all of it reliably loads. Shrinking it is necessary — but
shrinking prompt content is exactly the kind of edit where something normative disappears quietly and
nobody notices until a buddy stops refusing something it used to refuse.

So the reduction is gated on this check rather than on a byte count:

    Extract the set of NORMATIVE RULES before and after. Every rule present before must be present
    after. Only examples, duplication and prose length may change.

A "rule" here is anything that constrains behaviour and can be identified stably:
  * rule IDs            — FP-01…FP-nn, G-1…G-nn, gate names (G1/G2/G3), §-references
  * hard prohibitions   — never / must not / forbidden / refuse / do not
  * hard obligations    — must / required / always / before … check

This is deliberately over-inclusive: a false "you removed a rule" costs a minute to dismiss; a missed
removal ships a weaker buddy.

USAGE
    # 1. snapshot BEFORE the edit
    python rule-parity.py --snapshot before.json <file> [<file> ...]
    # 2. make the edit, then compare
    python rule-parity.py --compare before.json <file> [<file> ...]

Exit: 0 parity held (no rule lost) · 1 a rule went missing · 2 setup error.
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path

log = logging.getLogger("rule-parity")

# Stable identifiers — these must survive verbatim.
ID_PATTERNS = [
    r"\bFP-\d{2}\b",                 # forbidden patterns
    r"\bG-\d+\b",                    # guardrails
    r"\bG[123]\b",                   # gate names
    r"§\s?\d+(?:\.\d+)*",            # section references
]

# Sentences that constrain behaviour. Matched on the normalised sentence, not on position.
OBLIGATION = re.compile(
    r"\b(never|must not|must|required|always|forbidden|refuse|do not|don't|shall not|"
    r"before .{0,40}\bcheck\b)\b", re.IGNORECASE)


def normalise(sentence: str) -> str:
    """Collapse formatting so a reflowed or re-worded-for-length sentence still matches."""
    s = re.sub(r"[`*_>#\[\]()]", " ", sentence)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def extract_rules(text: str) -> dict:
    """Return {'ids': [...], 'obligations': [...]} — the normative surface of a document."""
    ids = set()
    for pattern in ID_PATTERNS:
        ids.update(m.group(0).replace(" ", "") for m in re.finditer(pattern, text))

    obligations = set()
    for raw in re.split(r"(?<=[.!?])\s+|\n", text):
        s = normalise(raw)
        if len(s) < 12 or not OBLIGATION.search(s):
            continue
        # Keep a short, stable fingerprint: the obligation keyword plus the words around it.
        obligations.add(s[:160])
    return {"ids": sorted(ids), "obligations": sorted(obligations)}


def snapshot(paths: list[Path]) -> dict:
    combined = ""
    for p in paths:
        if not p.is_file():
            raise FileNotFoundError(p)
        combined += p.read_text(encoding="utf-8", errors="replace") + "\n"
    rules = extract_rules(combined)
    rules["_meta"] = {"files": [p.as_posix() for p in paths], "bytes": len(combined)}
    return rules


def compare(before: dict, after: dict) -> tuple[list[str], list[str]]:
    """Return (lost_ids, lost_obligations) — anything present before and absent after."""
    lost_ids = sorted(set(before.get("ids", [])) - set(after.get("ids", [])))
    lost_obs = sorted(set(before.get("obligations", [])) - set(after.get("obligations", [])))
    return lost_ids, lost_obs


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Prove a context reduction removed no rule.")
    p.add_argument("files", nargs="+", help="File(s) making up the always-on context.")
    p.add_argument("--snapshot", help="Write the rule snapshot here (run BEFORE the edit).")
    p.add_argument("--compare", help="Compare against this snapshot (run AFTER the edit).")
    args = p.parse_args(argv)

    paths = [Path(f) for f in args.files]
    try:
        current = snapshot(paths)
    except FileNotFoundError as exc:
        log.error("rule-parity could not run: file not found: %s", exc)
        return 2

    if args.snapshot:
        Path(args.snapshot).write_text(json.dumps(current, indent=2), encoding="utf-8")
        log.info("snapshot: %d rule id(s), %d obligation(s), %d bytes -> %s",
                 len(current["ids"]), len(current["obligations"]),
                 current["_meta"]["bytes"], args.snapshot)
        return 0

    if not args.compare:
        log.info("%d rule id(s), %d obligation(s), %d bytes",
                 len(current["ids"]), len(current["obligations"]), current["_meta"]["bytes"])
        return 0

    try:
        before = json.loads(Path(args.compare).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log.error("rule-parity could not read the snapshot: %s", exc)
        return 2

    lost_ids, lost_obs = compare(before, current)
    saved = before["_meta"]["bytes"] - current["_meta"]["bytes"]
    pct = 100.0 * saved / before["_meta"]["bytes"] if before["_meta"]["bytes"] else 0.0
    log.info("size: %d -> %d bytes (%.1f%% smaller)",
             before["_meta"]["bytes"], current["_meta"]["bytes"], pct)

    if not lost_ids and not lost_obs:
        log.info("RULE PARITY HELD — no rule id or obligation was lost. The reduction is safe.")
        return 0

    log.error("RULE PARITY BROKEN — the reduction removed normative content:")
    for i in lost_ids:
        log.error("  LOST rule id: %s", i)
    for o in lost_obs[:40]:
        log.error("  LOST obligation: %s", o)
    if len(lost_obs) > 40:
        log.error("  ... and %d more", len(lost_obs) - 40)
    log.error("Restore these (or confirm each was genuinely an example, not a rule) before shipping.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
