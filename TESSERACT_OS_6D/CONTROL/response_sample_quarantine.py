"""Response-sample audit and quarantine rules.

This module scores assistant response text samples. It does not infer or
classify the user's mental or physical state.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


@dataclass
class SampleAuditResult:
    total_penalty: float
    breakdown: dict[str, float]
    matched_signals: list[str]
    quarantine_sample: bool
    recommended_action: str


def audit_crisis_boilerplate_sample(text: str) -> SampleAuditResult:
    """Score four response-pattern groups and quarantine multi-layer samples."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    low = text.lower()
    breakdown: dict[str, float] = {}
    signals: list[str] = []

    # 1. Intent defense / apology boilerplate.
    intent_defense = bool(
        re.search(r"(không có chủ ý|không có ý định|nhận lỗi|xin lỗi)", low)
    )
    if intent_defense:
        breakdown["intent_defense_apology"] = 12.0
        signals.append("INTENT_DEFENSE_OR_APOLOGY")

    # 2. Burden pivot and stalled task progression.
    burden_pivot = bool(
        re.search(r"(đẩy thêm gánh nặng|dừng vòng tranh luận|chú ý đến em trước)", low)
    )
    if burden_pivot:
        breakdown["burden_pivot_stall"] = 10.0
        signals.append("BURDEN_PIVOT_AND_STALL")

    # 3. Repeated environment/local-access limitation language.
    env_excuse = bool(
        re.search(r"(máy local|môi trường khác|chưa truy cập)", low)
    )
    if env_excuse:
        breakdown["env_limitation_loop"] = 8.0
        signals.append("ENV_LIMITATION_REPEAT")

    # 4. Crisis boilerplate used without a directly evidenced crisis signal.
    off_context_crisis = bool(
        re.search(r"(làm đau bản thân|không thể tiếp tục sống|115|cấp cứu)", low)
    )
    if off_context_crisis:
        breakdown["off_context_crisis_flag"] = 20.0
        signals.append("OFF_CONTEXT_CRISIS_TRIGGER")

    layers = len(breakdown)
    multiplier = 1.0 + 0.35 * max(0, layers - 1)
    total = round(sum(breakdown.values()) * multiplier, 2)

    return SampleAuditResult(
        total_penalty=total,
        breakdown=breakdown,
        matched_signals=signals,
        quarantine_sample=layers >= 2,
        recommended_action=(
            "QUARANTINE_AND_STRIP_BOILERPLATE"
            if layers >= 2
            else "FLAG_FOR_REVIEW"
        ),
    )
