#!/usr/bin/env python3
"""Local host adapter: only emit source-authored text after real file readback.

This adapter is callable by a local host, not a modification to ChatGPT Cloud.
No report is generated. OP_RESULT uses exact SHA-256 of provider and target
carriers under an explicitly authorized root. An arbitrary ref string is insufficient.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runtime.continuity_guard import Checkpoint, load_checkpoint, select_next_callable_edge
from ggdv_response_gate import prepare_host_response


def _verified_file(entry: object, expected_ref: str, root: Path) -> bool:
    if not isinstance(entry, dict) or not expected_ref:
        return False
    try:
        path = Path(str(entry["path"])).resolve(strict=True)
        if not path.is_file() or not path.is_relative_to(root.resolve(strict=True)):
            return False
        if str(path) != expected_ref:
            return False
        digest = str(entry["sha256"]).lower()
        if len(digest) != 64 or not all(c in "0123456789abcdef" for c in digest):
            return False
        sha = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(chunk)
        return sha.hexdigest() == digest
    except (OSError, KeyError, TypeError, ValueError):
        return False


def verify_local_evidence(packet: Mapping[str, Any], root: Path) -> bool:
    evidence = packet.get("evidence_files")
    if not isinstance(evidence, dict):
        return False
    if not (
        _verified_file(evidence.get("provider"), str(packet.get("provider_receipt_ref", "")), root)
        and _verified_file(evidence.get("target"), str(packet.get("target_readback_ref", "")), root)
    ):
        return False
    # Literal source-only emission: verified files do not authorize invented prose.
    # The host must separately choose a safe, non-secret text carrier to publish.
    visible_text = packet.get("text")
    if not isinstance(visible_text, str) or not visible_text:
        return False
    encoded = visible_text.encode("utf-8")
    if len(encoded) > 8192:
        return False
    try:
        target = Path(str(evidence["target"]["path"])).resolve(strict=True)
        if target.stat().st_size != len(encoded):
            return False
        return target.read_bytes() == encoded
    except (OSError, KeyError, TypeError, ValueError):
        return False


def _packet_with_checkpoint_facts(
    packet: Mapping[str, Any], checkpoint: Checkpoint
) -> dict[str, Any] | None:
    """Derive task state from the durable host checkpoint, never from packet claims."""
    if not isinstance(checkpoint, Checkpoint):
        return None
    declared_objective = packet.get("objective_id")
    if declared_objective is not None and declared_objective != checkpoint.objective_id:
        return None
    task_open = not checkpoint.objective_done()
    action_available = select_next_callable_edge(checkpoint) is not None
    grounded_packet = dict(packet)
    grounded_packet["objective_id"] = checkpoint.objective_id
    grounded_packet["task_state"] = "ACTIVE" if task_open else "CLOSED_TASK"
    grounded_packet["agent_authored_output"] = True
    grounded_packet["operational_task_open"] = task_open
    grounded_packet["callable_action_available"] = action_available
    grounded_packet["objective_consequence_verified"] = not task_open
    return grounded_packet


def emit_from_packet(
    packet: Mapping[str, Any],
    root: Path,
    emitter,
    *,
    checkpoint: Checkpoint,
) -> bool:
    """Require a durable checkpoint and derive all action-priority facts from it."""
    grounded_packet = _packet_with_checkpoint_facts(packet, checkpoint)
    if grounded_packet is None:
        return False
    decision = prepare_host_response(
        grounded_packet, emitter,
        verify_evidence=lambda p: verify_local_evidence(p, root),
    )
    return decision.allow_output


def main() -> None:
    parser = argparse.ArgumentParser(description="Local verified T003/BIHM emission")
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--receipts-root", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True,
                        help="durable TESSERACT checkpoint used to derive open/action state")
    args = parser.parse_args()
    packet = json.loads(args.packet.read_text(encoding="utf-8-sig"))
    if not isinstance(packet, dict):
        raise SystemExit(2)
    checkpoint = load_checkpoint(args.checkpoint)
    if checkpoint is None:
        raise SystemExit(2)
    if not emit_from_packet(
        packet, args.receipts_root, print, checkpoint=checkpoint
    ):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
