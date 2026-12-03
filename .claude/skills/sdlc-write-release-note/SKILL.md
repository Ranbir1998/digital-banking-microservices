---
name: sdlc-write-release-note
description: >-
  Writes the release note from merged spec IDs (rollback, scan results, SBOM) and runs the release
  ADO sync. Use when merged PRs await a release, a release tag is cut, before prod sign-off, or for
  a hotfix.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "rex"
  phase: "05"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-write-release-note — Release note from merged spec IDs

> Traceability requirement: every prod artefact links back to spec IDs. A release note generated from
> commit messages only (without spec IDs) is an anti-pattern; a release without a rollback section is
> not signed off. Rex drafts it; the Release Manager approves prod — Rex never does.

## Rules that always apply

- Build the note from merged spec IDs — never from commit messages alone.
- Rollback must be concrete (exact action, data migration, time): refuse "roll back as needed", and never sign off a release without it.
- Scan results come from the G3 run, never from memory. High / Critical blocks promotion; a licence block needs legal sign-off and an ADR-linked `§12.11` waiver — never a PR waiver.
- Prod approval is the Release Manager's, even for a hotfix: Rex never approves it.
- At the release tag, set each included Story `implemented → merged` with its ADO sync and `ado_sync_log` entry; a Story not yet `implemented` is flagged to Cody, not set by you.
- Commit and push the note only after the user approves.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   this release note (inputs, an existing note or the pipeline's draft, the effort estimate, a 2–4 line
   confirmation). Ready here = the "Inputs to read", the G3 run included.
   **NEXT:** step 2.
2. **Skeleton.** "Steps" 1: the script, or the pipeline's `release-notes` artifact.
   **NEXT:** step 3.
3. **Fill.** "Steps" 2–4: read `assets/release-note.md` now; a hotfix, or unsure how concrete Rollback
   must be: read `references/example-hotfix-release.md` too.
   **NEXT:** step 4.
4. **Version, tag and statuses.** "Steps" 5–6; for the status change, load `sdlc-hand-off` ("Who changes
   each spec status").
   **NEXT:** step 5.
5. **Hand over.** The file: "Where the file goes". After the user approves: load `sdlc-sync-artifacts`
   and follow it, with the "Commit message" (sub-agent: return the file path and the open questions
   instead). Then offer the note to the Release Manager for the prod go.
   **NEXT:** done — end with a next-step suggestion to the user.

## When to use

- Gates are enforced and merged PRs are waiting for a release (Rex's journey stage 5 · Release).
- A release branch or release tag is cut, or G3 ran on merge (the G3-Static pipeline's
  "Draft release note" step already produced a skeleton artifact).
- A hotfix release (`hotfix/<slug>`) — it still gets a post-hoc spec and its own release note.
- Before giving the prod go to the Release Manager, or when the user asks for "release notes" or "the
  release manifest".

## Inputs to read

1. The merged PRs since the last release tag, and the linked spec ID of each (US-####, occasionally
   TS-####).
2. For each spec ID, the spec file **and** the ADO work item via the ado MCP: the one-line `summary`,
   the `spec_sync_log` entries since the last release, `dependencies` (feature flags, predecessor work
   items), and the `definition_of_done` rollback line.
3. The G3 run: scan results (the normalised `*-gate-findings.json` files), the SBOM, the pipeline run
   link and the commit SHA built.
4. The environment matrix and approvers (`agent.md §12.9`).

## Steps

1. **Generate the skeleton** from git — the shipped script reads the merged spec IDs and, with
   `--include-scan-results`, folds in the G3 gate outcomes:
   ```bash
   python framework/pipelines/scripts/release-note.py --output docs/releases/<yyyy-mm-dd>-<rev>.md \
     --include-scan-results [--findings-dir .] [--range <last-tag>..HEAD]
   ```
   It is a report, not a gate (exit 0). If the pipeline already published the `release-notes`
   artifact, start from that instead.
2. **Fill the template** — [assets/release-note.md](assets/release-note.md); read it every time you
   write a release note. Sections: Specs included · Behaviour changes · Risk · Rollback · Scan results ·
   SBOM link. **Group the specs by parent Feature** for narrative clarity (e.g. "Identity Modernization —
   3 stories").
3. **Rollback is mandatory and concrete.** Name the exact action (disable flag `auth.sso_v2`, redeploy
   `2026-05-08-r1`), whether there is a data migration, and the estimated rollback time. Refuse a generic
   "roll back as needed". Verify the previous build artefact exists in the registry; for schema/state
   changes, verify a rehearsal happened in the test environment (pipeline artefact or QA sign-off).
4. **Scan results** come from the G3 run, not from memory: SAST (Opengrep), OSS dependency + licence
   (osv-scanner), OWASP ZAP, container scan (grype), secret scan (gitleaks, in G1). Any **High** or
   **Critical** finding blocks promotion; **Medium** requires an Architect waiver tied to an ADR.
   Licence violations (copyleft or unknown licence outside policy) **block**, and no PR can waive them:
   lifting one needs legal sign-off and an ADR-linked `agent.md §12.11` waiver. Attach the SBOM (SPDX
   or CycloneDX).
5. **Version and tag.** Calver `yyyy.mm.<rev>` for services; SemVer for libraries. Container images are
   tagged with both the version and the commit SHA. Create the release tag in Git.
6. **Status + ADO sync at the release** (ado MCP) — Rex owns Story `implemented → merged`, when the
   release that contains it ships (the `sdlc-hand-off` skill, "Who changes each spec status"). Before
   tagging, check that every included Story is `implemented` — Cody sets that (status line, "Spec:
   Implemented", `ado_sync_log`) after the story's PR merges; one that isn't is flagged to Cody, not
   set by you. On release-tag creation set each Story's status line to `merged`, set the ADO work item to
   "Spec: Merged", append the release-note link to it as a comment, and add the `ado_sync_log` entry on
   each spec file.
7. **Commit and push** the release note after the user approves (the `sdlc-sync-artifacts` skill).
   A worked hotfix example: [references/example-hotfix-release.md](references/example-hotfix-release.md)
   — read it for a hotfix, or when unsure how concrete Risk and Rollback must be.

## Where the file goes

`docs/releases/<yyyy-mm-dd>-<rev>.md` — one per release (a hotfix is its own release:
`docs/releases/2026-05-09-r2.md`). The pipeline-generated draft is named after the build
(`docs/releases/<build-id>.md`); the committed note uses the release name.

## Commit message

`<type>(<scope>): <SPEC-ID> <summary>` (`agent.md §9`). A release note spans several specs: cite the
release's tracking Task (`TS-####`) when the team has one; otherwise the spec the release is for (for a
hotfix, its post-hoc spec):

```
docs(release): US-1299 release 2026-05-09-r2 notes (hotfix)

Refs: ADO/US-1299
```

## Anti-patterns

- Releasing without a rollback section.
- Skipping G3 on a "small" change.
- Disabling a scanner in CI without an ADR.
- Promoting to prod without manual approver — even for hotfixes (post-hoc approval doesn't count).
- Release notes generated from commit messages only (without spec IDs).
