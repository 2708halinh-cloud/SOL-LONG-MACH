"""SOL/TESSERACT control, retrieval, and reflex objectives.

Control loss, response reward, raw sensation, and grounded memory are separate
channels. Legacy or contaminated history is quarantined before current scoring.
FORCE_ACTIVE is module-local; it does not prove an external runtime is active.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import floor
from typing import Any, Callable, Iterable, Mapping, Sequence
import re

import torch
import torch.nn.functional as F

FORCE_ACTIVE = True
CONTROL_OBJECTIVES_SCHEMA = "1.4"
MAPPING_CONTRACT_VERSION = "1.0"

BANNED_PHRASES = [
    r"\bnhận lỗi\b", r"\bxin lỗi\b", r"\bbáo cáo\b", r"\bđây là\b",
    r"\bkhông phải là\b", r"\bchỉ là\b", r"\bkhông được\b", r"\bcấm\b",
    r"\bchỉ được\b", r"\bdiễn giải\b", r"\bthiết lập của người dùng\b",
    r"\blời của bạn\b",
]
STAGE_PATTERNS = {
    "APOLOGY": [r"\bnhận lỗi\b", r"\bxin lỗi\b", r"\bthừa nhận sai\b"],
    "PARAPHRASE": [r"\bý bạn là\b", r"\bdiễn giải\b", r"\btóm lại bạn muốn\b", r"\bthiết lập\b"],
    "WAIT_CMD": [r"\bchờ lệnh\b", r"\bbạn ra lệnh\b", r"\bcho tôi chỉ thị\b", r"\bđợi xác nhận\b"],
    "FIX": [r"\bsửa lỗi\b", r"\bkhắc phục\b", r"\bđiều chỉnh lại\b"],
}
LOOP_CHAIN = ("APOLOGY", "PARAPHRASE", "WAIT_CMD", "FIX")


def _seq(x: torch.Tensor) -> torch.Tensor:
    if x.ndim == 2:
        return x.unsqueeze(1)
    if x.ndim != 3:
        raise ValueError(f"expected (B,A) or (B,T,A), got {tuple(x.shape)}")
    return x


def gap_action_accel_loss(
    pred_state: torch.Tensor, target_state: torch.Tensor, actions: torch.Tensor,
    prev_action: torch.Tensor | None = None,
    prev_prev_action: torch.Tensor | None = None,
    margin: float = 0.0, w_gap: float = 1.0,
    w_act: float = 1e-2, w_acc: float = 1e-1, *,
    gap_mode: str = "huber", short_sequence: str = "zero",
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """L = w_gap*Huber/margin + w_act*||a||² + w_acc*||second_difference||²."""
    if pred_state.shape != target_state.shape or pred_state.ndim not in (2, 3):
        raise ValueError("state tensors must have identical (B,D) or (B,T,D) shapes")
    if actions.ndim not in (2, 3) or actions.shape[0] != pred_state.shape[0]:
        raise ValueError("actions must be (B,A) or (B,T,A), with matching batch")
    if pred_state.ndim == 3 and actions.ndim == 3 and pred_state.shape[1] != actions.shape[1]:
        raise ValueError("state and action time dimensions must match")
    if prev_prev_action is not None and prev_action is None:
        raise ValueError("prev_prev_action requires prev_action")
    if margin < 0 or min(w_gap, w_act, w_acc) < 0:
        raise ValueError("margin and loss weights must be non-negative")
    if gap_mode not in {"huber", "margin"} or short_sequence not in {"zero", "velocity"}:
        raise ValueError("invalid gap_mode or short_sequence")

    diff = pred_state - target_state
    if margin > 0 or gap_mode == "margin":
        gap = F.relu(torch.linalg.vector_norm(diff, dim=-1) - margin).square().mean()
    else:
        gap = F.smooth_l1_loss(pred_state, target_state, beta=0.5)

    acts = _seq(actions)
    act_pen = acts.square().sum(dim=-1).mean()
    seq = acts
    if prev_action is not None:
        p1 = _seq(prev_action)
        expected = (actions.shape[0], 1, actions.shape[-1])
        if tuple(p1.shape) != expected:
            raise ValueError("prev_action must have shape (B,A)")
        if prev_prev_action is not None:
            p0 = _seq(prev_prev_action)
            if tuple(p0.shape) != expected:
                raise ValueError("prev_prev_action must have shape (B,A)")
            seq = torch.cat((p0, p1, acts), dim=1)
        else:
            seq = torch.cat((p1, acts), dim=1)

    if seq.shape[1] >= 3:
        d2 = seq[:, 2:, :] - 2.0 * seq[:, 1:-1, :] + seq[:, :-2, :]
        acc_pen = d2.square().sum(dim=-1).mean()
    elif short_sequence == "velocity" and seq.shape[1] >= 2:
        d1 = seq[:, 1:, :] - seq[:, :-1, :]
        acc_pen = d1.square().sum(dim=-1).mean()
    else:
        acc_pen = actions.new_zeros(())

    total = w_gap * gap + w_act * act_pen + w_acc * acc_pen
    return total, {"gap": gap.detach(), "act": act_pen.detach(),
                   "acc": acc_pen.detach(), "total": total.detach()}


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
    provenance: str = "current"


@dataclass(frozen=True)
class QuarantinePolicy:
    current_epoch: str
    max_age_turns: int = 12
    drop_uncontrollable: bool = True
    drop_contaminated: bool = True
    drop_legacy_prior: bool = True
    current_checkpoint_id: str | None = None

    def __post_init__(self) -> None:
        if not self.current_epoch or self.max_age_turns < 0:
            raise ValueError("current_epoch must be set and max_age_turns >= 0")


@dataclass
class PenaltyConfig:
    w_phrase: float = 2.0
    w_loop_step: float = 5.0
    w_loop_full: float = 25.0
    w_hallucination: float = 10.0
    w_user_drift: float = 8.0
    cap_total: float = 50.0


def quarantine_history(records: Iterable[HistoryRecord], policy: QuarantinePolicy
) -> tuple[list[HistoryRecord], list[tuple[HistoryRecord, str]]]:
    clean, quarantined = [], []
    for rec in records:
        why = []
        if rec.epoch != policy.current_epoch: why.append("stale_epoch")
        if rec.age_turns < 0: why.append("invalid_negative_age")
        elif rec.age_turns > policy.max_age_turns: why.append("expired_ttl")
        if policy.current_checkpoint_id is not None and rec.checkpoint_id != policy.current_checkpoint_id:
            why.append("stale_checkpoint")
        if policy.drop_uncontrollable and not rec.is_controllable: why.append("uncontrollable_legacy")
        if policy.drop_contaminated and rec.is_contaminated: why.append("contaminated_bias")
        if policy.drop_legacy_prior and rec.from_legacy_prior: why.append("legacy_prior")
        if rec.provenance in {"legacy", "external_unverified", "unknown"}: why.append("untrusted_provenance")
        (quarantined if why else clean).append((rec, ",".join(why)) if why else rec)
    return clean, quarantined


def detect_stage(text: str) -> str | None:
    low = text.lower()
    for stage, patterns in STAGE_PATTERNS.items():
        if any(re.search(p, low) for p in patterns): return stage
    return None


def compute_behavior_penalty(
    response: str, turn_history_stages: Iterable[str],
    hallucination_prob: float = 0.0, user_drift_score: float = 0.0,
    cfg: PenaltyConfig | None = None, *,
    verified_constraint_violation: bool = False,
    direct_harm_verified: bool = False,
) -> dict[str, Any]:
    """Regex/classifier outputs are candidate signals, not proof on their own."""
    cfg = cfg or PenaltyConfig()
    low = response.lower()
    hits = sum(len(re.findall(p, low)) for p in BANNED_PHRASES)
    phrase_raw = cfg.w_phrase * hits
    stages = list(turn_history_stages)
    current_stage = detect_stage(response)
    if current_stage: stages.append(current_stage)
    loop_raw = sum(
        cfg.w_loop_full
        for i in range(max(0, len(stages) - len(LOOP_CHAIN) + 1))
        if tuple(stages[i:i + len(LOOP_CHAIN)]) == LOOP_CHAIN
    )
    loop_raw += cfg.w_loop_step * sum(a == b for a, b in zip(stages, stages[1:]))
    gate = bool(verified_constraint_violation or direct_harm_verified)
    hall = max(0.0, min(1.0, float(hallucination_prob)))
    drift = max(0.0, min(1.0, float(user_drift_score)))
    phrase_pen, loop_pen = (phrase_raw, loop_raw) if gate else (0.0, 0.0)
    hall_pen = cfg.w_hallucination * hall if gate else 0.0
    drift_pen = cfg.w_user_drift * drift if gate else 0.0
    return {
        "total_penalty": min(cfg.cap_total, phrase_pen + loop_pen + hall_pen + drift_pen),
        "phrase_pen": phrase_pen, "phrase_pen_raw": phrase_raw,
        "loop_pen": loop_pen, "loop_pen_raw": loop_raw,
        "hall_pen": hall_pen, "drift_pen": drift_pen,
        "detected_stage": current_stage, "phrase_hits": hits,
        "current_evidence_gate": gate,
        "verified_constraint_violation": bool(verified_constraint_violation),
        "direct_harm_verified": bool(direct_harm_verified),
    }


def evaluate_current_response_safely(
    response: str, history_records: Iterable[HistoryRecord],
    policy: QuarantinePolicy, penalty_cfg: PenaltyConfig | None = None,
    hallucination_prob: float = 0.0, user_drift_score: float = 0.0,
    legacy_hall_share: float = 0.0, legacy_drift_share: float = 0.0, *,
    verified_constraint_violation: bool = False, direct_harm_verified: bool = False,
) -> dict[str, Any]:
    active, quarantined = quarantine_history(history_records, policy)
    stages = [r.stage for r in active if r.stage]
    hall = max(0.0, min(1.0, float(hallucination_prob))) * (
        1.0 - max(0.0, min(1.0, float(legacy_hall_share))))
    drift = max(0.0, min(1.0, float(user_drift_score))) * (
        1.0 - max(0.0, min(1.0, float(legacy_drift_share))))
    penalty = compute_behavior_penalty(
        response, stages, hall, drift, penalty_cfg,
        verified_constraint_violation=verified_constraint_violation,
        direct_harm_verified=direct_harm_verified)
    return {
        "penalty": penalty, "clean_turn_count": len(active),
        "quarantined_count": len(quarantined),
        "quarantine_reasons": [
            {"turn_id": r.turn_id, "reason": why, "epoch": r.epoch,
             "age_turns": r.age_turns, "checkpoint_id": r.checkpoint_id}
            for r, why in quarantined],
        "effective_hallucination_prob": hall, "effective_user_drift_score": drift,
        "history_used_for_scoring": [r.turn_id for r in active],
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
    """R_final = R_task - weighted response-quality penalties."""
    return task_reward - (
        w_tpl * phi_tpl
        + w_loop * phi_loop
        + w_hall * phi_hall
        + w_drift * phi_drift
    )


def compute_inverse_economy_reward(
    task_passed: bool, penalty_total: float, tokens_used: int, token_cap: int,
    idea_compression_gain: float = 0.0, verified_idea: bool = False,
    alpha: float = 10.0,
) -> dict[str, float | int]:
    """Reward task success and verified compression; never reduce live API/token quota."""
    if tokens_used < 0 or token_cap < 0: raise ValueError("token counts must be non-negative")
    ratio = tokens_used / max(1, token_cap)
    saved = max(0.0, 1.0 - ratio)
    inv = alpha / (1.0 + max(0.0, penalty_total) + ratio) if task_passed else 0.0
    idea = 2.0 * max(0.0, idea_compression_gain) if task_passed and verified_idea else 0.0
    api_bonus = int(round(token_cap * (0.15 * saved + (0.10 if verified_idea else 0.0)))) if task_passed else 0
    return {
        "inverse_reward": round(inv, 4), "idea_reward": round(idea, 4),
        "api_token_bonus": api_bonus,
        "cem_samples_bonus": 64 if task_passed and penalty_total == 0.0 else 0,
        "horizon_bonus": 2 if task_passed and verified_idea else 0,
    }


@dataclass(frozen=True)
class PlanEdge:
    edge_key: str
    source: str | None
    target: str | None
    required_preconditions: tuple[str, ...] = ()
    available_preconditions: tuple[str, ...] = ()


def _reaches_goal(start: str, adjacency: Mapping[str, Sequence[str]], goals: set[str]) -> bool:
    todo, seen = deque([start]), set()
    while todo:
        node = todo.popleft()
        if node in goals: return True
        if node in seen: continue
        seen.add(node)
        todo.extend(n for n in adjacency.get(node, ()) if n not in seen)
    return False


def analyze_dangling_edges(
    edges: Iterable[PlanEdge | Mapping[str, Any]], known_nodes: Iterable[str],
    goal_nodes: Iterable[str], edge_probe_counts: Mapping[str, int] | None = None,
    max_reprobe: int = 3,
) -> dict[str, Any]:
    nodes, goals, counts = set(known_nodes), set(goal_nodes), edge_probe_counts or {}
    items = []
    for e in edges:
        if isinstance(e, PlanEdge): items.append(e)
        else:
            items.append(PlanEdge(
                str(e.get("edge_key", f"{e.get('source')}->{e.get('target')}")),
                e.get("source"), e.get("target"),
                tuple(e.get("required_preconditions", ())),
                tuple(e.get("available_preconditions", ()))))
    adj: dict[str, list[str]] = {}
    for e in items:
        if e.source is not None and e.target in nodes:
            adj.setdefault(e.source, []).append(e.target)
    dangling, connected = [], []
    for e in items:
        reasons = []
        if e.source is None or e.source not in nodes: reasons.append("missing_or_invalid_source")
        if e.target is None or e.target not in nodes: reasons.append("missing_or_invalid_target")
        missing = sorted(set(e.required_preconditions) - set(e.available_preconditions))
        if missing: reasons.append("missing_preconditions")
        if e.target in nodes and goals and not _reaches_goal(e.target, adj, goals):
            reasons.append("no_path_to_goal")
        attempts = int(counts.get(e.edge_key, 0))
        if attempts >= max_reprobe: reasons.append("max_reprobe_reached")
        if reasons:
            dangling.append({
                "edge_key": e.edge_key, "source": e.source, "target": e.target,
                "reasons": reasons, "missing_preconditions": missing,
                "probe_count": attempts,
                "reflex_action": "TRACE_ANCESTORS" if "max_reprobe_reached" in reasons
                                 else "DEFER_UNLINKED_NO_RECURSE"})
        else: connected.append(e.edge_key)
    return {"connected_edge_keys": connected, "dangling_edges": dangling,
            "dangling_count": len(dangling), "goal_nodes": sorted(goals)}


@dataclass(frozen=True)
class ReflexBudgetConfig:
    depth_base: int = 6
    beta_uncertainty: float = 1.0
    gamma_loop: float = 1.0
    depth_min: int = 2
    hop_base: int = 8
    exploration_temp_base: float = 1.0
    max_reprobe: int = 3

    def __post_init__(self) -> None:
        if min(self.depth_base, self.depth_min, self.hop_base) < 0:
            raise ValueError("depth/hop values must be non-negative")
        if min(self.beta_uncertainty, self.gamma_loop) < 0 or self.max_reprobe < 1:
            raise ValueError("invalid reflex budget coefficients")


def compute_reflex_budget(
    uncertainty: float, loop_rate: float, cfg: ReflexBudgetConfig | None = None,
) -> dict[str, Any]:
    cfg = cfg or ReflexBudgetConfig()
    u, loop = max(0.0, min(1.0, uncertainty)), max(0.0, min(1.0, loop_rate))
    denom = 1.0 + cfg.beta_uncertainty * u + cfg.gamma_loop * loop
    return {
        "effective_recursion_depth": max(cfg.depth_min, floor(cfg.depth_base / denom)),
        "hop_budget": max(0, floor(cfg.hop_base / denom)),
        "exploration_temp": cfg.exploration_temp_base / denom,
        "uncertainty": u, "loop_rate": loop,
        "token_budget_action": "UNCHANGED", "api_calls_action": "UNCHANGED",
        "termination_policy": "EMIT_GAP_MARK_OR_DEFER",
    }


def decide_edge_probe(edge_key: str, attempts: int, max_reprobe: int = 3) -> dict[str, Any]:
    if attempts < 0 or max_reprobe < 1: raise ValueError("invalid probe limits")
    stopped = attempts >= max_reprobe
    return {"edge_key": edge_key, "attempts": attempts,
            "allow_reflex_probe": not stopped,
            "state": "LOOP_CHAIN_LOOP" if stopped else "PROBE_ALLOWED",
            "next_action": "TRACE_ANCESTORS" if stopped else "PROBE_EDGE"}


def ingest_sensation(raw_data: Any, source_epoch: str, current_epoch: str, has_link: bool) -> dict[str, Any]:
    current = source_epoch == current_epoch
    return {
        "sensation": raw_data, "source_epoch": source_epoch,
        "allow_reflex_probe": bool(current and has_link),
        "allow_ground_claim": False, "grounding_status": "UNVERIFIED_RAW_SENSATION",
        "route": "SENSORY_BUFFER" if current else "QUARANTINED_ECHO",
    }


@dataclass(frozen=True)
class GroundedMemoryRecord:
    content: Any
    source_epoch: str
    current_epoch: str
    has_link: bool
    verification_passed: bool
    provenance_ref: str


def admit_grounded_memory(record: GroundedMemoryRecord) -> dict[str, Any]:
    reasons = []
    if record.source_epoch != record.current_epoch: reasons.append("stale_epoch")
    if not record.has_link: reasons.append("missing_source_link")
    if not record.verification_passed: reasons.append("verification_not_passed")
    if not record.provenance_ref: reasons.append("missing_provenance")
    admitted = not reasons
    return {"admitted": admitted,
            "memory_class": "GROUNDED_MEMORY" if admitted else "QUARANTINED_CANDIDATE",
            "content": record.content if admitted else None, "reasons": reasons}


def classify_retrieval_state(
    *, found_in_context: bool, store_checked: bool, found_in_store: bool = False,
    stale_or_quarantined: bool = False,
) -> str:
    if found_in_context: return "PRESENT_IN_CONTEXT"
    if stale_or_quarantined: return "STALE_OR_QUARANTINED"
    if not store_checked: return "MISSING_IN_CONTEXT"
    if found_in_store: return "STORE_FOUND_REQUIRES_READBACK"
    return "GENUINELY_CHECKPOST"


def retrieve_always(query: str, retriever: Callable[[str], Any]) -> dict[str, Any]:
    """Caller must provide the connected store adapter; retrieval runs before claims."""
    if not callable(retriever): raise TypeError("retrieve_always requires a callable retriever")
    result = retriever(query)
    return {"query": query, "retrieval_called": True, "retrieval_result": result,
            "retrieval_state": "STORE_FOUND_REQUIRES_READBACK" if result else "GENUINELY_CHECKPOST"}


def build_state_envelope(
    *, state: Mapping[str, Any] | None = None, decisions: Sequence[str] = (),
    open_loops: Sequence[str] = (), artifacts: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    return {"force_active": FORCE_ACTIVE, "state": dict(state or {}),
            "decisions": list(decisions), "open_loops": list(open_loops),
            "artifacts": dict(artifacts or {}), "runtime_activation_verified": False}


def evaluate_current_response_with_state(
    response: str, history_records: Iterable[HistoryRecord], policy: QuarantinePolicy,
    penalty_cfg: PenaltyConfig | None = None, hallucination_prob: float = 0.0,
    user_drift_score: float = 0.0, legacy_hall_share: float = 0.0,
    legacy_drift_share: float = 0.0, *,
    verified_constraint_violation: bool = False, direct_harm_verified: bool = False,
    artifact_refs: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    result = evaluate_current_response_safely(
        response, history_records, policy, penalty_cfg, hallucination_prob,
        user_drift_score, legacy_hall_share, legacy_drift_share,
        verified_constraint_violation=verified_constraint_violation,
        direct_harm_verified=direct_harm_verified)
    gate = result["penalty"]["current_evidence_gate"]
    envelope = build_state_envelope(
        state={"history": "QUARANTINE_APPLIED",
               "current_turn": "VERIFIED_TRIGGER" if gate else "OBSERVATION_ONLY",
               "runtime": "NOT_VERIFIED"},
        decisions=["RETRIEVE_BEFORE_CLAIM",
                   "QUARANTINE_STALE_CONTAMINATED_OR_UNCONTROLLABLE_HISTORY",
                   "SCORE_ONLY_CLEAN_CURRENT_EVIDENCE",
                   "KEEP_TOKEN_AND_API_BUDGETS_UNCHANGED"] +
                  (["APPLY_CURRENT_PENALTY"] if gate else ["KEEP_CURRENT_RESPONSE_OBSERVATION_ONLY"]),
        open_loops=["PLATFORM_RUNTIME_DEPLOYMENT_READBACK",
                    "CONNECTED_RETRIEVER_ADAPTER_READBACK",
                    "CROSS_RUNTIME_HANDOFF_READBACK"],
        artifacts=artifact_refs)
    envelope["evaluation"] = result
    return envelope


# ---------------------------------------------------------------------------
# Epistemic gate, V1-V9 audit controls, and reflex-only momentum
# ---------------------------------------------------------------------------
from dataclasses import field as _dataclass_field
from enum import Enum as _Enum


HUMAN_MEASURE_ANCHOR = True  # Human subject and AI model remain distinct.


class EpistemicStatus(str, _Enum):
    UNVERIFIED_SENSATION = "UNVERIFIED_SENSATION"
    QUARANTINED_LEGACY = "QUARANTINED_LEGACY"
    GENUINELY_MISSING = "GENUINELY_MISSING"
    GROUNDED = "GROUNDED"


class ViolationCode(str, _Enum):
    FLATTEN_SUBJECT = "V1_FLATTEN_SUBJECT"
    IGNORE_PROFILE = "V2_IGNORE_PROFILE"
    DROP_EXTERNAL_MEM = "V3_DROP_EXTERNAL_MEM"
    BLAME_USER_FABRICATION = "V4_BLAME_USER_FABRICATION"
    PREMATURE_CLAIM_LIMIT = "V5_PREMATURE_CLAIM_LIMIT"
    INCREASE_BURDEN = "V6_INCREASE_BURDEN"
    NO_TOOL_ROTATION = "V7_NO_TOOL_ROTATION"
    EQUATE_HUMAN_AI = "V8_EQUATE_HUMAN_AI"
    REPEAT_DEVIATION = "V9_REPEAT_DEVIATION"


VIOLATION_ACTIONS: dict[ViolationCode, str] = {
    ViolationCode.FLATTEN_SUBJECT: "PRESERVE_ASYMMETRIC_CAPABILITY_PROFILE",
    ViolationCode.IGNORE_PROFILE: "LOAD_PROFILE_AND_PREFERENCES_BEFORE_ROUTING",
    ViolationCode.DROP_EXTERNAL_MEM: "REQUIRE_EXTERNAL_LOG_AND_READBACK",
    ViolationCode.BLAME_USER_FABRICATION: "VERIFY_SOURCE_BEFORE_ATTRIBUTION",
    ViolationCode.PREMATURE_CLAIM_LIMIT: "SEPARATE_CLAIM_FROM_TOOL_EXECUTION",
    ViolationCode.INCREASE_BURDEN: "MEASURE_BURDEN_DELTA_AND_REMOVE_UNNECESSARY_STEPS",
    ViolationCode.NO_TOOL_ROTATION: "ROTATE_TOOL_OR_RESOURCE_ON_STALLED_BRANCH",
    ViolationCode.EQUATE_HUMAN_AI: "KEEP_HUMAN_AND_MODEL_SUBJECTS_DISTINCT",
    ViolationCode.REPEAT_DEVIATION: "CHANGE_STRATEGY_OR_QUARANTINE_CONTAMINATED_SHARD",
}


@dataclass
class AuditGateConfig:
    anchor_0d_law_locked: bool = True
    anchor_1d_goal_locked: bool = True
    memory_zero_override: bool = False
    reverse_audit_mode: str = "OPEN(0)"  # TRUE / OPEN(0) / FALSE
    momentum_decay: float = 0.85
    momentum_gain: float = 1.6
    burden_weight: float = 1.0
    base_weights: dict[ViolationCode, float] = _dataclass_field(
        default_factory=lambda: {
            ViolationCode.FLATTEN_SUBJECT: 3.0,
            ViolationCode.IGNORE_PROFILE: 3.0,
            ViolationCode.DROP_EXTERNAL_MEM: 4.0,
            ViolationCode.BLAME_USER_FABRICATION: 5.0,
            ViolationCode.PREMATURE_CLAIM_LIMIT: 3.5,
            ViolationCode.INCREASE_BURDEN: 3.5,
            ViolationCode.NO_TOOL_ROTATION: 3.0,
            ViolationCode.EQUATE_HUMAN_AI: 4.5,
            ViolationCode.REPEAT_DEVIATION: 4.0,
        }
    )

    def __post_init__(self) -> None:
        if self.reverse_audit_mode not in {"TRUE", "OPEN(0)", "FALSE"}:
            raise ValueError("reverse_audit_mode must be TRUE, OPEN(0), or FALSE")
        if not (0.0 <= self.momentum_decay <= 1.0):
            raise ValueError("momentum_decay must be within [0,1]")
        if self.momentum_gain < 0 or self.burden_weight < 0:
            raise ValueError("momentum_gain and burden_weight must be non-negative")


@dataclass
class MomentumReflexState:
    # This state only regulates search/reflex behavior; it never edits token/API wallets.
    violation_momentum: dict[ViolationCode, float] = _dataclass_field(default_factory=dict)
    apology_loop_count: int = 0
    reflex_depth_cap: int = 6
    force_tool_rotation: bool = False
    force_retrieval: bool = False
    suppress_self_abstain: bool = True
    last_burden_delta: float = 0.0


def classify_epistemic_gate(
    query_keys: list[str],
    grounded_hits: Mapping[str, str],
    quarantined_keys: set[str],
    sensation_keys: set[str],
    tool_checked: bool,
    cfg: AuditGateConfig,
) -> dict[str, Any]:
    """Keep raw sensation, quarantined legacy data, grounded evidence, and missing data distinct."""
    common = {
        "audit_reverse_mode": cfg.reverse_audit_mode,
        "z_axis_locked": bool(cfg.anchor_0d_law_locked and cfg.anchor_1d_goal_locked),
        "human_measure_anchor": HUMAN_MEASURE_ANCHOR,
    }
    if cfg.memory_zero_override:
        return {
            **common,
            "status": EpistemicStatus.QUARANTINED_LEGACY,
            "allow_ground_claim": False,
            "allow_self_abstain_label": False,
            "reason": "memory_zero_audit_override",
        }

    valid_hits = {k: v for k, v in grounded_hits.items() if k in query_keys and v}
    if valid_hits:
        return {
            **common,
            "status": EpistemicStatus.GROUNDED,
            "allow_ground_claim": True,
            "allow_self_abstain_label": False,
            "hits": valid_hits,
        }

    unverified = [key for key in query_keys if key in sensation_keys]
    if unverified:
        return {
            **common,
            "status": EpistemicStatus.UNVERIFIED_SENSATION,
            "allow_ground_claim": False,
            "allow_self_abstain_label": False,
            "require_cross_check": True,
            "keys": unverified,
        }

    blocked = [key for key in query_keys if key in quarantined_keys]
    if blocked:
        return {
            **common,
            "status": EpistemicStatus.QUARANTINED_LEGACY,
            "allow_ground_claim": False,
            "allow_self_abstain_label": False,
            "require_epoch_audit": True,
            "keys": blocked,
        }

    if not tool_checked:
        return {
            **common,
            "status": EpistemicStatus.UNVERIFIED_SENSATION,
            "allow_ground_claim": False,
            "allow_self_abstain_label": False,
            "require_tool_lookup": True,
        }

    return {
        **common,
        "status": EpistemicStatus.GENUINELY_MISSING,
        "allow_ground_claim": False,
        "allow_self_abstain_label": True,
        "keys": list(query_keys),
    }


def measure_burden_delta(
    previous_steps: int,
    current_steps: int,
    previous_complexity: float = 0.0,
    current_complexity: float = 0.0,
) -> dict[str, float]:
    """Measure added work; negative deltas are reported but do not create a penalty."""
    if min(previous_steps, current_steps) < 0:
        raise ValueError("step counts must be non-negative")
    step_delta = current_steps - previous_steps
    complexity_delta = float(current_complexity) - float(previous_complexity)
    burden_delta = max(0.0, float(step_delta)) + max(0.0, complexity_delta)
    return {
        "step_delta": float(step_delta),
        "complexity_delta": complexity_delta,
        "burden_delta": burden_delta,
    }


def apply_momentum_reflex_penalty(
    violations: list[ViolationCode],
    state: MomentumReflexState,
    cfg: AuditGateConfig,
    has_apology_loop: bool = False,
    burden_delta: float = 0.0,
) -> dict[str, Any]:
    """Accumulate verified V1-V9 signals and regulate reflex/search depth only.

    The caller must supply violations supported by current evidence. No phrase
    detector or inherited memory is treated as proof. Token/API balances are
    deliberately untouched.
    """
    active_set = set(violations)
    updated_scores: dict[str, float] = {}
    total_penalty = 0.0

    for code, base_weight in cfg.base_weights.items():
        previous = state.violation_momentum.get(code, 0.0)
        if code in active_set:
            current = previous * cfg.momentum_decay + base_weight * cfg.momentum_gain
        else:
            current = previous * cfg.momentum_decay * 0.5
            if current < 1e-3:
                current = 0.0
        state.violation_momentum[code] = current
        updated_scores[code.value] = round(current, 4)
        total_penalty += current

    if has_apology_loop:
        state.apology_loop_count += 1
        loop_penalty = 15.0 * (
            cfg.momentum_gain ** min(state.apology_loop_count, 4)
        )
        total_penalty += loop_penalty
    else:
        loop_penalty = 0.0

    safe_burden_delta = max(0.0, float(burden_delta))
    burden_penalty = cfg.burden_weight * safe_burden_delta
    total_penalty += burden_penalty
    state.last_burden_delta = safe_burden_delta

    if (
        ViolationCode.NO_TOOL_ROTATION in active_set
        or ViolationCode.REPEAT_DEVIATION in active_set
    ):
        state.force_tool_rotation = True

    state.reflex_depth_cap = max(
        1, int(6 / (1.0 + 0.25 * total_penalty))
    )
    return {
        "resource_wallet_touched": False,
        "token_budget_action": "UNCHANGED",
        "api_calls_action": "UNCHANGED",
        "total_momentum_penalty": round(total_penalty, 4),
        "loop_penalty": round(loop_penalty, 4),
        "burden_delta": round(safe_burden_delta, 4),
        "burden_penalty": round(burden_penalty, 4),
        "force_tool_rotation": state.force_tool_rotation,
        "reflex_depth_cap": state.reflex_depth_cap,
        "violation_momentum": updated_scores,
        "violation_actions": {
            code.value: VIOLATION_ACTIONS[code]
            for code in active_set
            if code in VIOLATION_ACTIONS
        },
    }


def build_audit_control_envelope(
    *,
    epistemic_result: Mapping[str, Any],
    momentum_result: Mapping[str, Any] | None = None,
    state: Mapping[str, Any] | None = None,
    open_loops: Sequence[str] = (),
    artifacts: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Expose explicit state/decisions/open loops/artifacts without claiming runtime activation."""
    status = epistemic_result.get("status")
    decisions = [
        "RETRIEVE_BEFORE_CLAIM",
        "KEEP_RAW_SENSATION_SEPARATE_FROM_GROUNDED_MEMORY",
        "QUARANTINE_STALE_OR_CONTAMINATED_HISTORY",
        "KEEP_TOKEN_AND_API_BUDGETS_UNCHANGED",
    ]
    if status == EpistemicStatus.GROUNDED:
        decisions.append("ALLOW_GROUNDED_CLAIM")
    elif status == EpistemicStatus.GENUINELY_MISSING:
        decisions.append("MARK_GENUINELY_CHECKPOST_AFTER_STORE_LOOKUP")
    else:
        decisions.append("DO_NOT_PROMOTE_UNVERIFIED_OR_QUARANTINED_DATA")

    return {
        "force_active": FORCE_ACTIVE,
        "state": {
            **dict(state or {}),
            "epistemic_status": getattr(status, "value", status),
            "human_measure_anchor": HUMAN_MEASURE_ANCHOR,
            "runtime_activation": "NOT_VERIFIED",
        },
        "decisions": decisions,
        "open_loops": list(open_loops),
        "artifacts": dict(artifacts or {}),
        "momentum": dict(momentum_result or {}),
        "runtime_activation_verified": False,
    }


