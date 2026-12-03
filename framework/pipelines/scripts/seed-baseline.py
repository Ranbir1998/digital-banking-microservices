#!/usr/bin/env python3
"""G3 — seed / verify the security baseline (reference implementation, project-agnostic).

The baseline is the list of finding ids that already existed when the framework was adopted on a
brownfield repo. G3 keeps scanning the WHOLE app but only NEW findings block; baseline findings become
risk-ordered TS-*-MAINT debt (agent.md §9.1, §12.10). This helper turns the first full G3 run into
that list: it reads every <gate>-gate-findings.json and writes a baseline file of their finding ids.

Governance rules it enforces (so the baseline can't quietly become an amnesty):
  * `--seed`   : write the baseline for the first time (fails if it already exists — no silent reseed).
  * `--adopt-gate <gate>` : add ONE named gate's current findings to an EXISTING baseline. For a gate
    the framework added after the baseline was seeded -- without it, such a gate cannot be adopted at
    all, because --seed refuses to reseed. Adds only that gate's ids; removes nothing.
  * `--verify` : the baseline may only SHRINK. Fails when a current finding id is NOT in the committed
                 baseline (it must be fixed or waived, never appended). Resolved ids that dropped out
                 are reported so you can trim them. This is the "may only shrink" invariant (§12.10).
                 F49 — only a finding the gate would BLOCK counts as growth: a §12.11-waived finding
                 (`kind: waived`), one below the gate's severity floor (`blocking: false`), or one from
                 a gate in `warn` / `not-applicable` mode is reported, not failed. Before, a waived
                 finding failed verify although the message said "add a §12.11 waiver", and every
                 newly published low/medium advisory turned G3 red with no code change.

F48 — entries are PATH-SCOPED. `--seed` and `--adopt-gate` record `id:path` (normalised, no line: lines
move with every edit) for the gates whose `file` is a repository path, and `--verify` matches with the
same keys the gates use (_gatelib.finding_keys: `id:path:line`, `id:path`, `id`, and every alias). Before,
only the bare id was recorded, and a bare id matches its rule IN EVERY FILE: seeding two old SAST findings
wrote one entry that then absorbed any new finding of that rule anywhere — on push builds nothing else
catches it, because the touched-file always-block rule needs a PR target. Container and ZAP findings keep
the bare id: their `file` is a package@version or a site URL, which changes on every base-image bump or
environment, and the container id already names the package. A baseline seeded before v1.39.3 keeps
working (a bare id still matches); verify counts its rule-wide entries so they can be narrowed.

`--narrow` rewrites such a baseline ONCE into `id:path` entries, from the findings of the run it was
SEEDED from: each entry becomes one entry per file where it matched a finding then. Never from a later
run — that would turn whatever the rule-wide entries had absorbed since into accepted debt. It can only
narrow: every new entry covers a finding an old one already covered; entries that matched nothing are
left as they were and listed. (On a real repo: 522 bare entries → 813 `id:path`, no verdict changed.)

Usage:
    python seed-baseline.py --seed --findings-dir . --out docs/ops/security-baseline.json
    (a project file — keep it under docs/ops/, never under framework/, which an update owns)
    python seed-baseline.py --verify --findings-dir . --baseline docs/ops/security-baseline.json
    python seed-baseline.py --narrow --findings-dir <the seed run's findings> --baseline docs/ops/security-baseline.json

Exit: 0 ok · 1 invariant violated · 2 setup error.
"""
from __future__ import annotations

import argparse
import glob
import json
import logging
import sys
from pathlib import Path

import _gatelib as gl   # F48 — the same finding keys and path normalisation the gates match with

log = logging.getLogger("seed-baseline")

# F48 — gates whose finding `file` is a path in the repository, so `id:path` is a stable, narrower key.
# Not container (`file` = package@version) nor zap (`file` = the scanned site's URL).
PATH_SCOPED_GATES = {"sast", "osv", "gitleaks"}


