#!/usr/bin/env python3
"""Evidence gate for multi-route capability scans.

A failed connector is one failed edge, not proof that all execution routes are
unavailable. A stop/no-route claim requires a complete executor-sourced matrix.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any, Mapping
import json
import re

EXECUTOR_SOURCE = "EXECUTOR_MACHINE_CHANNEL"
REQUIRED_EDGES = frozenset({
    "rdc",
    "powershell",
    "cmd",
    "python",
    "filesystem_watcher",
    "vscode",
    "notepad",
    "browser_tabs",
    "clipboard",
    "screen_capture",
    "github",
    "onedrive",
    "dropbox",
    "rclone",
    "local_git",
    "codex_app_server",
    "node_repl",
    "artifact_session",
    "mcp_server",
    "session_jsonl",
    "ui_export",
    "clipboard_watcher",
    "local_proxy",
})


def canonical_manifest_hash(manifest: Mapping[str, Any]) -> str:
    """Hash every manifest field except the hash field itself."""
    clean = dict(manifest)
    clean.pop("manifest_hash", None)
    raw = json.dumps(clean, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(raw).hexdigest()


def validate_capability_matrix(manifest: object) -> dict[str, Any]:
    """Validate completeness, raw executor evidence, edge availability and digest."""
    if not isinstance(manifest, Mapping):
        return {"valid": False, "no_callable_edge": None, "missing_edges": sorted(REQUIRED_EDGES),
                "reason": "CAPABILITY_MATRIX_MISSING"}
    if manifest.get("source") != EXECUTOR_SOURCE:
        return {"valid": False, "no_callable_edge": None, "missing_edges": sorted(REQUIRED_EDGES),
                "reason": "CAPABILITY_MATRIX_NOT_EXECUTOR_SOURCED"}

    rows = manifest.get("edges")
    if not isinstance(rows, list):
        return {"valid": False, "no_callable_edge": None, "missing_edges": sorted(REQUIRED_EDGES),
                "reason": "CAPABILITY_MATRIX_EDGES_NOT_LIST"}

    by_name: dict[str, Mapping[str, Any]] = {}
    malformed: list[str] = []
    for row in rows:
        if not isinstance(row, Mapping) or not isinstance(row.get("edge"), str):
            malformed.append("MALFORMED_EDGE_ROW")
            continue
        name = row["edge"]
        if name in by_name:
            malformed.append("DUPLICATE_EDGE:" + name)
        by_name[name] = row

    missing = sorted(REQUIRED_EDGES - set(by_name))
    untested: list[str] = []
    invalid_raw: list[str] = []
    callable_edges: list[str] = []
    for name in sorted(REQUIRED_EDGES & set(by_name)):
        row = by_name[name]
        if row.get("tested") is not True:
            untested.append(name)
        has_exit = isinstance(row.get("raw_exit"), int)
        has_error = isinstance(row.get("raw_error"), str) and bool(row.get("raw_error"))
        if not (has_exit or has_error):
            invalid_raw.append(name)
        if row.get("callable") is True or row.get("status") == "OK":
            callable_edges.append(name)

    expected_no_callable = not missing and not untested and not invalid_raw and not callable_edges
    supplied_no_callable = manifest.get("no_callable_edge")
    digest = manifest.get("manifest_hash")
    expected_digest = canonical_manifest_hash(manifest)
    digest_text = digest.split(":", 1)[1] if isinstance(digest, str) and digest.startswith("sha256:") else digest
    digest_ok = isinstance(digest_text, str) and re.fullmatch(r"[0-9a-f]{64}", digest_text) is not None and digest_text == expected_digest

    valid = (
        not malformed
        and not missing
        and not untested
        and not invalid_raw
        and supplied_no_callable is expected_no_callable
        and digest_ok
        and (expected_no_callable or bool(manifest.get("selected_alternate_edge")))
    )
    reason = "OK" if valid else "INCOMPLETE_OR_INCONSISTENT_CAPABILITY_MATRIX"
    return {
        "valid": valid,
        "no_callable_edge": expected_no_callable if valid else None,
        "missing_edges": missing,
        "untested_edges": untested,
        "missing_raw_evidence_edges": invalid_raw,
        "callable_edges": callable_edges,
        "malformed_rows": malformed,
        "manifest_hash_valid": digest_ok,
        "reason": reason,
    }


def next_callable_edge(manifest: object, tried: set[str] | None = None) -> str | None:
    """Return an actual callable edge only from a complete, hash-verified scan."""
    if not validate_capability_matrix(manifest)["valid"]:
        return None
    if not isinstance(manifest, Mapping) or manifest.get("source") != EXECUTOR_SOURCE:
        return None
    already = tried or set()
    rows = manifest.get("edges")
    if not isinstance(rows, list):
        return None
    for row in rows:
        if (isinstance(row, Mapping) and row.get("tested") is True
                and (row.get("callable") is True or row.get("status") == "OK")
                and isinstance(row.get("edge"), str)
                and row["edge"] not in already):
            return row["edge"]
    return None
