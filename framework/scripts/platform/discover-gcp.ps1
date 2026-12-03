#!/usr/bin/env pwsh
<#
.SYNOPSIS
  STUB - read-only GCP discovery for the platform-prerequisites pre-flight.
  Fill in when a team adopts GCP. Must stay read-only (describe/list/test-iam-permissions only).

.NOTES
  Implement the same two checks per resource as discover-azure.ps1:
    1. Does it exist?  2. If not, can the operator/pipeline identity create or bind it?
  Suggested read-only commands:
    gcloud config get-value project
    gcloud artifacts repositories describe <repo> --location <region>
    gcloud secrets list
    gcloud run services list   /   gcloud container clusters list
    gcloud logging logs list
    gcloud iam service-accounts describe <workload-sa-email>
    # can-I checks (no changes made):
    gcloud projects test-iam-permissions <project> \
        --permissions resourcemanager.projects.setIamPolicy,iam.serviceAccounts.actAs
#>
param(
  [Parameter(Mandatory = $true)] [string] $Project,
  [string] $Region,
  [string] $ArtifactRepo,
  [string] $WorkloadServiceAccount
)
Write-Host "discover-gcp.ps1 is a STUB - see framework/skills/platform-profiles/gcp.md to complete it."
Write-Host "Project=$Project Region=$Region ArtifactRepo=$ArtifactRepo WorkloadSA=$WorkloadServiceAccount"
exit 0