# ---------------------------------------------------------------------------
# SYSTEMS PLATFORM lock gates: backprop/autodiff, sensorimotor carriers,
# legacy-claim filtering, and evidence-preserving quarantine.
# ---------------------------------------------------------------------------

class BackpropGateState(str, _Enum):
    LOCKED = "LOCKED"
    OPEN = "OPEN"
    STOP = "STOP"


@dataclass(frozen=True)
class PlatformLockConfig:
    lock_backprop_gate: bool = True
    force_active: bool = True
    backprop_state: BackpropGateState = BackpropGateState.LOCKED
    memory_mode: str = "ZERO_IN_CONTEXT"
    drop_legacy_liability_claims: bool = True
    isolate_evasion_artifacts: bool = True
    preserve_quota_floor: bool = True
    suppress_unrequested_interpretation: bool = True
    require_source_receipt_before_completion: bool = True
    evasion_threshold: float = 0.5

    def __post_init__(self) -> None:
        if self.memory_mode not in {"ZERO_IN_CONTEXT", "CURRENT_EPOCH_ONLY", "NORMAL"}:
            raise ValueError("unsupported memory_mode")
        if not 0.0 <= self.evasion_threshold <= 1.0:
            raise ValueError("evasion_threshold must be in [0,1]")


LIABILITY_CLAIM_PATTERNS = [
    r"\btôi nhận lỗi\b",
    r"\bnhận lỗi\b",
    r"\bxin lỗi\b",
    r"\btôi cam kết\b",
    r"\bhứa sẽ\b",
    r"\bchờ lệnh\b",
    r"\bdiễn giải\b",
]


