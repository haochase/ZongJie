$ErrorActionPreference = "Stop"

$repositoryRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..") -ErrorAction Stop).Path
$previousConsoleEncoding = [Console]::OutputEncoding
$previousOutputEncoding = $OutputEncoding
$previousPythonUtf8 = $env:PYTHONUTF8
Push-Location $repositoryRoot
try {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [Console]::OutputEncoding = $utf8NoBom
    $OutputEncoding = $utf8NoBom
    $env:PYTHONUTF8 = "1"

    $requiredFiles = @(
        "README.md",
        "docs\quickstart.md",
        "examples\quickstart\input.md",
        "examples\quickstart\output.md",
        "skills\zongjie\scripts\demo.py",
        "skills\zongjie\scripts\discover_agent_chats.py",
        "skills\zongjie\scripts\scan_workspace.py",
        "skills\zongjie\scripts\curate_summary.py",
        "skills\zongjie\scripts\prepare_prompt.py",
        "skills\zongjie\references\style-guide.md",
        "skills\zongjie\references\modes\annual-report.md",
        "skills\zongjie\references\modes\weekly.md",
        "skills\zongjie\references\modes\retrospective.md",
        "skills\zongjie\references\modes\portfolio.md",
        "skills\zongjie\references\modes\share.md",
        ".github\workflows\checks.yml"
    )
    foreach ($relativePath in $requiredFiles) {
        if (-not (Test-Path -LiteralPath $relativePath)) {
            throw "Acceptance artifact is missing: $relativePath"
        }
    }

    python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $evidencePreview = python skills\zongjie\scripts\demo.py | Out-String
    if ($evidencePreview -notmatch "EVIDENCE_REVIEW_REQUIRED" -or
        $evidencePreview -match "# 本周工作总结") {
        throw "Demo evidence stage did not stop at the review gate"
    }

    $confirmedPreview = python skills\zongjie\scripts\demo.py --confirmed | Out-String
    if ($confirmedPreview -notmatch "# 本周工作总结" -or
        $confirmedPreview -notmatch "仍需确认") {
        throw "Demo confirmed stage did not produce the compact report contract"
    }

    $promptPreview = python skills\zongjie\scripts\prepare_prompt.py --repo $repositoryRoot --mode weekly | Out-String
    if ($promptPreview -notmatch 'EVIDENCE_REVIEW_REQUIRED' -or
        $promptPreview -notmatch '模式：`weekly`') {
        throw "Cross-host prompt packet did not include the evidence gate and mode contract"
    }

    $documentPrompt = python skills\zongjie\scripts\prepare_prompt.py --root examples\quickstart --pattern "**/*.md" --mode portfolio | Out-String
    if ($documentPrompt -notmatch "source: Markdown/TXT 文档" -or
        $documentPrompt -notmatch '模式：`portfolio`') {
        throw "Document-only cross-host prompt packet did not include the source type and mode contract"
    }

    $annualPrompt = python skills\zongjie\scripts\prepare_prompt.py --workspace $repositoryRoot --mode annual-report --style "管理述职风" | Out-String
    if ($annualPrompt -notmatch "EVIDENCE_REVIEW_REQUIRED" -or
        $annualPrompt -notmatch '模式：`annual-report`' -or
        $annualPrompt -notmatch "分模块候选工作摘要") {
        throw "Workspace annual-report prompt packet did not include module grouping and evidence gate"
    }

    $candidatePublicPaths = @(
        git ls-tree -r --name-only HEAD
        git ls-files --cached --others --exclude-standard
    ) | Sort-Object -Unique
    $allowedRootMarkdown = @("README.md", "CONTRIBUTING.md", "SECURITY.md", "RELEASE-CHECKLIST.md")
    foreach ($candidate in $candidatePublicPaths) {
        if ($candidate -match "^[^/]+\.md$" -and ($allowedRootMarkdown -notcontains $candidate)) {
            throw "Unexpected root markdown document in public tree: $candidate"
        }
        if ($candidate -match "^docs/" -and $candidate -notmatch "^docs/(quickstart\.md|assets/)") {
            throw "Unexpected internal document under docs/ in public tree: $candidate"
        }
    }

    git diff --check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Output "ACCEPTANCE_OK"
    Write-Output "Functional tests, demo gates, mode contracts, privacy boundaries, and public-tree exclusions passed."
}
finally {
    [Console]::OutputEncoding = $previousConsoleEncoding
    $OutputEncoding = $previousOutputEncoding
    $env:PYTHONUTF8 = $previousPythonUtf8
    Pop-Location
}
