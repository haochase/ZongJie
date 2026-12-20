param(
    [ValidateSet("codex", "opencode")]
    [string]$TargetHost = "codex",
    [string]$ProjectPath = (Get-Location).Path
)

$project = (Resolve-Path -LiteralPath $ProjectPath -ErrorAction Stop).Path
$skillSource = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\skills\zongjie") -ErrorAction Stop).Path
$hostDirectory = if ($TargetHost -eq "codex") { ".agents\skills" } else { ".opencode\skills" }
$targetParent = Join-Path $project $hostDirectory
$target = Join-Path $targetParent "zongjie"

New-Item -ItemType Directory -Force -Path $targetParent | Out-Null
if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
}
Copy-Item -LiteralPath $skillSource -Destination $target -Recurse -Force

Write-Output "Installed zongjie for $TargetHost"
Write-Output "Project: $project"
Write-Output "Skill: $target"
