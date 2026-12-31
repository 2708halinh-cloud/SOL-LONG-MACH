"""Continuous signal-to-state energy transducer for TESSERACT.

All inputs are retained as source-bound signals and transformed through a
bounded continuous controller. "Energy" is a normalized computational
accounting metaphor, not a claim about physical joules or consciousness.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math


def _unit(name: str, value: float) -> float:
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return float(value)


@dataclass(frozen=True)
class Signal:
    signal_id: str
    source_ref: str
    magnitude: float = 0.5
    uncertainty: float = 0.0
    novelty: float = 0.0
    correction: float = 0.0
    actionability: float = 0.0
    urgency: float = 0.0
    memory_need: float = 0.25
    resource_pressure: float = 0.0

    def validate(self) -> None:
        if not isinstance(self.signal_id, str) or not self.signal_id.strip():
            raise ValueError("signal_id is required")
        if not isinstance(self.source_ref, str) or not self.source_ref.strip():
            raise ValueError("source_ref is required")
        for name in (
            "magnitude", "uncertainty", "novelty", "correction",
            "actionability", "urgency", "memory_need", "resource_pressure",
        ):
            _unit(name, getattr(self, name))


@dataclass(frozen=True)
class EnergyState:
    reservoir: float = 0.0
    cycle: int = 0

    def validate(self) -> None:
        if not math.isfinite(self.reservoir) or self.reservoir < 0:
            raise ValueError("reservoir must be finite and non-negative")
        if not isinstance(self.cycle, int) or self.cycle < 0:
            raise ValueError("cycle must be a non-negative integer")


def transform_signal(signal: Signal, previous: EnergyState | None = None) -> dict:
    """Transform every valid signal; never classify or discard it as good/bad.

    The normalized balance is:
        prior reservoir + potential + kinetic
        = action + learning + memory + regulation + next reservoir.
    """
    signal.validate()
    prior = previous or EnergyState()
    prior.validate()

    potential = signal.magnitude * (0.5 + 0.5 * signal.uncertainty)
    kinetic = signal.magnitude * (
        0.40 * signal.actionability
        + 0.30 * signal.urgency
        + 0.30 * signal.correction
    )
    incoming = potential + kinetic
    available = prior.reservoir + incoming

    # Resource pressure changes conversion speed continuously. It does not
    # turn the signal off or prevent source capture.
    response_gain = max(0.15, min(1.0, 1.0 - 0.65 * signal.resource_pressure))
    conversion_rate = 0.20 + 0.60 * response_gain
    converted = available * conversion_rate

    weights = {
        "action": signal.actionability * (0.40 + 0.60 * signal.urgency)
                  + 0.50 * signal.correction * signal.actionability,
        "learning": signal.novelty + 0.60 * signal.uncertainty
                    + 0.80 * signal.correction,
        "memory": signal.memory_need + 0.05,
        "regulation": signal.resource_pressure + (1.0 - response_gain) + 0.05,
    }
    total_weight = sum(weights.values())
    allocations = {
        name: converted * weight / total_weight
        for name, weight in weights.items()
    }
    next_reservoir = max(0.0, available - converted)
    accounted = sum(allocations.values()) + next_reservoir
    balance_error = available - accounted

    return {
        "signal_id": signal.signal_id,
        "source_ref": signal.source_ref,
        "cycle": prior.cycle + 1,
        "signal": asdict(signal),
        "input": {
            "potential": potential,
            "kinetic": kinetic,
            "incoming_total": incoming,
            "prior_reservoir": prior.reservoir,
            "available_total": available,
        },
        "regulation": {
            "response_gain": response_gain,
            "conversion_rate": conversion_rate,
            "converted_total": converted,
        },
        "conversion": allocations,
        "next_state": {
            "reservoir": next_reservoir,
            "cycle": prior.cycle + 1,
        },
        "accounting": {
            "available_total": available,
            "converted_total": sum(allocations.values()),
            "retained_total": next_reservoir,
            "balance_error": balance_error,
        },
        "classification": None,
        "source_preserved": True,
    }


def next_energy_state(result: dict) -> EnergyState:
    """Build the next state from a verified transducer result."""
    if not result.get("source_preserved") or result.get("classification") is not None:
        raise ValueError("result is not a source-preserving transducer output")
    accounting = result["accounting"]
    if not math.isclose(
        accounting["available_total"],
        accounting["converted_total"] + accounting["retained_total"],
        rel_tol=1e-10,
        abs_tol=1e-10,
    ):
        raise ValueError("energy accounting does not balance")
    state = result["next_state"]
    return EnergyState(reservoir=float(state["reservoir"]), cycle=int(state["cycle"]))