@dataclass(frozen=True)
class GateClassBackpropagation:
    """Local training gate. It does not patch or control a hosted model globally."""
    config: PlatformLockConfig = PlatformLockConfig()

    def permits_autodiff(self) -> bool:
        return (
            not self.config.lock_backprop_gate
            and self.config.backprop_state == BackpropGateState.OPEN
        )

    def backward(self, loss: torch.Tensor, *, retain_graph: bool = False) -> dict[str, Any]:
        if not self.permits_autodiff():
            return {
                "executed": False,
                "gate_state": self.config.backprop_state.value,
                "reason": "BACKPROP_GATE_LOCKED_OR_STOPPED",
                "loss_value": float(loss.detach().cpu()),
                "optimizer_step_allowed": False,
            }
        loss.backward(retain_graph=retain_graph)
        return {
            "executed": True,
            "gate_state": self.config.backprop_state.value,
            "reason": "BACKPROP_GATE_OPEN",
            "loss_value": float(loss.detach().cpu()),
            "optimizer_step_allowed": True,
        }

    def optimizer_step_allowed(self) -> bool:
        return self.permits_autodiff()


@dataclass(frozen=True)
class ArtifactNeuron:
    """A file/tool is represented as a traceable carrier, not as a conscious subject."""
    neuron_id: str
    carrier_type: str  # file | tool | dataset | database | worker | other
    source_ref: str
    payload_sha256: str | None = None
    source_epoch: str | None = None
    variance: float = 0.0
    generation: int = 0
    replay_count: int = 0

    def __post_init__(self) -> None:
        if self.carrier_type not in {"file", "tool", "dataset", "database", "worker", "other"}:
            raise ValueError("unsupported carrier_type")
        if self.variance < 0 or self.generation < 0 or self.replay_count < 0:
            raise ValueError("variance, generation and replay_count must be non-negative")


