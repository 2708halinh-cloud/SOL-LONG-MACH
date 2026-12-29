[CmdletBinding()]
param(
    [string[]]$CandidateRoots = @(
        "\Agents_Local",
        (Join-Path $env:USERPROFILE "Agents_Local"),
        "D:\Agents_Local",
        "D:\Model",
        (Join-Path $env:USERPROFILE ".codex"),
        (Join-Path $env:USERPROFILE ".agents"),
        (Join-Path $env:USERPROFILE ".gemini"),
        (Join-Path $env:USERPROFILE ".vscode\extensions"),
        (Join-Path $env:APPDATA "OpenAI"),
        (Join-Path $env:APPDATA "Google"),
        (Join-Path $env:APPDATA "Code"),
        (Join-Path $env:APPDATA "Microsoft"),
        (Join-Path $env:APPDATA "Mozilla\Firefox\Profiles"),
        (Join-Path $env:APPDATA "Opera Software"),
        (Join-Path $env:LOCALAPPDATA "OpenAI"),
        (Join-Path $env:LOCALAPPDATA "Google"),
        (Join-Path $env:LOCALAPPDATA "Microsoft"),
        (Join-Path $env:LOCALAPPDATA "Programs\Microsoft VS Code"),
        (Join-Path $env:LOCALAPPDATA "Antigravity"),
        (Join-Path $env:LOCALAPPDATA "Google\Chrome\User Data"),
        (Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data"),
        (Join-Path $env:LOCALAPPDATA "BraveSoftware\Brave-Browser\User Data"),
        (Join-Path $env:LOCALAPPDATA "Vivaldi\User Data"),
        (Join-Path $env:LOCALAPPDATA "Opera Software"),
        (Join-Path $env:LOCALAPPDATA "Cursor\User")
    ),
    [ValidateRange(1,20)][int]$MaxDepth = 6,
    [ValidateRange(1,4096)][int]$HashThresholdMB = 64,
    [switch]$HashAllFiles,
    [switch]$IncludeCacheTrees,
    [string]$OutputPath = (Join-Path (Get-Location) ("HOME_SOURCE_DEVICE_INVENTORY_{0}.json" -f (Get-Date -Format "yyyyMMdd_HHmmss")))
)

$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"
$started = (Get-Date).ToUniversalTime()
$hashThresholdBytes = [int64]$HashThresholdMB * 1MB
$items = New-Object System.Collections.Generic.List[object]
$errors = New-Object System.Collections.Generic.List[object]
$missingRoots = New-Object System.Collections.Generic.List[string]
$specificFiles = New-Object System.Collections.Generic.List[object]
$skippedDirectories = New-Object System.Collections.Generic.List[object]
$gitRepoPaths = New-Object System.Collections.Generic.List[string]
$keywordSet = @(
    "SOL","SOL-CU-NHO","Hà Linh","MINH","MEI","XIANG","HOME_SOURCE",
    "POWER_STONE","MIND","SOUL","REALITY","SPACE","TIME","Tools-Router",
    "Agents_Local","MODEL_GGUF","llama-server","MCP","worktree","hook",
    "Computer Use","plugin","skills"
)
$textExtensions = @(".md",".txt",".json",".jsonl",".toml",".yaml",".yml",".adp",".ps1",".psm1",".sh",".cmd",".bat",".py",".js",".ts",".ini",".conf")
$excludedDirectoryNames = @(
    "node_modules",".git","Cache","Caches","Code Cache","GPUCache",
    "blob_storage","CacheStorage","Service Worker","Temp","tmp"
)

function Add-ErrorRecord {
    param([string]$Stage,[string]$Target,[string]$Message)
    $errors.Add([pscustomobject]@{
        stage=$Stage
        target=$Target
        error=$Message
        observed_at_utc=(Get-Date).ToUniversalTime().ToString("o")
    }) | Out-Null
}

function Get-TextSignals {
    param([string]$LiteralPath,[int64]$Length)
    $result = [ordered]@{
        inspected=$false
        reason=$null
        keyword_counts=@{}
        secret_pattern_present=$false
        secret_pattern_types=@()
    }
    if ($Length -gt 2MB) {
        $result.reason="TEXT_SCAN_SKIPPED_OVER_2MB"
        return [pscustomobject]$result
    }
    try {
        $content = [System.IO.File]::ReadAllText($LiteralPath)
        $result.inspected=$true
        foreach ($term in $keywordSet) {
            $count = [regex]::Matches($content,[regex]::Escape($term),[System.Text.RegularExpressions.RegexOptions]::IgnoreCase).Count
            if ($count -gt 0) { $result.keyword_counts[$term]=$count }
        }
        $patterns = [ordered]@{
            openai_like = '(?i)\bsk-[A-Za-z0-9_-]{12,}\b'
            github_token_like = '(?i)\bgh[pousr]_[A-Za-z0-9_]{20,}\b'
            slack_token_like = '(?i)\bxox[baprs]-[A-Za-z0-9-]{10,}\b'
            google_oauth_like = '(?i)\bya29\.[A-Za-z0-9._-]{10,}\b'
            private_key_header = '-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----'
        }
        foreach ($key in $patterns.Keys) {
            if ([regex]::IsMatch($content,$patterns[$key])) {
                $result.secret_pattern_present=$true
                $result.secret_pattern_types += $key
            }
        }
        $result.reason="CONTENT_SCANNED; SECRET_VALUES_NOT_CAPTURED"
    }
    catch {
        $result.reason="READ_ERROR"
        Add-ErrorRecord -Stage "text_scan" -Target $LiteralPath -Message $_.Exception.Message
    }
    return [pscustomobject]$result
}

function Add-RootInventory {
    param([string]$Root,[int]$DepthLimit)
    if (-not (Test-Path -LiteralPath $Root)) {
        $missingRoots.Add($Root) | Out-Null
        return
    }
    try {
        $resolvedRoot = (Resolve-Path -LiteralPath $Root -ErrorAction Stop).Path
    }
    catch {
        Add-ErrorRecord -Stage "resolve_root" -Target $Root -Message $_.Exception.Message
        return
    }
    $queue = New-Object System.Collections.Queue
    $queue.Enqueue([pscustomobject]@{path=$resolvedRoot;depth=0})
    while ($queue.Count -gt 0) {
        $current = $queue.Dequeue()
        try {
            $children = Get-ChildItem -LiteralPath $current.path -Force -ErrorAction Stop
        }
        catch {
            Add-ErrorRecord -Stage "list_directory" -Target $current.path -Message $_.Exception.Message
            continue
        }
        foreach ($child in $children) {
            if ($child.PSIsContainer) {
                if ($child.Name -eq ".git") {
                    $gitRepoPaths.Add((Split-Path -Parent $child.FullName)) | Out-Null
                    $skippedDirectories.Add([pscustomobject]@{
                        path=$child.FullName
                        reason="GIT_METADATA_DIRECTORY_NOT_RECURSED; WORKTREE_LIST_CHECKED_SEPARATELY"
                    }) | Out-Null
                    continue
                }
                if (-not $IncludeCacheTrees -and $excludedDirectoryNames -contains $child.Name) {
                    $skippedDirectories.Add([pscustomobject]@{
                        path=$child.FullName
                        reason="CACHE_OR_HIGH_VOLUME_TREE_SKIPPED"
                    }) | Out-Null
                    continue
                }
                if ($current.depth -lt $DepthLimit) {
                    $queue.Enqueue([pscustomobject]@{path=$child.FullName;depth=$current.depth+1})
                }
                else {
                    $skippedDirectories.Add([pscustomobject]@{
                        path=$child.FullName
                        reason="MAX_DEPTH_REACHED"
                    }) | Out-Null
                }
                continue
            }

            $hash = $null
            $hashState = "NOT_REQUESTED"
            try {
                if ($HashAllFiles -or $child.Length -le $hashThresholdBytes) {
                    $hash = (Get-FileHash -LiteralPath $child.FullName -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
                    $hashState = "SHA256_READ"
                }
                else {
                    $hashState = "SKIPPED_OVER_HASH_THRESHOLD"
                }
            }
            catch {
                $hashState = "HASH_ERROR"
                Add-ErrorRecord -Stage "hash_file" -Target $child.FullName -Message $_.Exception.Message
            }

            $signals = $null
            if ($textExtensions -contains $child.Extension.ToLowerInvariant()) {
                $signals = Get-TextSignals -LiteralPath $child.FullName -Length $child.Length
            }

            $items.Add([pscustomobject]@{
                root=$resolvedRoot
                path=$child.FullName
                name=$child.Name
                extension=$child.Extension.ToLowerInvariant()
                size_bytes=[int64]$child.Length
                last_write_time_utc=$child.LastWriteTimeUtc.ToString("o")
                attributes=$child.Attributes.ToString()
                sha256=$hash
                hash_state=$hashState
                text_signals=$signals
            }) | Out-Null
        }
    }
}

foreach ($root in $CandidateRoots) {
    Add-RootInventory -Root $root -DepthLimit $MaxDepth
}

$knownFiles = @(
    (Join-Path $env:USERPROFILE "Agents_Skill_2.md"),
    (Join-Path $env:USERPROFILE "Agents_Skill.md"),
    (Join-Path $env:USERPROFILE "AGENTS.md"),
    (Join-Path $env:USERPROFILE "Aisstangt.adp")
)
foreach ($knownFile in $knownFiles) {
    if (Test-Path -LiteralPath $knownFile -PathType Leaf) {
        try {
            $fi=Get-Item -LiteralPath $knownFile -Force
            $sha=$null
            if ($HashAllFiles -or $fi.Length -le $hashThresholdBytes) {
                $sha=(Get-FileHash -LiteralPath $knownFile -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
            }
            $signals=$null
            if ($textExtensions -contains $fi.Extension.ToLowerInvariant()) {
                $signals=Get-TextSignals -LiteralPath $knownFile -Length $fi.Length
            }
            $specificFiles.Add([pscustomobject]@{
                path=$fi.FullName
                name=$fi.Name
                size_bytes=[int64]$fi.Length
                sha256=$sha
                text_signals=$signals
            }) | Out-Null
        }
        catch {
            Add-ErrorRecord -Stage "known_file_inventory" -Target $knownFile -Message $_.Exception.Message
        }
    }
}

$installedApps = New-Object System.Collections.Generic.List[object]
$uninstallKeys = @(
    "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*",
    "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*",
    "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*"
)
foreach ($key in $uninstallKeys) {
    try {
        Get-ItemProperty -Path $key -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName } | ForEach-Object {
            $installedApps.Add([pscustomobject]@{
                display_name=$_.DisplayName
                display_version=$_.DisplayVersion
                publisher=$_.Publisher
                install_location=$_.InstallLocation
                install_date=$_.InstallDate
                registry_source=$key
            }) | Out-Null
        }
    }
    catch {
        Add-ErrorRecord -Stage "installed_apps_registry" -Target $key -Message $_.Exception.Message
    }
}

$appxPackages = @()
try {
    $appxPackages = @(Get-AppxPackage | ForEach-Object {
        [pscustomobject]@{
            name=$_.Name
            package_full_name=$_.PackageFullName
            publisher=$_.Publisher
            version=$_.Version.ToString()
            install_location=$_.InstallLocation
        }
    })
}
catch {
    Add-ErrorRecord -Stage "appx_inventory" -Target "Get-AppxPackage" -Message $_.Exception.Message
}

$processes = @()
try {
    $processes = @(Get-Process | ForEach-Object {
        $path=$null
        try { $path=$_.Path } catch {}
        [pscustomobject]@{
            name=$_.ProcessName
            pid=$_.Id
            path=$path
        }
    })
}
catch {
    Add-ErrorRecord -Stage "process_inventory" -Target "Get-Process" -Message $_.Exception.Message
}

$listeners = @()
try {
    if (Get-Command Get-NetTCPConnection -ErrorAction SilentlyContinue) {
        $listeners = @(Get-NetTCPConnection -State Listen | ForEach-Object {
            [pscustomobject]@{
                local_address=$_.LocalAddress
                local_port=$_.LocalPort
                owning_process_id=$_.OwningProcess
            }
        })
    }
}
catch {
    Add-ErrorRecord -Stage "tcp_listener_inventory" -Target "Get-NetTCPConnection" -Message $_.Exception.Message
}

$services = @()
try {
    $services = @(Get-CimInstance Win32_Service | Where-Object {
        $_.Name -match "openai|google|gemini|antigravity|mcp|ollama|llama|codex|vscode|code"
        } | ForEach-Object {
            [pscustomobject]@{
                name=$_.Name
                display_name=$_.DisplayName
                state=$_.State
                start_mode=$_.StartMode
                process_id=$_.ProcessId
                path_name=$_.PathName
            }
        })
}
catch {
    Add-ErrorRecord -Stage "service_inventory" -Target "Win32_Service" -Message $_.Exception.Message
}

$scheduledTasks = @()
try {
    if (Get-Command Get-ScheduledTask -ErrorAction SilentlyContinue) {
        $scheduledTasks = @(Get-ScheduledTask | Where-Object {
            $_.TaskName -match "openai|google|gemini|antigravity|mcp|ollama|llama|codex|vscode|code"
        } | ForEach-Object {
            [pscustomobject]@{
                task_name=$_.TaskName
                task_path=$_.TaskPath
                state=$_.State.ToString()
                actions_executable=(@($_.Actions | ForEach-Object { $_.Execute }) -join ";")
            }
        })
    }
}
catch {
    Add-ErrorRecord -Stage "scheduled_task_inventory" -Target "Get-ScheduledTask" -Message $_.Exception.Message
}

$startupEntries = @()
$runKeys = @(
 "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run",
 "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run",
 "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"
)
foreach ($key in $runKeys) {
    try {
        $props=Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue
        if ($props) {
            foreach ($p in $props.PSObject.Properties) {
                if ($p.Name -notmatch "^PS") {
                    $startupEntries += [pscustomobject]@{
                        registry_key=$key
                        value_name=$p.Name
                        command_present=([bool]$p.Value)
                        command_value_not_exported=$true
                    }
                }
            }
        }
    }
    catch {
        Add-ErrorRecord -Stage "startup_inventory" -Target $key -Message $_.Exception.Message
    }
}

$gitWorktrees = @()
$gitExe = Get-Command git -ErrorAction SilentlyContinue
if ($gitExe) {
    $repoCandidates = $gitRepoPaths | Select-Object -Unique
    foreach ($repoPath in $repoCandidates) {
        try {
            $out = & $gitExe.Source -C $repoPath worktree list --porcelain 2>$null
            $gitWorktrees += [pscustomobject]@{repository=$repoPath;output=($out -join [Environment]::NewLine)}
        }
        catch {
            Add-ErrorRecord -Stage "git_worktree" -Target $repoPath -Message $_.Exception.Message
        }
    }
}

$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
$report = [ordered]@{
    schema="HOME_SOURCE_DEVICE_READONLY_INVENTORY/1.0"
    status="READ_ONLY_INVENTORY_ONLY_NO_REMOVAL"
    generated_at_utc=$started.ToString("o")
    device=@{
        computer_name=$env:COMPUTERNAME
        username=$env:USERNAME
        user_profile=$env:USERPROFILE
        os_caption=$os.Caption
        os_version=$os.Version
    }
    requested_literal_paths=@("\Agents_Local","D:\Model")
    candidate_roots=$CandidateRoots
    missing_roots=@($missingRoots)
    file_inventory=@($items)
    known_file_inventory=@($specificFiles)
    skipped_directories=@($skippedDirectories)
    installed_apps=@($installedApps)
    appx_packages=$appxPackages
    processes=$processes
    listeners=$listeners
    matching_services=$services
    matching_scheduled_tasks=$scheduledTasks
    startup_registry_entries=$startupEntries
    git_worktrees=$gitWorktrees
    errors=@($errors)
    safety=@{
        files_deleted=0
        apps_uninstalled=0
        registry_changed=$false
        services_stopped=0
        processes_killed=0
        settings_changed=$false
        secret_values_exported=$false
        raw_file_contents_exported=$false
        note="This script only inventories metadata and selected text signals. Secret values and file contents are never written to the report."
    }
}
try {
    $parent=Split-Path -Parent $OutputPath
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $OutputPath -Encoding UTF8
    Write-Output ("INVENTORY_WRITTEN=" + (Resolve-Path -LiteralPath $OutputPath).Path)
    Write-Output ("FILES=" + $items.Count)
    Write-Output ("MISSING_ROOTS=" + $missingRoots.Count)
    Write-Output ("ERRORS=" + $errors.Count)
    Write-Output "MUTATIONS=0"
}
catch {
    Write-Error ("Could not write inventory report: " + $_.Exception.Message)
    exit 2
}
