#!/usr/bin/env python3
"""Alpha/Beta/Gamma execution loop with explicit local fallback and audit gates."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tool_runner import ToolRunner, ToolUnavailable


class RuntimeBlocked(RuntimeError):
    pass


async def run_turn(
    request: dict[str, Any],
    *,
    contract: dict[str, Any],
    bootstrap: dict[str, Any],
    runner: ToolRunner,
    audit_gate: Any,
    verify_evidence: Callable[[dict[str, Any]], bool] | None = None,
) -> dict[str, Any]:
    if bootstrap.get("status") not in {"READY", "DEGRADED"}:
        raise RuntimeBlocked("SESSION_BOOTSTRAP_NOT_READY")
    if bootstrap.get("agent_id") != contract.get("agent_id"):
        raise RuntimeBlocked("AGENT_ID_MISMATCH")
    if bootstrap.get("session", {}).get("reloaded_from_single_state_root") is not True:
        raise RuntimeBlocked("SESSION_STATE_NOT_RELOADED")

    is_operation = request.get("operation") is True
    input_packet = request.get("audit_packet")
    if not isinstance(input_packet, dict):
        input_packet = {
            "type": "OP_ACTION" if is_operation else "DIALOGUE",
            "input_open": True,
            "task_state": "ACTIVE" if is_operation else None,
            "history_checked": bootstrap.get("history_checked") is True,
            "history_refs": bootstrap.get("history_refs", []),
            "source_refs": request.get("source_refs", []),
            "operational_task_open": bool(is_operation),
            "callable_action_available": request.get("callable_action_available", False),
            "agent_authored_output": False,
        }
        input_packet = {k: v for k, v in input_packet.items() if v is not None}
    decision = audit_gate.inspect_input(input_packet, bootstrap=bootstrap)
    if not decision.allow_output:
        raise RuntimeBlocked("INPUT_AUDIT_GATE_BLOCKED:" + ",".join(decision.reason_codes))

    route = contract["model_routing"]
    providers = [route["primary"], route["fallback_local"]]
    model_receipts: list[dict[str, Any]] = []
    result = None
    selected_provider = None
    for provider in providers:
        try:
            receipt = await runner.invoke(
                "model.invoke",
                provider=provider,
                request=request,
                session_id=bootstrap.get("session", {}).get("session_id"),
                phase="ALPHA"
            )
            model_receipts.append(receipt)
            result = receipt["result"]
            selected_provider = provider
            break
        except (ToolUnavailable, TimeoutError, RuntimeError) as error:
            model_receipts.append({
                "status": "FAILED",
                "provider": provider,
                "error": str(error)
            })
            if provider == route["fallback_local"]:
                raise RuntimeBlocked("ALL_MODEL_ROUTES_FAILED") from error

    if selected_provider is None:
        raise RuntimeBlocked("MODEL_ROUTE_NOT_SELECTED")

    beta = {
        "status": "PASS",
        "source": "local_canonical_audit_gate",
        "input_decision": decision.as_dict()
    }
    critic = runner.adapters.get("audit.inspect")
    if critic is not None:
        beta = await runner.invoke(
            "audit.inspect",
            payload=result,
            request=request,
            session_id=bootstrap.get("session", {}).get("session_id"),
            phase="BETA"
        )

    if is_operation:
        outgoing = request.get("result_packet")
        if not isinstance(outgoing, dict) or outgoing.get("type") != "OP_RESULT":
            raise RuntimeBlocked("OPERATIONAL_OUTPUT_REQUIRES_OP_RESULT_PACKET")
        outgoing = dict(outgoing)
        outgoing.setdefault("input_open", True)
        outgoing.setdefault("agent_authored_output", True)
        outgoing.setdefault("text", str(result))
        output_decision = audit_gate.inspect_output(
            outgoing,
            verify_evidence=verify_evidence
        )
    else:
        outgoing = {
            "type": "DIALOGUE",
            "input_open": True,
            "text": str(result),
            "agent_authored_output": True,
            "session_id": bootstrap.get("session", {}).get("session_id"),
            "selected_provider": selected_provider
        }
        output_decision = audit_gate.inspect_output(outgoing)
    if not output_decision.allow_output:
        raise RuntimeBlocked("OUTPUT_AUDIT_GATE_BLOCKED:" + ",".join(output_decision.reason_codes))

    return {
        "status": "PASS",
        "phase": "GAMMA",
        "selected_provider": selected_provider,
        "fallback_used": selected_provider != route["primary"],
        "alpha_model_receipts": model_receipts,
        "beta_critic_receipt": beta,
        "gamma_output_gate": output_decision.as_dict(),
        "result": result,
    }


def run_turn_sync(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return asyncio.run(run_turn(*args, **kwargs))