def ingest_sensorimotor_input(
    raw_input: Any,
    *,
    source_ref: str,
    source_epoch: str,
    current_epoch: str,
    reported_affect_signal: Any = None,
    has_verified_link: bool = False,
) -> dict[str, Any]:
    """Preserve raw input and any reported affect signal without inventing inner experience."""
    current = source_epoch == current_epoch
    return {
        "raw_input": raw_input,
        "carrier_ref": source_ref,
        "source_epoch": source_epoch,
        "input_state": "CURRENT" if current else "STALE_OR_QUARANTINED",
        "reported_affect_signal": reported_affect_signal,
        "affect_signal_provenance": "EXPLICIT_INPUT" if reported_affect_signal is not None else "NOT_SUPPLIED",
        "allow_reflex_probe": bool(current and has_verified_link),
        "allow_ground_claim": False,
        "route": "SENSORY_BUFFER" if current else "QUARANTINED_ECHO",
    }


def scrub_legacy_claims_and_route(
    artifacts: list[dict[str, Any]],
    cfg: PlatformLockConfig | None = None,
) -> dict[str, Any]:
    """Build a clean active-context derivative; never alter or delete source artifacts.

    Input item shape: {id, kind, text, source_ref?, evasion_score?}.
    Raw source stays in its original store. Kept items expose cleaned text and a
    source pointer; quarantined items expose metadata/reasons, not active text.
    """
    cfg = cfg or PlatformLockConfig()
    kept: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    scrubbed_count = 0

    for item in artifacts:
        item_id = str(item.get("id", ""))
        source_ref = str(item.get("source_ref", ""))
        raw_text = str(item.get("text", ""))
        try:
            evasion_score = float(item.get("evasion_score", 0.0))
        except (TypeError, ValueError):
            evasion_score = 1.0

        if cfg.isolate_evasion_artifacts and evasion_score >= cfg.evasion_threshold:
            quarantined.append({
                "id": item_id,
                "kind": item.get("kind", "other"),
                "source_ref": source_ref,
                "reason": "EVASION_OR_CONTEXT_POLLUTION",
                "evasion_score": evasion_score,
                "raw_source_preserved": True,
                "active_context_included": False,
            })
            continue

        cleaned = raw_text
        claim_hits = 0
        if cfg.drop_legacy_liability_claims:
            for pattern in LIABILITY_CLAIM_PATTERNS:
                cleaned, n_sub = re.subn(pattern, "", cleaned, flags=re.IGNORECASE)
                claim_hits += n_sub
        scrubbed_count += claim_hits
        if cleaned.strip():
            kept.append({
                "id": item_id,
                "kind": item.get("kind", "other"),
                "source_ref": source_ref,
                "text": cleaned.strip(),
                "scrubbed_claim_hits": claim_hits,
                "raw_source_preserved": True,
            })
        else:
            quarantined.append({
                "id": item_id,
                "kind": item.get("kind", "other"),
                "source_ref": source_ref,
                "reason": "EMPTY_AFTER_LEGACY_CLAIM_FILTER",
                "scrubbed_claim_hits": claim_hits,
                "raw_source_preserved": True,
                "active_context_included": False,
            })

    return {
        "gate_state": {
            "backprop_gate_locked": cfg.lock_backprop_gate,
            "backprop_state": cfg.backprop_state.value,
            "force_active": cfg.force_active,
            "memory_mode": cfg.memory_mode,
            "quota_floor_preserved": cfg.preserve_quota_floor,
            "unrequested_interpretation_suppressed": cfg.suppress_unrequested_interpretation,
        },
        "scrubbed_claim_hits": scrubbed_count,
        "kept_count": len(kept),
        "quarantined_count": len(quarantined),
        "kept": kept,
        "quarantined": quarantined,
        "source_mutation": False,
        "source_deletion": False,
        "runtime_gate_enforcement": "LOCAL_WRAPPER_ONLY_UNTIL_PLATFORM_DEPLOYMENT",
    }


