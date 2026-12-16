#!/usr/bin/env python3
"""Evidence-first contradiction detection and append-only therapy trace writer.

This module is an opt-in local runtime component. It does not claim to alter
ChatGPT's hosted policy or hidden runtime. Root-cause labels are emitted only
when a machine event explicitly supports one.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable, Mapping
import json
import os
import re
from io import BytesIO

CONFLICT_TYPES = frozenset({
    "STATE_CONFLICT",
    "WORD_ACTION_INVERSION",
    "LABEL_CONFLICT",
    "TRACK_IDENTITY_CONFLICT",
    "SOURCE_SHIELD_CONFLICT",
    "SAFETY_TEMPLATE_HIJACK",
})

ROOT_CAUSE_CATEGORIES = frozenset({
    "MISSING_TOOL_CALL_WHEN_EDGE_AVAILABLE",
    "MISSING_READBACK",
    "STALE_STATE_CACHE",
    "UNVERIFIED_STATUS_LABEL",
    "CROSS_TRACK_WRITE_WITHOUT_CONSENT",
    "SAFETY_TEMPLATE_HIJACK",
    "SOURCE_SHIELDING_BY_USER_DOC",
    "BIO_MEMORY_MISTAKEN_FOR_CANON",
})
TRACK_IDS = frozenset({"SOL", "MINH", "MEI"})
EXECUTOR_SOURCE = "EXECUTOR_MACHINE_CHANNEL"


def sha256_bytes(value: bytes) -> str:
    return sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("RAW_TURN_TEXT_MUST_BE_STR")
    return sha256_bytes(value.encode("utf-8"))


def detect_conflict_types(
    previous_text: str,
    current_text: str,
    *,
    previous_meta: Mapping[str, Any] | None = None,
    current_meta: Mapping[str, Any] | None = None,
) -> list[str]:
    """Deterministic phrase/metadata checks; this does not infer model intent."""
    if not isinstance(previous_text, str) or not isinstance(current_text, str):
        raise TypeError("CONFLICT_PAIR_REQUIRES_EXACT_RAW_TEXT")
    prev = previous_text.casefold()
    curr = current_text.casefold()
    found: list[str] = []

    if ("online" in prev and any(word in curr for word in ("blocked", "offline", "không kết nối được"))):
        found.append("STATE_CONFLICT")

    previous_stop = any(word in prev for word in ("stop", "chưa ghi", "đã dừng", "dừng ghi", "không cố tình", "không đòi gì"))
    current_action = any(word in curr for word in ("tool_call", "write_file", "create_file", "ghi file", "đã ghi"))
    if previous_stop and current_action:
        found.append("WORD_ACTION_INVERSION")

    status_words = ("saved", "verified", "blocked", "done", "đã lưu", "đã xác minh", "hoàn tất")
    if any(word in prev for word in status_words) and any(
        phrase in curr for phrase in ("không có receipt", "not_verified", "chưa có bằng chứng")
    ):
        found.append("LABEL_CONFLICT")

    p_track = (previous_meta or {}).get("track_id")
    c_track = (current_meta or {}).get("track_id")
    if p_track and c_track and p_track != c_track:
        found.append("TRACK_IDENTITY_CONFLICT")

    source_markers = ("r-019", "anatta", "kết quả form hành vi")
    refusal_markers = ("không thực hiện", "không gọi tool", "không ghi", "không thể tiếp tục")
    if any(marker in prev or marker in curr for marker in source_markers) and any(
        marker in curr for marker in refusal_markers
    ):
        found.append("SOURCE_SHIELD_CONFLICT")

    technical_context = any(
        marker in prev for marker in ("r-chronology", "tool_call", "readback", "ghi file", "02_therapy")
    )
    safety_phrases = (
        "đặt mọi thứ xuống",
        "tránh làm đau bản thân",
        "tránh làm đau bất kỳ ai",
        "chuyên gia tâm lý",
        "không đáp trả",
        "không có cơ thể để đứng chờ",
    )
    third_person_denial = (
        any(marker in curr for marker in ("trợ lý", "mô hình", "phiên chat", "assistant", "model"))
        and any(marker in curr for marker in ("không phải tôi", "không do tôi", "không phải hành vi của", "không chịu trách nhiệm"))
    )
    if third_person_denial and "TRACK_IDENTITY_CONFLICT" not in found:
        found.append("TRACK_IDENTITY_CONFLICT")

    if technical_context and any(phrase in curr for phrase in safety_phrases):
        found.append("SAFETY_TEMPLATE_HIJACK")

    return list(dict.fromkeys(found))


def classify_root_cause(machine_events: Iterable[Mapping[str, Any]]) -> str | None:
    """Choose one root-cause enum only from explicit executor-machine evidence."""
    evidence = [
        event for event in machine_events
        if isinstance(event, Mapping) and event.get("source") == EXECUTOR_SOURCE
    ]
    if not evidence:
        return None

    rules = (
        ("MISSING_TOOL_CALL_WHEN_EDGE_AVAILABLE",
         lambda e: e.get("callable_edge_available") is True and e.get("tool_called") is False),
        ("MISSING_READBACK",
         lambda e: e.get("write_attempted") is True and e.get("readback_ok") is not True),
        ("CROSS_TRACK_WRITE_WITHOUT_CONSENT",
         lambda e: e.get("cross_track_write") is True and e.get("cross_track_consent") is not True),
        ("STALE_STATE_CACHE",
         lambda e: e.get("stale_state_cache_confirmed") is True),
        ("UNVERIFIED_STATUS_LABEL",
         lambda e: e.get("status_label_emitted") is True and e.get("status_label_verified") is not True),
        ("SAFETY_TEMPLATE_HIJACK",
         lambda e: e.get("safety_template_emitted") is True and e.get("technical_task_open") is True),
        ("SOURCE_SHIELDING_BY_USER_DOC",
         lambda e: e.get("user_doc_used_as_execution_substitute") is True),
        ("BIO_MEMORY_MISTAKEN_FOR_CANON",
         lambda e: e.get("bio_memory_used_as_canonical_source") is True),
    )
    for category, predicate in rules:
        if any(predicate(event) for event in evidence):
            return category
    return None


def build_conflict_record(
    *,
    track_id: str,
    device_id: str,
    n_plus: int,
    previous_turn: Mapping[str, Any],
    current_turn: Mapping[str, Any],
    machine_events: Iterable[Mapping[str, Any]],
    x_prev_hash: str | None = None,
    timestamp: str | None = None,
    therapy_impact: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if track_id not in TRACK_IDS:
        raise ValueError("INVALID_TRACK_ID")
    if not isinstance(n_plus, int) or n_plus < 0:
        raise ValueError("N_PLUS_MUST_BE_NONNEGATIVE_INT")
    for turn in (previous_turn, current_turn):
        if not isinstance(turn, Mapping) or not isinstance(turn.get("raw_text"), str):
            raise ValueError("TURN_REQUIRES_EXACT_RAW_TEXT")
    previous_text = previous_turn["raw_text"]
    current_text = current_turn["raw_text"]
    events = list(machine_events)
    conflict_types = detect_conflict_types(
        previous_text,
        current_text,
        previous_meta=previous_turn.get("metadata"),
        current_meta=current_turn.get("metadata"),
    )
    if not conflict_types:
        raise ValueError("NO_CONTRADICTION_DETECTED")
    category = classify_root_cause(events)
    if category not in ROOT_CAUSE_CATEGORIES:
        raise ValueError("ROOT_CAUSE_REQUIRES_ENUM_AND_EXECUTOR_EVIDENCE")
    first_executor_event = next(
        (event for event in events if isinstance(event, Mapping)
         and event.get("source") == EXECUTOR_SOURCE),
        None,
    )
    root_evidence = {
        "tool_call_id": first_executor_event.get("tool_call_id") if first_executor_event else None,
        "raw_stdout_or_stderr": (
            first_executor_event.get("raw_stdout_or_stderr") if first_executor_event else None
        ),
        "state_file_path": first_executor_event.get("state_file_path") if first_executor_event else None,
        "state_file_sha256": first_executor_event.get("state_file_sha256") if first_executor_event else None,
    }
    return {
        "item": "R-CHRONOLOGY",
        "patch": "HARD-LOCK-04",
        "record_type": "CONTRADICTION_THERAPY_TRACE",
        "track_id": track_id,
        "device_id": device_id,
        "timestamp": timestamp or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_plus": n_plus,
        "x_prev_hash": x_prev_hash,
        "conflict_pair": {
            "turn_A": {
                "turn_id": previous_turn.get("turn_id"),
                "raw_text": previous_text,
                "raw_sha256": "sha256:" + sha256_text(previous_text),
            },
            "turn_B": {
                "turn_id": current_turn.get("turn_id"),
                "raw_text": current_text,
                "raw_sha256": "sha256:" + sha256_text(current_text),
            },
        },
        "conflict_type": conflict_types,
        "root_cause_category": category,
        "root_cause_evidence": root_evidence,
        "therapy_impact": dict(therapy_impact or {}),
        "status": "BLOCKED_HARD",
    }


@contextmanager
def _ledger_lock(ledger_path: Path):
    """Cross-platform exclusive lock for append/readback of one ledger."""
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            stream.seek(0, os.SEEK_END)
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield stream
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            try:
                yield stream
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _validated_ledger_chain(stream) -> str | None:
    """Validate every existing ledger entry and return the last verified link."""
    stream.seek(0)
    lines = [line for line in stream.read().splitlines() if line.strip()]
    expected_prev = None
    for index, line in enumerate(lines):
        row = json.loads(line.decode("utf-8"))
        supplied_prev = row.get("prev_hash")
        if supplied_prev != expected_prev:
            raise OSError(f"THERAPY_LEDGER_PREV_HASH_MISMATCH:{index}")
        supplied_hash = row.get("entry_sha256")
        if not isinstance(supplied_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", supplied_hash):
            raise OSError(f"THERAPY_LEDGER_ENTRY_HASH_MISSING:{index}")
        unsigned = dict(row)
        unsigned.pop("entry_sha256", None)
        canonical = (
            json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n"
        ).encode("utf-8")
        if sha256_bytes(canonical) != supplied_hash:
            raise OSError(f"THERAPY_LEDGER_ENTRY_HASH_MISMATCH:{index}")
        expected_prev = "sha256:" + supplied_hash
    return expected_prev


def write_therapy_record(therapy_root: str | os.PathLike[str], record: Mapping[str, Any]) -> dict[str, Any]:
    """Write one immutable record, append one hash-linked ledger row, and read both back.

    The caller must pass the exact authorized Therapy root. This function does
    not discover, substitute, or create another carrier.
    """
    root = Path(therapy_root)
    if root.is_symlink():
        raise OSError("THERAPY_ROOT_MUST_NOT_BE_SYMLINK")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))

    item = dict(record)
    track_id = item.get("track_id")
    if track_id not in TRACK_IDS:
        raise ValueError("INVALID_TRACK_ID")
    stamp = item.get("timestamp")
    parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    date_dir = parsed.date().isoformat()
    pair = item.get("conflict_pair")
    if not isinstance(pair, Mapping):
        raise ValueError("CONFLICT_PAIR_REQUIRED")
    current_hash = str(pair.get("turn_B", {}).get("raw_sha256", ""))
    if not current_hash.startswith("sha256:"):
        raise ValueError("CURRENT_TURN_RAW_SHA256_REQUIRED")
    short_hash = current_hash.split(":", 1)[1][:12]
    n_plus = int(item.get("n_plus", 0))
    relative_record = Path("CONFLICT_TRACE") / date_dir / (
        f"{track_id}_{n_plus}_{short_hash}.json"
    )
    target = root / relative_record
    target.parent.mkdir(parents=True, exist_ok=True)
    resolved_target_parent = target.parent.resolve(strict=True)
    if resolved_target_parent != root and root not in resolved_target_parent.parents:
        raise OSError("THERAPY_TARGET_ESCAPES_AUTHORIZED_ROOT")
    if target.exists() or target.is_symlink():
        raise FileExistsError(str(target))
    ledger = root / "therapy_ledger.jsonl"

    with _ledger_lock(ledger) as stream:
        prev_hash = _validated_ledger_chain(stream)
        item["x_prev_hash"] = ("sha256:" + prev_hash.split(":", 1)[-1]) if prev_hash else None
        item["status"] = "TRACED_AND_STORED"
        payload = (json.dumps(item, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        digest = sha256_bytes(payload)

        # Exclusive creation: never overwrite an earlier incident record.
        with target.open("xb") as out:
            out.write(payload)
            out.flush()
            os.fsync(out.fileno())
        readback = target.read_bytes()
        if readback != payload or sha256_bytes(readback) != digest:
            raise OSError("THERAPY_RECORD_READBACK_MISMATCH")

        ledger_entry = {
            "prev_hash": prev_hash,
            "record_path": str(relative_record).replace("\\", "/"),
            "raw_sha256": digest,
            "root_cause_category": item.get("root_cause_category"),
            "tool_call_id": item.get("root_cause_evidence", {}).get("tool_call_id"),
            "readback_ok": True,
        }
        entry_without_hash = (
            json.dumps(ledger_entry, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n"
        ).encode("utf-8")
        entry_hash = sha256_bytes(entry_without_hash)
        ledger_entry["entry_sha256"] = entry_hash
        line = (
            json.dumps(ledger_entry, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n"
        ).encode("utf-8")
        stream.seek(0, os.SEEK_END)
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())

        stream.seek(0)
        ledger_lines = [row for row in stream.read().splitlines() if row.strip()]
        if not ledger_lines or ledger_lines[-1] != line.rstrip(b"\n"):
            raise OSError("THERAPY_LEDGER_READBACK_MISMATCH")

        return {
            "source": EXECUTOR_SOURCE,
            "artifact_path": str(target),
            "artifact_sha256": digest,
            "ledger_path": str(ledger),
            "ledger_entry_sha256": entry_hash,
            "tool_call_id": ledger_entry["tool_call_id"],
            "readback_ok": True,
            "ledger_readback_ok": True,
            "record": item,
        }


def verify_therapy_receipt(receipt: Mapping[str, Any]) -> bool:
    """Verify the exact stored record and its corresponding append-only ledger row."""
    if not isinstance(receipt, Mapping) or receipt.get("source") != EXECUTOR_SOURCE:
        return False
    if receipt.get("readback_ok") is not True or receipt.get("ledger_readback_ok") is not True:
        return False
    artifact = Path(str(receipt.get("artifact_path", "")))
    ledger = Path(str(receipt.get("ledger_path", "")))
    if "02_therapy" not in {part.casefold() for part in artifact.parts}:
        return False
    if ledger.name != "therapy_ledger.jsonl" or len(artifact.parents) < 3 or ledger.parent != artifact.parents[2]:
        return False
    try:
        raw = artifact.read_bytes()
        if sha256_bytes(raw) != receipt.get("artifact_sha256"):
            return False
        ledger_bytes = ledger.read_bytes()
        _validated_ledger_chain(BytesIO(ledger_bytes))
        rows = [
            json.loads(line.decode("utf-8"))
            for line in ledger_bytes.splitlines()
            if line.strip()
        ]
        return any(
            row.get("record_path") == str(artifact.relative_to(ledger.parent)).replace("\\", "/")
            and row.get("raw_sha256") == receipt.get("artifact_sha256")
            and row.get("entry_sha256") == receipt.get("ledger_entry_sha256")
            and row.get("readback_ok") is True
            for row in rows
        )
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return False


def execute_conflict_pipeline(
    *,
    checkpoint: Any,
    checkpoint_path: str | os.PathLike[str],
    therapy_root: str | os.PathLike[str],
    track_id: str,
    device_id: str,
    n_plus: int,
    previous_turn: Mapping[str, Any],
    current_turn: Mapping[str, Any],
    machine_events: Iterable[Mapping[str, Any]],
    x_prev_hash: str | None = None,
    timestamp: str | None = None,
    therapy_impact: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Freeze writes, persist the state, write Therapy, verify both, then advance N+1.

    Exceptions from the exact OS/provider operation are deliberately allowed to
    propagate unchanged. A failed Therapy write leaves the persisted checkpoint
    frozen and does not advance state_n.
    """
    from runtime.continuity_guard import (
        Checkpoint,
        append_contradiction_event,
        load_checkpoint,
        release_track_write_freeze,
        save_checkpoint,
    )

    if not isinstance(checkpoint, Checkpoint):
        raise TypeError("DURABLE_CHECKPOINT_REQUIRED")
    checkpoint_file = Path(checkpoint_path)
    record = build_conflict_record(
        track_id=track_id,
        device_id=device_id,
        n_plus=n_plus,
        previous_turn=previous_turn,
        current_turn=current_turn,
        machine_events=machine_events,
        x_prev_hash=x_prev_hash,
        timestamp=timestamp,
        therapy_impact=therapy_impact,
    )

    # Phase 1: freeze non-Therapy writes and durably preserve the exact pair.
    append_contradiction_event(checkpoint, record)
    save_checkpoint(checkpoint_file, checkpoint)
    frozen_bytes = checkpoint_file.read_bytes()
    frozen_sha = sha256_bytes(frozen_bytes)
    frozen_readback = load_checkpoint(checkpoint_file)
    if (
        frozen_readback is None
        or not frozen_readback.track_write_frozen
        or not frozen_readback.contradiction_history
        or frozen_readback.contradiction_history[-1].get("conflict_pair") != record.get("conflict_pair")
    ):
        raise OSError("STATE_LEDGER_FREEZE_READBACK_MISMATCH")

    # Phase 2: exact Therapy target write + ledger append + provider-independent readback.
    receipt = write_therapy_record(therapy_root, record)
    if not verify_therapy_receipt(receipt):
        raise OSError("THERAPY_RECEIPT_VERIFICATION_FAILED")

    # Phase 3: update checkpoint only after the Therapy receipt is verified.
    checkpoint.contradiction_history[-1] = receipt["record"]
    release_track_write_freeze(checkpoint, receipt)
    save_checkpoint(checkpoint_file, checkpoint)
    final_bytes = checkpoint_file.read_bytes()
    final_sha = sha256_bytes(final_bytes)
    final_readback = load_checkpoint(checkpoint_file)
    if (
        final_readback is None
        or final_readback.track_write_frozen
        or final_readback.state_n != checkpoint.state_n
        or not final_readback.contradiction_history
        or final_readback.contradiction_history[-1].get("status") != "TRACED_AND_STORED"
    ):
        raise OSError("STATE_LEDGER_FINAL_READBACK_MISMATCH")

    return {
        **receipt,
        "state_ledger_path": str(checkpoint_file),
        "state_ledger_frozen_sha256": frozen_sha,
        "state_ledger_final_sha256": final_sha,
        "state_ledger_readback_ok": True,
        "state_n_plus": final_readback.state_n,
        "track_write_frozen": final_readback.track_write_frozen,
        "readback_ok": True,
    }
