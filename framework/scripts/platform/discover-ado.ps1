#!/usr/bin/env pwsh
<#
.SYNOPSIS
  Read-only Azure DevOps CI discovery for the platform-prerequisites pre-flight.
  Reads the pipeline YAML for the service-connection + variable-group names and, when -Project
  (and -Repository) are given with an `az devops` login, enumerates the REAL CI state: existing
  pipeline definitions + last-run status, agent pools, and the protected branch's build-validation
  policy (is it present AND Required?). Never modifies anything.

.EXAMPLE
  ./discover-ado.ps1 -RepoRoot . -PipelineYaml pipelines/g3-container-deploy.yml
.EXAMPLE
  ./discover-ado.ps1 -RepoRoot . -Organization https://dev.azure.com/<org> -Project <proj> -Repository <repo> -ProtectedBranch main
#>
param(
  [Parameter(Mandatory = $true)] [string] $RepoRoot,
  [string] $PipelineYaml,
  [string] $Organization,               # e.g. https://dev.azure.com/<org> - enables live ADO enumeration
  [string] $Project,
  [string] $Repository,
  [string] $ProtectedBranch = "main"    # branch the build-validation policy must protect (B3)
)

$ErrorActionPreference = "Continue"
function info($t) { Write-Host "  [INFO] $t" }

Write-Host "=== Azure DevOps CI discovery (read-only) ==="

# Locate pipeline YAML(s)
$yamls = @()
if ($PipelineYaml) { $yamls = @(Join-Path $RepoRoot $PipelineYaml) }
else { $yamls = Get-ChildItem -Path $RepoRoot -Recurse -Include "*.yml", "*.yaml" -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match "pipeline|azure-pipelines|g1|g2|g3" } | Select-Object -ExpandProperty FullName }

if (-not $yamls) { info "No pipeline YAML found under $RepoRoot - confirm the pipeline path."; }

$allGroups = @()        # every variable group any pipeline YAML links (checked live below)
foreach ($y in $yamls) {
  if (-not (Test-Path $y)) { info "Not found: $y"; continue }
  Write-Host "`n--- $y ---"
  $text = Get-Content $y -Raw
  $sc = [regex]::Matches($text, "(?im)^\s*(serviceConnection|azureSubscription)\s*:\s*['""]?([^'""\r\n]+)") |
        ForEach-Object { $_.Groups[2].Value.Trim() } | Sort-Object -Unique
  $vg = [regex]::Matches($text, "(?im)^\s*-?\s*group\s*:\s*['""]?([^'""\s\r\n#]+)") |
        ForEach-Object { $_.Groups[1].Value.Trim() } | Sort-Object -Unique
  $allGroups += $vg
  # Finding 3: a pipeline that maps `adoPat: $(adoPat)` but links no variable group can never see the
  # secret stored in Library, and its preflight fails with UNSET SECRET VAR: adoPat.
  if ($text -match '(?m)^\s*adoPat\s*:\s*\$\(adoPat\)' -and -not $vg) {
    info "Maps adoPat but links NO variable group -> classify Missing: this pipeline cannot see the secret (Rex adds the link)."
  }
  if ($sc) { info "Service connection(s) referenced: $($sc -join ', ')" } else { info "No serviceConnection/azureSubscription reference found." }
  if ($vg) { info "Variable group(s) referenced: $($vg -join ', ')" } else { info "No variable groups referenced." }
}

Write-Host "`n--- Phase 0b.5: CI identity match ---"
info "The serviceConnection name above MUST match the ADO service connection name exactly."
if (Get-Command az -ErrorAction SilentlyContinue) {
  info "List ADO service connections (read-only, requires 'az devops' + login):"
  info '  az devops service-endpoint list --query "[].name" -o tsv'
} else {
  info "Verify in the ADO UI: Project Settings -> Service connections."
}

Write-Host "`n--- Agent pool inventory (advisory) ---"
# Answers "do we even have a fixed-egress agent?" (staticEgressPool). ADVISORY: regex cannot resolve
# template parameters or conditionals, so treat the YAML-derived view as a hint, not ground truth.
$poolRefs = @()
foreach ($y in $yamls) {
  if (-not (Test-Path $y)) { continue }
  $t = Get-Content $y -Raw
  if ($t -match "(?im)^\s*vmImage\s*:") { $poolRefs += "Microsoft-hosted (vmImage) referenced" }
  [regex]::Matches($t, "(?im)^\s*pool\s*:\s*[\r\n]+\s*name\s*:\s*['""]?([^'""\r\n]+)") |
    ForEach-Object { $poolRefs += "named pool: $($_.Groups[1].Value.Trim())" }
}
if ($poolRefs) { $poolRefs | Sort-Object -Unique | ForEach-Object { info "YAML (advisory): $_" } }
else { info "YAML (advisory): no explicit pool/vmImage found (may be set via template parameters)." }
if (Get-Command az -ErrorAction SilentlyContinue) {
  info "List agent pools (read-only; verify the pool schema for your CLI version):"
  info "  az pipelines pool list -o table"
} else {
  info "Verify in the ADO UI: Project Settings -> Agent pools."
}