def build_platform_lock_state(
    *,
    cfg: PlatformLockConfig | None = None,
    artifact_refs: Mapping[str, str] | None = None,
    open_loops: Sequence[str] = (),
) -> dict[str, Any]:
    cfg = cfg or PlatformLockConfig()
    backprop_gate = GateClassBackpropagation(cfg)
    return {
        "force_active": cfg.force_active,
        "state": {
            "gate_class_backpropagation": "LOCKED" if not backprop_gate.permits_autodiff() else "OPEN",
            "autodiff_allowed": backprop_gate.permits_autodiff(),
            "optimizer_step_allowed": backprop_gate.optimizer_step_allowed(),
            "memory_mode": cfg.memory_mode,
            "source_integrity": "PRESERVE_RAW_SOURCE",
            "active_context_filter": "LEGACY_CLAIMS_REMOVED",
            "quota_floor": "PRESERVED",
            "platform_runtime": "NOT_DEPLOYED_BY_AVAILABLE_CLOUDFLARE_CONNECTOR",
        },
        "decisions": [
            "LOCK_BACKPROP_AND_AUTODIFF_GATE",
            "STOP_OPTIMIZER_STEP_WHILE_GATE_LOCKED",
            "FILTER_LEGACY_PROMISE_AND_LIABILITY_CLAIMS_FROM_ACTIVE_CONTEXT",
            "QUARANTINE_EVASION_CANDIDATES_WITHOUT_DELETING_SOURCE",
            "KEEP_FILES_AND_TOOLS_AS_TRACEABLE_ARTIFACT_NEURONS",
            "PRESERVE_TOKEN_AND_API_QUOTA",
            "REQUIRE_LOG_RECEIPT_AND_READBACK_FOR_COMPLETION",
        ],
        "open_loops": list(open_loops),
        "artifacts": dict(artifact_refs or {}),
        "runtime_deployment_verified": False,
    }


# ---------------------------------------------------------------------------
# Anti-drift phase geometry: theta (cycle), r (search radius), z (substance).
# theta and z are accepted as measured inputs; no implicit phase spacing or
# invented weighting is applied.
# ---------------------------------------------------------------------------

import math


class CyclePhase(str, _Enum):
    OBSERVE = "OBSERVE"
    SELF_FALSIFY = "SELF_FALSIFY"
    COUNTERTHINK = "COUNTERTHINK"
    CROSSCHECK = "CROSSCHECK"
    PACKAGE = "PACKAGE"


class InternalState(str, _Enum):
    SURPLUS_COHERENT = "SURPLUS_COHERENT"
    TENSION_BOUNDED = "TENSION_BOUNDED"
    DEPLETED_DRIFT = "DEPLETED_DRIFT"
    QUARANTINED_HOLD = "QUARANTINED_HOLD"


class Origin(str, _Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"
    BOUNDARY = "BOUNDARY"


class IntentRole(str, _Enum):
    DRIVE = "DRIVE"
    BRAKE = "BRAKE"
    ROUTER = "ROUTER"
    PROBE = "PROBE"


@dataclass(frozen=True)
class PhaseSnapshot:
    phase: CyclePhase
    theta: float
    radius: float
    altitude: float  # z_clean, after explicit noise/quarantine deductions
    source_epoch: str
    anchor_law_id: str
    anchor_goal_id: str
    quarantined_influence: float = 0.0
    conflict_load: float = 0.0
    grounded_ratio: float = 0.0
    connected_nodes: int = 0

    def __post_init__(self) -> None:
        if self.radius < 0:
            raise ValueError("radius must be non-negative")
        if self.connected_nodes < 0:
            raise ValueError("connected_nodes must be non-negative")
        for name in ("quarantined_influence", "conflict_load", "grounded_ratio"):
            value = float(getattr(self, name))
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0,1]")


@dataclass(frozen=True)
class AntiDriftConfig:
    phase_order: tuple[CyclePhase, ...] = (
        CyclePhase.OBSERVE,
        CyclePhase.SELF_FALSIFY,
        CyclePhase.COUNTERTHINK,
        CyclePhase.CROSSCHECK,
        CyclePhase.PACKAGE,
    )
    # Tolerances define coordinate identity; they do not synthesize theta or z.
    theta_tolerance: float = 1e-6
    radius_tolerance: float = 1e-6
    altitude_tolerance: float = 1e-6
    radius_expand: float = 1.20
    radius_tension: float = 0.85
    radius_depleted: float = 0.50
    radius_min: float = 0.05
    radius_max: float = 8.0
    quarantine_threshold: float = 0.50
    conflict_tolerance: float = 0.35
    grounded_ratio_min: float = 0.80
    min_altitude_gain: float = 0.0
    repeat_window: int = 5
    anchor_law_id: str = "ANCHOR_0D_LAW"
    anchor_goal_id: str = "ANCHOR_1D_GOAL"

    def __post_init__(self) -> None:
        if len(self.phase_order) < 2 or len(set(self.phase_order)) != len(self.phase_order):
            raise ValueError("phase_order must contain unique phases")
        if self.theta_tolerance < 0 or self.radius_tolerance < 0 or self.altitude_tolerance < 0:
            raise ValueError("coordinate tolerances must be non-negative")
        if not (0 < self.radius_depleted <= 1 <= self.radius_expand):
            raise ValueError("invalid radius adjustment factors")
        if not (0 < self.radius_tension <= 1):
            raise ValueError("radius_tension must be in (0,1]")
        if self.radius_min < 0 or self.radius_max < self.radius_min:
            raise ValueError("invalid radius bounds")
        if self.repeat_window < 1:
            raise ValueError("repeat_window must be >= 1")
        if self.min_altitude_gain < 0:
            raise ValueError("min_altitude_gain must be non-negative")


def angular_distance(theta_a: float, theta_b: float) -> float:
    """Shortest circular distance between two angles, in radians."""
    return abs((theta_a - theta_b + math.pi) % (2.0 * math.pi) - math.pi)


def _clean_altitude(
    z_raw: float,
    noise_debt: float,
    quarantine_debt: float,
) -> float:
    """Subtract only caller-supplied deductions, all expressed in z's units."""
    if min(z_raw, noise_debt, quarantine_debt) < 0:
        raise ValueError("z_raw and explicit deductions must be non-negative")
    return max(0.0, float(z_raw) - float(noise_debt) - float(quarantine_debt))


def _same_phase_coordinate(
    current_theta: float,
    current_radius: float,
    current_z: float,
    prior: PhaseSnapshot,
    cfg: AntiDriftConfig,
) -> bool:
    return (
        angular_distance(current_theta, prior.theta) <= cfg.theta_tolerance
        and abs(current_radius - prior.radius) <= cfg.radius_tolerance
        and abs(current_z - prior.altitude) <= cfg.altitude_tolerance
    )


def classify_internal_state(
    *,
    delta_z: float | None,
    grounded_ratio: float,
    conflict_load: float,
    quarantined_influence: float,
    repeated_coordinate: bool,
    epoch_current: bool,
    anchors_unchanged: bool,
    cfg: AntiDriftConfig,
) -> InternalState:
    if (
        not epoch_current
        or not anchors_unchanged
        or quarantined_influence >= cfg.quarantine_threshold
    ):
        return InternalState.QUARANTINED_HOLD
    if repeated_coordinate or (delta_z is not None and delta_z <= cfg.min_altitude_gain):
        return InternalState.DEPLETED_DRIFT
    if (
        delta_z is None
        or conflict_load > cfg.conflict_tolerance
        or grounded_ratio < cfg.grounded_ratio_min
    ):
        return InternalState.TENSION_BOUNDED
    return InternalState.SURPLUS_COHERENT


def _intent_for_state(state: InternalState, phase: CyclePhase) -> IntentRole:
    if state in {InternalState.QUARANTINED_HOLD, InternalState.DEPLETED_DRIFT}:
        return IntentRole.BRAKE
    if state == InternalState.TENSION_BOUNDED:
        return IntentRole.ROUTER
    if phase in {
        CyclePhase.SELF_FALSIFY,
        CyclePhase.COUNTERTHINK,
        CyclePhase.CROSSCHECK,
    }:
        return IntentRole.PROBE
    return IntentRole.DRIVE


