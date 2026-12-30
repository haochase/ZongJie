$ErrorActionPreference = "Stop"

$repositoryRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..") -ErrorAction Stop).Path
Push-Location $repositoryRoot
try {
    python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }

    python -m py_compile `
        skills\zongjie\scripts\scan_git_repo.py `
        skills\zongjie\scripts\validate_report.py `
        skills\zongjie\scripts\save_checkpoint.py `
        skills\zongjie\scripts\rollup_checkpoints.py `
        skills\zongjie\scripts\scan_documents.py `
        skills\zongjie\scripts\discover_agent_chats.py `
        skills\zongjie\scripts\scan_workspace.py `
        skills\zongjie\scripts\curate_summary.py `
        skills\zongjie\scripts\render_share_card.py `
        skills\zongjie\scripts\demo.py `
        skills\zongjie\scripts\prepare_prompt.py
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }

    python skills\zongjie\scripts\scan_git_repo.py --help | Out-Null
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }

    git diff --check
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }

    $forbiddenArtifacts = @(
        (Join-Path $repositoryRoot "evals\opencode\replay-after-evidence-upgrade.jsonl"),
        (Join-Path $repositoryRoot ".eval-repos"),
        (Join-Path $repositoryRoot ".eval-repos-results")
    )
    foreach ($artifact in $forbiddenArtifacts) {
        if (Test-Path -LiteralPath $artifact) {
            throw "Release artifact must be removed before publication: $artifact"
        }
    }

    $publicDocs = git ls-files --cached --others --exclude-standard docs
    foreach ($docPath in $publicDocs) {
        if ($docPath -and $docPath -notmatch "^docs/(quickstart\.md|assets/)") {
            throw "Unexpected internal document under docs/: $docPath"
        }
    }

    Write-Output "Release checks passed"
}
finally {
    Pop-Location
}