def baseline_entry(finding: dict, gate: str) -> str:
    """F48 — what --seed / --adopt-gate record for one finding: `id:path` for a path-scoped gate with a
    file, else the bare id. Never the line — it moves with every edit above the finding."""
    fid = str(finding.get("id", "")).strip()
    path = gl._norm(finding.get("file", "")) if gate in PATH_SCOPED_GATES else ""
    return f"{fid}:{path}" if path else fid


def counts_as_growth(finding: dict, gate_mode: str) -> bool:
    """F49 — would this finding, if it is not in the baseline, violate the shrink-only invariant?

    Only a finding the gate would BLOCK does. A gate adapter classifies every finding (_gatelib):
    `kind` is new / baseline / waived and `blocking` already applies the severity floor and the
    always-block rules. A findings file without those keys (an older or third-party adapter) keeps
    the previous behaviour: every id counts.
    """
    if str(gate_mode).lower() in ("warn", "not-applicable"):
        return False                     # the gate itself does not block in this mode
    if finding.get("kind") == "waived":
        return False                     # an active §12.11 waiver is the sanctioned exit
    if "blocking" in finding:
        return bool(finding["blocking"])  # below the floor = reported, not a violation
    return True


def _gate_name(path: str, data: dict) -> str:
    return str(data.get("gate") or Path(path).name.replace("-gate-findings.json", "")).strip().lower()


