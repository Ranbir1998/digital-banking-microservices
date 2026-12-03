#!/usr/bin/env python3
"""Adoption baseline + productivity gain — the measured "before" and "after" (reference implementation).

REFERENCE IMPLEMENTATION — ADO-coupled. Adapt the WIQL/field names if your process template differs.

WHY THIS EXISTS: the framework tells teams to capture a baseline before adopting, but a baseline written
by hand (or narrated by an assistant) is not comparable to anything — two runs with different filters or
a different done-date field produce different numbers and a different conclusion. This script makes the
baseline **reproducible**: it pins the window, the filter and the method *inside the artifact*, and
refuses to compare two runs that were not measured the same way.

    A baseline is not a document. It is a pinned {window + filter + method} plus the numbers it produced.

WHAT IT MEASURES (per the sdlc-capture-baseline skill):
  velocity · SP/FTE · cycle time · lead time · bug density · rework rate · sprint completion ·
  PR merge time · team size.
Function Points / Cost-per-FP are deliberately out — they need FP counting and budget data.

HOW IT TALKS TO ADO — chosen for portability, not elegance:
  * **WIQL + `workitemsbatch`** (`_apis/wit/...`, api 7.1). Works on any ADO project. (An earlier version
    used Analytics OData, which requires the Analytics extension and an Iterations entity many projects
    do not populate.)
  * **Sprints are DATE BUCKETS, not iteration paths.** Iteration tagging is unreliable in practice — where
    teams leave completed work on an old iteration, an iteration-keyed report understates throughput
    badly. Bucketing by done-date is immune to that.
  * **Done-date fallback:** `ClosedDate` → `ChangedDate`. Some process templates do not carry ClosedDate
    at all; without the fallback, cycle/lead time are simply not computable there.

AUTH (first that works):
  1. `--pat` / `$ADO_PAT`
  2. `az account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798 [--tenant ...]`
     (that GUID is Azure DevOps' own public resource id — identical in every tenant, not project data).
     Pass `--tenant` when the ADO organisation is backed by a different Entra tenant than your default
     `az login`, otherwise the token is issued for the wrong tenant and every call 401s.

USAGE
    # 1. capture the baseline once, before/at adoption
    python baseline-metrics.py --org <org> --project <proj> --since 2026-05-04 --until 2026-07-13 \
        --tags <TEAMTAG> --fte 10 --out docs/metrics/baseline.json --markdown docs/metrics/baseline.md

    # 2. later, measure the gain against it
    python baseline-metrics.py --org <org> --project <proj> --since 2026-07-13 --until 2026-09-05 \
        --compare docs/metrics/baseline.json --markdown docs/metrics/productivity-gain.md

    # offline (tests / no ADO): compute from a normalised dataset
    python baseline-metrics.py --local fixture.json --out baseline.json

Exit: 0 ok · 1 comparison refused (incomparable method/filter) · 2 setup error.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import logging
import os
import statistics
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

log = logging.getLogger("baseline-metrics")

# Azure DevOps' own public resource id — the same in every tenant. Not project data.
ADO_RESOURCE_ID = "499b84ac-1321-427f-aa17-267ca6975798"
API = "7.1"
DONE_STATES = ("Done", "Closed", "Completed", "Resolved")

# Done-date candidates, in preference order. The first one actually present in the project's process
# template wins, and WHICH ONE WAS USED IS RECORDED in the artifact — two runs that used different
# date fields are not comparable.
DONE_DATE_FIELDS = ["Microsoft.VSTS.Common.ClosedDate", "System.ChangedDate"]

FIELDS = [
    "System.Id", "System.WorkItemType", "System.State", "System.CreatedDate", "System.ChangedDate",
    "System.AssignedTo", "System.Tags",
    "Microsoft.VSTS.Common.ActivatedDate", "Microsoft.VSTS.Common.ClosedDate",
    "Microsoft.VSTS.Common.ResolvedDate", "Microsoft.VSTS.Scheduling.StoryPoints",
]


class BaselineError(RuntimeError):
    """A setup problem the operator must fix (auth, unreachable, bad input)."""


# --------------------------------------------------------------------------- small pure helpers
def _dt(value):
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    for candidate in (text, text[:19], text[:10]):
        try:
            return dt.datetime.fromisoformat(candidate).replace(tzinfo=None)
        except ValueError:
            continue
    return None


def _days(a, b):
    a, b = _dt(a), _dt(b)
    return None if not a or not b or b < a else (b - a).total_seconds() / 86400.0


def _hours(a, b):
    a, b = _dt(a), _dt(b)
    return None if not a or not b or b < a else (b - a).total_seconds() / 3600.0


def percentile(values, pct):
    """Nearest-rank percentile — no numpy, well-defined on the tiny samples a baseline has."""
    data = sorted(v for v in values if v is not None)
    if not data:
        return None
    rank = max(1, min(len(data), int(round(pct / 100.0 * len(data) + 0.5))))
    return round(data[rank - 1], 2)


def _median(values):
    data = [v for v in values if v is not None]
    return round(statistics.median(data), 2) if data else None


def _is_done(item):
    return str(item.get("state", "")).strip().lower() in {s.lower() for s in DONE_STATES}


# --------------------------------------------------------------------------- sprint bucketing
def build_buckets(since: str, until: str, weeks: int = 2) -> list[dict]:
    """N-week date buckets across the window. Deliberately NOT iteration paths — see module docstring."""
    start = dt.date.fromisoformat(since)
    end = dt.date.fromisoformat(until)
    out = []
    while start < end:
        stop = min(start + dt.timedelta(weeks=weeks), end)
        out.append({"name": start.isoformat(), "start": start.isoformat(), "end": stop.isoformat()})
        start = stop
    return out


def bucket_of(when, buckets):
    when = _dt(when)
    if not when:
        return None
    for b in buckets:
        if dt.date.fromisoformat(b["start"]) <= when.date() < dt.date.fromisoformat(b["end"]):
            return b["name"]
    return None


# --------------------------------------------------------------------------- metric calculations
def velocity(data):
    per = {}
    for b in data.get("buckets", []):
        per[b["name"]] = sum(float(w.get("story_points") or 0)
                             for w in data.get("work_items", [])
                             if w.get("bucket") == b["name"] and _is_done(w))
    points = list(per.values())
    return {"per_sprint": per,
            "mean": round(statistics.mean(points), 2) if points else None,
            "stdev": round(statistics.stdev(points), 2) if len(points) > 1 else 0.0}


def cycle_time(data):
    vals = [d for d in (_days(w.get("activated"), w.get("done")) for w in data.get("work_items", []))
            if d is not None]
    return {"median_days": _median(vals), "p90_days": percentile(vals, 90), "sample": len(vals)}


def lead_time(data):
    vals = [d for d in (_days(w.get("created"), w.get("done")) for w in data.get("work_items", []))
            if d is not None]
    return {"median_days": _median(vals), "p90_days": percentile(vals, 90), "sample": len(vals)}


def bug_metrics(data):
    bugs = data.get("bugs", [])
    prod = [b for b in bugs if str(b.get("environment", "")).strip().lower() == "production"]
    done_stories = [w for w in data.get("work_items", []) if _is_done(w)]
    return {"total": len(bugs),
            "escape_rate_pct": round(100.0 * len(prod) / len(bugs), 2) if bugs else None,
            "density_per_story": round(len(bugs) / len(done_stories), 2) if done_stories else None}


def rework_rate(data):
    items = data.get("work_items", [])
    rew = [w for w in items if w.get("reverted")]
    return {"reverted": len(rew), "total": len(items),
            "pct": round(100.0 * len(rew) / len(items), 2) if items else None}


def sprint_completion(data):
    items = [w for w in data.get("work_items", []) if w.get("committed")]
    done = [w for w in items if _is_done(w)]
    return {"committed": len(items), "done": len(done),
            "pct": round(100.0 * len(done) / len(items), 2) if items else None}


def pr_merge_time(data):
    vals = [h for h in (_hours(p.get("created"), p.get("completed"))
                        for p in data.get("pull_requests", [])) if h is not None]
    return {"median_hours": _median(vals), "p90_hours": percentile(vals, 90), "sample": len(vals)}


def team_size(data):
    people = {w.get("assignee") for w in data.get("work_items", []) if w.get("assignee")}
    return {"distinct_assignees": len(people), "fte": data.get("team", {}).get("fte")}


def sp_per_fte(data):
    mean_v = velocity(data)["mean"]
    fte = (data.get("team", {}) or {}).get("fte")
    if not mean_v or not fte:
        return {"value": None, "note": "needs team.fte and at least one bucket of velocity"}
    return {"value": round(mean_v / float(fte), 2), "note": "mean story points per sprint per FTE"}


def compute_baseline(data: dict) -> dict:
    """Run every metric over a normalised dataset. Pure — this is what the tests exercise."""
    return {
        "captured": dt.date.today().isoformat(),
        # The method/filter/window are pinned HERE so a later comparison can prove it is like-for-like.
        "window": data.get("window", {}),
        "filter": data.get("filter", {}),
        "method": data.get("method", {}),
        "buckets": len(data.get("buckets", [])),
        "work_items": len(data.get("work_items", [])),
        "velocity": velocity(data),
        "sp_per_fte": sp_per_fte(data),
        "cycle_time": cycle_time(data),
        "lead_time": lead_time(data),
        "bugs": bug_metrics(data),
        "rework": rework_rate(data),
        "sprint_completion": sprint_completion(data),
        "pr_merge_time": pr_merge_time(data),
        "team": team_size(data),
        "computable": data.get("computable", {}),
    }


# --------------------------------------------------------------------------- comparison (the gain)
COMPARABLE_KEYS = [("filter", "tags"), ("filter", "area_path"),
                   ("method", "done_date_field"), ("method", "bucket_weeks")]


def comparability_errors(base: dict, curr: dict) -> list[str]:
    """Refuse to compare two runs measured differently — the failure that invalidates a 'gain'."""
    errors = []
    for section, key in COMPARABLE_KEYS:
        a = (base.get(section) or {}).get(key)
        b = (curr.get(section) or {}).get(key)
        if a != b:
            errors.append(f"{section}.{key} differs: baseline={a!r} vs current={b!r}")
    return errors


def _delta(before, after, lower_is_better=False):
    if before in (None, 0) or after is None:
        return "—"
    pct = (after - before) / abs(before) * 100.0
    arrow = "↓" if pct < 0 else "↑"
    good = (pct < 0) if lower_is_better else (pct > 0)
    return f"{arrow} {abs(pct):.0f}% {'✅' if good else '⚠'}"


def to_comparison_markdown(base: dict, curr: dict) -> str:
    rows = [
        ("**Cycle time** median (d)", base["cycle_time"]["median_days"], curr["cycle_time"]["median_days"], True),
        ("Cycle time p90 (d)", base["cycle_time"]["p90_days"], curr["cycle_time"]["p90_days"], True),
        ("**Lead time** median (d)", base["lead_time"]["median_days"], curr["lead_time"]["median_days"], True),
        ("PR merge time median (h)", base["pr_merge_time"]["median_hours"], curr["pr_merge_time"]["median_hours"], True),
        ("Rework rate (%)", base["rework"]["pct"], curr["rework"]["pct"], True),
        ("Bug density (per story)", base["bugs"]["density_per_story"], curr["bugs"]["density_per_story"], True),
        ("Velocity (SP/sprint)", base["velocity"]["mean"], curr["velocity"]["mean"], False),
        ("SP / FTE", base["sp_per_fte"]["value"], curr["sp_per_fte"]["value"], False),
    ]
    body = "\n".join(
        f"| {name} | {'—' if b is None else b} | {'—' if a is None else a} | {_delta(b, a, lo)} |"
        for name, b, a, lo in rows)
    return (
        "## Productivity gain — measured vs the adoption baseline\n\n"
        f"> Baseline window **{base['window'].get('since')} → {base['window'].get('until')}** · "
        f"current window **{curr['window'].get('since')} → {curr['window'].get('until')}**.\n"
        f"> Same filter and method (verified): tags=`{(base.get('filter') or {}).get('tags')}` · "
        f"done-date field=`{(base.get('method') or {}).get('done_date_field')}`.\n\n"
        "| Metric | Baseline | Current | Δ |\n|---|---:|---:|:--|\n" + body + "\n\n"
        "> **Read flow first.** Cycle and lead time are the primary signal — they measure how fast work\n"
        "> moves start-to-done. **Throughput (velocity / SP/FTE) is NOT expected to rise** and is volatile\n"
        "> sprint-to-sprint; treat a flat SP/FTE as normal, not as a failure of adoption.\n"
    )


# --------------------------------------------------------------------------- rendering
def _f(v):
    return "—" if v is None else str(v)


def to_markdown(b: dict) -> str:
    v, c, l = b["velocity"], b["cycle_time"], b["lead_time"]
    bg, r, s = b["bugs"], b["rework"], b["sprint_completion"]
    p, t, f = b["pr_merge_time"], b["team"], b["sp_per_fte"]
    w, flt, m = b.get("window", {}), b.get("filter", {}), b.get("method", {})
    rows = [
        ("**Cycle time** (days)", f"median {_f(c['median_days'])} · p90 {_f(c['p90_days'])}", f"n={c['sample']} — the headline flow metric"),
        ("**Lead time** (days)", f"median {_f(l['median_days'])} · p90 {_f(l['p90_days'])}", f"n={l['sample']}"),
        ("PR merge time (hours)", f"median {_f(p['median_hours'])} · p90 {_f(p['p90_hours'])}", f"n={p['sample']}"),
        ("Rework rate (%)", _f(r["pct"]), f"{r['reverted']} of {r['total']} items"),
        ("Bug density (per story)", _f(bg["density_per_story"]), f"{bg['total']} bugs"),
        ("Bug escape rate (%)", _f(bg["escape_rate_pct"]), "production-tagged bugs"),
        ("Sprint completion (%)", _f(s["pct"]), f"{s['done']} of {s['committed']} committed"),
        ("Velocity (SP/sprint)", f"{_f(v['mean'])} ± {_f(v['stdev'])}", f"mean ± sd over {b['buckets']} bucket(s)"),
        ("SP / FTE", _f(f["value"]), f["note"]),
        ("Team size", _f(t["distinct_assignees"]), f"distinct assignees · {_f(t['fte'])} FTE"),
    ]
    body = "\n".join(f"| {n} | {val} | {basis} |" for n, val, basis in rows)
    notes = ""
    missing = [k for k, ok in (b.get("computable") or {}).items() if not ok]
    if missing:
        notes = ("\n> ⚠ **Not computable in this project:** " + ", ".join(missing) +
                 ". The required field is absent or unpopulated — see the method block above.\n")
    return (
        f"# Adoption baseline — captured {b['captured']}\n\n"
        f"> **Window** {w.get('since')} → {w.get('until')} · **Filter** tags=`{flt.get('tags') or 'none'}`"
        f" area=`{flt.get('area_path') or 'none'}` · **Method** {m.get('bucket_weeks')}-week buckets,"
        f" done-date=`{m.get('done_date_field')}`.\n"
        "> These three lines are the *definition of this baseline* — a later run must match them to be\n"
        "> comparable. Re-run with `--compare` against the JSON to measure the gain.\n"
        f"{notes}\n"
        "| Metric | Value | Basis |\n|---|---|---|\n" + body + "\n\n"
        "> **Flow first:** cycle/lead time are the primary signal. Throughput (velocity, SP/FTE) is\n"
        "> volatile and is **not expected to rise** — do not read a flat SP/FTE as failed adoption.\n"
    )


# --------------------------------------------------------------------------- ADO access (WIQL)
def _auth_header(pat: str | None, tenant: str | None) -> str:
    if pat:
        return "Basic " + base64.b64encode(f":{pat}".encode()).decode()
    cmd = ["az", "account", "get-access-token", "--resource", ADO_RESOURCE_ID]
    if tenant:
        cmd += ["--tenant", tenant]
    cmd += ["--query", "accessToken", "-o", "tsv"]
    try:
        # v1.37.1: shell=True (B602) replaced with a list-form call — see adoption-report.py.
        out = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    except OSError as exc:
        raise BaselineError(f"could not run the Azure CLI: {exc}") from exc
    token = out.stdout.strip()
    if out.returncode != 0 or not token:
        raise BaselineError(
            "no credentials. Provide --pat/$ADO_PAT, or sign in with `az login` so a token can be "
            f"issued. az said: {out.stderr.strip() or 'no output'}. If the ADO organisation uses a "
            "different Entra tenant than your default login, pass --tenant <tenant-id>.")
    return f"Bearer {token}"


def _post(url: str, body: dict, auth: str) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Authorization": auth, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:      # noqa: S310 — fixed https host
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise BaselineError(f"ADO returned {exc.code} for {url}. Check credentials, the project name, "
                            "and that the token's tenant matches the organisation.") from exc
    except urllib.error.URLError as exc:
        raise BaselineError(f"could not reach ADO ({exc.reason}). Check network/egress.") from exc


def probe_done_date_field(org, project, auth) -> str:
    """Pick the first done-date field the project actually populates (ClosedDate → ChangedDate)."""
    for field in DONE_DATE_FIELDS:
        wiql = (f"SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = '{project}' "
                f"AND [{field}] <> '' ")
        try:
            res = _post(f"https://dev.azure.com/{org}/{project}/_apis/wit/wiql?api-version={API}&$top=1",
                        {"query": wiql}, auth)
        except BaselineError:
            continue
        if res.get("workItems"):
            return field
    raise BaselineError("no usable done-date field — neither ClosedDate nor ChangedDate is populated.")


def fetch_from_ado(org, project, since, until, tags, area_path, weeks, auth) -> dict:
    """WIQL + workitemsbatch → the normalised dataset. Portable across process templates."""
    done_field = probe_done_date_field(org, project, auth)
    clauses = [f"[System.TeamProject] = '{project}'",
               "[System.State] IN (" + ", ".join(f"'{s}'" for s in DONE_STATES) + ")",
               f"[{done_field}] >= '{since}T00:00:00'", f"[{done_field}] < '{until}T00:00:00'"]
    if tags:
        clauses += [f"[System.Tags] CONTAINS '{t.strip()}'" for t in tags.split(",") if t.strip()]
    if area_path:
        clauses.append(f"[System.AreaPath] UNDER '{area_path}'")

    def ids_for(witype):
        wiql = ("SELECT [System.Id] FROM WorkItems WHERE "
                + " AND ".join(clauses + [f"[System.WorkItemType] = '{witype}'"]))
        res = _post(f"https://dev.azure.com/{org}/{project}/_apis/wit/wiql?api-version={API}",
                    {"query": wiql}, auth)
        return [w["id"] for w in res.get("workItems", [])]

    def batch(ids):
        rows = []
        for i in range(0, len(ids), 200):
            res = _post(f"https://dev.azure.com/{org}/{project}/_apis/wit/workitemsbatch?api-version={API}",
                        {"ids": ids[i:i + 200], "fields": FIELDS}, auth)
            rows.extend(res.get("value", []))
        return rows

    buckets = build_buckets(since, until, weeks)
    stories = batch(ids_for("User Story"))
    bugs = batch(ids_for("Bug"))

    def norm(raw):
        f = raw.get("fields", {})
        done = f.get(done_field)
        assignee = f.get("System.AssignedTo")
        if isinstance(assignee, dict):
            assignee = assignee.get("uniqueName") or assignee.get("displayName")
        return {"id": f.get("System.Id"), "state": f.get("System.State"),
                "story_points": f.get("Microsoft.VSTS.Scheduling.StoryPoints"),
                "created": f.get("System.CreatedDate"),
                "activated": f.get("Microsoft.VSTS.Common.ActivatedDate"),
                "done": done, "assignee": assignee, "committed": True,
                "bucket": bucket_of(done, buckets)}

    work_items = [norm(r) for r in stories]
    bug_rows = [{"id": r.get("fields", {}).get("System.Id"),
                 "environment": "production" if "production" in
                 str(r.get("fields", {}).get("System.Tags", "")).lower() else ""}
                for r in bugs]

    # Which metrics can this project actually produce? Report it rather than emitting silent nulls.
    computable = {
        "cycle_time": any(w.get("activated") for w in work_items),
        "lead_time": any(w.get("created") for w in work_items),
        "velocity / SP-FTE": any(w.get("story_points") for w in work_items),
        "bug_escape_rate": any(b["environment"] for b in bug_rows),
        "rework_rate": False,          # needs state-transition history — not fetched by this reference impl
        "pr_merge_time": False,        # needs the PR API — see adoption-report.py / a project extension
    }
    return {"window": {"since": since, "until": until},
            "filter": {"tags": tags or None, "area_path": area_path or None},
            "method": {"done_date_field": done_field, "bucket_weeks": weeks,
                       "bucketing": "done-date into fixed date buckets (not iteration path)"},
            "buckets": buckets, "work_items": work_items, "bugs": bug_rows,
            "pull_requests": [], "team": {}, "computable": computable}


# --------------------------------------------------------------------------- entry point
def load_local(path: Path) -> dict:
    if not path.is_file():
        raise BaselineError(f"--local dataset not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BaselineError(f"--local dataset is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise BaselineError("--local dataset must be a JSON object (see the module docstring).")
    data.setdefault("buckets", [])
    for w in data.get("work_items", []):
        w.setdefault("done", w.get("closed"))
        if data["buckets"] and not w.get("bucket"):
            w["bucket"] = bucket_of(w.get("done"), data["buckets"])
    return data


def parse_args(argv):
    p = argparse.ArgumentParser(description="Adoption baseline + productivity gain (the sdlc-capture-baseline skill).")
    p.add_argument("--org", help="ADO organisation name.")
    p.add_argument("--project", help="ADO project name.")
    p.add_argument("--since", help="Window start (YYYY-MM-DD).")
    p.add_argument("--until", help="Window end (YYYY-MM-DD).")
    p.add_argument("--tags", help="Comma-separated work-item tags scoping the team/POD (optional).")
    p.add_argument("--area-path", help="Area path scoping the team (optional alternative to --tags).")
    p.add_argument("--sprint-weeks", type=int, default=2, help="Bucket length in weeks (default 2).")
    p.add_argument("--fte", type=float, help="Team FTE — required for the SP/FTE figure.")
    p.add_argument("--pat", help="ADO PAT (else $ADO_PAT, else an Azure CLI token).")
    p.add_argument("--tenant", help="Entra tenant id, when the ADO org differs from your default az login.")
    p.add_argument("--local", help="Normalised dataset JSON instead of querying ADO (offline/tests).")
    p.add_argument("--compare", help="Baseline JSON to measure against — emits the gain report.")
    p.add_argument("--out", help="Where to write the JSON artifact.")
    p.add_argument("--markdown", help="Where to write the markdown report.")
    return p.parse_args(argv)


def _force_utf8_stdout() -> None:
    """Windows consoles default to cp1252, which cannot encode the arrows/± in the report."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    _force_utf8_stdout()
    args = parse_args(argv)
    try:
        if args.local:
            data = load_local(Path(args.local))
        elif args.org and args.project and args.since and args.until:
            auth = _auth_header(args.pat or os.environ.get("ADO_PAT"), args.tenant)
            data = fetch_from_ado(args.org, args.project, args.since, args.until,
                                  args.tags, args.area_path, args.sprint_weeks, auth)
        else:
            raise BaselineError("give --local <dataset.json>, or --org --project --since --until.")
        if args.fte:
            data.setdefault("team", {})["fte"] = args.fte
        current = compute_baseline(data)
    except BaselineError as exc:
        log.error("baseline-metrics could not run: %s", exc)
        return 2

    report = to_markdown(current)
    if args.compare:
        try:
            base = json.loads(Path(args.compare).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            log.error("could not read the baseline to compare against: %s", exc)
            return 2
        problems = comparability_errors(base, current)
        if problems:
            log.error("REFUSING TO COMPARE — the two windows were not measured the same way, so any "
                      "'gain' would be an artefact of the method, not a real change:")
            for p in problems:
                log.error("  - %s", p)
            log.error("Re-run the current window with the baseline's filter/method, or re-capture the "
                      "baseline with today's.")
            return 1
        report = to_comparison_markdown(base, current) + "\n\n---\n\n" + report

    if args.out:
        Path(args.out).write_text(json.dumps(current, indent=2), encoding="utf-8")
        log.info("baseline JSON -> %s", args.out)
    if args.markdown:
        Path(args.markdown).write_text(report, encoding="utf-8")
        log.info("markdown -> %s", args.markdown)
    if not args.out and not args.markdown:
        print(report)

    for name, ok in (current.get("computable") or {}).items():
        if not ok:
            log.warning("not computable here: %s", name)
    if current["sp_per_fte"]["value"] is None:
        log.warning("SP/FTE not computed (%s) — pass --fte.", current["sp_per_fte"]["note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
