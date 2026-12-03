#!/usr/bin/env python3
"""G3 — ADO Advanced Security secret-scanning check (reference implementation).

Secret detection is mandatory (agent.md §8); the *tool* is a choice. This adapter is the DEFAULT for
teams licensed for ADO Advanced Security. It has three modes so a licence gap is a recorded decision,
never a permanently-failing gate:

  * enforce         (default) — require Advanced Security enabled AND no open secret alerts; else fail.
  * warn            — onboarding: report the same, but never block.
  * not-applicable  — the project recorded the free fallback (gitleaks) in §12; this check no-ops
                      (use gitleaks-gate.py instead).

Reachability (G-9): if the ADO API can't be reached, that is "could not run" (exit 2), never a silent
pass — a green gate must never mean "we couldn't check".

Usage:
    python ado-advanced-security-check.py --feature SecretScanning --mode enforce \
        [--require-enabled] [--fail-on-open-alerts]
    python ado-advanced-security-check.py --mode not-applicable      # gitleaks fallback recorded in §12

Env: ADO_PAT (Advanced Security: Read), ADO_ORG_URL, ADO_PROJECT, BUILD_REPOSITORY_ID (ADO System.*).
Exit: 0 ok/na · 1 gate fail · 2 could-not-run / setup error.
"""
from __future__ import annotations

import argparse
import base64
import logging
import os
import sys

log = logging.getLogger("ado-advsec")


def check(org: str, project: str, repo_id: str, pat: str, fail_on_alerts: bool) -> int:
    try:
        import requests  # noqa: PLC0415
    except ImportError:
        log.error("The 'requests' package is not installed (requirements-g3.txt).")
        return 2
    token = base64.b64encode(f":{pat}".encode()).decode()
    headers = {"Authorization": f"Basic {token}"}
    base = f"{org.rstrip('/')}/{project}/_apis"
    try:
        # Enablement (advanced security management API).
        en = requests.get(f"{base}/management/repositories/{repo_id}/enablement?api-version=7.2-preview.1",
                          headers=headers, timeout=25)
        # v1.38.0: ADO answers an UNAUTHENTICATED REST call with HTTP 203 and an HTML sign-in
        # page, not 401. The old guard tested only `>= 300`, so execution fell through to
        # `.json()` and the JSONDecodeError was swallowed into a message that named nothing —
        # which is exactly the "bad or unscoped PAT" cause the v1.37.1 message offers. A response
        # that is not JSON cannot be a valid answer, whatever its status code.
        if en.status_code >= 300 or "json" not in en.headers.get("Content-Type", "").lower():
            log.error("could not read Advanced Security enablement (HTTP %s) — NOT a pass.", en.status_code)
            # v1.37.1: this is the first thing an UNLICENSED adopter hits, because secretScanner
            # defaults to this (licensed) product. A bare 403 sent them looking for a permissions
            # problem that does not exist. Name the actual choice instead.
            if en.status_code in (401, 403, 404, 203) or "json" not in en.headers.get(
                    "Content-Type", "").lower():
                log.error(
                    "HTTP %s usually means this organisation is not licensed for ADO Advanced "
                    "Security, or the PAT lacks 'Advanced Security: Read'. Secret detection is "
                    "mandatory (§8) but the TOOL is a choice — if you do not have the licence, set "
                    "the pipeline parameter `secretScanner: gitleaks` to use the free fallback, and "
                    "record that decision in agent.md §12. Do not disable the gate.", en.status_code)
            return 2
        if not en.json().get("advSecEnabled", False):
            log.error("Advanced Security is NOT enabled for this repo. Enable it, or record the free "
                      "gitleaks fallback in §12 and run this with --mode not-applicable.")
            return 1
        if fail_on_alerts:
            al = requests.get(f"{base}/alert/repositories/{repo_id}/alerts?criteria.alertType=secret"
                              f"&criteria.states=active&api-version=7.2-preview.1", headers=headers, timeout=25)
            if al.status_code >= 300:
                log.error("could not read secret alerts (HTTP %s) — NOT a pass.", al.status_code)
                return 2
            open_alerts = al.json().get("count", len(al.json().get("value", [])))
            if open_alerts:
                log.error("%d open secret-scanning alert(s) — rotate + resolve before merge.", open_alerts)
                return 1
    except Exception as exc:  # noqa: BLE001 — reachability error is "could not run", exit 2, never a pass
        log.error("Advanced Security check could not run (%s) — NOT a pass (see G-9).", exc)
        return 2
    log.info("Advanced Security enabled; no open secret alerts.")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    p = argparse.ArgumentParser(description="Check ADO Advanced Security secret scanning.")
    p.add_argument("--feature", default="SecretScanning")
    p.add_argument("--mode", choices=["enforce", "warn", "not-applicable"], default="enforce")
    p.add_argument("--require-enabled", action="store_true")
    p.add_argument("--fail-on-open-alerts", action="store_true")
    p.add_argument("--org-url", default=os.environ.get("ADO_ORG_URL", os.environ.get("SYSTEM_COLLECTIONURI", "")))
    p.add_argument("--project", default=os.environ.get("ADO_PROJECT", os.environ.get("SYSTEM_TEAMPROJECT", "")))
    p.add_argument("--repo-id", default=os.environ.get("ADO_REPO_ID", os.environ.get("BUILD_REPOSITORY_ID", "")))
    args = p.parse_args(argv)

    if args.mode == "not-applicable":
        log.info("ADO Advanced Security check skipped — free fallback (gitleaks) recorded in §12.")
        return 0

    pat = os.environ.get("ADO_PAT")
    missing = [n for n, v in (("ADO_PAT", pat), ("--org-url", args.org_url),
                              ("--project", args.project), ("--repo-id", args.repo_id)) if not v]
    if missing:
        log.error("cannot check Advanced Security — missing: %s", ", ".join(missing))
        return 2

    rc = check(args.org_url, args.project, args.repo_id, pat, args.fail_on_open_alerts)
    if args.mode == "warn" and rc == 1:
        log.warning("[warn mode / onboarding] Advanced Security gate would FAIL — not blocking yet.")
        return 0
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
