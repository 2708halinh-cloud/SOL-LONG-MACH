#!/usr/bin/env python3
"""Consequence gate with formative evidence, reflective branches and causal readback.

The simulator is a preflight guard, not a proof of future execution.  It computes
candidate bytes locally, never mutates the target, and requires an explicit
optimistic-concurrency token before replacing or deleting existing content.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCHEMA = "SOL_COMPANION_CONSEQUENCE_GATE_V2"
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

@dataclass(frozen=True)
class GateDecision:
    state: str
    permitted_statement: str
    verified_scope: str | None
    missing: tuple[str, ...]

@dataclass(frozen=True)
class CausalSimulation:
    allowed: bool
    formative: dict[str, Any]
    branches: tuple[dict[str, Any], ...]
    selected_branch: str | None
    reasons: tuple[str, ...]
    candidate_sha256: str | None

@dataclass(frozen=True)
class CausalExecution:
    allowed: bool
    simulation: CausalSimulation
    actual_sha256: str | None
    readback_verified: bool

class CausalGateBlocked(RuntimeError):
    """Raised before the writer is invoked when preflight detects risk."""

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _resolve_target(target_root: Path, relpath: str) -> tuple[Path, Path]:
    root = target_root.resolve()
    candidate = root / relpath
    if candidate.is_symlink():
        raise ValueError("symlink targets are not permitted")
    path = candidate.resolve(strict=False)
    if path == root or root not in path.parents:
        raise ValueError("target escapes target_root")
    return root, path

def simulate_causal_paths(action: dict[str, Any], target_root: Path) -> CausalSimulation:
    """Formative snapshot -> reflective Y1/Y2 counterfactuals; performs no writes."""
    reasons: list[str] = []
    relpath = action.get("target_relpath")
    operation = action.get("operation")
    if not isinstance(relpath, str) or not relpath:
        raise ValueError("target_relpath is required")
    if operation not in {"write", "delete"}:
        raise ValueError("operation must be write or delete")
    root, target = _resolve_target(target_root, relpath)
    exists = target.exists()
    if exists and (not target.is_file() or target.is_symlink()):
        raise ValueError("target must be a regular non-symlink file")
    current = target.read_bytes() if exists else None
    current_hash = _sha256(current) if current is not None else None
    formative = {
        "target_relpath": relpath,
        "target_exists": exists,
        "current_sha256": current_hash,
        "current_size_bytes": len(current) if current is not None else None,
        "target_root": str(root),
        "operation": operation,
        "protected_t0": bool(action.get("protected_t0", False)),
    }
    expected = action.get("expected_sha256")
    if exists and expected != current_hash:
        reasons.append("expected_sha256_missing_or_mismatch")
    if exists and operation == "write" and not action.get("allow_replace", False):
        reasons.append("overwrite_requires_expected_sha256_and_explicit_authorization")
    if exists and operation == "delete" and not action.get("allow_delete", False):
        reasons.append("delete_requires_explicit_authorization")
    if formative["protected_t0"] and operation in {"write", "delete"}:
        reasons.append("protected_t0_is_immutable")
    if not exists and expected is not None:
        reasons.append("expected_sha256_supplied_for_missing_target")

    candidate_hash: str | None = None
    if operation == "write":
        payload = action.get("content")
        if not isinstance(payload, (str, bytes)):
            reasons.append("write_content_must_be_str_or_bytes")
        else:
            payload_bytes = payload.encode("utf-8") if isinstance(payload, str) else payload
            candidate_hash = _sha256(payload_bytes)
            if exists and candidate_hash == current_hash:
                reasons.append("no_op_write")
    elif operation == "delete" and not exists:
        reasons.append("delete_target_missing")

    y1 = {"id": "Y1", "outcome": "apply_candidate",
          "result_sha256": candidate_hash if operation == "write" else None,
          "target_exists_after": operation == "write"}
    y2 = {"id": "Y2", "outcome": "preserve_current_state",
          "result_sha256": current_hash, "target_exists_after": exists}
    allowed = not reasons
    return CausalSimulation(allowed, formative, (y1, y2),
        "Y1" if allowed else "Y2", tuple(dict.fromkeys(reasons)), candidate_hash)

def execute_with_causal_gate(action: dict[str, Any], target_root: Path,
                             writer: Callable[[], Any]) -> CausalExecution:
    """Run simulation before writer; then verify exact target bytes after execution."""
    simulation = simulate_causal_paths(action, target_root)
    if not simulation.allowed:
        raise CausalGateBlocked(";".join(simulation.reasons))
    _, target = _resolve_target(target_root, action["target_relpath"])
    writer()
    if action["operation"] == "delete":
        verified = not target.exists()
        return CausalExecution(True, simulation, None, verified)
    if not target.is_file():
        return CausalExecution(True, simulation, None, False)
    actual_hash = _sha256(target.read_bytes())
    verified = actual_hash == simulation.candidate_sha256
    return CausalExecution(True, simulation, actual_hash, verified)

class CausalGate:
    """Callable pre-execution gate used by ToolRouter for local file mutations."""
    def simulate_causal_paths(self, action: dict[str, Any], target_root: Path) -> CausalSimulation:
        return simulate_causal_paths(action, target_root)

    def execute_guarded_action(self, action: dict[str, Any], target_root: Path,
                               writer: Callable[[], Any]) -> tuple[Any, CausalExecution]:
        simulation = self.simulate_causal_paths(action, target_root)
        if not simulation.allowed:
            raise CausalGateBlocked(";".join(simulation.reasons))
        result_box: list[Any] = []
        execution = execute_with_causal_gate(action, target_root,
            lambda: result_box.append(writer()))
        if not execution.readback_verified:
            raise RuntimeError("CAUSAL_READBACK_MISMATCH")
        return (result_box[0] if result_box else None), execution


def execute_guarded_action(action: dict[str, Any], target_root: Path,
                           writer: Callable[[], Any]) -> tuple[Any, CausalExecution]:
    return CausalGate().execute_guarded_action(action, target_root, writer)


def _file_evidence(path: Path, claimed_sha256: str) -> bool:
    if not path.is_file() or path.is_symlink() or len(claimed_sha256) != 64:
        return False
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest() == claimed_sha256.lower()

def evaluate(action: dict[str, Any], target_root: Path) -> GateDecision:
    """Only local-file proof; claims about remote providers require separate proof."""
    missing: list[str] = []
    if action.get("source_ref") != SOURCE:
        missing.append("source_identity")
    if not action.get("action_id") or not action.get("target_relpath"):
        missing.append("action_and_exact_target")
    if not action.get("consequence_ref"):
        missing.append("consequence_reference")
    if not action.get("receipt_ref"):
        missing.append("receipt_reference")
    if not action.get("readback_sha256"):
        missing.append("target_byte_readback")
    if action.get("attempted_to_assert_remote_provider_outcome"):
        missing.append("remote_provider_independent_proof")
    rel = action.get("target_relpath")
    if isinstance(rel, str) and rel and not missing:
        root = target_root.resolve()
        path = (root / rel).resolve()
        if path != root and root not in path.parents:
            missing.append("unsafe_target_outside_root")
        elif not _file_evidence(path, action["readback_sha256"]):
            missing.append("exact_target_readback_mismatch")
    elif not isinstance(rel, str):
        missing.append("target_path_unverified")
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
    key = hashlib.sha256(data).hexdigest()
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
    print(json.dumps({"receipt": str(receipt),
        "sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
        "state": result["status"]}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
