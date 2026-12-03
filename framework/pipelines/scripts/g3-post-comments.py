#!/usr/bin/env python3
"""G3 — post a single security summary comment to the PR (reference implementation).

The G2 gate posts findings straight onto the PR (g2-post-comments.py); G3 historically only published
zip artefacts nobody opens, so pre-existing findings never became work and the baseline never shrank.
This adapter closes that loop: it reads every <gate>-gate-findings.json the G3 gate adapters write and
posts ONE summary comment — blocking findings first, then new findings that do NOT block (below the
severity floor, or from a gate in `warn` mode — F52), baseline findings collapsed into a count, waived
findings noted. Each list shows the most severe rows and links to the build artifacts for the rest,
and the text stays under ADO's 150,000-character limit (F46). Same ADO REST shape as
g2-post-comments.py, so a team on another tracker replaces just this file. `--dry-run` prints the
comment and makes no network call.

Env: ADO_PAT (Work Items/Code: Read & Write). Org/project/repo/pr come from the ADO System.* vars.

Usage:
    python g3-post-comments.py --findings-dir . [--dry-run]

Exit: 0 (posting is a report step — a failed gate has already failed its own job) · 1 the POST was
rejected · 2 setup error.
"""
from __future__ import annotations

import argparse
import base64
import glob
import json
import logging
import os
import sys
from pathlib import Path

log = logging.getLogger("g3-post-comments")
SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


class PostError(RuntimeError):
    """Setup problem (missing PAT / PR context / unreadable input). Exit code 2."""


