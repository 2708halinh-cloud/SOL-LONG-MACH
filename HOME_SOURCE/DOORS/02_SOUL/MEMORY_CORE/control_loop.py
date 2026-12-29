#!/usr/bin/env python3
"""Append-only recorder for the user's 3x2 control-loop state.

This records a measured transition. It does not spend API tokens, change model
weights, execute OS actions, or claim the runtime is active.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STAMP_BANDS = {"STAMP_OLD", "STAMP_LIVE", "STAMP_BETA"}
PHASE_TAGS = {"COMPILE-TIME", "ALPHA-RUNTIME", "BETA", "GAMMA", "DELTA", "THETA"}
LOOP_STATES = {"ACTIVE", "OPEN", "FALSE"}
FORCE_STATES = {"TRUE", "OPEN", "FALSE"}
OPEN_SEMANTICS = "LOOP-ACTIONS-LOOP"
SENSITIVE_KEYS = {
    "password", "passwd", "cookie", "setcookie", "apikey", "accesskey",
    "accesstoken", "refreshtoken", "privatekey", "secret", "biometricraw",
    "fingerprintraw", "facialraw", "irisraw"
}

JSON_FIELDS = {
    "objective_target": "objective_target_json",
    "observed_state": "observed_state_json",
    "deviation": "deviation_json",
    "loss_response": "loss_response_json",
    "reward": "reward_json",
    "activation": "activation_json",
    "optimizer_update": "optimizer_update_json",
    "regularization": "regularization_json",
    "route_action": "route_action_json",
    "state_before": "state_before_json",
    "state_during": "state_during_json",
    "state_after": "state_after_json",
}


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def reject_secret_payload(value: Any, prefix: str = "") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            compact = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if compact in SENSITIVE_KEYS:
                raise ValueError(f"Sensitive field is not allowed in portable loop memory: {prefix}{key}")
            reject_secret_payload(child, f"{prefix}{key}.")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_secret_payload(child, f"{prefix}[{index}].")


def validate(record: dict[str, Any]) -> None:
    required_strings = ("loop_record_id", "cycle_id", "actor_id")
    for key in required_strings:
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"{key} must be a non-empty string")

    if record.get("stamp_band") is not None and record["stamp_band"] not in STAMP_BANDS:
        raise ValueError("stamp_band must be STAMP_OLD, STAMP_LIVE, STAMP_BETA or null")
    slot = record.get("tense_slot")
    if slot is not None and (isinstance(slot, bool) or not isinstance(slot, int) or slot not in {1, 2, 3, 4}):
        raise ValueError("tense_slot must be an integer from 1 to 4 or null")
    phase = record.get("phase_tag")
    if phase is not None and phase not in PHASE_TAGS:
        raise ValueError("phase_tag is not one of the user-defined phase labels")

    loop_state = record.get("action_loop_state")
    force_state = record.get("force_state")
    if loop_state not in LOOP_STATES:
        raise ValueError("action_loop_state must be ACTIVE, OPEN or FALSE")
    if force_state not in FORCE_STATES:
        raise ValueError("force_state must be TRUE, OPEN or FALSE")
    if "OPEN" in {loop_state, force_state} and record.get("open_semantics") != OPEN_SEMANTICS:
        raise ValueError("OPEN requires open_semantics=LOOP-ACTIONS-LOOP")
    if record.get("open_semantics") not in {None, OPEN_SEMANTICS}:
        raise ValueError("open_semantics only accepts LOOP-ACTIONS-LOOP")

    penalty = record.get("loss_token_units", 0)
    if isinstance(penalty, bool) or not isinstance(penalty, int) or penalty < 0:
        raise ValueError("loss_token_units must be a non-negative integer count")

    for key in ("objective_target", "observed_state", "state_before", "state_during", "state_after"):
        if key not in record or not isinstance(record[key], (dict, list)):
            raise ValueError(f"{key} must be a JSON object or array")
    for key in JSON_FIELDS:
        if key in record and record[key] is not None and not isinstance(record[key], (dict, list)):
            raise ValueError(f"{key} must be a JSON object, array or null")

    if record.get("trust_state") is not None and not isinstance(record["trust_state"], str):
        raise ValueError("trust_state must be a string")
    reject_secret_payload(record)


def require_reference(conn: sqlite3.Connection, table: str, column: str, value: str | None) -> None:
    if value is None:
        return
    row = conn.execute(f"SELECT 1 FROM {table} WHERE {column}=?", (value,)).fetchone()
    if row is None:
        raise ValueError(f"Referenced {table}.{column} does not exist: {value}")


def record_control_loop(db_path: Path, record: dict[str, Any]) -> dict[str, Any]:
    validate(record)
    if not db_path.is_file():
        raise FileNotFoundError(f"Database does not exist: {db_path}")

    created_at = record.get("created_at_utc") or now_utc()
    values = {
        "loop_record_id": record["loop_record_id"],
        "cycle_id": record["cycle_id"],
        "parent_loop_record_id": record.get("parent_loop_record_id"),
        "actor_id": record["actor_id"],
        "event_id": record.get("event_id"),
        "source_id": record.get("source_id"),
        "raw_message_id": record.get("raw_message_id"),
        "stamp_band": record.get("stamp_band"),
        "tense_slot": record.get("tense_slot"),
        "phase_tag": record.get("phase_tag"),
        "action_loop_state": record["action_loop_state"],
        "force_state": record["force_state"],
        "open_semantics": record.get("open_semantics"),
        "objective_target_json": canonical_json(record["objective_target"]),
        "observed_state_json": canonical_json(record["observed_state"]),
        "deviation_json": canonical_json(record["deviation"]) if record.get("deviation") is not None else None,
        "loss_token_units": record.get("loss_token_units", 0),
        "loss_response_json": canonical_json(record["loss_response"]) if record.get("loss_response") is not None else None,
        "reward_json": canonical_json(record["reward"]) if record.get("reward") is not None else None,
        "activation_json": canonical_json(record["activation"]) if record.get("activation") is not None else None,
        "optimizer_update_json": canonical_json(record["optimizer_update"]) if record.get("optimizer_update") is not None else None,
        "regularization_json": canonical_json(record["regularization"]) if record.get("regularization") is not None else None,
        "route_action_json": canonical_json(record["route_action"]) if record.get("route_action") is not None else None,
        "state_before_json": canonical_json(record["state_before"]),
        "state_during_json": canonical_json(record["state_during"]),
        "state_after_json": canonical_json(record["state_after"]),
        "checkpoint_id": record.get("checkpoint_id"),
        "receipt_id": record.get("receipt_id"),
        "evidence_ref": record.get("evidence_ref"),
        "trust_state": record.get("trust_state", "UNVERIFIED_PENDING_SOURCE_RECONCILIATION"),
        "created_at_utc": created_at,
    }

    columns = list(values)
    placeholders = ",".join("?" for _ in columns)
    sql = f"INSERT INTO control_loop_records ({','.join(columns)}) VALUES ({placeholders})"

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    try:
        with conn:
            require_reference(conn, "actors", "actor_id", values["actor_id"])
            require_reference(conn, "events", "event_id", values["event_id"])
            require_reference(conn, "source_objects", "source_id", values["source_id"])
            require_reference(conn, "messages", "message_id", values["raw_message_id"])
            require_reference(conn, "checkpoints", "checkpoint_id", values["checkpoint_id"])
            require_reference(conn, "action_receipts", "receipt_id", values["receipt_id"])
            require_reference(conn, "control_loop_records", "loop_record_id", values["parent_loop_record_id"])
            conn.execute(sql, tuple(values[column] for column in columns))
            readback = conn.execute(
                "SELECT * FROM control_loop_records WHERE loop_record_id=?",
                (values["loop_record_id"],)
            ).fetchone()
            if readback is None:
                raise RuntimeError("Control-loop row missing after insert")
            row_names = [item[0] for item in conn.execute("SELECT * FROM control_loop_records LIMIT 0").description]
            actual = dict(zip(row_names, readback))
            for column, expected in values.items():
                if actual[column] != expected:
                    raise RuntimeError(f"Readback mismatch in {column}")
    finally:
        conn.close()

    record_hash = hashlib.sha256(canonical_json(values).encode("utf-8")).hexdigest()
    return {
        "status": "APPENDED_AND_READBACK_MATCHED",
        "loop_record_id": values["loop_record_id"],
        "actor_id": values["actor_id"],
        "cycle_id": values["cycle_id"],
        "action_loop_state": values["action_loop_state"],
        "force_state": values["force_state"],
        "open_semantics": values["open_semantics"],
        "loss_token_units": values["loss_token_units"],
        "created_at_utc": created_at,
        "readback_sha256": record_hash,
        "runtime_action_executed": False,
        "model_weights_updated": False,
        "external_tokens_charged": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--record", required=True, type=Path)
    args = parser.parse_args()
    try:
        payload = json.loads(args.record.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Record JSON root must be an object")
        result = record_control_loop(args.db, payload)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
