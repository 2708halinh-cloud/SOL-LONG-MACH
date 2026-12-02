# Multi-environment path contract

## Canonical rule

All paths stored in repository manifests are repository-relative POSIX paths using forward slashes, for example HOME_SOURCE/POWER_STONE_KHI_BRAIN_OS/03_MEMORY. Do not persist a developer's machine-specific absolute path or drive letter as a canonical source path.

## Root resolution

- SOL_REPO_ROOT: absolute path to the checked-out repository.
- HOME_SOURCE_ROOT: optional absolute override; otherwise resolve as SOL_REPO_ROOT/HOME_SOURCE.
- A manifest path is joined to SOL_REPO_ROOT, not to the process working directory.
- File identity is path + source repository + branch/commit + content hash/readback, not filename alone.

## Runtime adapters

| Environment | Root handling |
|---|---|
| Windows / PowerShell | Resolve from SOL_REPO_ROOT; use Join-Path and native Path APIs. |
| Linux | Resolve from SOL_REPO_ROOT; use pathlib.Path or std::path::PathBuf. |
| WSL | Treat the Linux checkout path as its own root; do not silently substitute /mnt/<drive> or a Windows path. |
| macOS | Resolve from SOL_REPO_ROOT; use pathlib.Path or std::path::PathBuf. |
| Android / Termux | Use the checked-out repository root or explicit HOME_SOURCE_ROOT; do not assume /sdcard or a device-specific mount. |
| Cloud VM / container | Resolve inside the mounted workspace; a repository-relative pointer does not prove a separate host mount is writable. |

## Naming and Unicode

- Stable directory identifiers use ASCII uppercase plus underscores.
- Vietnamese labels, emoji, colour labels and original source wording live in README/JSON metadata, not in the canonical folder identifier.
- Preserve existing Unicode paths exactly when referring to legacy carriers; do not rename them as a side effect.
- Never case-fold or Unicode-normalize a legacy source path and then assume it is the same path. Any normalization comparison must preserve the original literal and record the mapping.

## Portable implementation pattern

Python:
    from pathlib import Path
    repo_root = Path(os.environ["SOL_REPO_ROOT"]).resolve()
    target = repo_root / "HOME_SOURCE" / "STONE_REGISTRY.json"

Rust:
    let repo_root = std::env::var_os("SOL_REPO_ROOT").map(PathBuf::from)
        .ok_or("SOL_REPO_ROOT is not configured")?;
    let target = repo_root.join("HOME_SOURCE").join("STONE_REGISTRY.json");

PowerShell:
    $repoRoot = [System.IO.Path]::GetFullPath($env:SOL_REPO_ROOT)
    $target = Join-Path $repoRoot 'HOME_SOURCE/STONE_REGISTRY.json'

If a root is unavailable, report the exact missing root or mount; do not substitute another device's path.