def load_gates(findings_dir: str) -> list[dict]:
    gates = []
    # Recursive: after `download: current`, each gate's file sits under its own artifact subfolder.
    for path in sorted(glob.glob(str(Path(findings_dir) / "**" / "*-gate-findings.json"), recursive=True)):
        try:
            gates.append(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            log.warning("skipping unreadable %s: %s", path, exc)
    return gates


MAX_BLOCKING_ROWS = 100      # F46 — the comment shows the most severe; the artifacts hold every finding
MAX_INFO_ROWS = 30
CHAR_BUDGET = 140_000        # F46 — ADO rejects a discussion comment over 150,000 characters


def _enforces(gate: dict) -> bool:
    """F52 — a gate in `warn` or `not-applicable` mode blocks nothing, whatever its file counts."""
    return str(gate.get("mode", "enforce")).lower() not in ("warn", "not-applicable")


def _blocks(f: dict, gate: dict) -> bool:
    """F52 — does this finding block the merge? `blocking` is the gate adapter's own verdict (severity
    floor + always-block rules, _gatelib.classify); a file without it falls back to `kind: new`."""
    if not _enforces(gate):
        return False
    if "blocking" in f:
        return bool(f["blocking"])
    return f.get("kind") == "new"


def _row(f: dict, note: str = "") -> str:
    loc = f"`{f.get('file','')}:{f.get('line','')}`" if f.get("file") else ""
    ab = f" · **ALWAYS-BLOCK: {f['block_reason']}**" if f.get("block_reason") in \
        ("secret", "critical-severity", "changed-file") else ""
    return f"- **[{f.get('severity','?')}]** {f.get('id','')} {loc} — {f.get('title','')}{ab}{note}"


def artifacts_link() -> str:
    """The build's artifacts page, from the ADO System.* variables — '' outside a pipeline."""
    org = os.environ.get("SYSTEM_COLLECTIONURI", "").rstrip("/")
    project, build = os.environ.get("SYSTEM_TEAMPROJECT", ""), os.environ.get("BUILD_BUILDID", "")
    if not (org and project and build):
        return ""
    return f"{org}/{project}/_build/results?buildId={build}&view=artifacts"


def _more(n: int, link: str) -> str:
    where = f"[the published artifacts]({link})" if link else "the published artifacts"
    return f"- … and **{n} more** — every finding is in {where}."


def render_summary(gates: list[dict], link: str = "") -> str:
    # F52 — before, the header summed every file's `blocking` count and listed every `kind: new`
    # finding under "block this merge": a gate in `warn` mode (G1's gitleaks: 22 findings) and new
    # medium/low advisories below the `high` floor were all announced as blocking. On a real PR the
    # comment said 179 blocking when 157 blocked.
    pairs = [(f, g) for g in gates for f in g.get("findings", [])]
    blocking = [f for f, g in pairs if _blocks(f, g)]
    info = [(f, g) for f, g in pairs if f.get("kind") == "new" and not _blocks(f, g)]
    total_base = sum(g.get("baseline", 0) for g in gates)
    total_waived = sum(g.get("waived", 0) for g in gates)
    total_excluded = sum(g.get("excluded", 0) for g in gates)
    # Applied waiver IDs (the ids of waived findings) — a waived pass must show WHICH waivers, not a count.
    waived_ids = sorted({str(f.get("id", "")) for g in gates for f in g.get("findings", [])
                         if f.get("kind") == "waived" and f.get("id")})
    header = "✅ **G3 security gates — clean**" if not blocking else \
        f"❌ **G3 security gates — {len(blocking)} blocking finding(s)**"
    counts = (f"_Blocking: {len(blocking)} · new, not blocking: {len(info)} · pre-existing baseline: "
              f"{total_base} · waived: {total_waived}")
    if total_excluded:
        counts += f" · outside the scan scope: {total_excluded}"
    lines = [header, "", counts + "_", ""]

    # Blocking findings first, most severe first — these are what the PR must fix.
    # Always-block findings (secret / critical / touched-file) are flagged so they're not mistaken for
    # ordinary severity blocks (they block regardless of the baseline — agent.md §12.11).
    blocking.sort(key=lambda f: SEV_ORDER.get(f.get("severity", "low"), 3))
    if blocking:
        lines.append("### Blocking findings (fix before merge)")
        lines += [_row(f) for f in blocking[:MAX_BLOCKING_ROWS]]
        if len(blocking) > MAX_BLOCKING_ROWS:
            lines.append(_more(len(blocking) - MAX_BLOCKING_ROWS, link))
        lines.append("")
    if info:
        info.sort(key=lambda fg: SEV_ORDER.get(fg[0].get("severity", "low"), 3))
        lines.append(f"### New, not blocking — for information: {len(info)} finding(s)")
        lines.append("Below the gate's severity floor, or from a gate in `warn` mode. They do not stop "
                     "this merge.")
        for f, g in info[:MAX_INFO_ROWS]:
            note = "" if _enforces(g) else f" _({g.get('gate', '?')} gate in `{g.get('mode')}` mode)_"
            lines.append(_row(f, note))
        if len(info) > MAX_INFO_ROWS:
            lines.append(_more(len(info) - MAX_INFO_ROWS, link))
        lines.append("")
    if total_base:
        lines.append(f"### Pre-existing baseline: {total_base} finding(s)")
        lines.append("Tracked as `TS-*-MAINT` debt (agent.md §9.1); the baseline may only shrink "
                     "(§12.10). Not shown individually here — see the published artefacts.")
        lines.append("")
    if waived_ids:
        lines.append(f"### Waived (§12.11): {len(waived_ids)} — {', '.join(waived_ids)}")
        lines.append("Each cites an active, non-expired registry row; a waived pass ≠ a clean pass.")
        lines.append("")
    if link:
        lines.append(f"Full reports: [build artifacts]({link})")
    text = "\n".join(lines)
    if len(text) > CHAR_BUDGET:
        # F46 — rows are capped above, but titles have no fixed length; never exceed ADO's limit.
        cut = text[:CHAR_BUDGET].rsplit("\n", 1)[0]
        text = cut + "\n\n" + _more(text[len(cut):].count("\n- "), link).replace("- … and", "… and")
    return text


def post_comment(content: str, *, org_url: str, project: str, repo_id: str, pr_id: str, pat: str) -> None:
    import requests  # noqa: PLC0415 — optional dep, only for real posting
    url = (f"{org_url}/{project}/_apis/git/repositories/{repo_id}/pullRequests/"
           f"{pr_id}/threads?api-version=7.1")
    token = base64.b64encode(f":{pat}".encode()).decode()
    body = {"comments": [{"parentCommentId": 0, "content": content, "commentType": 1}], "status": "active"}
    resp = requests.post(url, json=body, headers={"Authorization": f"Basic {token}"}, timeout=30)
    if resp.status_code >= 300:
        raise PostError(f"ADO thread POST failed ({resp.status_code}): {resp.text[:500]}")


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Post a G3 security summary to the PR.")
    p.add_argument("--findings-dir", default=".")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--pr-id", default=os.environ.get("SYSTEM_PULLREQUEST_PULLREQUESTID"))
    p.add_argument("--org-url", default=os.environ.get("ADO_ORG_URL", os.environ.get("SYSTEM_COLLECTIONURI", "")))
    p.add_argument("--project", default=os.environ.get("ADO_PROJECT", os.environ.get("SYSTEM_TEAMPROJECT", "")))
    p.add_argument("--repo-id", default=os.environ.get("ADO_REPO_ID", os.environ.get("BUILD_REPOSITORY_ID", "")))
    args = p.parse_args(argv)

    gates = load_gates(args.findings_dir)
    if not gates:
        log.info("No G3 gate findings files found — nothing to post.")
        return 0
    summary = render_summary(gates, link=artifacts_link())

    if args.dry_run:
        log.info("[dry-run] would post:\n%s", summary)
        return 0

    pat = os.environ.get("ADO_PAT")

    # v1.37.1 BUGFIX: there may be no PR to comment on, and that is not a failure.
    # G3 runs when Build.Reason != 'PullRequest' (it is deliberately not a PR gate), so
    # SYSTEM_PULLREQUEST_PULLREQUESTID is absent on exactly the builds G3 runs on. This job used to
    # exit 2 every time, in every project, because the stage condition guaranteed the variable it
    # needed was missing.
    #
    # The distinction that matters: NO PR CONTEXT is a clean skip (the gate results are already in
    # the artifacts and the gate scripts themselves decided pass/fail -- this job only renders a
    # comment). A PR that EXISTS but cannot be posted to is still an error.
    if not args.pr_id:
        log.info("No pull request in context (Build.Reason=%s) — nothing to comment on. The G3 "
                 "results are published as build artifacts; this job renders a PR comment and is "
                 "a no-op outside a PR. Use --dry-run to preview the summary.",
                 os.environ.get("BUILD_REASON", "unknown"))
        return 0

    missing = [n for n, v in (("ADO_PAT", pat), ("--org-url", args.org_url),
                              ("--project", args.project), ("--repo-id", args.repo_id)) if not v]
    if missing:
        log.error("A pull request IS in context (id %s) but posting is not configured — missing: "
                  "%s. (Use --dry-run to preview.)", args.pr_id, ", ".join(missing))
        return 2
    try:
        post_comment(summary, org_url=args.org_url.rstrip("/"), project=args.project,
                     repo_id=args.repo_id, pr_id=args.pr_id, pat=pat)
    except PostError as exc:
        # F46 — a rejected or failed POST is a run failure (1), not a setup error (2): the setup was fine.
        log.error("Posting failed: %s", exc)
        return 1
    except ImportError:
        log.error("The 'requests' package is not installed.")
        return 2
    log.info("Posted G3 security summary to PR %s.", args.pr_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
