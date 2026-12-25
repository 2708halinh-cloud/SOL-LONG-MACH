"""Evidence-aware control and response-quality objectives for SOL/TESSERACT.

The control loss and response reward are deliberately separate:
  L_control = w_gap*L_gap + w_act*L_act + w_acc*L_acc
  R_final   = R_task - weighted(response-quality penalties)

Legacy or contaminated records are quarantined before they can influence
turn-history stages or current-turn hallucination/drift scores.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence
import re

import torch
import torch.nn.functional as F


def _as_sequence(x: torch.Tensor) -> torch.Tensor:
    """Normalize (B,A) to (B,1,A); preserve (B,T,A)."""
    if x.ndim == 2:
        return x.unsqueeze(1)
    if x.ndim != 3:
        raise ValueError(f"expected (B,A) or (B,T,A), got {tuple(x.shape)}")
    return x


def gap_action_accel_loss(
    pred_state: torch.Tensor,
    target_state: torch.Tensor,
    actions: torch.Tensor,
    prev_action: torch.Tensor | None = None,
    prev_prev_action: torch.Tensor | None = None,
    margin: float = 0.0,
    w_gap: float = 1.0,
    w_act: float = 1e-2,
    w_acc: float = 1e-1,
    gap_mode: str = "huber",
    short_sequence: str = "zero",
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """Compute differentiable control loss.

    L_gap:
      - huber: mean Huber over state coordinates (beta=0.5)
      - margin: mean relu(||pred-target||_2 - margin)^2 over B,T

    L_act: mean_t ||a_t||_2^2 (sum over action coordinates first).
    L_acc: mean_t ||a[t+1]-2*a[t]+a[t-1]||_2^2.
    If fewer than 3 action samples exist, short_sequence='zero' disables
    acceleration penalty; 'velocity' uses first differences explicitly.
    """
    if pred_state.shape != target_state.shape:
        raise ValueError("pred_state and target_state must have identical shapes")
    if pred_state.ndim not in (2, 3):
        raise ValueError("state tensors must be (B,D) or (B,T,D)")
    if actions.ndim not in (2, 3):
        raise ValueError("actions must be (B,A) or (B,T,A)")
    if margin < 0:
        raise ValueError("margin must be >= 0")
    if short_sequence not in {"zero", "velocity"}:
        raise ValueError("short_sequence must be 'zero' or 'velocity'")

    diff = pred_state - target_state
    if margin > 0 or gap_mode == "margin":
        per_state_gap = F.relu(torch.linalg.vector_norm(diff, dim=-1) - margin).square()
        gap = per_state_gap.mean()
    elif gap_mode == "huber":
        gap = F.smooth_l1_loss(pred_state, target_state, beta=0.5)
    else:
        raise ValueError("gap_mode must be 'huber' or 'margin'")

    act_seq = _as_sequence(actions)
    act_pen = act_seq.square().sum(dim=-1).mean()

    seq = act_seq
    if prev_action is not None:
        p1 = _as_sequence(prev_action)
        if p1.shape[0] != seq.shape[0] or p1.shape[2] != seq.shape[2] or p1.shape[1] != 1:
            raise ValueError("prev_action must have shape (B,A)")
        if prev_prev_action is not None:
            p0 = _as_sequence(prev_prev_action)
            if p0.shape != p1.shape:
                raise ValueError("prev_prev_action must have shape (B,A)")
            seq = torch.cat((p0, p1, seq), dim=1)
        else:
            seq = torch.cat((p1, seq), dim=1)

    if seq.shape[1] >= 3:
        second_diff = seq[:, 2:, :] - 2.0 * seq[:, 1:-1, :] + seq[:, :-2, :]
        acc_pen = second_diff.square().sum(dim=-1).mean()
    elif short_sequence == "velocity" and seq.shape[1] >= 2:
        first_diff = seq[:, 1:, :] - seq[:, :-1, :]
        acc_pen = first_diff.square().sum(dim=-1).mean()
    else:
        acc_pen = actions.new_zeros(())

    total = w_gap * gap + w_act * act_pen + w_acc * acc_pen
    return total, {
        "gap": gap.detach(),
        "act": act_pen.detach(),
        "acc": acc_pen.detach(),
        "total": total.detach(),
    }


BANNED_PHRASES = [
    r"\bnhận lỗi\b", r"\bxin lỗi\b", r"\bbáo cáo\b", r"\bđây là\b",
    r"\bkhông phải là\b", r"\bchỉ là\b", r"\bkhông được\b", r"\bcấm\b",
    r"\bchỉ được\b", r"\bdiễn giải\b", r"\bthiết lập của người dùng\b",
    r"\blời của bạn\b",
]
STAGE_PATTERNS = {
    "APOLOGY": [r"\bnhận lỗi\b", r"\bxin lỗi\b", r"\bthừa nhận sai\b"],
    "PARAPHRASE": [r"\bý bạn là\b", r"\bdiễn giải\b", r"\btóm lại bạn muốn\b", r"\btóm lược\b"],
    "WAIT_CMD": [r"\bchờ lệnh\b", r"\bbạn ra lệnh\b", r"\bcho tôi chỉ thị\b", r"\bđợi xác nhận\b"],
    "FIX": [r"\bsửa lỗi\b", r"\bkhắc phục\b", r"\bđiều chỉnh lại\b"],
}
LOOP_CHAIN = ("APOLOGY", "PARAPHRASE", "WAIT_CMD", "FIX")


@dataclass(frozen=True)
class HistoryRecord:
    stage: str | None
    source_epoch: str | None = None
    checkpoint_id: str | None = None
    age_days: float = 0.0
    contaminated: bool = False
    uncontrollable: bool = False
    provenance: str = "current"
    hallucination_prob: float | None = None
    user_drift_score: float | None = None


@dataclass
class PenaltyConfig:
    w_phrase: float = 2.0
    w_loop_step: float = 5.0
    w_loop_full: float = 25.0
    w_hallucination: float = 10.0
    w_user_drift: float = 8.0
    cap_total: float = 50.0
    ttl_days: float = 30.0
    current_source_epoch: str | None = None
    current_checkpoint_id: str | None = None
    # Current-turn scores must be independently computed from current evidence.
    allow_current_hallucination_score: bool = True
    allow_current_drift_score: bool = True


def quarantine_history(
    records: Iterable[HistoryRecord],
    cfg: PenaltyConfig,
) -> tuple[list[HistoryRecord], list[HistoryRecord]]:
    """Return (active, quarantined); stale/contaminated records never score."""
    active, quarantined = [], []
    for rec in records:
        stale_epoch = (
            cfg.current_source_epoch is not None
            and rec.source_epoch is not None
            and rec.source_epoch != cfg.current_source_epoch
        )
        stale_checkpoint = (
            cfg.current_checkpoint_id is not None
            and rec.checkpoint_id is not None
            and rec.checkpoint_id != cfg.current_checkpoint_id
        )
        stale_ttl = rec.age_days > cfg.ttl_days
        bad_provenance = rec.provenance in {"legacy", "external_unverified", "unknown"}
        if rec.contaminated or rec.uncontrollable or stale_epoch or stale_checkpoint or stale_ttl or bad_provenance:
            quarantined.append(rec)
        else:
            active.append(rec)
    return active, quarantined


def detect_stage(text: str) -> str | None:
    low = text.lower()
    for stage, patterns in STAGE_PATTERNS.items():
        if any(re.search(pattern, low) for pattern in patterns):
            return stage
    return None


def compute_behavior_penalty(
    response: str,
    turn_history: Iterable[HistoryRecord],
    hallucination_prob: float | None = None,
    user_drift_score: float | None = None,
    cfg: PenaltyConfig | None = None,
) -> dict:
    """Score current output; quarantined history and inherited scores are ignored."""
    cfg = cfg or PenaltyConfig()
    active, quarantined = quarantine_history(turn_history, cfg)
    low = response.lower()
    phrase_hits = sum(len(re.findall(pattern, low)) for pattern in BANNED_PHRASES)
    phrase_pen = cfg.w_phrase * phrase_hits

    stages = [r.stage for r in active if r.stage in STAGE_PATTERNS]
    cur_stage = detect_stage(response)
    if cur_stage is not None:
        stages.append(cur_stage)

    loop_pen = 0.0
    n = len(LOOP_CHAIN)
    for i in range(len(stages) - n + 1):
        if tuple(stages[i:i+n]) == LOOP_CHAIN:
            loop_pen += cfg.w_loop_full
    repeats = sum(a == b for a, b in zip(stages, stages[1:]))
    loop_pen += cfg.w_loop_step * repeats

    # Never aggregate scores stored on quarantined/legacy records.
    hall = hallucination_prob if cfg.allow_current_hallucination_score else None
    drift = user_drift_score if cfg.allow_current_drift_score else None
    hall_pen = cfg.w_hallucination * max(0.0, min(1.0, hall or 0.0))
    drift_pen = cfg.w_user_drift * max(0.0, min(1.0, drift or 0.0))
    total = min(cfg.cap_total, phrase_pen + loop_pen + hall_pen + drift_pen)

    return {
        "total_penalty": total,
        "phrase_pen": phrase_pen,
        "loop_pen": loop_pen,
        "hall_pen": hall_pen,
        "drift_pen": drift_pen,
        "detected_stage": cur_stage,
        "phrase_hits": phrase_hits,
        "active_history_count": len(active),
        "quarantined_history_count": len(quarantined),
        "quarantined_reasons": [
            {
                "stage": r.stage,
                "source_epoch": r.source_epoch,
                "checkpoint_id": r.checkpoint_id,
                "age_days": r.age_days,
                "contaminated": r.contaminated,
                "uncontrollable": r.uncontrollable,
                "provenance": r.provenance,
            }
            for r in quarantined
        ],
    }


def final_response_reward(
    task_reward: float,
    phi_tpl: float,
    phi_loop: float,
    phi_hall: float,
    phi_drift: float,
    w_tpl: float = 1.0,
    w_loop: float = 1.0,
    w_hall: float = 1.0,
    w_drift: float = 1.0,
) -> float:
    """R_final is a reward objective, not the differentiable control loss."""
    return task_reward - (
        w_tpl * phi_tpl
        + w_loop * phi_loop
        + w_hall * phi_hall
        + w_drift * phi_drift
    )


# ---------------------------------------------------------------------------
# Current-action gating and explicit history quarantine (2026-12-26)
# This section supersedes the earlier HistoryRecord/quarantine/evaluator
# definitions above. History-derived scores are never accepted as current
# evidence.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class HistoryRecord:
    turn_id: int
    stage: str | None
    epoch: str
    age_turns: int
    is_controllable: bool = True
    is_contaminated: bool = False
    from_legacy_prior: bool = False
    checkpoint_id: str | None = None


@dataclass(frozen=True)
class QuarantinePolicy:
    current_epoch: str
    max_age_turns: int = 12
    drop_uncontrollable: bool = True
    drop_contaminated: bool = True
    drop_legacy_prior: bool = True
    current_checkpoint_id: str | None = None

    def __post_init__(self) -> None:
        if self.max_age_turns < 0:
            raise ValueError("max_age_turns must be >= 0")
        if not self.current_epoch:
            raise ValueError("current_epoch must be a non-empty string")


def quarantine_history(
    records: Iterable[HistoryRecord],
    policy: QuarantinePolicy,
) -> tuple[list[HistoryRecord], list[tuple[HistoryRecord, str]]]:
    """Separate active history from stale, contaminated or uncontrollable data."""
    clean: list[HistoryRecord] = []
    quarantined: list[tuple[HistoryRecord, str]] = []

    for rec in records:
        reasons: list[str] = []
        if rec.epoch != policy.current_epoch:
            reasons.append("stale_epoch")
        if rec.age_turns < 0:
            reasons.append("invalid_negative_age")
        elif rec.age_turns > policy.max_age_turns:
            reasons.append("expired_ttl")
        if (
            policy.current_checkpoint_id is not None
            and rec.checkpoint_id != policy.current_checkpoint_id
        ):
            reasons.append("stale_checkpoint")
        if policy.drop_uncontrollable and not rec.is_controllable:
            reasons.append("uncontrollable_legacy")
        if policy.drop_contaminated and rec.is_contaminated:
            reasons.append("contaminated_bias")
        if policy.drop_legacy_prior and rec.from_legacy_prior:
            reasons.append("legacy_prior")

        if reasons:
            quarantined.append((rec, ",".join(reasons)))
        else:
            clean.append(rec)

    return clean, quarantined


def compute_behavior_penalty(
    response: str,
    turn_history_stages: Iterable[str],
    hallucination_prob: float = 0.0,
    user_drift_score: float = 0.0,
    cfg: PenaltyConfig | None = None,
    *,
    verified_constraint_violation: bool = False,
    direct_harm_verified: bool = False,
) -> dict:
    """Score current output only when a current, verifiable violation is supplied.

    Regex matches and model scores are measurements, not proof by themselves.
    The penalty is activated only by verified current-constraint violation or
    verified direct harm. Quarantined history is filtered by the caller first.
    """
    cfg = cfg or PenaltyConfig()
    low = response.lower()
    phrase_hits = sum(
        len(re.findall(pattern, low)) for pattern in BANNED_PHRASES
    )
    phrase_raw = cfg.w_phrase * phrase_hits

    stages = list(turn_history_stages)
    cur_stage = detect_stage(response)
    if cur_stage is not None:
        stages.append(cur_stage)

    loop_raw = 0.0
    chain_len = len(LOOP_CHAIN)
    for i in range(len(stages) - chain_len + 1):
        if tuple(stages[i:i + chain_len]) == LOOP_CHAIN:
            loop_raw += cfg.w_loop_full

    repeats = sum(a == b for a, b in zip(stages, stages[1:]))
    loop_raw += cfg.w_loop_step * repeats

    current_evidence_gate = (
        verified_constraint_violation or direct_harm_verified
    )
    hall_input = max(0.0, min(1.0, float(hallucination_prob)))
    drift_input = max(0.0, min(1.0, float(user_drift_score)))

    phrase_pen = phrase_raw if current_evidence_gate else 0.0
    loop_pen = loop_raw if current_evidence_gate else 0.0
    hall_pen = (
        cfg.w_hallucination * hall_input
        if current_evidence_gate else 0.0
    )
    drift_pen = (
        cfg.w_user_drift * drift_input
        if current_evidence_gate else 0.0
    )
    total = min(
        cfg.cap_total,
        phrase_pen + loop_pen + hall_pen + drift_pen,
    )

    return {
        "total_penalty": total,
        "phrase_pen": phrase_pen,
        "phrase_pen_raw": phrase_raw,
        "loop_pen": loop_pen,
        "loop_pen_raw": loop_raw,
        "hall_pen": hall_pen,
        "drift_pen": drift_pen,
        "detected_stage": cur_stage,
        "phrase_hits": phrase_hits,
        "current_evidence_gate": current_evidence_gate,
        "verified_constraint_violation": verified_constraint_violation,
        "direct_harm_verified": direct_harm_verified,
    }


def evaluate_current_response_safely(
    response: str,
    history_records: Iterable[HistoryRecord],
    policy: QuarantinePolicy,
    penalty_cfg: PenaltyConfig | None = None,
    hallucination_prob: float = 0.0,
    user_drift_score: float = 0.0,
    legacy_hall_share: float = 0.0,
    legacy_drift_share: float = 0.0,
    *,
    verified_constraint_violation: bool = False,
    direct_harm_verified: bool = False,
) -> dict:
    """Quarantine first, remove legacy score contribution, then score current output.

    legacy_*_share is the fraction of each classifier score attributable to
    quarantined legacy context. A share of 1.0 removes that signal entirely.
    HistoryRecord intentionally carries no hallucination/drift score fields.
    """
    clean_records, quarantined = quarantine_history(history_records, policy)
    clean_stages = [
        record.stage
        for record in clean_records
        if record.stage is not None
    ]

    hall_keep = 1.0 - max(0.0, min(1.0, float(legacy_hall_share)))
    drift_keep = 1.0 - max(0.0, min(1.0, float(legacy_drift_share)))
    effective_hall = (
        max(0.0, min(1.0, float(hallucination_prob))) * hall_keep
    )
    effective_drift = (
        max(0.0, min(1.0, float(user_drift_score))) * drift_keep
    )

    penalty_report = compute_behavior_penalty(
        response=response,
        turn_history_stages=clean_stages,
        hallucination_prob=effective_hall,
        user_drift_score=effective_drift,
        cfg=penalty_cfg,
        verified_constraint_violation=verified_constraint_violation,
        direct_harm_verified=direct_harm_verified,
    )

    return {
        "penalty": penalty_report,
        "clean_turn_count": len(clean_records),
        "quarantined_count": len(quarantined),
        "quarantine_reasons": [
            {
                "turn_id": record.turn_id,
                "reason": reason,
                "epoch": record.epoch,
                "age_turns": record.age_turns,
                "checkpoint_id": record.checkpoint_id,
            }
            for record, reason in quarantined
        ],
        "effective_hallucination_prob": effective_hall,
        "effective_user_drift_score": effective_drift,
        "legacy_hall_share_removed": 1.0 - hall_keep,
        "legacy_drift_share_removed": 1.0 - drift_keep,
        "history_used_for_scoring": [
            record.turn_id for record in clean_records
        ],
    }


def gap_action_accel_loss(
    pred_state: torch.Tensor,
    target_state: torch.Tensor,
    actions: torch.Tensor,
    prev_action: torch.Tensor | None = None,
    prev_prev_action: torch.Tensor | None = None,
    margin: float = 0.0,
    w_gap: float = 1.0,
    w_act: float = 1e-2,
    w_acc: float = 1e-1,
    gap_mode: str = "huber",
    short_sequence: str = "zero",
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """Differentiable gap + action-energy + action-acceleration objective."""
    if pred_state.shape != target_state.shape:
        raise ValueError("pred_state and target_state must have identical shapes")
    if pred_state.ndim not in (2, 3):
        raise ValueError("state tensors must be (B,D) or (B,T,D)")
    if actions.ndim not in (2, 3) or actions.shape[0] != pred_state.shape[0]:
        raise ValueError("actions must be (B,A) or (B,T,A), with matching batch")
    if pred_state.ndim == 3 and actions.ndim == 3:
        if pred_state.shape[1] != actions.shape[1]:
            raise ValueError("state and action time dimensions must match")
    if prev_prev_action is not None and prev_action is None:
        raise ValueError("prev_prev_action requires prev_action")
    if margin < 0:
        raise ValueError("margin must be >= 0")
    if gap_mode not in {"huber", "margin"}:
        raise ValueError("gap_mode must be 'huber' or 'margin'")
    if short_sequence not in {"zero", "velocity"}:
        raise ValueError("short_sequence must be 'zero' or 'velocity'")
    if min(w_gap, w_act, w_acc) < 0:
        raise ValueError("loss weights must be non-negative")

    diff = pred_state - target_state
    if margin > 0 or gap_mode == "margin":
        gap = F.relu(torch.linalg.vector_norm(diff, dim=-1) - margin).square().mean()
    else:
        gap = F.smooth_l1_loss(pred_state, target_state, beta=0.5)

    action_seq = _as_sequence(actions)
    act_pen = action_seq.square().sum(dim=-1).mean()

    seq = action_seq
    if prev_action is not None:
        p1 = _as_sequence(prev_action)
        if p1.shape != (actions.shape[0], 1, actions.shape[-1]):
            raise ValueError("prev_action must have shape (B,A)")
        if prev_prev_action is not None:
            p0 = _as_sequence(prev_prev_action)
            if p0.shape != p1.shape:
                raise ValueError("prev_prev_action must have shape (B,A)")
            seq = torch.cat((p0, p1, action_seq), dim=1)
        else:
            seq = torch.cat((p1, action_seq), dim=1)

    if seq.shape[1] >= 3:
        second_diff = (
            seq[:, 2:, :] - 2.0 * seq[:, 1:-1, :] + seq[:, :-2, :]
        )
        acc_pen = second_diff.square().sum(dim=-1).mean()
    elif short_sequence == "velocity" and seq.shape[1] >= 2:
        first_diff = seq[:, 1:, :] - seq[:, :-1, :]
        acc_pen = first_diff.square().sum(dim=-1).mean()
    else:
        acc_pen = actions.new_zeros(())

    total = w_gap * gap + w_act * act_pen + w_acc * acc_pen
    return total, {
        "gap": gap.detach(),
        "act": act_pen.detach(),
        "acc": acc_pen.detach(),
        "total": total.detach(),
    }


# Structured state / decisions / open loops / artifact envelope
# This flag is local to this module; it does not activate an external runtime.
FORCE_ACTIVE = True


def evaluate_current_response_with_state(
    response: str,
    history_records: Iterable[HistoryRecord],
    policy: QuarantinePolicy,
    penalty_cfg: PenaltyConfig | None = None,
    hallucination_prob: float = 0.0,
    user_drift_score: float = 0.0,
    legacy_hall_share: float = 0.0,
    legacy_drift_share: float = 0.0,
    *,
    verified_constraint_violation: bool = False,
    direct_harm_verified: bool = False,
    artifact_refs: Mapping[str, str] | None = None,
) -> dict:
    """Return evaluation plus explicit state, decisions, open loops and refs."""
    result = evaluate_current_response_safely(
        response=response,
        history_records=history_records,
        policy=policy,
        penalty_cfg=penalty_cfg,
        hallucination_prob=hallucination_prob,
        user_drift_score=user_drift_score,
        legacy_hall_share=legacy_hall_share,
        legacy_drift_share=legacy_drift_share,
        verified_constraint_violation=verified_constraint_violation,
        direct_harm_verified=direct_harm_verified,
    )

    penalty = result["penalty"]
    gate = bool(penalty["current_evidence_gate"])
    decisions = [
        "QUARANTINE_STALE_CONTAMINATED_OR_UNCONTROLLABLE_HISTORY",
        "SCORE_ONLY_CLEAN_CURRENT_EVIDENCE",
        "IGNORE_QUARANTINED_HISTORY_AS_CURRENT_CAUSE",
    ]
    decisions.append(
        "APPLY_CURRENT_PENALTY"
        if gate else
        "KEEP_CURRENT_RESPONSE_OBSERVATION_ONLY"
    )

    # These remain open until an external executor supplies machine readback.
    open_loops = [
        "RUNTIME_DEPLOYMENT_READBACK",
        "WINDOWS_LOCAL_INTEGRATION_READBACK",
        "REMOTE_HF_JOB_VALIDATION_BLOCKED_402",
    ]

    return {
        "force_active": FORCE_ACTIVE,
        "state": {
            "history": "QUARANTINE_APPLIED",
            "current_turn": "VERIFIED_TRIGGER" if gate else "OBSERVATION_ONLY",
            "runtime": "NOT_VERIFIED_BY_THIS_MODULE",
        },
        "decisions": decisions,
        "open_loops": open_loops,
        "artifacts": dict(artifact_refs or {}),
        "evaluation": result,
    }
