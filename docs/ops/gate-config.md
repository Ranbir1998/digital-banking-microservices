# Gate configuration

**Active profile:** the default (minimal) profile — nothing was changed at setup.

This is the **minimal working setup**: G1 (tests + secrets) + G2 (lint/types + spec) + the
G3-Static security tier (SAST + SCA) run on every PR, so the security gate can block a merge.
The G3-Deploy tier is off until you have a container registry and a deployed environment.
**You do not need to change anything to start, and you never edit pipeline YAML.** Rex applies
these values to your pipeline when he wires the CI (your `azure-pipelines.yml` is a copy of
`azure-pipelines.root.yml`; each value below becomes that parameter's `default:`). To change a
choice later, edit it here and ask Rex: *"Rex, apply docs/ops/gate-config.md"*.
See `framework/TOOLING-BOM.md §1a` (gate structure) and `agent.md §12.5` (tool choices).

## 1. Root pipeline parameters (active)

Root declares and forwards each of these; Rex sets them in `azure-pipelines.yml`:

```yaml
onboardingMode: false   # mirrors agent.md §12.10 gate_onboarding_mode
runG3: true
g3StageCondition: "succeeded()"
runG3Deploy: false
secretScanner: gitleaks
```

## 2. Optional Level-O tools (off by default — uncomment to enable)

A line with no `#` is ENABLED (chosen at setup); a `#`-commented line is available but off.

### Root parameters (add to the block above)
```yaml
# enableBandit: true    # Bandit (Python-depth SAST)
# enableIacScan: true    # Trivy config (IaC misconfiguration — advisory)
```

### Pipeline variables (set by Rex on the ADO pipeline — not in YAML)
```yaml
# EnableSpectral: true    # Spectral (OpenAPI lint)
# EnableSchemathesis: true    # Schemathesis (API contract)
# EnableSonarQube: true    # SonarQube CB (quality trend)
```

### Wire per the BoM (no single toggle — see the BoM section cited)
- [ ] Dependency-Check — see TOOLING-BOM.md §4.3 (needs nvdApiKey)
- [ ] ADS Code Security — see TOOLING-BOM.md §4.3

## 3. Enabling the G3-Deploy tier later

When you have a container registry and a deployed environment, set `runG3Deploy: true`
above and add these as **pipeline variables** for the target environment (NOT parameters —
they are per-environment, like `stagingUrl`, and `preflight.py` checks for them here):

```yaml
# containerRegistry: <your-registry>            # e.g. myacr.azurecr.io
# imageName: <your-image>                       # e.g. myapp
# dockerRegistryServiceConnection: <name>       # the Docker Registry service connection
# stagingUrl: <https://your-staging-url>        # where ZAP / E2E / smoke run
#
# Job switches — set EACH to true or false (preflight fails on an unset one):
# HasUI: true|false                             # E2E (Playwright) against stagingUrl
# HasPerfSLO: true|false                        # load / perf (JMeter) — needs perf/*.jmx
# HasRunningApp: true|false                     # DAST (OWASP ZAP baseline)
```

Build-shape inputs (`dockerfilePath`, `buildContext`, `containerPort`) are root parameters
with sensible defaults — override them in block 1 only if your build differs.

When the deploy tier runs is the root parameter `g3DeployStageCondition` (empty = the same as
`g3StageCondition`). It never runs on a pull request, whatever you set. While G3-Static is
still red during brownfield onboarding, you can run it anyway with
`g3DeployStageCondition: "in(dependencies.G3_Static.result, 'Succeeded', 'SucceededWithIssues', 'Failed')"`.

