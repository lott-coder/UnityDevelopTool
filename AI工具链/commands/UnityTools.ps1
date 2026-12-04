# Run from Windows PowerShell 5.1 or PowerShell 7. Source and installed layouts share this launcher.
$ErrorActionPreference = 'Stop'
if ($args.Count -eq 0 -or $args[0] -in @('-h', '--help', 'help')) {
    Write-Output 'UnityTools.ps1 <install|doctor|archive|workflow|unity-test|perf|editor-lease> [options]'
    Write-Output 'Add --help to see the arguments of a command.'
    exit 0
}

$command = $args[0]
$rest = @($args | Select-Object -Skip 1)
$installed = (Split-Path -Leaf $PSScriptRoot) -eq '.unity-tools'
$aiRoot = Split-Path -Parent $PSScriptRoot
$releaseRoot = if ($installed) { $PSScriptRoot } else { Split-Path -Parent $aiRoot }
$installerRoot = if ($installed) { Join-Path $aiRoot 'UnityDevelopTool~' } else { $releaseRoot }
$scaffold = Join-Path $releaseRoot '脚手架'
$prefix = @()
if ($installed -and $command -in @('install', 'doctor')) { $prefix = @('--project', $aiRoot) }
switch -CaseSensitive ($command) {
    'install' { $script = Join-Path $installerRoot 'Install-Codex.py' }
    'doctor' { $script = Join-Path $installerRoot 'Install-Codex.py'; $prefix += '--doctor' }
    'archive' {
        $script = Join-Path $PSScriptRoot 'task.py'
        if (-not $installed) { $script = Join-Path $aiRoot '归档/task.py' }
        $prefix = @('archive')
    }
    'workflow' {
        $skillRoot = if ($installed) { Join-Path $aiRoot '.agents/skills' } else { Join-Path $aiRoot 'skills' }
        $script = Join-Path $skillRoot 'unity-workflow/scripts/workflow.py'
    }
    'unity-test' { $script = Join-Path $scaffold '验收/run_unity_tests.py' }
    'perf' { $script = Join-Path $scaffold '性能基准/perf.py' }
    'editor-lease' { $script = if ($installed) { Join-Path $PSScriptRoot 'editor_lease.py' } else { Join-Path $aiRoot 'mcp-lock/editor_lease.py' } }
    default { throw "Unknown command: $command" }
}
if (-not (Test-Path -LiteralPath $script -PathType Leaf)) { throw "Use the toolkit root launcher for $command." }
$candidates = @()
if ($env:UNITYTOOLS_PYTHON) { $candidates = @($env:UNITYTOOLS_PYTHON) } else {
    $candidates += @(Get-Command py,python3,python -CommandType Application -ErrorAction SilentlyContinue | ForEach-Object Source)
    if ($env:USERPROFILE) {
        $candidates += Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    }
}
foreach ($exe in $candidates) {
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { continue }
    $pyArgs = @()
    if ((Split-Path -Leaf $exe) -eq 'py.exe') { $pyArgs = @('-3') }
    & $exe @pyArgs -c 'import sys; sys.exit(int(sys.version_info < (3, 8)))' 2>$null
    if ($LASTEXITCODE -ne 0) { continue }
    if ($command -eq 'archive' -and $MyInvocation.ExpectingInput -and $rest -contains '-') {
        $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
        $input | & $exe @pyArgs -X utf8 -B $script @prefix @rest
    } else {
        & $exe @pyArgs -X utf8 -B $script @prefix @rest
    }
    exit $LASTEXITCODE
}
throw 'Python 3.8+ required. Set UNITYTOOLS_PYTHON to the absolute interpreter path.'