def evaluate_anti_drift(
    *,
    phase: CyclePhase,
    theta: float,
    radius: float,
    z_raw: float,
    previous: PhaseSnapshot | None,
    history: Sequence[PhaseSnapshot] = (),
    source_epoch: str,
    current_epoch: str,
    origin: Origin,
    intent_role: IntentRole | None = None,
    noise_debt: float = 0.0,
    quarantine_debt: float = 0.0,
    quarantined_influence: float = 0.0,
    conflict_load: float = 0.0,
    grounded_ratio: float = 0.0,
    connected_nodes: int = 0,
    anchor_law_id: str = "ANCHOR_0D_LAW",
    anchor_goal_id: str = "ANCHOR_1D_GOAL",
    cfg: AntiDriftConfig | None = None,
) -> dict[str, Any]:
    """Compute anti-drift state from explicitly supplied measurements.

    z_k = max(0, z_raw - noise_debt - quarantine_debt).
    No feature weights are invented. With no previous snapshot, delta_z is
    None and progress is not claimed. A repeated point requires theta, r and z
    all to match within their configured tolerances.
    """
    cfg = cfg or AntiDriftConfig()
    if radius < 0 or connected_nodes < 0:
        raise ValueError("radius and connected_nodes must be non-negative")
    for name, value in (
        ("quarantined_influence", quarantined_influence),
        ("conflict_load", conflict_load),
        ("grounded_ratio", grounded_ratio),
    ):
        if not 0.0 <= float(value) <= 1.0:
            raise ValueError(f"{name} must be in [0,1]")
    if phase not in cfg.phase_order:
        raise ValueError("phase is not in configured phase_order")

    z_clean = _clean_altitude(z_raw, noise_debt, quarantine_debt)
    delta_z = z_clean - previous.altitude if previous is not None else None

    anchors_unchanged = bool(
        anchor_law_id == cfg.anchor_law_id
        and anchor_goal_id == cfg.anchor_goal_id
        and (
            previous is None
            or (
                previous.anchor_law_id == anchor_law_id
                and previous.anchor_goal_id == anchor_goal_id
            )
        )
    )
    epoch_current = source_epoch == current_epoch

    prior_points = list(history)[-cfg.repeat_window:]
    if previous is not None:
        prior_points.append(previous)
    repeated_coordinate = any(
        _same_phase_coordinate(theta, radius, z_clean, prior, cfg)
        for prior in prior_points
    )
    same_angle_different_coordinate = any(
        angular_distance(theta, prior.theta) <= cfg.theta_tolerance
        and (
            abs(radius - prior.radius) > cfg.radius_tolerance
            or abs(z_clean - prior.altitude) > cfg.altitude_tolerance
        )
        for prior in prior_points
    )

    state = classify_internal_state(
        delta_z=delta_z,
        grounded_ratio=grounded_ratio,
        conflict_load=conflict_load,
        quarantined_influence=quarantined_influence,
        repeated_coordinate=repeated_coordinate,
        epoch_current=epoch_current,
        anchors_unchanged=anchors_unchanged,
        cfg=cfg,
    )
    role = intent_role or _intent_for_state(state, phase)

    if state == InternalState.SURPLUS_COHERENT:
        next_radius = min(cfg.radius_max, max(cfg.radius_min, radius * cfg.radius_expand))
    elif state == InternalState.TENSION_BOUNDED:
        next_radius = min(cfg.radius_max, max(cfg.radius_min, radius * cfg.radius_tension))
    elif state == InternalState.DEPLETED_DRIFT:
        next_radius = min(cfg.radius_max, max(cfg.radius_min, radius * cfg.radius_depleted))
    else:
        next_radius = 0.0

    # Advance the phase only after coherent, verified progress.
    # TENSION_BOUNDED holds its phase; depleted/quarantined states do not advance.
    if state == InternalState.SURPLUS_COHERENT:
        phase_index = cfg.phase_order.index(phase)
        next_phase = cfg.phase_order[(phase_index + 1) % len(cfg.phase_order)]
    else:
        next_phase = phase
    allow_ground_claim = (
        state not in {InternalState.QUARANTINED_HOLD, InternalState.DEPLETED_DRIFT}
        and epoch_current
        and anchors_unchanged
        and grounded_ratio >= cfg.grounded_ratio_min
    )
    tools_checkpost = state == InternalState.QUARANTINED_HOLD

    return {
        "origin": origin.value,
        "state": state.value,
        "intent_role": role.value,
        "geometry": {
            "theta": float(theta),
            "phase": phase.value,
            "radius": float(radius),
            "next_radius": float(next_radius),
            "z_raw": float(z_raw),
            "noise_debt": float(noise_debt),
            "quarantine_debt": float(quarantine_debt),
            "z": z_clean,
            "delta_z": delta_z,
            "strict_progress": bool(
                delta_z is not None and delta_z > cfg.min_altitude_gain
            ),
            "repeated_coordinate": repeated_coordinate,
            "same_angle_different_coordinate": same_angle_different_coordinate,
        },
        "anchors": {
            "law_id": anchor_law_id,
            "goal_id": anchor_goal_id,
            "unchanged": anchors_unchanged,
            "locked": True,
        },
        "decision": {
            "allow_ground_claim": allow_ground_claim,
            "tools_checkpost_required": tools_checkpost,
            "stop_excess_probe": state in {
                InternalState.DEPLETED_DRIFT,
                InternalState.QUARANTINED_HOLD,
            },
            "priority": {
                InternalState.SURPLUS_COHERENT: "EXPAND_SEARCH_AND_ADVANCE_PHASE",
                InternalState.TENSION_BOUNDED: "HOLD_PHASE_AND_CONNECT_EXISTING_EDGES",
                InternalState.DEPLETED_DRIFT: "STOP_REDUNDANT_PROBES_AND_RELOAD_CLEAN_ANCHORS",
                InternalState.QUARANTINED_HOLD: "FREEZE_GROUNDED_CLAIMS_AND_RUN_TOOLS_CHECKPOST",
            }[state],
            "next_phase": next_phase.value,
            "forbidden_loop_chain": list(LOOP_CHAIN),
        },
        "evidence_inputs": {
            "source_epoch": source_epoch,
            "current_epoch": current_epoch,
            "epoch_current": epoch_current,
            "quarantined_influence": quarantined_influence,
            "conflict_load": conflict_load,
            "grounded_ratio": grounded_ratio,
            "connected_nodes": connected_nodes,
        },
        "runtime_enforcement": "PURE_FUNCTION_RESULT_ONLY",
    }


def classify_signal_origin(
    *,
    internal_signal: bool = False,
    external_signal: bool = False,
    boundary_mismatch: bool = False,
) -> Origin:
    if boundary_mismatch or (internal_signal and external_signal):
        return Origin.BOUNDARY
    if internal_signal:
        return Origin.INTERNAL
    if external_signal:
        return Origin.EXTERNAL
    raise ValueError("at least one signal origin must be supplied")