# Common az args from the provided context. Splatted into every `az devops`-family call so the script
# never depends on `az devops configure --defaults` having been run.
$adoArgs = @()
if ($Organization) { $adoArgs += @("--organization", $Organization) }
if ($Project)      { $adoArgs += @("--project", $Project) }
$azOk = [bool](Get-Command az -ErrorAction SilentlyContinue)

Write-Host "`n--- Pipeline definitions + last run (C1) ---"
# Makes Rex starting-state-independent: what pipelines already exist here, and did the last run pass?
if ($azOk -and $Project) {
  $defs = az pipelines list @adoArgs -o json 2>$null | ConvertFrom-Json
  if ($defs) {
    foreach ($d in $defs) {
      info "pipeline: $($d.name) (id=$($d.id), folder=$($d.folder))"
      $runs = az pipelines runs list @adoArgs --pipeline-ids $d.id --top 1 -o json 2>$null | ConvertFrom-Json
      if ($runs) { info "  last run: status=$($runs[0].status) result=$($runs[0].result) @ $($runs[0].finishTime)" }
      else { info "  last run: none yet (or not queryable)" }
    }
  } else { info "No pipeline definitions found (or none queryable) - a first pipeline is part of onboarding." }
} else {
  info "Provide -Project (and run 'az login' + 'az devops') to enumerate pipeline definitions + last-run status. Manual:"
  info "  az pipelines list -o table   ;   az pipelines runs list --pipeline-ids <id> --top 1 -o table"
}

Write-Host "`n--- Branch policy on protected branch '$ProtectedBranch' (B3) ---"
# A gate that can be bypassed protects nothing: assert a build-validation policy exists AND is Required
# (isBlocking) on the protected branch. This is the source Lex's L1 report claims but today collects nothing.
if ($azOk -and $Project -and $Repository) {
  $repoObj = az repos show --repository $Repository @adoArgs -o json 2>$null | ConvertFrom-Json
  if ($repoObj) {
    $policies = az repos policy list @adoArgs --repository-id $repoObj.id --branch $ProtectedBranch -o json 2>$null | ConvertFrom-Json
    $bv = @($policies | Where-Object { $_.isEnabled -and $_.type.displayName -match "Build" })
    if ($bv.Count -gt 0) {
      $required = @($bv | Where-Object { $_.isBlocking })
      if ($required.Count -gt 0) { info "Build-validation policy PRESENT and REQUIRED (isBlocking) on '$ProtectedBranch' -> gates cannot be bypassed. OK." }
      else { info "Build-validation policy exists but is NOT Required (isBlocking=false) on '$ProtectedBranch' -> classify Blocked: it can be bypassed." }
    } else { info "NO build-validation policy on '$ProtectedBranch' -> classify Blocked: gates never run on PRs (Lex L1 source is empty until this exists)." }
  } else { info "Repository '$Repository' not found (or not queryable) - check -Repository / login." }
} else {
  info "Provide -Project -Repository (and 'az devops' login) to assert the branch policy. Manual:"
  info "  az repos policy list --branch $ProtectedBranch -o table   (look for a Build policy with isBlocking=true)"
}

Write-Host "`n--- Pipeline secrets: variable group + adoPat (finding 3) ---"
# Read-only. Answers: does each linked group exist, and does it hold `adoPat` as a SECRET? Secret values
# are never returned by the API and never printed. Pipeline permission on the group is checked by Rex
# (see rex-devops-buddy.md "Pipeline secrets"), or surfaces on the first run as a "Permit" prompt.
$groups = @($allGroups | Sort-Object -Unique)
if (-not $groups) {
  info "No variable group linked in any pipeline YAML -> classify Missing (the shipped pipelines link 'sdlc-pipeline-secrets')."
} elseif ($azOk -and $Project) {
  foreach ($g in $groups) {
    $found = az pipelines variable-group list --group-name $g @adoArgs -o json 2>$null | ConvertFrom-Json
    if (-not $found) { info "Variable group '$g' NOT FOUND -> classify Missing (Rex creates it)."; continue }
    $vars = $found[0].variables
    $pat = $null
    if ($vars) { $pat = $vars.PSObject.Properties | Where-Object { $_.Name -eq "adoPat" } | Select-Object -First 1 }
    if (-not $pat) { info "Group '$g' (id=$($found[0].id)) has NO adoPat -> classify Missing (the user adds the value)." }
    elseif (-not $pat.Value.isSecret) { info "Group '$g' has adoPat but NOT marked Secret -> classify Wrong-scope (mark it Secret)." }
    else { info "Group '$g' (id=$($found[0].id)) has adoPat as a Secret. OK." }
  }
} else {
  info "Provide -Project (and 'az devops' login) to check the group. Manual:"
  info "  az pipelines variable-group list --group-name <name> -o table   (adoPat present, Secret)"
}

Write-Host "`n=== End ADO discovery. Record matches/mismatches in the gate doc section 3. ==="
