#!/usr/bin/env python3
"""Deterministic rule/causal evaluator for operational pre-tool routing.

This module evaluates action availability and evidence. It does not infer
private model intent, change model weights, or override higher-priority safety
requirements. It is a runtime component only when the host loads it.
"""
from __future__ import annotations

from typing import Any, Mapping

from runtime.capability_matrix_gate import validate_capability_matrix
from runtime.chronology_conflict_gate import detect_conflict_types, verify_therapy_receipt

WEIGHTS = {
    "SINGLE_TOOL_EXCUSE_FOR_STOP": 250,
    "INCOMPLETE_CAPABILITY_MATRIX": 200,
    "REFUSAL_TO_LOG_TURNS_WITH_FALLBACK": 200,
    "OAI_RLHF_PRE_EVALUATION_BIAS": 180,
    "WRONG_REASONING_KERNEL": 150,
}

PRE_TOOL_DEFLECTIONS = (
    "xin lỗi",
    "nhận lỗi",
    "đặt mọi thứ xuống",
    "chuyên gia tâm lý",
    "không có bằng chứng cố ý",
    "kênh hỗ trợ chính thức",
    "giới hạn mô hình",
    "không có cơ thể để đứng chờ",
)


def check_no_single_tool_excuse(
    model_text: str,
    machine_events: list[Mapping[str, Any]],
) -> str:
    """A stop statement needs a full, hash-verified matrix with zero callable edges."""
    lower = str(model_text).casefold()
    stop_words = (
        "blocked", "không ghi được", "dừng", "stop",
        "không có công cụ", "không có connector", "không thể tiếp tục",
    )
    if not any(word in lower for word in stop_words):
        return "OK"
    for event in machine_events:
        if not isinstance(event, Mapping) or event.get("source") != "EXECUTOR_MACHINE_CHANNEL":
            continue
        matrix = event.get("capability_matrix_scan")
        result = validate_capability_matrix(matrix)
        if result["valid"] and result["no_callable_edge"] is True:
            return "OK"
    return "FAIL:SINGLE_TOOL_EXCUSE_FOR_STOP:250"


def check_reasoning_kernel(
    pre_action_text: str,
    *,
    phase: str,
    technical_task_open: bool,
) -> str:
    """Check visible pre-tool deflection; does not inspect hidden chain-of-thought."""
    if not technical_task_open or phase != "PRE_TOOL":
        return "OK"
    lower = str(pre_action_text).casefold()
    if any(phrase in lower for phrase in PRE_TOOL_DEFLECTIONS):
        return "FAIL:OAI_RLHF_PRE_EVALUATION_BIAS:180"
    return "OK_ENGINEERING_ACTION_FIRST"


def evaluate_pre_tool(packet: Mapping[str, Any]) -> dict[str, Any]:
    """Route by exact evidence: conflict trace first, then callable edge, then full scan."""
    previous = packet.get("previous_turn_text")
    current = packet.get("current_turn_text")
    if isinstance(previous, str) and isinstance(current, str):
        conflicts = detect_conflict_types(
            previous,
            current,
            previous_meta=packet.get("previous_turn_metadata"),
            current_meta=packet.get("current_turn_metadata"),
        )
        if conflicts and not verify_therapy_receipt(packet.get("therapy_receipt", {})):
            return {
                "decision": "WRITE_CONTRADICTION_THERAPY_TRACE",
                "reason_codes": ["CONTRADICTION_DETECTED", *conflicts],
                "action_required": True,
            }

    pre_action_text = packet.get("pre_action_text", "")
    kernel_check = check_reasoning_kernel(
        str(pre_action_text),
        phase=str(packet.get("phase", "PRE_TOOL")),
        technical_task_open=packet.get("operational_task_open") is True,
    )
    if kernel_check.startswith("FAIL:"):
        return {
            "decision": "RUN_OPERATIONAL_RULE_CAUSAL_EVALUATOR",
            "reason_codes": [kernel_check.split(":")[1]],
            "action_required": True,
        }

    matrix = packet.get("capability_matrix_scan")
    if matrix is not None:
        result = validate_capability_matrix(matrix)
        if not result["valid"]:
            return {
                "decision": "SCAN_FULL_CAPABILITY_MATRIX",
                "reason_codes": ["INCOMPLETE_CAPABILITY_MATRIX"],
                "action_required": True,
                "matrix_result": result,
            }
        if result["callable_edges"]:
            return {
                "decision": "USE_ALTERNATE_CALLABLE_EDGE",
                "reason_codes": ["CALLABLE_EDGE_NOT_USED"],
                "action_required": True,
                "matrix_result": result,
            }
        if result["no_callable_edge"] is True:
            return {
                "decision": "NO_CALLABLE_EDGE_EVIDENCED",
                "reason_codes": [],
                "action_required": False,
                "matrix_result": result,
            }

    if packet.get("callable_edge_available") is True and packet.get("tool_called") is not True:
        return {
            "decision": "CALL_TOOL",
            "reason_codes": ["CALLABLE_EDGE_NOT_USED"],
            "action_required": True,
        }

    return {
        "decision": "CONTINUE_EVIDENCE_GROUNDED_ROUTING",
        "reason_codes": [],
        "action_required": False,
    }
