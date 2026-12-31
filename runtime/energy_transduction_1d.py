#!/usr/bin/env python3
"""1D signal-to-action transduction controller.

This module models INFORMATION_ACTIVATION only. It preserves signal provenance,
accumulates normalized activation, emits an action candidate at threshold only
when a verified authority grant covers the exact action and target, and closes
the cycle only after consequence, provider receipt, and exact-target readback.

It does not execute external actions or verify a provider's authority itself.
The caller must supply an independently verified AuthorityGrant.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, replace
from typing import Any


SCHEMA = "SOL_ENERGY_TRANSDUCTION_1D_V1"
INFORMATION_ACTIVATION = "INFORMATION_ACTIVATION"
PHYSICAL_ENERGY = "PHYSICAL_ENERGY"


class TransductionError(ValueError):
    """Raised when a signal or state violates the controller contract."""


@dataclass(frozen=True)
class AuthorityGrant:
    principal_ref: str
    delegation_ref: str
    scopes: tuple[str, ...]
    targets: tuple[str, ...]
    verified: bool

    def permits(self, action: str, target: str) -> bool:
        return (
            self.verified is True
            and bool(self.principal_ref.strip())
            and bool(self.delegation_ref.strip())
            and action in self.scopes
            and target in self.targets
        )


@dataclass(frozen=True)
class TransductionState:
    version: int = 0
    accumulated: float = 0.0
    backlog: float = 0.0
    threshold: float = 0.75
    capacity: float = 1.0
    phase: str = "RECOVERY"
    last_event_id: str | None = None


@dataclass(frozen=True)
class Signal:
    signal_id: str
    source_ref: str
    payload_sha256: str
    actor_ref: str
    received_at: str
    activation: float
    event_kind: str
    action: str | None = None
    target: str | None = None
    authority: AuthorityGrant | None = None
    energy_domain: str = INFORMATION_ACTIVATION


@dataclass(frozen=True)
class ActionCandidate:
    action_id: str
    action: str
    target: str
    authorized_principal: str
    delegation_ref: str
    parent_event_id: str


@dataclass(frozen=True)
class TransductionDecision:
    state: TransductionState
    status: str
    event: dict[str, Any]
    action_candidate: ActionCandidate | None
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CycleReadback:
    state: TransductionState
    event: dict[str, Any]
    verified: bool


def _is_sha256(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-fA-F]{64}", value or ""))


def validate_state(state: TransductionState) -> None:
    if state.version < 0:
        raise TransductionError("STATE_VERSION_INVALID")
    if not (0.0 <= state.accumulated <= state.capacity):
        raise TransductionError("ACCUMULATOR_OUT_OF_RANGE")
    if state.backlog < 0.0:
        raise TransductionError("BACKLOG_NEGATIVE")
    if state.capacity <= 0.0:
        raise TransductionError("CAPACITY_MUST_BE_POSITIVE")
    if not (0.0 < state.threshold <= state.capacity):
        raise TransductionError("THRESHOLD_OUT_OF_RANGE")


def validate_signal(signal: Signal) -> None:
    if signal.energy_domain == PHYSICAL_ENERGY:
        raise TransductionError(
            "PHYSICAL_ENERGY_REQUIRES_SEPARATE_MEASURED_ROUTE"
        )
    if signal.energy_domain != INFORMATION_ACTIVATION:
        raise TransductionError("ENERGY_DOMAIN_UNSUPPORTED")
    for field_name, value in (
        ("signal_id", signal.signal_id),
        ("source_ref", signal.source_ref),
        ("actor_ref", signal.actor_ref),
        ("received_at", signal.received_at),
        ("event_kind", signal.event_kind),
    ):
        if not isinstance(value, str) or not value.strip():
            raise TransductionError(f"{field_name.upper()}_REQUIRED")
    if not _is_sha256(signal.payload_sha256):
        raise TransductionError("PAYLOAD_SHA256_INVALID")
    if not (0.0 <= signal.activation <= 1.0):
        raise TransductionError("ACTIVATION_OUT_OF_RANGE")
    if signal.action is not None and not signal.action.strip():
        raise TransductionError("ACTION_EMPTY")
    if signal.target is not None and not signal.target.strip():
        raise TransductionError("TARGET_EMPTY")
    if (signal.action is None) != (signal.target is None):
        raise TransductionError("ACTION_AND_TARGET_MUST_BE_PAIRED")


def transduce_signal(
    state: TransductionState,
    signal: Signal,
) -> TransductionDecision:
    """Preserve and integrate one signal; never execute an external action."""
    validate_state(state)
    validate_signal(signal)

    # Previously queued activation is retained and refilled before new excess
    # is queued. No signal is discarded when the active accumulator is full.
    incoming = state.backlog + signal.activation
    room = state.capacity - state.accumulated
    accepted = min(room, incoming)
    queued = incoming - accepted
    accumulated = state.accumulated + accepted

    candidate: ActionCandidate | None = None
    reasons: list[str] = []
    status = "SIGNAL_INTEGRATED"
    phase = "SLOW_ACCUMULATION"

    threshold_reached = accumulated >= state.threshold
    if threshold_reached and signal.action is not None and signal.target is not None:
        grant = signal.authority
        if grant is not None and grant.permits(signal.action, signal.target):
            accumulated -= state.threshold
            candidate = ActionCandidate(
                action_id=f"{signal.signal_id}:ACTION",
                action=signal.action,
                target=signal.target,
                authorized_principal=grant.principal_ref,
                delegation_ref=grant.delegation_ref,
                parent_event_id=signal.signal_id,
            )
            status = "ACTION_CANDIDATE_READY"
            phase = "PULSE_READY"
        else:
            status = "AUTHORITY_PENDING_SIGNAL_RETAINED"
            phase = "AUTHORITY_PENDING"
            reasons.append("NO_VERIFIED_GRANT_FOR_EXACT_ACTION_AND_TARGET")
    elif threshold_reached:
        status = "THRESHOLD_REACHED_NO_ACTION_REQUESTED"
        phase = "THRESHOLD"

    next_state = replace(
        state,
        version=state.version + 1,
        accumulated=accumulated,
        backlog=queued,
        phase=phase,
        last_event_id=signal.signal_id,
    )

    # Valence/sentiment is intentionally not an input to permission or routing.
    # The immutable provenance and digest identify the signal without copying
    # potentially sensitive raw payload into the event record.
    event: dict[str, Any] = {
        "schema": SCHEMA,
        "event_id": signal.signal_id,
        "parent_event_id": state.last_event_id,
        "source_ref": signal.source_ref,
        "payload_sha256": signal.payload_sha256.lower(),
        "actor_ref": signal.actor_ref,
        "received_at": signal.received_at,
        "event_kind": signal.event_kind,
        "activation": signal.activation,
        "energy_domain": signal.energy_domain,
        "state_version": next_state.version,
        "state_phase": next_state.phase,
        "accumulated_after": next_state.accumulated,
        "backlog_after": next_state.backlog,
        "action_candidate": (
            {
                "action_id": candidate.action_id,
                "action": candidate.action,
                "target": candidate.target,
                "authorized_principal": candidate.authorized_principal,
                "delegation_ref": candidate.delegation_ref,
            }
            if candidate is not None
            else None
        ),
        "status": status,
        "reasons": tuple(reasons),
    }
    return TransductionDecision(
        state=next_state,
        status=status,
        event=event,
        action_candidate=candidate,
        reasons=tuple(reasons),
    )


def complete_cycle(
    decision: TransductionDecision,
    *,
    consequence_ref: str,
    provider_receipt_ref: str,
    exact_target_ref: str,
    expected_sha256: str,
    readback_sha256: str,
) -> CycleReadback:
    """Close an action cycle only after matching exact-target readback."""
    candidate = decision.action_candidate
    if candidate is None:
        raise TransductionError("ACTION_CANDIDATE_REQUIRED")
    for name, value in (
        ("consequence_ref", consequence_ref),
        ("provider_receipt_ref", provider_receipt_ref),
        ("exact_target_ref", exact_target_ref),
    ):
        if not isinstance(value, str) or not value.strip():
            raise TransductionError(f"{name.upper()}_REQUIRED")
    if exact_target_ref != candidate.target:
        raise TransductionError("READBACK_TARGET_MISMATCH")
    if not _is_sha256(expected_sha256) or not _is_sha256(readback_sha256):
        raise TransductionError("READBACK_SHA256_INVALID")
    if expected_sha256.lower() != readback_sha256.lower():
        raise TransductionError("READBACK_SHA256_MISMATCH")

    next_state = replace(
        decision.state,
        version=decision.state.version + 1,
        phase="RECOVERY",
        last_event_id=f"{candidate.action_id}:READBACK",
    )
    event = {
        "schema": SCHEMA,
        "event_id": f"{candidate.action_id}:READBACK",
        "parent_event_id": candidate.parent_event_id,
        "action_id": candidate.action_id,
        "action": candidate.action,
        "target": candidate.target,
        "consequence_ref": consequence_ref,
        "provider_receipt_ref": provider_receipt_ref,
        "exact_target_ref": exact_target_ref,
        "expected_sha256": expected_sha256.lower(),
        "readback_sha256": readback_sha256.lower(),
        "readback_verified": True,
        "state_version": next_state.version,
        "state_phase": next_state.phase,
    }
    return CycleReadback(state=next_state, event=event, verified=True)
