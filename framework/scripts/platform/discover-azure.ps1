#!/usr/bin/env pwsh
<#
.SYNOPSIS
  Read-only Azure discovery for Rex's platform-prerequisites pre-flight.
  Validates EXISTENCE and PERMISSIONS-TO-CREATE. Never creates or modifies resources.

.DESCRIPTION
  Probes the resources in the Azure platform profile (RG, ACR, Key Vault, Container Apps env,
  Log Analytics, workload managed identities, RBAC) and runs can-I-create / can-I-assign checks.
  For each outbound endpoint a gate must call it also reads the LOCKDOWN SHAPE
  (publicNetworkAccess + IP allowlist) and, given -EgressIp, reconciles the CI pool's egress IP
  against that allowlist to pre-fill section 4b (existence + permission != reachability). The
  connection test itself stays out of read-only discovery (a probe pipeline confirms it).
  Paste the output into docs/ops/platform-prerequisites-{env}.md section 2 (and 4b).

.EXAMPLE
  ./discover-azure.ps1 -Subscription 00000000-... -ResourceGroup rg-app-dev -Acr myacr -KeyVault mykv -EgressIp 20.1.2.3
#>
param(
  [Parameter(Mandatory = $true)] [string] $Subscription,
  [Parameter(Mandatory = $true)] [string] $ResourceGroup,
  [string] $Acr,
  [string] $KeyVault,
  [string] $ContainerAppEnv,
  [string[]] $WorkloadIdentities = @(),
  [string] $EgressIp,                 # optional: the CI fixed-egress IP to reconcile against each allowlist (section 4b)
  [switch] $CheckLlm,                 # optional: read Azure OpenAI deployments (LLM/agentic projects)
  [string] $AzureOpenAIAccount        # optional: a specific Azure OpenAI account name
)

$ErrorActionPreference = "Continue"
function line($t) { Write-Host $t }
function ok($t)   { Write-Host "  [FOUND]   $t" }
function miss($t) { Write-Host "  [MISSING] $t" }
function info($t) { Write-Host "  [INFO]    $t" }

