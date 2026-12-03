# sdlc-check-platform-prerequisites — reference: the preflight guard and switching G3-Deploy on

> Part of the `sdlc-check-platform-prerequisites` skill. Read it before setting `runG3Deploy: true`, or
> when `preflight.py` fails the build on the gate doc.

## The guard (shipped)

The guard runs the gates/provisioning/deploy **only if** the environment's gate doc exists, is `go`,
and the CI identity matches (Phase 0b.5). This is **shipped and enforced**, not a project pattern:
`framework/pipelines/scripts/preflight.py` (the first root pipeline stage) reads the gate doc for the
`targetEnv` variable and **fails the build** when:

```
docs/ops/platform-prerequisites-{targetEnv}.md is missing
  OR its gate_status != go            (blocked / unreachable / unknown all block)
  OR its ci_identity != the pipeline's ciIdentity variable
```

Set `targetEnv` and `ciIdentity` as pipeline variables (agent.md §12.9 / §12.14). **With G3-Deploy on,
the check always applies** — `targetEnv` defaults to `dev` — so the deploy tier cannot run before this
pre-flight has written its gate doc at `go`. With G3-Deploy off and `targetEnv` unset, it is skipped. The gate doc's
`gate_status:` and `ci_identity:` YAML keys are the machine-read fields — see the template's front
block. No project-side guard to write; the enforcement is the same for every project.

## Before switching G3-Deploy on

Rex does all of this **before** setting `runG3Deploy: true`, in this order:

1. **Run this pre-flight for the environment** and write `docs/ops/platform-prerequisites-<env>.md` from
   `framework/templates/platform-prerequisites.md` — gap matrix, `gate_status`, `ci_identity`. It must be
   `go`. Never report "pre-flight passed" without this file: preflight fails the run without it.
2. **Plan the deploy tier from the project's structure** — `agent.md §12.15` components and the
   Dockerfiles in the repo — not from the template's defaults: the primary image (the app ZAP and E2E
   test) plus one `g3AdditionalImages` entry per other image, all in the one G3_Deploy stage. Never
   edit `framework/pipelines/*` or add build-and-push-only stages.
3. **Set the pipeline variables:** `containerRegistry`, `imageName`, `dockerRegistryServiceConnection`
   and **`stagingUrl`** — the URL ZAP and E2E test; nothing else tells the tier where the app runs.
4. **Set the three job switches**, each to `true` or `false` (preflight refuses them unset):
   `HasUI` (E2E / Playwright), `HasPerfSLO` (JMeter), `HasRunningApp` (ZAP).
5. Then set `runG3Deploy: true` and confirm one run.
