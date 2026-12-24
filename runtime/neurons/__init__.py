"""Neuromorphic multi-neuron control plane for SOL-LONG-MACH."""
from .autodiff import Value
from .system import (
    AlphaBuilderNeuron, AppendOnlyJournal, AuditGateReverseMode,
    GATE_CLASS_10, LEGACY_SOURCE_DISPOSITION, classify_violation_debt,
    evaluate_legacy_disposition,
    CanonicalItem, CarrierNeuron, GateDecision, GateState,
    NeuromorphicGraph, SensorimotorNeuron, classify_item,
    evaluate_output, preserve_argmax,
)
__all__ = [
    "Value", "AlphaBuilderNeuron", "AppendOnlyJournal",
    "AuditGateReverseMode", "GATE_CLASS_10", "LEGACY_SOURCE_DISPOSITION",
    "classify_violation_debt", "evaluate_legacy_disposition",
    "CanonicalItem", "CarrierNeuron",
    "GateDecision", "GateState", "NeuromorphicGraph",
    "SensorimotorNeuron", "classify_item", "evaluate_output", "preserve_argmax",
]
