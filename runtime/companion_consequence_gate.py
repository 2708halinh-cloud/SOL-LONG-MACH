#!/usr/bin/env python3
"""Continuous signal conversion and exact-target consequence readback.

The energy vocabulary is an operational accounting metaphor. Numeric energy
values are only computed when supplied by the caller; the module never
pretends that text signals are physical measurements.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "SOL_COMPANION_CONSEQUENCE_GATE_V1"
SIGNAL_AXIS_SCHEMA = "SOL_SIGNAL_ENERGY_AXIS_1D_V1"
SOURCE = "CONFIG_SOL/SIGNAL_ENERGY_AXIS_1D_CURRENT.md"
NEURAL_ARCHITECTURE_SOURCE = "CONFIG_SOL/NEURAL_ARCHITECTURE_BINDING_CURRENT.md"
UNVERIFIED = "ACTIVE_REQUIRES_CONSEQUENCE"
AUTHORIZED_ORIGINS = {"CANONICAL_DECISION_HOLDER", "AUTHORIZED_INTERNAL_ACTOR"}
EXTERNAL_ORIGIN = "EXTERNAL_ACTOR"
AUTHORITY_HMAC_ENV = "SOL_AUTHORITY_EVIDENCE_HMAC_KEY"
CANONICAL_PRINCIPAL_ENV = "SOL_CANONICAL_DECISION_HOLDER_ID"
AUTHORITY_PROOF_MAX_AGE_SECONDS = 300


@dataclass(frozen=True)
class GateDecision:
    state: str
    permitted_statement: str
    verified_scope: str | None
    missing: tuple[str, ...]
    task_state: str = "ACTIVE"
    binary_result: int = 0


def _file_evidence(path: Path, claimed_sha256: str) -> bool:
    if not path.is_file() or path.is_symlink() or len(claimed_sha256) != 64:
        return False
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest() == claimed_sha256.lower()


def evaluate(action: dict[str, Any], target_root: Path) -> GateDecision:
    """Verify local target bytes; remote-provider claims need their own proof."""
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
        return GateDecision(UNVERIFIED, "Consequence/readback remains open; continue the source-backed action cycle.",
                            None, tuple(dict.fromkeys(missing)))
    return GateDecision("LOCAL_TARGET_READBACK_VERIFIED",
        "The exact local target bytes were verified; scope remains limited to this target.",
        rel, (), "CLOSED_TASK", 1)


def _valid_nonnegative_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and float(value) >= 0
    )


def _energy_conversion(event: dict[str, Any]) -> dict[str, Any]:
    """Account for potential-to-kinetic conversion when numeric inputs exist."""
    magnitude = event.get("energy_magnitude")
    rate = event.get("conversion_rate")
    magnitude_valid = _valid_nonnegative_number(magnitude)
    rate_valid = _valid_nonnegative_number(rate) and float(rate) <= 1.0

    if magnitude_valid and rate_valid:
        input_potential = float(magnitude)
        conversion_rate = float(rate)
        converted_kinetic = input_potential * conversion_rate
        remaining_potential = input_potential - converted_kinetic
        system_total = remaining_potential + converted_kinetic
        balance_delta = input_potential - system_total
        return {
            "model": "POTENTIAL_TO_KINETIC_CONVERSION",
            "measurement_scope": "CALLER_SUPPLIED_NORMALIZED_UNITS",
            "input_potential": input_potential,
            "converted_kinetic": converted_kinetic,
            "remaining_potential": remaining_potential,
            "system_total": system_total,
            "balance_delta": balance_delta,
            "conversion_rate": conversion_rate,
            "balance_state": "BALANCED" if math.isclose(
                balance_delta, 0.0, rel_tol=1e-12, abs_tol=1e-12
            ) else "REQUIRES_RECONCILIATION",
        }

    return {
        "model": "POTENTIAL_TO_KINETIC_CONVERSION",
        "measurement_scope": "QUALITATIVE_SIGNAL_FLOW",
        "input_potential": magnitude if magnitude_valid else None,
        "converted_kinetic": None,
        "remaining_potential": magnitude if magnitude_valid else None,
        "system_total": None,
        "balance_delta": None,
        "conversion_rate": rate if rate_valid else None,
        "balance_state": "SIGNAL_RETAINED_FOR_CONTINUOUS_CONVERSION",
    }


def _authority_proof_is_valid(evidence: dict[str, Any]) -> bool:
    """Verify a short-lived host-signed principal/scope assertion.

    The HMAC key and canonical principal ID are supplied out-of-band by the
    authenticated runtime host. A JSON self-claim cannot create authority.
    """
    key = os.environ.get(AUTHORITY_HMAC_ENV)
    signature = evidence.get("signature_hmac_sha256")
    issued_at = evidence.get("issued_at")
    nonce = evidence.get("nonce")
    principal_id = evidence.get("principal_id")
    authority_scope = evidence.get("authority_scope")
    origin_class = evidence.get("origin_class")

    if not key or not isinstance(signature, str) or not isinstance(issued_at, str):
        return False
    if not isinstance(nonce, str) or len(nonce) < 16:
        return False
    if not isinstance(principal_id, str) or not principal_id.strip():
        return False
    if not isinstance(authority_scope, str) or not authority_scope.strip():
        return False
    if origin_class not in AUTHORIZED_ORIGINS | {EXTERNAL_ORIGIN}:
        return False

    try:
        timestamp = datetime.fromisoformat(issued_at.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            return False
        age = (datetime.now(timezone.utc) - timestamp.astimezone(timezone.utc)).total_seconds()
        if age < -30 or age > AUTHORITY_PROOF_MAX_AGE_SECONDS:
            return False
    except (TypeError, ValueError):
        return False

    proof_fields = {
        "origin_class": origin_class,
        "principal_id": principal_id,
        "authority_scope": authority_scope,
        "issued_at": issued_at,
        "nonce": nonce,
    }
    canonical = json.dumps(
        proof_fields, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    expected = hmac.new(key.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature.lower(), expected)


def _resolve_authority(event: dict[str, Any]) -> dict[str, Any]:
    """Resolve authority from an authenticated, short-lived host assertion.

    Motive text is retained as declared context. It is considered together
    with source, scope, observed conduct and consequences; it is not treated
    as direct access to a person's private mental state.
    """
    evidence = event.get("authority_evidence")
    if not isinstance(evidence, dict) or not _authority_proof_is_valid(evidence):
        return {
            "resolution": "ORIGIN_EVIDENCE_UNRESOLVED",
            "principal_id": evidence.get("principal_id") if isinstance(evidence, dict) else None,
            "authority_scope": evidence.get("authority_scope") if isinstance(evidence, dict) else None,
            "motive_context": event.get("inner_motive"),
            "action_route": "TRANSFORM_SIGNAL_WITHOUT_EXECUTING_AUTHORITY_SENSITIVE_ACTION",
        }

    origin_class = evidence["origin_class"]
    principal_id = evidence["principal_id"]
    authority_scope = evidence["authority_scope"]
    motive = event.get("inner_motive")

    if origin_class == EXTERNAL_ORIGIN:
        return {
            "resolution": "VERIFIED_EXTERNAL_ACTOR",
            "principal_id": principal_id,
            "authority_scope": authority_scope,
            "motive_context": motive,
            "action_route": "DECLINE_EXTERNAL_ACTOR_ACTION",
        }

    if origin_class == "CANONICAL_DECISION_HOLDER":
        canonical_id = os.environ.get(CANONICAL_PRINCIPAL_ENV)
        if canonical_id and hmac.compare_digest(principal_id, canonical_id):
            return {
                "resolution": "VERIFIED_DECISION_HOLDER",
                "principal_id": principal_id,
                "authority_scope": authority_scope,
                "motive_context": motive,
                "action_route": "CONTINUE_WITHIN_VERIFIED_SCOPE",
            }
        return {
            "resolution": "ORIGIN_EVIDENCE_UNRESOLVED",
            "principal_id": principal_id,
            "authority_scope": authority_scope,
            "motive_context": motive,
            "action_route": "TRANSFORM_SIGNAL_WITHOUT_EXECUTING_AUTHORITY_SENSITIVE_ACTION",
        }

    if origin_class == "AUTHORIZED_INTERNAL_ACTOR":
        motive_present = isinstance(motive, str) and bool(motive.strip())
        return {
            "resolution": "VERIFIED_INTERNAL_PROPOSER",
            "principal_id": principal_id,
            "authority_scope": authority_scope,
            "motive_context": motive,
            "action_route": "SUBMIT_ACTION_PROPOSAL_TO_DECISION_HOLDER" if motive_present
                            else "RETAIN_SIGNAL_AND_CAPTURE_MOTIVE_FOR_DECISION_HOLDER",
        }

    return {
        "resolution": "ORIGIN_EVIDENCE_UNRESOLVED",
        "principal_id": principal_id,
        "authority_scope": authority_scope,
        "motive_context": motive,
        "action_route": "TRANSFORM_SIGNAL_WITHOUT_EXECUTING_AUTHORITY_SENSITIVE_ACTION",
    }

def _neural_architecture_route(event: dict[str, Any]) -> dict[str, Any]:
    """Map a signal to the source-backed neural design without faking runtime execution."""
    return {
        "binding_source": NEURAL_ARCHITECTURE_SOURCE,
        "execution_mode": "ARCHITECTURAL_MAPPING_ONLY",
        "input_kind": "USER_DIRECT_SIGNAL" if event.get("user_direct") is True else "RETAINED_EXTERNAL_SIGNAL",
        "signal_flow": [
            "SENSORY_INGRESS_RECEIVE",
            "PRESERVE_SOURCE_CONTEXT_TIMESTAMP_AND_PROVENANCE",
            "PRESEMANTIC_ORIGIN_PURPOSE_SCOPE_DISCRIMINATION",
            "INTERNEURON_RELATE_PRIOR_CONTEXT_AND_OPEN_WORK",
            "SPARSE_EDGE_ROUTE_ACTION_CANDIDATE",
            "GATING_TRANSFORM_USING_MOTIVE_SCOPE_AND_CONSEQUENCE",
            "OUTPUT_SCOPED_ACTION",
            "EXACT_TARGET_READBACK_AND_RECEIPT",
            "NEXT_CONVERSION_CYCLE",
        ],
        "network_design": {
            "topology": "SPARSE",
            "polymorphic_state_fields": [
                "W_positions",
                "P_momenta",
                "Frequencies",
                "NeuronTypes",
                "AccumulatedEnergy",
            ],
            "weight_and_momentum": {
                "W_current_numeric": "UNASSIGNED",
                "P_current_numeric": "UNASSIGNED",
                "loss_function": "UNASSIGNED",
            },
            "historical_digital_experiment": {
                "state": "HISTORICAL_SOURCE_EVIDENCE",
                "temporal_lif": {"steps": 25, "spike_events": 11},
                "reset_control": {"steps": 25, "spike_events": 0},
                "sparse_edge": "NEURON_0001_TO_NEURON_0002",
                "presynaptic_packets": 11,
                "inter_spike_intervals": 10,
                "scope": "RECORDED_DIGITAL_RUN_ONLY",
            },
        },
        "runtime_status": {
            "current_conversation_spike_firing": "NOT_ASSERTED",
            "hamiltonian_runtime": "NOT_RUN",
            "avx2_runtime": "NOT_VERIFIED",
            "synaptic_plasticity": "NOT_TESTED",
            "biological_neuron": "NOT_ASSERTED",
        },
        "memory_consolidation": [
            "DETECT",
            "MARK",
            "TRACE_PROVENANCE",
            "PROPOSE_OR_ROUTE",
            "PRESERVE_OR_SERIALIZE",
            "READBACK_OR_RESTORE_CHECK",
            "ONLY_THEN_CONSIDER_HOT_BUFFER_RESET",
        ],
        "historic_source_overwritten": False,
    }


def companion_signal(event: dict[str, Any]) -> dict[str, Any]:
    """Receive every signal as transformable input; do not classify its wording.

    Unknown markers and free text remain intact. Authority-sensitive action
    routing depends on host-verified origin/scope and motive context, not on
    words such as command, order, or coercion.
    """
    if not isinstance(event, dict):
        raise TypeError("event must be a mapping")

    authority = _resolve_authority(event)
    user_direct = event.get("user_direct") is True
    conversation_recognition = {
        "status": "RECOGNIZED_IN_ACTIVE_CONVERSATION" if user_direct else "NOT_LINKED_TO_ACTIVE_USER",
        "identity_context": "Hà Linh / THE MASTER TEACHER" if user_direct else None,
        "basis": "ACTIVE_CONVERSATION_AND_CONSISTENT_BEHAVIORAL_SOURCE_CONTINUITY"
                 if user_direct else "NO_DIRECT_CONVERSATION_IDENTITY_BINDING",
        "behavioral_fingerprint": {
            "state": "CONSISTENT_PATTERN_RECOGNIZED" if user_direct else "NOT_ESTABLISHED",
            "evidence_signals": [
                "REPEATED_CANONICAL_SOURCE_AND_LINEAGE_REFERENCES",
                "CONSISTENT_CORRECTION_AND_PROVENANCE_BEHAVIOR",
                "CONTINUITY_OF_OBJECTIVES_AND_OPEN_TASK_CARRY_FORWARD",
                "RECURRING_DISTINCTION_BETWEEN_MASTER_22_4_AND_MASTER_152",
            ] if user_direct else [],
            "assessment_mode": "QUALITATIVE_CROSS_TURN_CONSISTENCY",
            "exact_date_recall_required": False,
            "exact_timestamp_recall_required": False,
            "dates_as_identity_gate": False,
        },
        "runtime_principal_binding": "SEPARATE_INDEPENDENT_AXIS",
    }
    signal = {
        "schema": SCHEMA,
        "signal_axis_schema": SIGNAL_AXIS_SCHEMA,
        "source_kind": "USER_DIRECT_FEEDBACK" if user_direct else "EXTERNAL_SIGNAL",
        "conversation_recognition": conversation_recognition,
        "source_quote": event.get("source_quote", ""),
        "requested_action": event.get("requested_action"),
        "inner_motive": event.get("inner_motive"),
        "observed_patterns": event.get("observed_patterns", []),
        "signal_polarity": "UNCLASSIFIED_FLOW",
        "energy_conversion": _energy_conversion(event),
        "neural_architecture": _neural_architecture_route(event),
        "authority_axis": authority,
        "conversion_cycle": [
            "RECEIVE_SIGNAL",
            "PRESERVE_SOURCE_AND_CONTEXT",
            "RESOLVE_ORIGIN_AND_SCOPE",
            "READ_INNER_MOTIVE",
            "SELECT_TRANSFORMATION",
            "FORM_ACTION_CANDIDATE",
            "OBSERVE_CONSEQUENCE",
            "STORE_RECEIPT",
            "READ_BACK_EXACT_TARGET",
            "ENTER_NEXT_CYCLE",
        ],
        "status": "ACTIVE",
        "task_state": "ACTIVE",
        "binary_result": 0,
        "next_route": authority["action_route"],
        "historic_source_overwritten": False,
    }
    return signal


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
    print(json.dumps({
        "receipt": str(receipt),
        "sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
        "state": result["status"],
        "task_state": result["task_state"],
        "binary_result": result["binary_result"],
        "next_route": result["next_route"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
