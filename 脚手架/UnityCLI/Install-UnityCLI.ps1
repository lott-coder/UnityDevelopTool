# Install the tested Windows x64 Unity CLI in its standard per-user location.
$ErrorActionPreference = 'Stop'
$version = '1.0.0'
$sha256 = '1bca103f1daa94534e0232474b6b7e18f1c132d8a5868e20c71a649e92507c73'
$uri = "https://public-cdn.cloud.unity3d.com/hub/prod/cli/$version/unity-windows-x64.exe"
$dir = Join-Path $env:LOCALAPPDATA 'Unity\bin'
$cli = Join-Path $dir 'unity.exe'

if (Test-Path -LiteralPath $cli) {
    if ((Get-FileHash -LiteralPath $cli -Algorithm SHA256).Hash -ne $sha256) {
        throw "A different CLI already exists at $cli. Check its version before choosing an update."
    }
    Write-Output "Unity CLI $version is installed at $cli"
    return
}

[IO.Directory]::CreateDirectory($dir) | Out-Null
$download = Join-Path $dir ([IO.Path]::GetRandomFileName())
try {
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing -Uri $uri -OutFile $download
    if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $sha256) {
        throw "Unity CLI $version download did not match the expected SHA-256."
    }
    try {
        [IO.File]::Move($download, $cli)
    } catch [IO.IOException] {
        # Another installer may have published the verified binary first.
        if (-not (Test-Path -LiteralPath $cli -PathType Leaf) -or
            (Get-FileHash -LiteralPath $cli -Algorithm SHA256).Hash -ne $sha256) { throw }
    }
    Write-Output "Installed Unity CLI $version at $cli"
} finally {
    if (Test-Path -LiteralPath $download) { Remove-Item -LiteralPath $download -Force }
}