# can-I-create at a scope (read-only checkAccess). Extends the RG-only check to every resource the
# operator may need to provision, so the synopsis's "PERMISSIONS-TO-CREATE" is true past the RG (A4).
function canCreate($actionId, $scope, $label) {
  $can = az rest --method post `
    --url "https://management.azure.com$scope/providers/Microsoft.Authorization/checkAccess?api-version=2018-09-01-preview" `
    --body (@{ Actions = @(@{ Id = $actionId }) } | ConvertTo-Json -Depth 5) `
    -o json 2>$null
  if ($can -match '"accessDecision"\s*:\s*"Allowed"') { info "Operator CAN create $label (${actionId}: Allowed) -> classify Missing (creatable)" }
  else { info "Operator may NOT create $label -> classify Blocked (verify $actionId at $scope)" }
}

# Lockdown SHAPE of an outbound endpoint (section 4b). The two shapes need different fixes: an
# IP-allowlist gate is fixed by allowlisting the egress IP; a private-only endpoint is not (it needs a
# private route / in-network job). Given -EgressIp, reconcile the pool IP against the allowlist here.
function lockdown($label, $pna, $ipRules) {
  $rules = @($ipRules | Where-Object { $_ })
  if ($pna -and $pna -ieq "Disabled") {
    info "$label lockdown: PRIVATE-ONLY (publicNetworkAccess=Disabled) -> needs a private route / in-network job; an IP allowlist will NOT help. Section 4b: private-only."
  } elseif ($rules.Count -gt 0) {
    info "$label lockdown: IP-ALLOWLIST (publicNetworkAccess=$pna). Allowed: $($rules -join ', ')"
    if ($EgressIp) {
      if ($rules -contains $EgressIp) { info "  Egress IP $EgressIp IS on the allowlist -> reachable on the allowlist dimension." }
      else { info "  Egress IP $EgressIp is NOT on the allowlist -> classify Unreachable until it is added. Section 4b." }
    } else { info "  Pass -EgressIp <fixed-egress IP> to reconcile the CI pool IP against this allowlist." }
  } else {
    info "$label lockdown: OPEN (publicNetworkAccess=$pna, no IP rules) -> reachable from any egress. Confirm this is intended."
  }
}

# Runtime prerequisites (Phase 0a). If a prerequisite is missing, INSTALL it - do NOT edit
# this script to work around it (guardrail G-8).
line "=== Azure platform discovery (read-only) ==="
info "PowerShell: $($PSVersionTable.PSVersion) (pwsh 7+ recommended)"
if (-not (Get-Command az -ErrorAction SilentlyContinue)) {
  Write-Error "Azure CLI (az) not found. Install it and run 'az login', then retry. Do NOT edit this script."
  exit 1
}
az account set --subscription $Subscription 2>$null
$acct = az account show -o json 2>$null | ConvertFrom-Json
if ($acct) { info "Subscription: $($acct.name) ($($acct.id))" } else { Write-Error "Not logged in / no access to $Subscription"; exit 1 }
$signedIn = az ad signed-in-user show -o json 2>$null | ConvertFrom-Json
if ($signedIn) { info "Operator: $($signedIn.userPrincipalName)" }

line "`n--- Resource group ---"
$rg = az group show -n $ResourceGroup -o json 2>$null | ConvertFrom-Json
if ($rg) { ok "RG $ResourceGroup ($($rg.location))" }
else {
  miss "RG $ResourceGroup"
  # can-I-create check: resourceGroups/write at subscription scope
  $can = az rest --method post `
    --url "https://management.azure.com/subscriptions/$Subscription/providers/Microsoft.Authorization/checkAccess?api-version=2018-09-01-preview" `
    --body (@{ Actions = @(@{ Id = "Microsoft.Resources/subscriptions/resourceGroups/write" }) } | ConvertTo-Json -Depth 5) `
    -o json 2>$null
  if ($can -match '"accessDecision"\s*:\s*"Allowed"') { info "Operator CAN create the RG (resourceGroups/write: Allowed) -> classify Missing (creatable)" }
  else { info "Operator may NOT be able to create the RG -> classify Blocked (verify resourceGroups/write)" }
}

if ($Acr) {
  line "`n--- Azure Container Registry ---"
  $r = az acr show -n $Acr -o json 2>$null | ConvertFrom-Json
  if ($r) {
    ok "ACR $Acr (login=$($r.loginServer))"
    lockdown "ACR $Acr" $r.publicNetworkAccess (@($r.networkRuleSet.ipRules | ForEach-Object { $_.ipAddressOrRange }))
  } else {
    miss "ACR $Acr"
    canCreate "Microsoft.ContainerRegistry/registries/write" "/subscriptions/$Subscription/resourceGroups/$ResourceGroup" "ACR $Acr"
  }
}

if ($KeyVault) {
  line "`n--- Key Vault ---"
  $kv = az keyvault show -n $KeyVault -o json 2>$null | ConvertFrom-Json
  if ($kv) {
    ok "Key Vault $KeyVault"
    lockdown "Key Vault $KeyVault" $kv.properties.publicNetworkAccess (@($kv.properties.networkAcls.ipRules | ForEach-Object { $_.value }))
    $secrets = az keyvault secret list --vault-name $KeyVault --query "[].name" -o tsv 2>$null
    if ($secrets) { info "Secret names present:`n    $($secrets -replace "`n", "`n    ")" } else { info "No secrets readable (or none) - confirm the names your app expects." }
  } else {
    miss "Key Vault $KeyVault"
    canCreate "Microsoft.KeyVault/vaults/write" "/subscriptions/$Subscription/resourceGroups/$ResourceGroup" "Key Vault $KeyVault"
  }
}

if ($ContainerAppEnv) {
  line "`n--- Container Apps environment ---"
  $cae = az containerapp env show -g $ResourceGroup -n $ContainerAppEnv -o json 2>$null | ConvertFrom-Json
  if ($cae) {
    ok "CAE $ContainerAppEnv"
    if ($cae.properties.vnetConfiguration -and $cae.properties.vnetConfiguration.internal) {
      info "CAE $ContainerAppEnv ingress: INTERNAL vnet -> a gate reaching the staging URL needs an in-network job / private route. Section 4b (staging ingress): private-only."
    } else { info "CAE $ContainerAppEnv ingress: external -> staging URL reachable from any egress; confirm intended." }
  } else {
    miss "CAE $ContainerAppEnv"
    canCreate "Microsoft.App/managedEnvironments/write" "/subscriptions/$Subscription/resourceGroups/$ResourceGroup" "CAE $ContainerAppEnv"
  }
}

line "`n--- Workload managed identities ---"
if ($WorkloadIdentities.Count -eq 0) {
  $ids = az identity list -g $ResourceGroup --query "[].name" -o tsv 2>$null
  if ($ids) { info "User-assigned MIs in ${ResourceGroup}:`n    $($ids -replace "`n", "`n    ")" } else { info "No user-assigned MIs found in $ResourceGroup" }
} else {
  foreach ($mi in $WorkloadIdentities) {
    $m = az identity show -g $ResourceGroup -n $mi -o json 2>$null | ConvertFrom-Json
    if ($m) { ok "MI $mi (clientId=$($m.clientId))" } else { miss "MI $mi" }
  }
}

line "`n--- Can the pipeline identity assign workload RBAC? (the #1 G3 403 cause) ---"
info "Check whether the deploy identity holds Microsoft.Authorization/roleAssignments/write on the"
info "target scope (ACR/KV/RG). If NOT (typical on Global CIO subscriptions):"
info "  -> app Bicep must NOT contain roleAssignments; workload RBAC = platform/CDM or bootstrap."
info "Inspect existing assignments (read-only):"
info "  az role assignment list --scope <resource-id> -o table"

if ($CheckLlm) {
  line "`n--- LLM models (Azure OpenAI) - optional, agentic/LLM projects ---"
  $accounts = if ($AzureOpenAIAccount) { @($AzureOpenAIAccount) } else {
    az cognitiveservices account list -g $ResourceGroup --query "[?kind=='OpenAI'].name" -o tsv 2>$null
  }
  if (-not $accounts) { info "No Azure OpenAI accounts found in $ResourceGroup (or none queryable)." }
  foreach ($a in $accounts) {
    if (-not $a) { continue }
    ok "Azure OpenAI account: $a"
    $deps = az cognitiveservices account deployment list -g $ResourceGroup -n $a `
            --query "[].{model:properties.model.name, version:properties.model.version, sku:sku.name}" -o tsv 2>$null
    if ($deps) { info "Deployed models:`n    $($deps -replace "`n", "`n    ")" }
    else { info "No deployments readable on $a - confirm the models your design assumes are deployed." }
  }
}

line "`n=== End discovery. Classify each item Found / Missing / Wrong-scope / Blocked / Unreachable in the gate doc. ==="
