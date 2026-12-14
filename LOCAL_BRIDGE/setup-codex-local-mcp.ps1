[CmdletBinding()]
param(
    [string]$ServerName = "desktop-commander-sol-local"
)

$ErrorActionPreference = "Stop"

function Get-RequiredCommand {
    param([Parameter(Mandatory = $true)][string]$Name)
    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $command) {
        throw "PREREQUISITE_MISSING:$Name"
    }
    return $command
}

function Get-CodexMcpList {
    param([Parameter(Mandatory = $true)][string]$CodexPath)
    $output = & $CodexPath mcp list 2>&1
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw "CODEX_MCP_LIST_FAILED:$exitCode"
    }
    return ($output | Out-String)
}

$codex = Get-RequiredCommand -Name "codex"
$node = Get-RequiredCommand -Name "node"
$npx = Get-RequiredCommand -Name "npx"

$nodeVersionText = (& $node.Source --version 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0) {
    throw "NODE_VERSION_PROBE_FAILED"
}
$nodeVersion = $null
try {
    $nodeVersion = [version]($nodeVersionText -replace '^[vV]', '')
} catch {
    throw "NODE_VERSION_UNPARSEABLE:$nodeVersionText"
}
if ($nodeVersion -lt [version]"22.12.0") {
    throw "NODE_VERSION_TOO_OLD:require>=22.12.0;found=$nodeVersionText"
}

$before = Get-CodexMcpList -CodexPath $codex.Source
$existing = $before -match [regex]::Escape($ServerName)
$action = "EXISTING_ENTRY_RETAINED"

if (-not $existing) {
    & $codex.Source mcp add $ServerName -- npx -y "@wonderwhy-er/desktop-commander@latest" 2>&1 |
        ForEach-Object { Write-Output $_ }
    $addExitCode = $LASTEXITCODE
    if ($addExitCode -ne 0) {
        throw "CODEX_MCP_ADD_FAILED:$addExitCode"
    }
    $action = "ENTRY_ADDED"
}

$after = Get-CodexMcpList -CodexPath $codex.Source
if ($after -notmatch [regex]::Escape($ServerName)) {
    throw "CODEX_MCP_READBACK_MISSING:$ServerName"
}

$configPath = Join-Path (Join-Path $HOME ".codex") "config.toml"
if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
    throw "CODEX_CONFIG_FILE_NOT_FOUND_AFTER_ADD"
}
$configHash = (Get-FileHash -LiteralPath $configPath -Algorithm SHA256).Hash.ToLowerInvariant()
$sha256 = [Security.Cryptography.SHA256]::Create()
try {
    $listBytes = [Text.Encoding]::UTF8.GetBytes($after)
    $listHash = ([BitConverter]::ToString($sha256.ComputeHash($listBytes))).Replace("-", "").ToLowerInvariant()
} finally {
    $sha256.Dispose()
}

$receiptDirectory = Join-Path $env:LOCALAPPDATA "GGDV\pc-access"
New-Item -ItemType Directory -Path $receiptDirectory -Force | Out-Null
$receiptPath = Join-Path $receiptDirectory "CODEX_LOCAL_MCP_INSTALL_READBACK.json"
$tempPath = $receiptPath + ".tmp"

$receipt = [ordered]@{
    schema = "GGDV_CODEX_LOCAL_MCP_INSTALL_READBACK/1.0"
    observed_at = (Get-Date).ToString("o")
    computer_name = $env:COMPUTERNAME
    user_name = $env:USERNAME
    codex_executable = $codex.Source
    node_version = $nodeVersionText
    npx_executable = $npx.Source
    server_name = $ServerName
    server_command = "npx"
    server_arguments = @("-y", "@wonderwhy-er/desktop-commander@latest")
    action = $action
    config_path = $configPath
    config_sha256 = $configHash
    codex_mcp_list_sha256 = $listHash
    config_readback = "SERVER_NAME_PRESENT_IN_CODEX_MCP_LIST"
    runtime_probe = "NOT_PERFORMED_BY_INSTALLER"
    status = "CONFIGURED_READBACK_PASS_RUNTIME_NOT_YET_PROBED"
    safety = @{
        existing_servers_overwritten = $false
        credentials_read_or_written = $false
        administrator_elevation_requested = $false
        host_files_changed_by_installer = @($configPath, $receiptPath)
    }
}
$json = $receipt | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($tempPath, $json + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
Move-Item -LiteralPath $tempPath -Destination $receiptPath -Force

Write-Output $json
Write-Output "LOCAL_RECEIPT=$receiptPath"
