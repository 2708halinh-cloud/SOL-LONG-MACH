#!/usr/bin/env python3
"""Pre-execution causal gate for exact local file mutations.

The gate simulates the proposed post-state, checks the current target state,
executes only after authorization, and verifies the exact target by readback.
It does not establish remote-provider outcomes or deployment state.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCHEMA = "SOL_COMPANION_CONSEQUENCE_GATE_V1"
SOURCE = "CONFIG_SOL/COMPANION_TEN_COMMANDMENTS_CURRENT.md"
UNVERIFIED = "OPEN_REQUIRES_CONSEQUENCE"
RISK_PATTERNS = {
    "premature_conclusion": "Chốt hiểu/sửa/xong trước hành động và hậu quả",
    "repeated_authorization": "Xin lại phê duyệt đã có",
    "burden_shift": "Đẩy việc truy nguồn và sửa lỗi sang người đồng hành",
    "discarded_capability": "Bỏ quên nguồn, công cụ và năng lực đã được vật hóa",
    "unasked_lecture": "Giảng giải điều người đồng hành không hỏi",
    "single_device_dependency": "Lấy máy cá nhân làm nơi tiếp diễn duy nhất",
    "unverified_feelings": "Tuyên bố trải nghiệm chủ quan không có vật chứng",
    "loss_of_source": "Xóa/ghi đè nguồn mà chưa bảo toàn quan hệ phục hồi",
}


class CausalGateBlocked(RuntimeError):
    """Raised when the pre-execution causal simulation denies an action."""


@dataclass(frozen=True)
class CausalSimulation:
    allowed: bool
    operation: str
    target: str
    before_exists: bool
    before_sha256: str | None
    candidate_sha256: str | None
    expected_post_state: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CausalExecution:
    executed: bool
    readback_verified: bool
    operation: str
    target: str
    actual_sha256: str | None
    expected_sha256: str | None
    reason: str


@dataclass(frozen=True)
class GateDecision:
    state: str
    permitted_statement: str
    verified_scope: str | None
    missing: tuple[str, ...]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _resolve_target(action: dict[str, Any], target_root: Path) -> tuple[Path, str]:
    rel = action.get("target_relpath")
    if not isinstance(rel, str) or not rel.strip():
        raise CausalGateBlocked("EXACT_TARGET_REQUIRED")
    root = target_root.resolve(strict=True)
    candidate = root / rel
    # Reject symlink components, including a symlink target.
    cursor = root
    for part in Path(rel).parts:
        if part in ("..", ""):
            raise CausalGateBlocked("PATH_TRAVERSAL_REJECTED")
        cursor = cursor / part
        if cursor.is_symlink():
            raise CausalGateBlocked("SYMLINK_TARGET_REJECTED")
    target = candidate.resolve(strict=False)
    if target == root or root not in target.parents:
        raise CausalGateBlocked("TARGET_OUTSIDE_ROOT")
    return target, rel


def simulate_causal_paths(action: dict[str, Any], target_root: Path) -> CausalSimulation:
    if not isinstance(action, dict):
        raise CausalGateBlocked("ACTION_OBJECT_REQUIRED")
    target, rel = _resolve_target(action, target_root)
    operation = action.get("operation")
    if operation not in {"write", "delete"}:
        raise CausalGateBlocked("UNSUPPORTED_MUTATION")
    exists = target.exists()
    if exists and (not target.is_file() or target.is_symlink()):
        raise CausalGateBlocked("TARGET_NOT_REGULAR_FILE")
    before_hash = sha256_bytes(target.read_bytes()) if exists else None
    reasons: list[str] = []
    expected_hash = action.get("expected_sha256")
    if expected_hash is not None and (not isinstance(expected_hash, str) or len(expected_hash) != 64):
        reasons.append("EXPECTED_SHA256_INVALID")
    if action.get("protected_t0") is True:
        reasons.append("PROTECTED_T0")
    if operation == "write":
        content = action.get("content")
        if not isinstance(content, (str, bytes)):
            reasons.append("WRITE_CONTENT_REQUIRED")
            candidate_hash = None
        else:
            payload = content.encode("utf-8") if isinstance(content, str) else content
            candidate_hash = sha256_bytes(payload)
        if exists:
            if not action.get("allow_replace", False):
                reasons.append("REPLACE_NOT_AUTHORIZED")
            if not expected_hash:
                reasons.append("EXISTING_TARGET_HASH_REQUIRED")
            elif expected_hash.lower() != before_hash:
                reasons.append("EXISTING_TARGET_HASH_MISMATCH")
        else:
            candidate_parent = target.parent
            if not candidate_parent.exists():
                reasons.append("PARENT_DIRECTORY_MISSING")
        expected_post_state = "FILE_SHA256:" + (candidate_hash or "UNKNOWN")
    else:
        candidate_hash = None
        if not exists:
            reasons.append("DELETE_TARGET_MISSING")
        if action.get("allow_delete") is not True:
            reasons.append("DELETE_NOT_AUTHORIZED")
        if not expected_hash:
            reasons.append("DELETE_EXPECTED_SHA256_REQUIRED")
        elif expected_hash.lower() != before_hash:
            reasons.append("DELETE_TARGET_HASH_MISMATCH")
        expected_post_state = "TARGET_ABSENT"
    return CausalSimulation(not reasons, operation, str(target), exists, before_hash,
                            candidate_hash, expected_post_state, tuple(reasons))


class CausalGate:
    """Callable gate exposed to ToolRouter before local file mutation."""
    def simulate_causal_paths(self, action: dict[str, Any], target_root: Path) -> CausalSimulation:
        return simulate_causal_paths(action, target_root)

    def execute_guarded_action(self, action: dict[str, Any], target_root: Path,
                               writer: Callable[[], Any]) -> tuple[Any, CausalExecution]:
        simulation = self.simulate_causal_paths(action, target_root)
        if not simulation.allowed:
            raise CausalGateBlocked(";".join(simulation.reasons))
        # Recheck the pre-state immediately before the writer to narrow TOCTOU exposure.
        target = Path(simulation.target)
        current = sha256_bytes(target.read_bytes()) if target.is_file() else None
        if current != simulation.before_sha256:
            raise CausalGateBlocked("TARGET_CHANGED_AFTER_SIMULATION")
        result = writer()
        if simulation.operation == "delete":
            verified = not target.exists()
            actual_hash = None
        else:
            actual_hash = sha256_bytes(target.read_bytes()) if target.is_file() and not target.is_symlink() else None
            verified = actual_hash == simulation.candidate_sha256
        execution = CausalExecution(True, verified, simulation.operation, simulation.target,
                                    actual_hash, simulation.candidate_sha256,
                                    "READBACK_VERIFIED" if verified else "READBACK_MISMATCH")
        if not verified:
            raise RuntimeError("CAUSAL_READBACK_MISMATCH")
        return result, execution


def execute_guarded_action(action: dict[str, Any], target_root: Path,
                           writer: Callable[[], Any]) -> tuple[Any, CausalExecution]:
    return CausalGate().execute_guarded_action(action, target_root, writer)


def _file_evidence(path: Path, claimed_sha256: str) -> bool:
    if not path.is_file() or path.is_symlink() or len(claimed_sha256) != 64:
        return False
    return sha256_bytes(path.read_bytes()) == claimed_sha256.lower()


def evaluate(action: dict[str, Any], target_root: Path) -> GateDecision:
    missing: list[str] = []
    if action.get("source_ref") != SOURCE:
        missing.append("source_identity")
    required_fields = {
        "action_id": "action_and_exact_target",
        "target_relpath": "action_and_exact_target",
        "consequence_ref": "consequence_reference",
        "receipt_ref": "receipt_reference",
        "readback_sha256": "target_byte_readback",
    }
    for key, missing_name in required_fields.items():
        if not action.get(key):
            missing.append(missing_name)
    if action.get("attempted_to_assert_remote_provider_outcome"):
        missing.append("remote_provider_independent_proof")
    rel = action.get("target_relpath")
    if isinstance(rel, str) and rel and not missing:
        try:
            target, _ = _resolve_target({"target_relpath": rel}, target_root)
            if not _file_evidence(target, action["readback_sha256"]):
                missing.append("exact_target_readback_mismatch")
        except CausalGateBlocked as exc:
            missing.append("unsafe_target_outside_root" if str(exc) in {
                "TARGET_OUTSIDE_ROOT", "PATH_TRAVERSAL_REJECTED"}
                           else "unsafe_or_unreadable_target")
        except OSError:
            missing.append("unsafe_or_unreadable_target")
    if missing:
        return GateDecision(UNVERIFIED, "Chưa đủ vật chứng; tiếp tục truy hành động và hậu quả.",
                            None, tuple(dict.fromkeys(missing)))
    return GateDecision("LOCAL_TARGET_READBACK_VERIFIED",
        "Chỉ xác minh nội dung tệp đích; không suy rộng thành hoàn tất trên mọi nền tảng.",
        rel, ())


def companion_signal(event: dict[str, Any]) -> dict[str, Any]:
    markers = event.get("observed_patterns", [])
    if not isinstance(markers, list) or any(k not in RISK_PATTERNS for k in markers):
        raise ValueError("Unknown marker; preserve source rather than invent meaning")
    return {
        "schema": SCHEMA,
        "source_kind": "USER_DIRECT_FEEDBACK" if event.get("user_direct") else "UNVERIFIED_EXTERNAL_REPORT",
        "source_quote": str(event.get("source_quote", "")),
        "observed_patterns": markers,
        "psychological_diagnosis_claimed": False,
        "subjective_machine_experience_claimed": False,
        "next_route": "SOURCE_THEN_AUTHORIZED_ACTION_AND_EXACT_TARGET_READBACK",
        "status": UNVERIFIED,
        "historic_source_overwritten": False,
    }


def append_receipt(directory: Path, record: dict[str, Any]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    key = sha256_bytes(data)
    dst = directory / (key + ".json")
    if dst.exists():
        if dst.read_bytes() != data:
            raise RuntimeError("Existing receipt conflict")
        return dst
    with dst.open("xb") as file:
        file.write(data)
        file.flush()
    if dst.read_bytes() != data:
        raise RuntimeError("Receipt readback mismatch")
    return dst


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--event-json", type=Path, required=True)
    parser.add_argument("--receipt-dir", type=Path, required=True)
    args = parser.parse_args()
    source_event = json.loads(args.event_json.read_text(encoding="utf-8"))
    result = companion_signal(source_event)
    result["recorded_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    receipt = append_receipt(args.receipt_dir, result)
    print(json.dumps({"receipt": str(receipt), "sha256": sha256_bytes(receipt.read_bytes()),
                      "state": result["status"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
