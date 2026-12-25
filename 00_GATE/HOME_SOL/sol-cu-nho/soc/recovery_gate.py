#!/usr/bin/env python3
"""Preflight-only upgrade/restore gate. It does not execute destructive operations."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def recovery_preflight(
    *,
    contract: dict[str, Any],
    action: str,
    method: str,
    source_path: str,
    exact_target: str,
    expected_sha256: str,
    authorization_ref: str,
    explicit_authorization: bool,
    signature_verified: bool,
    full_target_replace: bool = False,
    platform_name: str = "Windows",
) -> dict[str, Any]:
    """Return an executable-route decision; never copy, overwrite, flash, or restore."""
    action = action.strip().upper()
    policy = contract["recovery_policy"]
    if action not in {"UPGRADE", "RESTORE"}:
        return {"status": "BLOCKED", "binary_result": 0, "reason": "ACTION_NOT_ALLOWED"}
    required_method = (
        policy["upgrade_method"] if action == "UPGRADE"
        else policy["restore_method"]
    )
    if method != required_method:
        return {
            "status": "BLOCKED",
            "binary_result": 0,
            "reason": "RECOVERY_METHOD_NOT_ALLOWED",
            "required_method": required_method
        }
    if policy["backup_slots"] != 1 or policy["automatic_backup_creation"] is not False:
        return {"status": "BLOCKED", "binary_result": 0, "reason": "DUPLICATE_BACKUP_POLICY_VIOLATION"}
    if policy["direct_filesystem_overwrite"] is not False:
        return {"status": "BLOCKED", "binary_result": 0, "reason": "DIRECT_OVERWRITE_MUST_REMAIN_DISABLED"}
    if not explicit_authorization or not authorization_ref.strip():
        return {"status": "APPROVAL_REQUIRED", "binary_result": 0, "reason": "EXACT_USER_AUTHORIZATION_REQUIRED"}
    if not source_path or not exact_target:
        return {"status": "BLOCKED", "binary_result": 0, "reason": "EXACT_SOURCE_AND_TARGET_REQUIRED"}
    source = Path(source_path)
    if not source.is_file() or source.is_symlink():
        return {"status": "BLOCKED", "binary_result": 0, "reason": "SOURCE_NOT_A_REGULAR_FILE"}
    actual_hash = sha256(source)
    if actual_hash != expected_sha256.lower():
        return {"status": "BLOCKED", "binary_result": 0, "reason": "SOURCE_SHA256_MISMATCH", "actual_sha256": actual_hash}
    if not signature_verified:
        return {"status": "BLOCKED", "binary_result": 0, "reason": "SIGNED_MANIFEST_VERIFICATION_REQUIRED"}
    if action == "RESTORE":
        if platform_name != "Windows":
            return {"status": "BLOCKED", "binary_result": 0, "reason": "WINDOWS_RECOVERY_ONLY"}
        if full_target_replace is not True or policy["full_replace_only"] is not True:
            return {"status": "BLOCKED", "binary_result": 0, "reason": "FULL_TARGET_REPLACEMENT_REQUIRED"}
        route = "WINDOWS_RECOVERY_FULL_REPLACE"
    else:
        route = "FASTBOOT_SIGNED_IMAGE"
    return {
        "status": "READY_FOR_APPROVED_RECOVERY_TOOL",
        "binary_result": 0,
        "action": action,
        "method": route,
        "source_path": str(source.resolve()),
        "source_sha256": actual_hash,
        "exact_target": exact_target,
        "authorization_ref": authorization_ref,
        "backup_slots": 1,
        "new_backup_files_created": 0,
        "execution_performed": False,
        "reason": "PREFLIGHT_ONLY; RECOVERY_TOOL_AND_POST_ACTION_READBACK_REQUIRED"
    }
