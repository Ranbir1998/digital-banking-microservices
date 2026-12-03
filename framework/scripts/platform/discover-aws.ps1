#!/usr/bin/env pwsh
<#
.SYNOPSIS
  STUB - read-only AWS discovery for the platform-prerequisites pre-flight.
  Fill in when a team adopts AWS. Must stay read-only (describe/list/simulate only).

.NOTES
  Implement the same two checks per resource as discover-azure.ps1:
    1. Does it exist?  2. If not, can the operator/pipeline role create or assign it?
  Suggested read-only commands:
    aws sts get-caller-identity
    aws ecr describe-repositories --repository-names <name>
    aws secretsmanager list-secrets   /   aws ssm describe-parameters
    aws ecs describe-clusters         /   aws eks describe-cluster --name <name>
    aws logs describe-log-groups
    aws iam get-role --role-name <workload-role>
    # can-I checks (no changes made):
    aws iam simulate-principal-policy --policy-source-arn <pipeline-role-arn> \
        --action-names iam:CreateRole iam:AttachRolePolicy iam:PassRole
#>
param(
  [Parameter(Mandatory = $true)] [string] $Region,
  [string] $EcrRepo,
  [string] $WorkloadRoleArn,
  [string] $PipelineRoleArn
)
Write-Host "discover-aws.ps1 is a STUB - see framework/skills/platform-profiles/aws.md to complete it."
Write-Host "Region=$Region EcrRepo=$EcrRepo WorkloadRoleArn=$WorkloadRoleArn PipelineRoleArn=$PipelineRoleArn"
exit 0
