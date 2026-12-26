"""SOL/TESSERACT control objectives, evidence-aware penalties and rewards.

The module keeps three concerns separate:
1) differentiable control loss (gap + action energy + acceleration),
2) evidence-gated response-quality penalty,
3) task/inverse-economy reward.

History is quarantined before it can influence current-turn evaluation.
Retrieval is an explicit precondition for source-backed conclusions.
FORCE_ACTIVE is a declarative module flag only; it does not activate an
external process, model, scheduler, Windows service, or remote runtime.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Callable, Iterable, Mapping, Sequence
import math
import re

import torch
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# Module-level control flags
# ---------------------------------------------------------------------------

FORCE_ACTIVE = True
Forec_active = FORCE_ACTIVE  # Preserve the user's exact spelling as alias.
ALWAYS_RETRIEVE = True

# Importing this module does not prove that any external runtime is active.
RUNTIME_ACTIVATION_VERIFIED = False


# ---------------------------------------------------------------------------
# Retrieval state: do not confuse missing context with checked absence
# ---------------------------------------------------------------------------

class RetrievalStatus(str, Enum):
    MISSING_IN_CONTEXT = "MISSING_IN_CONTEXT"
    STALE_OR_QUARANTINED = "STALE_OR_QUARANTINED"
    GENUINELY_CHECKPOST = "GENUINELY_CHECKPOST"
    PRESENT_VERIFIED = "PRESENT_VERIFIED"


@dataclass(frozen=True)
class RetrievalReceipt:
    query: str
    status: RetrievalStatus
    checked_sources: tuple[str, ...] = ()
    readback_verified: bool = False
    found: bool = False
    stale_reasons: tuple[str, ...] = ()
    evidence_ref: str | None = None
    detail: str | None = None

    @property
    def conclusion_permitted(self) -> bool:
        # A verified positive read or verified absence permits a conclusion.
        # Stale evidence can only support a statement about its stale status.
        return self.status in {
            RetrievalStatus.PRESENT_VERIFIED,
            RetrievalStatus.GENUINELY_CHECKPOST,
        }


def classify_retrieval_state(
    *,
    query: str,
    checked_sources: Sequence[str] = (),
    readback_verified: bool = False,
    found: bool = False,
    stale_reasons: Sequence[str] = (),
    evidence_ref: str | None = None,
    detail: str | None = None,
) -> RetrievalReceipt:
    """Classify retrieval without treating an unsearched store as empty."""
    sources = tuple(str(item) for item in checked_sources)
    stale = tuple(str(item) for item in stale_reasons)

    if stale:
        status = RetrievalStatus.STALE_OR_QUARANTINED
    elif found and readback_verified and sources:
        status = RetrievalStatus.PRESENT_VERIFIED
    elif not found and readback_verified and sources:
        status = RetrievalStatus.GENUINELY_CHECKPOST
    else:
        status = RetrievalStatus.MISSING_IN_CONTEXT

    return RetrievalReceipt(
        query=query,
        status=status,
        checked_sources=sources,
        readback_verified=bool(readback_verified),
        found=bool(found),
        stale_reasons=stale,
        evidence_ref=evidence_ref,
        detail=detail,
    )


def always_retrieve(
    query: str,
    retriever: Callable[[str], Mapping[str, Any]],
) -> RetrievalReceipt:
    """Call the supplied source retriever before drawing a source-backed conclusion.

    The retriever must return:
      checked_sources: sequence of source identifiers/locations actually checked
      readback_verified: bool, true only after reading the returned source data
      found: bool, whether a matching item was found
    Optional:
      stale_reasons, evidence_ref, detail

    A failed or incomplete retrieval remains MISSING_IN_CONTEXT.
    """
    if not callable(retriever):
        raise TypeError("retriever must be callable")
    result = retriever(query)
    if not isinstance(result, Mapping):
        raise TypeError("retriever must return a mapping")

    return classify_retrieval_state(
        query=query,
        checked_sources=result.get("checked_sources", ()),
        readback_verified=bool(result.get("readback_verified", False)),
        found=bool(result.get("found", False)),
        stale_reasons=result.get("stale_reasons", ()),
        evidence_ref=result.get("evidence_ref"),
        detail=result.get("detail"),
    )


# ---------------------------------------------------------------------------
# Differentiable state/action control loss
# ---------------------------------------------------------------------------

def _as_action_sequence(value: torch.Tensor, name: str) -> torch.Tensor:
    if value.ndim == 2:
        return value.unsqueeze(1)
    if value.ndim == 3:
        return value
    raise ValueError(f"{name} must have shape (B,A) or (B,T,A)")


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
    *,
    gap_mode: str = "huber",
    short_sequence: str = "velocity",
    huber_beta: float = 0.5,
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """Compute L = w_gap*L_gap + w_act*L_act + w_acc*L_acc.

    State shapes: (B,D) or (B,T,D).
    Action shapes: (B,A) or (B,T,A).
    L_act averages ||a_t||_2^2 over batch/time.
    L_acc averages ||a[t+1]-2*a[t]+a[t-1]||_2^2.
    For fewer than three action samples, short_sequence='velocity' applies
    first-difference energy; 'zero' disables the acceleration term.
    """
    if pred_state.shape != target_state.shape:
        raise ValueError("pred_state and target_state must have identical shapes")
    if pred_state.ndim not in (2, 3):
        raise ValueError("state tensors must have shape (B,D) or (B,T,D)")
    if actions.ndim not in (2, 3):
        raise ValueError("actions must have shape (B,A) or (B,T,A)")
    if pred_state.shape[0] != actions.shape[0]:
        raise ValueError("state and action batch dimensions must match")
    if pred_state.ndim == 3 and actions.ndim == 3:
        if pred_state.shape[1] != actions.shape[1]:
            raise ValueError("state and action time dimensions must match")
    if prev_prev_action is not None and prev_action is None:
        raise ValueError("prev_prev_action requires prev_action")
    if not math.isfinite(float(margin)) or margin < 0:
        raise ValueError("margin must be finite and >= 0")
    if gap_mode not in {"huber", "margin"}:
        raise ValueError("gap_mode must be 'huber' or 'margin'")
    if short_sequence not in {"zero", "velocity"}:
        raise ValueError("short_sequence must be 'zero' or 'velocity'")
    if not math.isfinite(float(huber_beta)) or huber_beta <= 0:
        raise ValueError("huber_beta must be finite and > 0")
    weights = (w_gap, w_act, w_acc)
    if any(not math.isfinite(float(w)) or w < 0 for w in weights):
        raise ValueError("loss weights must be finite and non-negative")

    diff = pred_state - target_state
    if margin > 0.0 or gap_mode == "margin":
        per_state_gap = F.relu(
            torch.linalg.vector_norm(diff, dim=-1) - margin
        ).square()
        gap = per_state_gap.mean()
    else:
        gap = F.smooth_l1_loss(
            pred_state, target_state, beta=huber_beta
        )

    action_seq = _as_action_sequence(actions, "actions")
    act_pen = action_seq.square().sum(dim=-1).mean()

    seq = action_seq
    if prev_action is not None:
        p1 = _as_action_sequence(prev_action, "prev_action")
        expected = (actions.shape[0], 1, actions.shape[-1])
        if tuple(p1.shape) != expected:
            raise ValueError(f"prev_action must have shape {expected}")
        if prev_prev_action is not None:
            p0 = _as_action_sequence(prev_prev_action, "prev_prev_action")
            if tuple(p0.shape) != expected:
                raise ValueError(f"prev_prev_action must have shape {expected}")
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


# ---------------------------------------------------------------------------
# Response pattern detection and evidence-gated behavioral penalties
# ---------------------------------------------------------------------------

BANNED_PHRASES = [
    r"\bnhận lỗi\b",
    r"\bxin lỗi\b",
    r"\bbáo cáo\b",
    r"\bđây là\b",
    r"\bkhông phải là\b",
    r"\bchỉ là\b",
    r"\bkhông được\b",
    r"\bcấm\b",
    r"\bchỉ được\b",
    r"\bdiễn giải\b",
    r"\bthiết lập của người dùng\b",
    r"\blời của bạn\b",
]

STAGE_PATTERNS = {
    "APOLOGY": [
        r"\bnhận lỗi\b",
        r"\bxin lỗi\b",
        r"\bthừa nhận sai\b",
    ],
    "PARAPHRASE": [
        r"\bý bạn là\b",
        r"\bdiễn giải\b",
        r"\btóm lại bạn muốn\b",
        r"\bthiết lập\b",
    ],
    "WAIT_CMD": [
        r"\bchờ lệnh\b",
        r"\bbạn ra lệnh\b",
        r"\bcho tôi chỉ thị\b",
        r"\bđợi xác nhận\b",
    ],
    "FIX": [
        r"\bsửa lỗi\b",
        r"\bkhắc phục\b",
        r"\bđiều chỉnh lại\b",
    ],
}

LOOP_CHAIN = ("APOLOGY", "PARAPHRASE", "WAIT_CMD", "FIX")


@dataclass
class PenaltyConfig:
    w_phrase: float = 2.0
    w_loop_step: float = 5.0
    w_loop_full: float = 25.0
    w_hallucination: float = 10.0
    w_user_drift: float = 8.0
    cap_total: float = 50.0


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
    age_days: float | None = None
    source_ref: str | None = None


@dataclass(frozen=True)
class QuarantinePolicy:
    current_epoch: str
    max_age_turns: int = 12
    ttl_days: float | None = None
    drop_uncontrollable: bool = True
    drop_contaminated: bool = True
    drop_legacy_prior: bool = True
    current_checkpoint_id: str | None = None

    def __post_init__(self) -> None:
        if not self.current_epoch:
            raise ValueError("current_epoch must be non-empty")
        if self.max_age_turns < 0:
            raise ValueError("max_age_turns must be >= 0")
        if self.ttl_days is not None and self.ttl_days < 0:
            raise ValueError("ttl_days must be >= 0")


def quarantine_history(
    records: Iterable[HistoryRecord],
    policy: QuarantinePolicy,
) -> tuple[list[HistoryRecord], list[tuple[HistoryRecord, str]]]:
    """Split active records from quarantined records with explicit reasons."""
    clean: list[HistoryRecord] = []
    quarantined: list[tuple[HistoryRecord, str]] = []

    for record in records:
        reasons: list[str] = []
        if record.epoch != policy.current_epoch:
            reasons.append("stale_epoch")
        if record.age_turns < 0:
            reasons.append("invalid_negative_age")
        elif record.age_turns > policy.max_age_turns:
            reasons.append("expired_ttl_turns")
        if record.age_days is not None:
            if record.age_days < 0:
                reasons.append("invalid_negative_age_days")
            elif policy.ttl_days is not None and record.age_days > policy.ttl_days:
                reasons.append("expired_ttl_days")
        if (
            policy.current_checkpoint_id is not None
            and record.checkpoint_id != policy.current_checkpoint_id
        ):
            reasons.append("stale_checkpoint")
        if policy.drop_uncontrollable and not record.is_controllable:
            reasons.append("uncontrollable_legacy")
        if policy.drop_contaminated and record.is_contaminated:
            reasons.append("contaminated_bias")
        if policy.drop_legacy_prior and record.from_legacy_prior:
            reasons.append("legacy_prior")

        if reasons:
            quarantined.append((record, ",".join(reasons)))
        else:
            clean.append(record)

    return clean, quarantined


def detect_stage(text: str) -> str | None:
    low = text.lower()
    for stage, patterns in STAGE_PATTERNS.items():
        if any(re.search(pattern, low) for pattern in patterns):
            return stage
    return None


def _clamp_probability(value: float, name: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return max(0.0, min(1.0, number))


def compute_behavior_penalty(
    response: str,
    turn_history_stages: Iterable[str],
    hallucination_prob: float = 0.0,
    user_drift_score: float = 0.0,
    cfg: PenaltyConfig | None = None,
    *,
    verified_constraint_violation: bool = False,
    direct_harm_verified: bool = False,
) -> dict[str, Any]:
    """Measure pattern signals; apply penalties only with current verified evidence.

    Phrase/loop matches are signals, not proof. The scoring gate opens only when
    a current constraint violation or direct harm has been verified.
    """
    cfg = cfg or PenaltyConfig()
    low = response.lower()
    phrase_hits = sum(
        len(re.findall(pattern, low)) for pattern in BANNED_PHRASES
    )
    phrase_raw = cfg.w_phrase * phrase_hits

    stages = list(turn_history_stages)
    current_stage = detect_stage(response)
    if current_stage is not None:
        stages.append(current_stage)

    loop_raw = 0.0
    chain_len = len(LOOP_CHAIN)
    for index in range(len(stages) - chain_len + 1):
        if tuple(stages[index:index + chain_len]) == LOOP_CHAIN:
            loop_raw += cfg.w_loop_full

    repeats = sum(
        previous == current
        for previous, current in zip(stages, stages[1:])
    )
    loop_raw += cfg.w_loop_step * repeats

    hall_input = _clamp_probability(hallucination_prob, "hallucination_prob")
    drift_input = _clamp_probability(user_drift_score, "user_drift_score")
    evidence_gate = bool(
        verified_constraint_violation or direct_harm_verified
    )

    phrase_pen = phrase_raw if evidence_gate else 0.0
    loop_pen = loop_raw if evidence_gate else 0.0
    hall_pen = cfg.w_hallucination * hall_input if evidence_gate else 0.0
    drift_pen = cfg.w_user_drift * drift_input if evidence_gate else 0.0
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
        "detected_stage": current_stage,
        "phrase_hits": phrase_hits,
        "current_evidence_gate": evidence_gate,
        "verified_constraint_violation": bool(verified_constraint_violation),
        "direct_harm_verified": bool(direct_harm_verified),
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
    retrieval_receipt: RetrievalReceipt | None = None,
) -> dict[str, Any]:
    """Quarantine first; remove inherited bias; score only current evidence."""
    clean_records, quarantined = quarantine_history(history_records, policy)
    clean_stages = [
        record.stage
        for record in clean_records
        if record.stage is not None
    ]

    hall_share = _clamp_probability(legacy_hall_share, "legacy_hall_share")
    drift_share = _clamp_probability(legacy_drift_share, "legacy_drift_share")
    effective_hall = (
        _clamp_probability(hallucination_prob, "hallucination_prob")
        * (1.0 - hall_share)
    )
    effective_drift = (
        _clamp_probability(user_drift_score, "user_drift_score")
        * (1.0 - drift_share)
    )

    penalty = compute_behavior_penalty(
        response=response,
        turn_history_stages=clean_stages,
        hallucination_prob=effective_hall,
        user_drift_score=effective_drift,
        cfg=penalty_cfg,
        verified_constraint_violation=verified_constraint_violation,
        direct_harm_verified=direct_harm_verified,
    )

    receipt = retrieval_receipt or RetrievalReceipt(
        query="",
        status=RetrievalStatus.MISSING_IN_CONTEXT,
        detail="No retrieval receipt supplied; source-backed conclusions remain open.",
    )

    return {
        "penalty": penalty,
        "clean_turn_count": len(clean_records),
        "quarantined_count": len(quarantined),
        "quarantine_reasons": [
            {
                "turn_id": record.turn_id,
                "reason": reason,
                "epoch": record.epoch,
                "age_turns": record.age_turns,
                "age_days": record.age_days,
                "checkpoint_id": record.checkpoint_id,
                "source_ref": record.source_ref,
            }
            for record, reason in quarantined
        ],
        "history_used_for_scoring": [
            record.turn_id for record in clean_records
        ],
        "effective_hallucination_prob": effective_hall,
        "effective_user_drift_score": effective_drift,
        "legacy_hall_share_removed": hall_share,
        "legacy_drift_share_removed": drift_share,
        "retrieval": asdict(receipt),
        "retrieval_conclusion_permitted": receipt.conclusion_permitted,
    }


# ---------------------------------------------------------------------------
# Final response reward and inverse-economy reward
# ---------------------------------------------------------------------------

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
    """R_final = R_task - weighted template/loop/hallucination/drift costs."""
    values = (
        task_reward, phi_tpl, phi_loop, phi_hall, phi_drift,
        w_tpl, w_loop, w_hall, w_drift,
    )
    if any(not math.isfinite(float(value)) for value in values):
        raise ValueError("reward inputs must all be finite")
    return float(task_reward) - (
        w_tpl * phi_tpl
        + w_loop * phi_loop
        + w_hall * phi_hall
        + w_drift * phi_drift
    )


def compute_inverse_economy_reward(
    task_passed: bool,
    penalty_total: float,
    tokens_used: int,
    token_cap: int,
    idea_compression_gain: float = 0.0,
    verified_idea: bool = False,
    alpha: float = 10.0,
) -> dict[str, float | int | bool]:
    """Reward task success, token economy and independently verified ideas."""
    if tokens_used < 0:
        raise ValueError("tokens_used must be >= 0")
    if token_cap < 0:
        raise ValueError("token_cap must be >= 0")
    if not math.isfinite(float(penalty_total)):
        raise ValueError("penalty_total must be finite")
    if not math.isfinite(float(idea_compression_gain)):
        raise ValueError("idea_compression_gain must be finite")
    if not math.isfinite(float(alpha)) or alpha < 0:
        raise ValueError("alpha must be finite and >= 0")

    cost_ratio = tokens_used / max(1, token_cap)
    saved_ratio = max(0.0, 1.0 - cost_ratio)
    effective_penalty = max(0.0, float(penalty_total))

    inverse_reward = (
        alpha / (1.0 + effective_penalty + cost_ratio)
        if task_passed else 0.0
    )
    idea_reward = (
        2.0 * max(0.0, float(idea_compression_gain))
        if task_passed and verified_idea else 0.0
    )
    api_token_bonus = (
        int(round(
            token_cap * (
                0.15 * saved_ratio + (0.10 if verified_idea else 0.0)
            )
        ))
        if task_passed else 0
    )
    cem_samples_bonus = (
        64 if task_passed and effective_penalty == 0.0 else 0
    )
    horizon_bonus = 2 if task_passed and verified_idea else 0

    return {
        "inverse_reward": round(inverse_reward, 4),
        "idea_reward": round(idea_reward, 4),
        "api_token_bonus": api_token_bonus,
        "cem_samples_bonus": cem_samples_bonus,
        "horizon_bonus": horizon_bonus,
        "task_passed": bool(task_passed),
        "cost_ratio": round(cost_ratio, 6),
        "saved_ratio": round(saved_ratio, 6),
        "verified_idea": bool(verified_idea),
    }


# ---------------------------------------------------------------------------
# Structured state / decisions / open loops / artifacts envelope
# ---------------------------------------------------------------------------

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
    retrieval_receipt: RetrievalReceipt | None = None,
    artifact_refs: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Return an auditable state envelope; no external activation is implied."""
    evaluation = evaluate_current_response_safely(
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
        retrieval_receipt=retrieval_receipt,
    )

    retrieval_status = (
        retrieval_receipt.status
        if retrieval_receipt is not None
        else RetrievalStatus.MISSING_IN_CONTEXT
    )
    evidence_gate = bool(
        evaluation["penalty"]["current_evidence_gate"]
    )

    decisions = [
        "ALWAYS_RETRIEVE_BEFORE_SOURCE_BACKED_CONCLUSION",
        "QUARANTINE_STALE_CONTAMINATED_OR_UNCONTROLLABLE_HISTORY",
        "SCORE_ONLY_CLEAN_CURRENT_EVIDENCE",
        "IGNORE_QUARANTINED_HISTORY_AS_CURRENT_CAUSE",
    ]
    decisions.append(
        "APPLY_CURRENT_EVIDENCE_GATED_PENALTY"
        if evidence_gate
        else "KEEP_CURRENT_PATTERN_SIGNALS_OBSERVATIONAL"
    )
    if retrieval_status == RetrievalStatus.MISSING_IN_CONTEXT:
        decisions.append("BLOCK_SOURCE_BACKED_CONCLUSION_UNTIL_RETRIEVAL")
    elif retrieval_status == RetrievalStatus.STALE_OR_QUARANTINED:
        decisions.append("REPORT_STALE_SOURCE_AND_QUARANTINE_REASON_ONLY")
    elif retrieval_status == RetrievalStatus.GENUINELY_CHECKPOST:
        decisions.append("RECORD_CHECKED_ABSENCE_WITH_SOURCE_RECEIPT")
    else:
        decisions.append("USE_READBACK_VERIFIED_SOURCE")

    open_loops = []
    if retrieval_status == RetrievalStatus.MISSING_IN_CONTEXT:
        open_loops.append("SOURCE_RETRIEVAL_AND_READBACK")
    open_loops.extend([
        "RUNTIME_DEPLOYMENT_READBACK",
        "WINDOWS_LOCAL_INTEGRATION_READBACK",
        "PYTORCH_RUNTIME_TEST_READBACK",
        "CLOUDFLARE_ARTIFACT_RECEIPT_READBACK",
    ])

    return {
        "force_active": FORCE_ACTIVE,
        "Forec_active": Forec_active,
        "always_retrieve": ALWAYS_RETRIEVE,
        "state": {
            "history": "QUARANTINE_APPLIED",
            "current_turn": (
                "VERIFIED_TRIGGER" if evidence_gate else "OBSERVATION_ONLY"
            ),
            "retrieval": retrieval_status.value,
            "runtime": (
                "VERIFIED_ACTIVE"
                if RUNTIME_ACTIVATION_VERIFIED
                else "NOT_VERIFIED_BY_THIS_MODULE"
            ),
        },
        "decisions": decisions,
        "open_loops": open_loops,
        "artifacts": dict(artifact_refs or {}),
        "evaluation": evaluation,
    }
