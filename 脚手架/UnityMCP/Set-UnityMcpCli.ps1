# Configure unity-mcp for this PowerShell session.
param(
    [ValidateRange(1, 65535)]
    [int]$Port = 8080,
    [string]$Instance
)

$env:UNITY_MCP_HOST = '127.0.0.1'
$env:UNITY_MCP_HTTP_PORT = [string]$Port
if ($PSBoundParameters.ContainsKey('Instance')) {
    $env:UNITY_MCP_INSTANCE = $Instance
}
