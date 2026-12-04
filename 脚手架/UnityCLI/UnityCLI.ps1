# Run the Unity CLI installed by Install-UnityCLI.ps1, even when PATH resolves unity to the Editor.
$cli = Join-Path $env:LOCALAPPDATA 'Unity\bin\unity.exe'
if (-not (Test-Path -LiteralPath $cli -PathType Leaf)) {
    [Console]::Error.WriteLine('Unity CLI is missing. Run Install-UnityCLI.ps1 from this directory.')
    exit 4
}
& $cli @args
exit $LASTEXITCODE