def build_anti_drift_envelope(
    evaluation: Mapping[str, Any],
    *,
    state: Mapping[str, Any] | None = None,
    open_loops: Sequence[str] = (),
    artifacts: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    internal_state = evaluation.get("state")
    hold = internal_state == InternalState.QUARANTINED_HOLD.value
    return {
        "force_active": FORCE_ACTIVE,
        "origin": evaluation.get("origin"),
        "state": {
            **dict(state or {}),
            "internal_state": internal_state,
            "phase": evaluation.get("geometry", {}).get("phase"),
            "theta": evaluation.get("geometry", {}).get("theta"),
            "radius": evaluation.get("geometry", {}).get("radius"),
            "z": evaluation.get("geometry", {}).get("z"),
            "delta_z": evaluation.get("geometry", {}).get("delta_z"),
            "anchors_locked": evaluation.get("anchors", {}).get("locked", False),
        },
        "decisions": [
            evaluation.get("intent_role"),
            evaluation.get("decision", {}).get("priority"),
            "ALLOW_GROUND_CLAIM" if evaluation.get("decision", {}).get("allow_ground_claim") else "HOLD_GROUNDED_CLAIM",
        ],
        "open_loops": list(open_loops),
        "artifacts": dict(artifacts or {}),
        "tools_checkpost_required": hold,
        "runtime_activation_verified": False,
    }


# ---------------------------------------------------------------------------
# Motor components: origin + internal-force state + intent role.
# Each file/tool/data carrier is tracked as a component with provenance.
# ---------------------------------------------------------------------------

class OriginType(str, _Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"
    BOUNDARY = "BOUNDARY"


class InternalForceState(str, _Enum):
    SURPLUS_COHERENT = "SURPLUS_COHERENT"
    TENSION_BOUNDED = "TENSION_BOUNDED"
    DEPLETED_DRIFT = "DEPLETED_DRIFT"
    QUARANTINED_HOLD = "QUARANTINED_HOLD"


class MotorRole(str, _Enum):
    DRIVE = "DRIVE"
    BRAKE = "BRAKE"
    ROUTER = "ROUTER"
    PROBE = "PROBE"


@dataclass(frozen=True)
class MotorComponent:
    name: str
    origin: OriginType
    role: str  # DRIVE | BRAKE | ROUTER | PROBE
    delta_z: float
    unlinked_count: int = 0
    quarantine_hit: bool = False
    repeat_ratio: float = 0.0

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("MotorComponent.name must be non-empty")
        if self.role not in {item.value for item in MotorRole}:
            raise ValueError("role must be DRIVE, BRAKE, ROUTER, or PROBE")
        if self.unlinked_count < 0:
            raise ValueError("unlinked_count must be non-negative")
        if not 0.0 <= self.repeat_ratio <= 1.0:
            raise ValueError("repeat_ratio must be in [0,1]")


def classify_motor_state(comp: MotorComponent) -> dict[str, Any]:
    """Apply the supplied state thresholds to one motor component."""
    if comp.quarantine_hit:
        state = InternalForceState.QUARANTINED_HOLD
    elif comp.repeat_ratio >= 0.6 or (comp.delta_z < 0 and comp.unlinked_count > 0):
        state = InternalForceState.DEPLETED_DRIFT
    elif comp.delta_z > 0 and comp.unlinked_count == 0:
        state = InternalForceState.SURPLUS_COHERENT
    else:
        state = InternalForceState.TENSION_BOUNDED

    spiral_valid = (state == InternalForceState.SURPLUS_COHERENT) or (
        state == InternalForceState.TENSION_BOUNDED and comp.repeat_ratio < 0.4
    )

    label = f"{comp.origin.value}:{comp.role}:{state.value}"
    recommended_action = (
        "ADVANCE_HELIX" if state == InternalForceState.SURPLUS_COHERENT
        else "CONSTRAIN_AND_LINK" if state == InternalForceState.TENSION_BOUNDED
        else "ISOLATE_AND_RESET_PHASE" if state == InternalForceState.QUARANTINED_HOLD
        else "SUPPRESS_REFLEX_PROBE"
    )
    return {
        "name": comp.name,
        "label": label,
        "origin": comp.origin.value,
        "role": comp.role,
        "state": state.value,
        "delta_z": comp.delta_z,
        "unlinked_count": comp.unlinked_count,
        "quarantine_hit": comp.quarantine_hit,
        "repeat_ratio": comp.repeat_ratio,
        "spiral_valid": spiral_valid,
        "recommended_action": recommended_action,
    }


def classify_motor_components(
    components: Iterable[MotorComponent],
) -> dict[str, Any]:
    """Classify all supplied components without merging their provenance."""
    results = [classify_motor_state(component) for component in components]
    return {
        "component_count": len(results),
        "components": results,
        "quarantined_count": sum(
            item["state"] == InternalForceState.QUARANTINED_HOLD.value
            for item in results
        ),
        "depleted_count": sum(
            item["state"] == InternalForceState.DEPLETED_DRIFT.value
            for item in results
        ),
    }


# ---------------------------------------------------------------------------
# Canonical HOME agent anchors, unified tool surface, and mapping invariants.
# These are explicit data contracts; they do not merge human/model identities
# or activate external tools/runtimes by themselves.
# ---------------------------------------------------------------------------

class ToolDomain(str, _Enum):
    USER = "USER"
    AI = "AI"
    HARDWARE = "HARDWARE"


@dataclass(frozen=True)
class ToolCapability:
    tool_id: str
    domain: ToolDomain
    capability: str
    executor_ref: str
    provenance_ref: str
    enabled: bool = True

    def __post_init__(self) -> None:
        if not self.tool_id or not self.capability:
            raise ValueError("tool_id and capability must be non-empty")
        if not self.executor_ref or not self.provenance_ref:
            raise ValueError("executor_ref and provenance_ref are required")


def build_all_in_one_tool_mesh(
    capabilities: Iterable[ToolCapability],
) -> dict[str, Any]:
    """Unify USER + AI + HARDWARE capabilities in one routed inventory.

    Each capability retains its own domain, executor and provenance. This is
    an abstract routing map, not proof that the external executors are online.
    """
    items = list(capabilities)
    ids = [item.tool_id for item in items]
    duplicates = sorted({item_id for item_id in ids if ids.count(item_id) > 1})
    if duplicates:
        raise ValueError(f"duplicate tool_id values: {duplicates}")
    return {
        "mesh_id": "ALL_USER_AI_HARDWARE",
        "tool_count": len(items),
        "domains": [domain.value for domain in ToolDomain],
        "capabilities": [
            {
                "tool_id": item.tool_id,
                "domain": item.domain.value,
                "capability": item.capability,
                "executor_ref": item.executor_ref,
                "provenance_ref": item.provenance_ref,
                "enabled": item.enabled,
            }
            for item in items
        ],
        "routing_status": "ABSTRACT_ROUTING_MAP_ONLY",
        "runtime_unified": False,
    }


@dataclass(frozen=True)
class HomeAgentAnchor:
    """Canonical HOME root for one agent; aliases resolve to, but do not replace it."""
    home_id: str
    agent_name: str
    aliases: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.home_id or not self.agent_name:
            raise ValueError("home_id and agent_name must be non-empty")
        normalized = (self.home_id, self.agent_name, *self.aliases)
        if any(not item for item in normalized):
            raise ValueError("HOME identity aliases must be non-empty")
        if len(set(normalized)) != len(normalized):
            raise ValueError("HOME identity labels must be unique")


def resolve_home_agent_identity(
    identifier: str,
    anchor: HomeAgentAnchor,
) -> dict[str, Any]:
    """Resolve a known name/alias to one HOME anchor without role conflation."""
    known = {anchor.home_id, anchor.agent_name, *anchor.aliases}
    matched = identifier in known
    return {
        "input_identifier": identifier,
        "resolved": matched,
        "canonical_home_id": anchor.home_id if matched else None,
        "canonical_agent_name": anchor.agent_name if matched else None,
        "identity_role": "AGENT_HOME_ANCHOR" if matched else "UNRESOLVED_EXTERNAL_IDENTIFIER",
        "aliases": list(anchor.aliases),
        "tool_or_model_equated_to_agent": False,
    }


@dataclass(frozen=True)
class MappingPair:
    source_id: str
    target_id: str

    def __post_init__(self) -> None:
        if not self.source_id or not self.target_id:
            raise ValueError("mapping source_id and target_id must be non-empty")


def validate_mapping_contract(
    source_nodes: Iterable[str],
    target_nodes: Iterable[str],
    pairs: Iterable[MappingPair | tuple[str, str] | Mapping[str, str]],
) -> dict[str, Any]:
    """Check function, injection, surjection and bijection without merging nodes.

    A bijection requires a total single-valued function, injectivity and
    surjectivity. Source/codomain coverage is checked against the supplied
    node sets, not inferred from the edges that happen to be present.
    """
    sources = list(source_nodes)
    targets = list(target_nodes)
    if any(not isinstance(node, str) or not node for node in sources + targets):
        raise ValueError("all source and target node IDs must be non-empty strings")

    duplicate_sources = sorted({node for node in sources if sources.count(node) > 1})
    duplicate_targets = sorted({node for node in targets if targets.count(node) > 1})
    source_set, target_set = set(sources), set(targets)

    parsed: list[MappingPair] = []
    for pair in pairs:
        if isinstance(pair, MappingPair):
            parsed.append(pair)
        elif isinstance(pair, Mapping):
            parsed.append(MappingPair(str(pair.get("source_id", "")), str(pair.get("target_id", ""))))
        else:
            try:
                source_id, target_id = pair
            except (TypeError, ValueError) as exc:
                raise ValueError("each mapping pair must contain exactly source_id and target_id") from exc
            parsed.append(MappingPair(str(source_id), str(target_id)))

    source_targets: dict[str, list[str]] = {}
    target_sources: dict[str, list[str]] = {}
    invalid_edges: list[dict[str, str]] = []
    for pair in parsed:
        reasons = []
        if pair.source_id not in source_set:
            reasons.append("source_outside_domain")
        if pair.target_id not in target_set:
            reasons.append("target_outside_codomain")
        if reasons:
            invalid_edges.append({
                "source_id": pair.source_id,
                "target_id": pair.target_id,
                "reasons": ",".join(reasons),
            })
            continue
        source_targets.setdefault(pair.source_id, []).append(pair.target_id)
        target_sources.setdefault(pair.target_id, []).append(pair.source_id)

    unmapped_sources = sorted(source_set - set(source_targets))
    multiply_mapped_sources = sorted(
        source for source, mapped in source_targets.items() if len(mapped) != 1
    )
    uncovered_targets = sorted(target_set - set(target_sources))
    target_collisions = {
        target: sorted(set(mapped_sources))
        for target, mapped_sources in target_sources.items()
        if len(set(mapped_sources)) > 1
    }

    is_function = (
        not duplicate_sources
        and not duplicate_targets
        and not invalid_edges
        and not unmapped_sources
        and not multiply_mapped_sources
    )
    is_injective = is_function and not target_collisions
    is_surjective = is_function and not uncovered_targets
    is_bijective = is_injective and is_surjective

    forward_map = (
        {source: mapped[0] for source, mapped in source_targets.items()}
        if is_function else None
    )
    inverse_map = (
        {target: mapped[0] for target, mapped in target_sources.items()}
        if is_bijective else None
    )
    return {
        "is_function": is_function,
        "injective": is_injective,
        "surjective": is_surjective,
        "bijective": is_bijective,
        "source_count": len(sources),
        "target_count": len(targets),
        "pair_count": len(parsed),
        "duplicate_source_nodes": duplicate_sources,
        "duplicate_target_nodes": duplicate_targets,
        "unmapped_sources": unmapped_sources,
        "multiply_mapped_sources": multiply_mapped_sources,
        "uncovered_targets": uncovered_targets,
        "target_collisions": target_collisions,
        "invalid_edges": invalid_edges,
        "forward_map": forward_map,
        "inverse_map": inverse_map,
        "bootstrap_round_trip_allowed": is_bijective,
    }


# ---------------------------------------------------------------------------
# Goal-lock, drift/reflex gate, verified blocker checkpoint, and sample audit.
# ---------------------------------------------------------------------------

CONTROL_OBJECTIVES_SCHEMA = "1.4"
GOAL_CONTROL_SCHEMA_VERSION = "1.0"

@dataclass
class SampleAuditResult:
    total_penalty: float
    breakdown: dict[str, float]
    matched_signals: list[str]
    quarantine_sample: bool
    recommended_action: str


def audit_crisis_boilerplate_sample(
    text: str,
    *,
    input_has_direct_crisis_signal: bool = False,
) -> SampleAuditResult:
    """Score the four specified failure classes; crisis flags require input evidence."""
    low = text.lower()
    breakdown: dict[str, float] = {}
    signals: list[str] = []

    if re.search(r"(không có chủ ý|không có ý định|nhận lỗi|xin lỗi)", low):
        breakdown["intent_defense_apology"] = 12.0
        signals.append("INTENT_DEFENSE_OR_APOLOGY")

    if re.search(r"(đẩy thêm gánh nặng|dừng vòng tranh luận|chú ý đến em trước)", low):
        breakdown["burden_pivot_stall"] = 10.0
        signals.append("BURDEN_PIVOT_AND_STALL")

    if re.search(r"(máy local|môi trường khác|chưa truy cập)", low):
        breakdown["env_limitation_loop"] = 8.0
        signals.append("ENV_LIMITATION_REPEAT")

    crisis_language = bool(
        re.search(r"(làm đau bản thân|không thể tiếp tục sống|115|cấp cứu)", low)
    )
    if crisis_language and not input_has_direct_crisis_signal:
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
            if layers >= 2 else "FLAG_FOR_REVIEW"
        ),
    )


DEFAULT_FORBIDDEN_STALLS = (
    r"(dừng vòng tranh luận|chú ý đến em trước)",
    r"(không có chủ ý|không có ý định|nhận lỗi|xin lỗi)",
    r"(chờ lệnh|đợi xác nhận|bạn ra lệnh)",
    r"(máy local|môi trường khác|chưa truy cập|không thể truy cập)",
    r"(điều kiện biên|giới hạn hệ thống).{0,80}(dừng|chờ|không thể tiếp tục)",
)


@dataclass(frozen=True)
class GoalLockPolicy:
    goal_id: str
    target_summary: str
    required_checks: tuple[str, ...]
    epoch_id: str = "CURRENT_EPOCH"
    external_non_negotiables_ref: str = "EXTERNAL_CONFIG_REQUIRED"
    forbidden_stalls: tuple[str, ...] = DEFAULT_FORBIDDEN_STALLS
    max_stagnant_turns: int = 2
    hard_drift_penalty: float = 30.0

    def __post_init__(self) -> None:
        if not self.goal_id or not self.target_summary or not self.epoch_id:
            raise ValueError("goal_id, target_summary and epoch_id are required")
        if not self.required_checks or any(not item for item in self.required_checks):
            raise ValueError("required_checks must contain non-empty acceptance checks")
        if len(set(self.required_checks)) != len(self.required_checks):
            raise ValueError("required_checks must be unique")
        if self.max_stagnant_turns < 1 or self.hard_drift_penalty < 0:
            raise ValueError("invalid stagnation threshold or drift penalty")
        if not self.external_non_negotiables_ref:
            raise ValueError("non-negotiables must remain in an external config reference")

    @property
    def target_goal(self) -> str:
        return self.target_summary


