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
        open_loops=["RUNTIME_DEPLOYMENT_READBACK", "WINDOWS_LOCAL_INTEGRATION_READBACK",
                    "EXTERNAL_RETRIEVER_ADAPTER"],
        artifacts=artifact_refs)
    envelope["evaluation"] = result
    return envelope
