#!/usr/bin/env python3
"""Host CLI for the exact-root R-CHRONOLOGY Therapy write pipeline.

Expected request JSON:
{
  "track_id": "SOL|MINH|MEI",
  "device_id": "PC-DESKTOP-WINDOWS11PRO-001",
  "n_plus": 1043,
  "previous_turn": {"turn_id": "...", "raw_text": "..."},
  "current_turn": {"turn_id": "...", "raw_text": "..."},
  "machine_events": [{"source": "EXECUTOR_MACHINE_CHANNEL", ...}],
  "therapy_impact": {}
}

No destination is inferred. --therapy-root must point to the exact authorized
02_Therapy directory on the host. The checkpoint remains frozen if write or
readback fails.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runtime.chronology_conflict_gate import execute_conflict_pipeline
from runtime.continuity_guard import load_checkpoint


def main() -> int:
    parser = argparse.ArgumentParser(description="Write and verify one R-CHRONOLOGY Therapy trace")
    parser.add_argument("--request-json", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--therapy-root", type=Path, required=True,
                        help="Exact authorized G:\\OS_Workspace\\02_Therapy root; never inferred")
    args = parser.parse_args()

    request = json.loads(args.request_json.read_text(encoding="utf-8-sig"))
    if not isinstance(request, dict):
        raise SystemExit("REQUEST_JSON_MUST_BE_OBJECT")
    checkpoint = load_checkpoint(args.checkpoint)
    if checkpoint is None:
        raise SystemExit("CHECKPOINT_NOT_FOUND")

    result = execute_conflict_pipeline(
        checkpoint=checkpoint,
        checkpoint_path=args.checkpoint,
        therapy_root=args.therapy_root,
        track_id=request["track_id"],
        device_id=request["device_id"],
        n_plus=request["n_plus"],
        previous_turn=request["previous_turn"],
        current_turn=request["current_turn"],
        machine_events=request["machine_events"],
        x_prev_hash=request.get("x_prev_hash"),
        timestamp=request.get("timestamp"),
        therapy_impact=request.get("therapy_impact"),
    )
    public_result = {
        key: value for key, value in result.items()
        if key != "record"
    }
    print(json.dumps(public_result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"THERAPY_WRITE_ERROR:{type(exc).__name__}:{exc}", file=sys.stderr)
        raise SystemExit(2)