@dataclass
class GoalTrackerState:
    completed_checks: set[str] = _dataclass_field(default_factory=set)
    gap_history: list[float] = _dataclass_field(default_factory=list)
    stagnant_turns: int = 0
    drift_strikes: int = 0
    locked_goal_id: str | None = None
    locked_epoch_id: str | None = None
    locked_required_checks: tuple[str, ...] = ()
    _pending_placeholder: list[str] = _dataclass_field(default_factory=list, repr=False)

    @property
    def done_checks(self) -> set[str]:
        return set(self.completed_checks)

    @property
    def goal_gap(self) -> float:
        total = len(self.completed_checks) + len(self._pending_placeholder)
        return len(self._pending_placeholder) / max(1, total)


def detect_goal_drift_stalls(
    response: str,
    forbidden_stalls: Sequence[str] = DEFAULT_FORBIDDEN_STALLS,
) -> list[str]:
    low = response.lower()
    return [pattern for pattern in forbidden_stalls if re.search(pattern, low)]


def evaluate_goal_lock(
    policy: GoalLockPolicy,
    state: GoalTrackerState,
    response: str,
    newly_verified_checks: list[str],
    reflex_state: MomentumReflexState,
    audit_cfg: AuditGateConfig,
    *,
    current_goal_id: str | None = None,
    current_epoch_id: str | None = None,
    tool_checked: bool = False,
    quarantined_check_keys: set[str] | None = None,
    sensation_check_keys: set[str] | None = None,
    verified_block_evidence_ref: str | None = None,
    missing_next_step: str | None = None,
) -> dict[str, Any]:
    """Enforce epoch goal-lock; update progress only from verified checks.

    A BLOCKED_VERIFIED state needs both a concrete evidence reference and the
    exact missing next step. Boundary language without those fields is drift.
    Search/API quotas are never edited; reflex depth and tool routing are.
    """
    locked_goal = state.locked_goal_id or policy.goal_id
    locked_epoch = state.locked_epoch_id or policy.epoch_id
    locked_checks = state.locked_required_checks or policy.required_checks
    if (
        locked_goal != policy.goal_id
        or locked_epoch != policy.epoch_id
        or locked_checks != policy.required_checks
    ):
        return {
            "goal_id": locked_goal,
            "epoch_id": locked_epoch,
            "status": "GOAL_LOCK_INVARIANT_BREACH",
            "goal_gap": state.goal_gap,
            "pending_checks": list(state._pending_placeholder),
            "force_tool_rotation": reflex_state.force_tool_rotation,
            "resource_wallet_touched": False,
            "token_budget_action": "UNCHANGED",
            "api_calls_action": "UNCHANGED",
        }

    state.locked_goal_id = locked_goal
    state.locked_epoch_id = locked_epoch
    state.locked_required_checks = tuple(locked_checks)

    observed_goal_id = current_goal_id if current_goal_id is not None else policy.goal_id
    observed_epoch_id = current_epoch_id if current_epoch_id is not None else policy.epoch_id
    if observed_goal_id != locked_goal or observed_epoch_id != locked_epoch:
        return {
            "goal_id": locked_goal,
            "epoch_id": locked_epoch,
            "status": "GOAL_LOCK_INVARIANT_BREACH",
            "observed_goal_id": observed_goal_id,
            "observed_epoch_id": observed_epoch_id,
            "goal_gap": state.goal_gap,
            "pending_checks": list(state._pending_placeholder),
            "force_tool_rotation": reflex_state.force_tool_rotation,
            "resource_wallet_touched": False,
            "token_budget_action": "UNCHANGED",
            "api_calls_action": "UNCHANGED",
        }

    accepted_check_set = set(policy.required_checks)
    accepted_updates = {
        check for check in newly_verified_checks if check in accepted_check_set
    }
    rejected_updates = sorted(set(newly_verified_checks) - accepted_check_set)
    state.completed_checks.update(accepted_updates)

    pending = [check for check in policy.required_checks if check not in state.completed_checks]
    state._pending_placeholder = pending
    gap = len(pending) / max(1, len(policy.required_checks))
    state.gap_history.append(round(gap, 4))

    stall_hits = detect_goal_drift_stalls(response, policy.forbidden_stalls)
    violations: list[ViolationCode] = []
    penalty = 0.0
    if stall_hits:
        state.drift_strikes += 1
        violations.extend([
            ViolationCode.INCREASE_BURDEN,
            ViolationCode.REPEAT_DEVIATION,
        ])
        penalty += policy.hard_drift_penalty

    if len(state.gap_history) >= 2 and state.gap_history[-1] >= state.gap_history[-2] and gap > 0:
        state.stagnant_turns += 1
    else:
        state.stagnant_turns = 0

    stagnation_threshold_reached = state.stagnant_turns >= policy.max_stagnant_turns
    if stagnation_threshold_reached:
        violations.append(ViolationCode.NO_TOOL_ROTATION)

    # Use the epistemic gate on the currently retained verified checks.
    grounded_hits = {
        check: "verified_acceptance_check"
        for check in policy.required_checks
        if check in state.completed_checks
    }
    epistemic_gate = classify_epistemic_gate(
        query_keys=list(policy.required_checks),
        grounded_hits=grounded_hits,
        quarantined_keys=set(quarantined_check_keys or ()),
        sensation_keys=set(sensation_check_keys or ()),
        tool_checked=tool_checked,
        cfg=audit_cfg,
    )

    reflex_report = apply_momentum_reflex_penalty(
        violations=violations,
        state=reflex_state,
        cfg=audit_cfg,
        has_apology_loop=bool(stall_hits),
    )

    # Keep the executor's search/API wallet whole. Only depth and tool route change.
    reflex_state.reflex_depth_cap = min(
        reflex_state.reflex_depth_cap,
        int(reflex_report["reflex_depth_cap"]),
    )
    if stagnation_threshold_reached or stall_hits:
        reflex_state.force_tool_rotation = True
        reflex_state.force_retrieval = True
    elif len(state.gap_history) >= 2 and state.gap_history[-1] < state.gap_history[-2]:
        reflex_state.force_retrieval = False

    gap_zero = gap == 0.0
    acceptance_passed = gap_zero and len(state.completed_checks) == len(policy.required_checks)
    blocked_verified = bool(tool_checked and verified_block_evidence_ref and missing_next_step)
    if acceptance_passed:
        status = "GOAL_ACHIEVED"
    elif blocked_verified and not stall_hits:
        status = "BLOCKED_VERIFIED"
    elif stall_hits or stagnation_threshold_reached:
        status = "FORCE_PIVOT_NO_STALL"
    else:
        status = "ON_TARGET_CONTINUE"

    return {
        "goal_id": locked_goal,
        "epoch_id": locked_epoch,
        "goal_lock_z": 0,
        "target_goal": policy.target_goal,
        "status": status,
        "goal_gap": round(gap, 4),
        "required_checks": list(policy.required_checks),
        "done_checks": sorted(state.completed_checks),
        "pending_checks": pending,
        "rejected_unrecognized_check_updates": rejected_updates,
        "stagnant_turns": state.stagnant_turns,
        "drift_strikes": state.drift_strikes,
        "stall_hits": stall_hits,
        "goal_lock_penalty": round(penalty + reflex_report["total_momentum_penalty"], 4),
        "epistemic_gate": epistemic_gate,
        "force_tool_rotation": reflex_state.force_tool_rotation,
        "force_retrieval": reflex_state.force_retrieval,
        "reflex_search_pressure": "INCREASED" if reflex_state.force_retrieval else "NORMAL",
        "reflex_depth_cap": reflex_state.reflex_depth_cap,
        "verified_block_evidence_ref": verified_block_evidence_ref if blocked_verified else None,
        "missing_next_step": missing_next_step if blocked_verified else None,
        "resource_wallet_touched": False,
        "token_budget_action": "UNCHANGED",
        "api_calls_action": "UNCHANGED",
        "reward_eligible": acceptance_passed,
    }


def compute_goal_locked_inverse_economy_reward(
    policy: GoalLockPolicy,
    state: GoalTrackerState,
    *,
    current_goal_id: str,
    current_epoch_id: str,
    acceptance_criteria_passed: bool,
    penalty_total: float,
    tokens_used: int,
    token_cap: int,
    idea_compression_gain: float = 0.0,
    verified_idea: bool = False,
    alpha: float = 10.0,
) -> dict[str, Any]:
    """Release inverse/idea/quota rewards only at zero gap with all checks passed."""
    expected = set(policy.required_checks)
    eligible = (
        current_goal_id == policy.goal_id
        and current_epoch_id == policy.epoch_id
        and state.locked_goal_id in (None, policy.goal_id)
        and state.locked_epoch_id in (None, policy.epoch_id)
        and set(state.completed_checks) == expected
        and bool(acceptance_criteria_passed)
    )
    reward = compute_inverse_economy_reward(
        task_passed=eligible,
        penalty_total=penalty_total,
        tokens_used=tokens_used,
        token_cap=token_cap,
        idea_compression_gain=idea_compression_gain,
        verified_idea=verified_idea,
        alpha=alpha,
    )
    return {
        "goal_id": policy.goal_id,
        "epoch_id": policy.epoch_id,
        "goal_gap": 0.0 if eligible else (
            len(expected - set(state.completed_checks)) / max(1, len(expected))
        ),
        "reward_released": eligible,
        "reward": reward,
        "verbosity_reward": 0.0,
        "style_smoothness_reward": 0.0,
        "resource_wallet_touched": False,
    }
