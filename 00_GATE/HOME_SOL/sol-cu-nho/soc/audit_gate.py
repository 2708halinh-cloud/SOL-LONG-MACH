#!/usr/bin/env python3
"""00_GATE entrypoint for the existing repository-wide GGDV Audit Gate.

The authoritative implementation remains runtime/ggdv_response_gate.py.
This module is a loader/adapter, not a second policy implementation.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any


def _load_canonical_gate():
    explicit = os.environ.get("GGDV_AUDIT_GATE_PATH")
    candidates = [Path(explicit)] if explicit else []
    here = Path(__file__).resolve()
    candidates.extend(parent / "runtime" / "ggdv_response_gate.py" for parent in here.parents)
    for candidate in candidates:
        if candidate and candidate.is_file() and not candidate.is_symlink():
            spec = importlib.util.spec_from_file_location("ggdv_canonical_response_gate", candidate)
            if spec is None or spec.loader is None:
                continue
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            try:
                spec.loader.exec_module(module)
            except Exception:
                sys.modules.pop(spec.name, None)
                raise
            return module, candidate.resolve()
    raise RuntimeError("CANONICAL_GGDV_AUDIT_GATE_NOT_FOUND; do not create a parallel copy")


def inspect_input(packet: dict[str, Any], *, bootstrap: dict[str, Any]):
    if bootstrap.get("status") not in {"READY", "DEGRADED"}:
        raise RuntimeError("BOOTSTRAP_REQUIRED_BEFORE_INPUT_GATE")
    if bootstrap.get("agent_id") != "sol-cu-nho":
        raise RuntimeError("AUDIT_GATE_AGENT_ID_MISMATCH")
    if bootstrap.get("session", {}).get("reloaded_from_single_state_root") is not True:
        raise RuntimeError("AUDIT_GATE_STATE_RELOAD_NOT_VERIFIED")
    if packet.get("type") in {"OP_ACTION", "OP_PROGRESS", "OP_RESULT"}:
        if not packet.get("history_checked") or not packet.get("history_refs"):
            raise RuntimeError("AUDIT_GATE_HISTORY_RELOAD_REQUIRED")
        if not packet.get("source_refs"):
            raise RuntimeError("AUDIT_GATE_SOURCE_PROVENANCE_REQUIRED")
    gate, _source = _load_canonical_gate()
    ingress = dict(packet)
    ingress["agent_authored_output"] = False
    return gate.inspect_output(ingress)


def inspect_output(packet: dict[str, Any], *, verify_evidence=None):
    gate, _source = _load_canonical_gate()
    if packet.get("type") == "OP_RESULT":
        decision = gate.prepare_host_response(
            packet,
            lambda _text: None,
            verify_evidence=verify_evidence
        )
    else:
        decision = gate.inspect_output(packet)
    return decision


def source_readback() -> dict[str, str]:
    _gate, path = _load_canonical_gate()
    import hashlib
    return {
        "canonical_path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="00_GATE canonical Audit Gate adapter")
    parser.add_argument("--mode", choices=("input", "output", "source-readback"), required=True)
    args = parser.parse_args()
    payload = json.load(sys.stdin) if args.mode != "source-readback" else None
    if args.mode == "source-readback":
        result = source_readback()
    elif args.mode == "input":
        if not isinstance(payload, dict):
            raise SystemExit("INPUT_PACKET_MUST_BE_OBJECT")
        result = inspect_input(
            payload.get("packet", {}),
            bootstrap=payload.get("bootstrap", {})
        ).as_dict()
    else:
        if not isinstance(payload, dict):
            raise SystemExit("OUTPUT_PACKET_MUST_BE_OBJECT")
        result = inspect_output(payload).as_dict()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("allow_output", result.get("canonical_path") is not None) else 2


if __name__ == "__main__":
    raise SystemExit(main())
