#!/usr/bin/env python3
"""Fail-closed completion gate for the SOL-LONG-MACH full-archive request.

This checks declared evidence fields. It does not authenticate a receipt by itself;
the caller must populate fields only after exact-source readback.
"""
from __future__ import annotations
from typing import Any

REQUIRED_SCOPE = (
    "all_requested_history_sources",
    "all_repository_file_contents",
    "all_live_tool_argument_schemas",
    "text_only_compression_target_met",
    "all_keys_and_payload_independently_verified",
    "notebook_ram_decryption_independently_verified",
    "user_controlled_offline_cold_storage_readback",
    "original_source_search_isolation_verified",
)

NEXT_ACTIONS = {
    "all_requested_history_sources": "reconcile named exports and source archives against raw conversation/message IDs",
    "all_repository_file_contents": "retrieve each repository blob and verify size/hash/readback",
    "all_live_tool_argument_schemas": "serialize the current callable tool schemas with secrets/account selectors protected",
    "text_only_compression_target_met": "separate text from already-compressed binary carriers and measure Zstandard ratio",
    "all_keys_and_payload_independently_verified": "verify every issued key unwraps and authenticates the same payload",
    "notebook_ram_decryption_independently_verified": "run the notebook path and confirm plaintext is not written to disk",
    "user_controlled_offline_cold_storage_readback": "copy to an offline user-controlled carrier and hash the destination",
    "original_source_search_isolation_verified": "verify search/indexing isolation at the original source or provider",
}


def evaluate_scope(manifest: dict[str, Any]) -> dict[str, Any]:
    scope = manifest.get("completion_scope")
    if not isinstance(scope, dict):
        scope = {}
    missing = [key for key in REQUIRED_SCOPE if scope.get(key) is not True]
    return {
        "schema": "SOL_ARCHIVE_SCOPE_GATE/1.0",
        "overall_completion_allowed": not missing,
        "missing_dimensions": missing,
        "next_actions": {key: NEXT_ACTIONS[key] for key in missing},
        "component_verification_is_not_overall_completion": True,
    }