def current_findings(findings_dir: str) -> tuple[list[tuple[str, dict, bool]], list[str], list[str]]:
    """Returns ([(gate, finding, counts as growth)], files read, unparseable files).

    F48 — whole findings, not ids: one rule in two files is two findings, and an entry is matched with
    _gatelib.finding_keys, which also covers every alias (F39 — osv-gate.py reports a vulnerability
    once and lists its other advisory ids), so a baseline seeded before the regrouping still matches.

    v1.37.1: this used to return only the ids, and silently skipped unreadable files. Both
    callers then could not tell "no findings" from "no input", which is the difference between
    a clean repo and a gate that never ran.
    """
    found: list[tuple[str, dict, bool]] = []
    read: list[str] = []
    bad: list[str] = []
    for path in sorted(glob.glob(str(Path(findings_dir) / "**" / "*-gate-findings.json"), recursive=True)):
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            bad.append(f"{path} ({exc.__class__.__name__})")
            continue
        read.append(path)
        gate = _gate_name(path, data)
        gate_mode = str(data.get("mode", "enforce"))
        for f in data.get("findings", []):
            if str(f.get("id", "")).strip():
                found.append((gate, f, counts_as_growth(f, gate_mode)))
    return found, read, bad


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Seed or verify the security baseline.")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seed", action="store_true", help="Write the baseline for the first time.")
    mode.add_argument("--verify", action="store_true", help="Assert the baseline may only shrink.")
    mode.add_argument("--adopt-gate", metavar="GATE",
                      help="Add ONE named gate's current findings to an existing baseline "
                           "(e.g. `container`). For adopting a gate that did not exist when the "
                           "baseline was seeded. Touches no other gate's ids.")
    mode.add_argument("--narrow", action="store_true",
                      help="Rewrite a rule-wide (pre-v1.39.3) baseline into id:path entries, ONCE, from "
                           "the findings of the run it was SEEDED from (--findings-dir).")
    p.add_argument("--findings-dir", default=".")
    p.add_argument("--expect", default="",
                   help="Comma-separated gate names whose findings files MUST be present "
                        "(e.g. `sast,license,secret`). The tier template knows which jobs it "
                        "ran; this script cannot, and should not have to guess.")
    p.add_argument("--baseline", default="security-baseline.json")
    p.add_argument("--target-baseline", default="",
                   help="F-G01 — the TARGET branch's copy of the baseline (a PR build). The PR's copy may "
                        "only lose entries: one the target lacks fails, unless --allow-adopt admits it. "
                        "`none` = the target has no baseline yet (this PR seeds it).")
    p.add_argument("--allow-adopt", default="",
                   help="F-G01 — a gate whose CURRENT findings a PR may add to the baseline (the reviewed "
                        "--adopt-gate route, set as a pipeline parameter). Nothing else may be added.")
    p.add_argument("--out", help="Where to write when seeding (default: --baseline).")
    args = p.parse_args(argv)

    found, files_read, unparseable = current_findings(args.findings_dir)
    bpath = Path(args.baseline)

    # v1.37.1 BUGFIX — the no-input case. An empty findings set is indistinguishable from a clean
    # repo, so with no input this script used to report "baseline verified" and exit 0, then advise
    # trimming every baselined id as resolved. A gate that did not run must never look like a pass.
    if unparseable:
        for b in unparseable:
            log.error("UNREADABLE findings file: %s", b)
        log.error("A present-but-unparseable gate report cannot be verified against. Fix the gate "
                  "that produced it; do not treat this as an empty result.")
        return 2
    if not files_read:
        log.error("No *-gate-findings.json found under %s — NOT a pass. This means the gates did "
                  "not run (or did not write their reports), not that the repo is clean. Common "
                  "cause: an earlier job failed, so its findings file was never produced. Run the "
                  "gates first, then verify.", args.findings_dir)
        return 2

    if args.narrow:
        # F48 follow-up — verify says "narrow them to id:path"; this is the command for it. Against the
        # SEED run's findings, so it records exactly what was accepted then and nothing absorbed since.
        if not bpath.is_file():
            log.error("baseline not found: %s — nothing to narrow.", bpath)
            return 2
        old = [str(e) for e in json.loads(bpath.read_text(encoding="utf-8"))]
        by_key = {e.strip().lower(): e for e in old}
        narrowed: set[str] = set()
        used: set[str] = set()
        for gate, f, _ in found:
            hits = [k.lower() for k in gl.finding_keys(f) if k.lower() in by_key]
            if hits:
                narrowed.add(baseline_entry(f, gate))
                used.update(by_key[h] for h in hits)
        untouched = sorted(set(old) - used)
        result = sorted(narrowed | set(untouched))
        bpath.write_text(json.dumps(result, indent=2), encoding="utf-8")
        log.info("narrowed %s: %d entries -> %d (%d from findings in %s, %d untouched).", bpath, len(old),
                 len(result), len(narrowed), args.findings_dir, len(untouched))
        if untouched:
            log.warning("%d entr(y/ies) matched no finding in that run and were left as they are — check "
                        "it is the run the baseline was seeded from: %s", len(untouched),
                        ", ".join(untouched[:20]) + (" …" if len(untouched) > 20 else ""))
        return 0

    if args.seed:
        out = Path(args.out or args.baseline)
        if out.exists():
            log.error("baseline already exists: %s — refusing to reseed (it may only shrink).", out)
            return 2
        # F50 — an `excluded` finding is outside this pipeline's scope: not this pipeline's debt.
        entries = {baseline_entry(f, gate) for gate, f, _ in found if f.get("kind") != "excluded"}
        out.parent.mkdir(parents=True, exist_ok=True)   # e.g. docs/ops/ (E)
        out.write_text(json.dumps(sorted(entries), indent=2), encoding="utf-8")
        log.info("seeded baseline with %d entr(y/ies) for %d finding(s): %s", len(entries), len(found), out)
        return 0

    # adopt one gate into an existing baseline
    #
    # WHY THIS EXISTS: the baseline is a single shared file and --seed refuses to reseed, so when
    # the framework adds a NEW gate, a project that already seeded a baseline had no sanctioned way
    # to take that gate's pre-existing findings on as debt. Its only options were hand-editing the
    # baseline (which breaks the shrink-only invariant this script enforces), waiving every finding
    # one by one, or switching the gate off. Every future gate would hit the same dead end.
    #
    # The invariant is preserved by construction: only ids from THIS gate's findings file are
    # added, and no existing id is ever removed.
    if args.adopt_gate:
        gate = args.adopt_gate.strip()
        if not bpath.is_file():
            log.error("baseline not found: %s — use --seed for the first baseline.", bpath)
            return 2
        gate_file = Path(args.findings_dir) / f"{gate}-gate-findings.json"
        if not gate_file.is_file():
            log.error("no findings file for gate `%s` at %s — run that gate first. A gate that "
                      "produced no report cannot be adopted (it may simply not have run).",
                      gate, gate_file)
            return 2
        try:
            gate_data = json.loads(gate_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            log.error("unreadable findings file %s: %s", gate_file, exc)
            return 2
        gate_ids = {baseline_entry(f, gate.lower()) for f in gate_data.get("findings", [])
                    if str(f.get("id", "")).strip() and f.get("kind") != "excluded"}   # F50
        if not gate_ids:
            log.info("gate `%s` reported no findings — nothing to adopt, and nothing to do.", gate)
            return 0
        existing = set(json.loads(bpath.read_text(encoding="utf-8")))
        added = sorted(gate_ids - existing)
        if not added:
            log.info("all %d finding(s) from gate `%s` are already in the baseline.",
                     len(gate_ids), gate)
            return 0
        bpath.write_text(json.dumps(sorted(existing | gate_ids), indent=2), encoding="utf-8")
        log.info("adopted %d pre-existing finding(s) from gate `%s` into %s (baseline now %d "
                 "entries). No other gate's ids were touched. These are now RECORDED DEBT, not an "
                 "amnesty: --verify keeps them shrink-only, and the PR comment shows the count.",
                 len(added), gate, bpath, len(existing | gate_ids))
        for i in added[:20]:
            log.info("  + %s", i)
        if len(added) > 20:
            log.info("  ... and %d more", len(added) - 20)
        return 0

    # verify
    if not bpath.is_file():
        log.error("baseline not found: %s (seed it once and commit it).", bpath)
        return 2
    baseline = set(json.loads(bpath.read_text(encoding="utf-8")))

    # F-G01 — compare against the TARGET branch's baseline, not only the PR's own copy. Before this, a PR
    # that added a finding AND appended it to security-baseline.json passed, and verify printed "no new
    # finding has been smuggled": it only ever read the PR's working tree.
    if args.target_baseline:
        if args.target_baseline.strip().lower() == "none":
            log.warning("the target branch has no baseline yet: this PR SEEDS it (%d entries) — review every "
                        "entry; from the merge on, it may only shrink.", len(baseline))
        else:
            tpath = Path(args.target_baseline)
            if not tpath.is_file():
                log.error("target baseline not found: %s — cannot prove the PR's copy only shrank.", tpath)
                return 2
            target = {str(e).strip().lower() for e in json.loads(tpath.read_text(encoding="utf-8"))}
            added = {e for e in baseline if str(e).strip().lower() not in target}
            adopt = args.allow_adopt.strip().lower()
            if adopt:
                adoptable = {baseline_entry(f, gate).lower() for gate, f, _ in found if gate == adopt}
                admitted = {e for e in added if str(e).strip().lower() in adoptable}
                if admitted:
                    log.warning("%d entr(y/ies) added for the adoption of gate `%s` (--allow-adopt): %s", len(admitted),
                                adopt, ", ".join(sorted(admitted)[:20]))
                added -= admitted
            if added:
                for e in sorted(added):
                    log.error("  ADDED to the baseline in this PR: %s — not on the target branch.", e)
                log.error("baseline invariant violated — a PR may only REMOVE baseline entries (§12.10). Fix or "
                          "waive (§12.11) the finding; adopting a new gate is the reviewed --allow-adopt route.")
                return 1

    # v1.38.0 — PARTIAL input. v1.37.1 closed the zero-input case; this closes the one that
    # actually bites. A gate that failed before writing its report contributes no ids, so every id
    # it would have found looks "resolved" — and the advice below would delete real accepted debt
    # from the record. A finding can only be called resolved by the gate that would have found it.
    gates_seen = {Path(f).name.replace("-gate-findings.json", "") for f in files_read}
    expected = {g.strip() for g in args.expect.replace(",", " ").split() if g.strip()}
    absent = sorted(expected - gates_seen)
    if absent:
        for g in absent:
            log.error("EXPECTED GATE DID NOT REPORT: %s — no %s-gate-findings.json. That gate did "
                      "not run, or failed before writing its report.", g, g)
        log.error("Cannot verify the baseline against a partial run: findings the missing gate(s) "
                  "would have reported are indistinguishable from findings that are resolved. "
                  "Fix the gate, then verify.")
        return 2

    # F48 — a finding is covered when any of its keys (id:path:line, id:path, id, each alias) is an
    # entry, exactly as the gate decides `kind: baseline`. A new BLOCKING finding not covered is growth.
    entries = {str(e).strip().lower(): str(e) for e in baseline}
    used: set[str] = set()
    grew: set[str] = set()
    reported: set[str] = set()      # F49 — waived / below floor / warn: not a violation
    rule_wide: set[str] = set()     # bare-id entries covering a finding that has a file
    for gate, f, growth in found:
        keys = [k.lower() for k in gl.finding_keys(f)]
        hits = [k for k in keys if k in entries]
        used.update(entries[k] for k in hits)
        if f.get("kind") == "excluded":
            continue                # F50 — out of scope: neither growth nor resolved, and not reported
        if hits:
            bare = {str(i).strip().lower() for i in [f.get("id", "")] + list(f.get("aliases") or [])}
            if gate in PATH_SCOPED_GATES and gl._norm(f.get("file", "")) and all(k in bare for k in hits):
                rule_wide.add(entries[hits[0]])
            continue
        (grew if growth else reported).add(baseline_entry(f, gate))
    shrank = set(baseline) - used   # entries no finding matched — the baseline SHOULD be trimmed
    log.info("baseline: %d entries · current findings: %d · new(not-baselined): %d · resolved: %d "
             "· read %d findings file(s) [%s]",
             len(baseline), len(found), len(grew), len(shrank), len(files_read),
             ", ".join(sorted(gates_seen)) or "none")
    if rule_wide:
        log.warning("%d baseline entr(y/ies) are rule-wide (a bare id, seeded before v1.39.3): each "
                    "also covers any NEW finding of that rule in any file. Narrow them to `id:path` "
                    "once, with `seed-baseline.py --narrow --findings-dir <the findings of the run the "
                    "baseline was seeded from>`: %s", len(rule_wide),
                    ", ".join(sorted(rule_wide)[:20]) + (" …" if len(rule_wide) > 20 else ""))
    if reported:
        log.info("%d new id(s) not counted against the baseline — waived (§12.11), below the gate's "
                 "severity floor, or from a gate in warn mode: %s", len(reported),
                 ", ".join(sorted(reported)[:20]) + (" …" if len(reported) > 20 else ""))
    if shrank:
        if expected:
            # Every expected gate reported, so "absent from today's run" really does mean resolved.
            log.info("resolved (trim these from the committed baseline): %s", ", ".join(sorted(shrank)))
        else:
            # No --expect, so we cannot know whether the reporting set is complete. Say what we
            # know and withhold the advice, rather than recommending a deletion we cannot justify.
            log.warning("%d baselined id(s) were not reported by this run. NOT advising a trim: "
                        "without --expect this script cannot tell a resolved finding from one "
                        "whose gate did not run. Pass --expect to enable the trim advice.",
                        len(shrank))
    if grew:
        for i in sorted(grew):
            log.error("  NEW finding not in baseline: %s — fix it or add a §12.11 waiver; do NOT append.", i)
        log.error("baseline invariant violated — the baseline may only SHRINK (§12.10).")
        return 1
    log.info("baseline verified — no new finding has been smuggled into it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
