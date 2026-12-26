# SOL local credential loader | Windows PowerShell 5.1+ / PowerShell 7 on Windows
# Enter newly rotated credentials locally. Values pasted into chat are never imported.
[CmdletBinding()]
param(
  [ValidateSet('Setup','Load','Status','Remove')]
  [string]$Action='Setup'
)
$ErrorActionPreference='Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Windows DPAPI is required.' }

$VaultDir=Join-Path $env:LOCALAPPDATA 'SOL'
$VaultPath=Join-Path $VaultDir 'credentials.dpapi.json'
$SecretNames=@(
'ANONROUTER_API_KEY','APIINONE_API_KEY','APIINONE_DEFAULT_KEY','FREELLMAPI_API_KEY',
'OPENROUTER_API_KEY','OPENROUTER_API_KEY_ALT1','OPENROUTER_API_KEY_ALT2','OPENROUTER_API_KEY_2','OPENROUTER_API_KEY_3',
'GITHUB_TOKEN','GEMINI_API_KEY','GEMINI_API_KEY_ALT1','ANTHROPIC_API_KEY',
'OPENAI_API_KEY_3','OPENAI_LOCAL_PROXY_API_KEY','OPENMODEL_API_KEY','LITELLM_MASTER_KEY',
'MEM0_API_KEY','NGROK_AUTHTOKEN','AIPOWERGRID_API_KEY','FREEMODEL_API_KEY','ARTIFICIALANALYSIS_API_KEY',
'ORCA_API_KEY','OTARI_API_KEY','OTARI_API_KEY_2','AGENTROUTER_API_KEY','TINYFISH_API_KEY',
'OLLAMA_API_KEY','OLLAMA_API_KEY_2','GROQ_API_KEY','OPENCODE_API_KEY','API_GAMMA_KEY',
'AI_GATEWAY_API_KEY','FPT_API_KEY','ARUZE_API_KEY','MONID_API_KEY','MAINNET_API_KEY','TESTNET_API_KEY',
'POSTHOG_API_KEY','GITKRAKEN_API_KEY','GITLENS_API_KEY','HUGGINGFACE_TOKEN','DEEPSEEK_API_KEY',
'PORK_API_KEY','GOOGLE_CLOUD_API_KEY','GOOGLE_CLOUD_OAUTH_TOKEN','COMET_API_KEY'
)
$NonSecretConfig=[ordered]@{
  ANONROUTER_API_URL='https://api.anonrouter.ai/v1'
  APIINONE_API_URL='https://apiin.one/api/v1'
  OPENAI_API_BASE='http://127.0.0.1:20128/v1'
}

function Set-VaultAcl([string]$Path) {
  $identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
  & icacls.exe $Path '/inheritance:r' '/grant:r' "$($identity):(F)" | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'Failed to restrict the vault ACL to the current Windows user.' }
}
function Convert-SecureToPlain([Security.SecureString]$Value) {
  $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
  try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}

switch ($Action) {
  'Setup' {
    New-Item -ItemType Directory -Path $VaultDir -Force | Out-Null
    $vault=[ordered]@{schema='SOL_DPAPI_VAULT/1.1';created_local=(Get-Date).ToString('o');protection='DPAPI CurrentUser';secrets=[ordered]@{}}
    Write-Host 'Enter NEWLY ROTATED provider credentials only. Press Enter to skip a variable.' -ForegroundColor Yellow
    Write-Host 'Do NOT enter exposed chat values, ChatGPT session JWTs, cookies, or passwords.' -ForegroundColor Yellow
    foreach ($name in $SecretNames) {
      $value=Read-Host -Prompt $name -AsSecureString
      if ($value.Length -gt 0) { $vault.secrets[$name]=ConvertFrom-SecureString -SecureString $value }
    }
    $tmp="$VaultPath.tmp"
    [IO.File]::WriteAllText($tmp,($vault|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tmp -Destination $VaultPath -Force
    Set-VaultAcl -Path $VaultPath
    $readback=Get-Content -LiteralPath $VaultPath -Raw | ConvertFrom-Json
    if ($readback.schema -ne 'SOL_DPAPI_VAULT/1.1' -or $readback.secrets.PSObject.Properties.Count -ne $vault.secrets.Count) { throw 'Vault read-back mismatch.' }
    Write-Host ("VAULT_WRITE=TRUE; ENCRYPTED_ENTRIES={0}; READBACK=TRUE" -f $vault.secrets.Count) -ForegroundColor Green
  }
  'Load' {
    if (-not (Test-Path -LiteralPath $VaultPath)) { throw 'Vault not found. Run -Action Setup first.' }
    $vault=Get-Content -LiteralPath $VaultPath -Raw | ConvertFrom-Json
    if ($vault.schema -ne 'SOL_DPAPI_VAULT/1.1') { throw 'Unsupported vault schema.' }
    $loaded=0
    foreach ($prop in $vault.secrets.PSObject.Properties) {
      $secure=ConvertTo-SecureString -String ([string]$prop.Value)
      $plain=Convert-SecureToPlain $secure
      Set-Item -Path ("Env:{0}" -f $prop.Name) -Value $plain
      $plain=$null
      $loaded++
    }
    foreach ($item in $NonSecretConfig.GetEnumerator()) { Set-Item -Path ("Env:{0}" -f $item.Key) -Value $item.Value }
    $env:SOL_CREDENTIAL_VAULT=$VaultPath
    Write-Host ("LOADED={0} credentials and {1} endpoint settings into this PowerShell process only." -f $loaded,$NonSecretConfig.Count) -ForegroundColor Green
    Write-Host 'Start Model Router/Codex as a child process of this same shell.'
  }
  'Status' {
    if (-not (Test-Path -LiteralPath $VaultPath)) { Write-Host 'VAULT=NOT_FOUND'; break }
    $vault=Get-Content -LiteralPath $VaultPath -Raw | ConvertFrom-Json
    Write-Host ("VAULT=FOUND; ENTRIES={0}; PROTECTION={1}; SCHEMA={2}" -f $vault.secrets.PSObject.Properties.Count,$vault.protection,$vault.schema)
    Write-Host 'Secret values are never displayed.'
  }
  'Remove' {
    if (Test-Path -LiteralPath $VaultPath) { Remove-Item -LiteralPath $VaultPath -Force; Write-Host 'Encrypted vault removed; provider credentials are NOT revoked.' }
    else { Write-Host 'VAULT=NOT_FOUND' }
  }
}
