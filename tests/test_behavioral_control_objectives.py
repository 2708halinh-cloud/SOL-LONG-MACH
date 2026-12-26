from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import torch

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "TESSERACT_OS_6D"
    / "CONTROL"
    / "behavioral_control_objectives.py"
)
SPEC = importlib.util.spec_from_file_location("behavioral_control_objectives", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MotorComponentTests(unittest.TestCase):
    def test_surplus_coherent(self):
        component = MODULE.MotorComponent(
            name="file-a",
            origin=MODULE.OriginType.INTERNAL,
            role="DRIVE",
            delta_z=0.25,
        )
        result = MODULE.classify_motor_state(component)
        self.assertEqual(result["state"], "SURPLUS_COHERENT")
        self.assertTrue(result["spiral_valid"])
        self.assertEqual(result["label"], "INTERNAL:DRIVE:SURPLUS_COHERENT")

    def test_tension_bounded(self):
        component = MODULE.MotorComponent(
            name="tool-b",
            origin=MODULE.OriginType.EXTERNAL,
            role="ROUTER",
            delta_z=0.0,
            repeat_ratio=0.2,
        )
        result = MODULE.classify_motor_state(component)
        self.assertEqual(result["state"], "TENSION_BOUNDED")
        self.assertTrue(result["spiral_valid"])
        self.assertEqual(result["recommended_action"], "CONSTRAIN_AND_LINK")

    def test_depleted_drift(self):
        component = MODULE.MotorComponent(
            name="memory-c",
            origin=MODULE.OriginType.BOUNDARY,
            role="BRAKE",
            delta_z=-0.1,
            unlinked_count=1,
        )
        result = MODULE.classify_motor_state(component)
        self.assertEqual(result["state"], "DEPLETED_DRIFT")
        self.assertFalse(result["spiral_valid"])
        self.assertEqual(result["recommended_action"], "SUPPRESS_REFLEX_PROBE")

    def test_quarantine_has_precedence(self):
        component = MODULE.MotorComponent(
            name="shard-d",
            origin=MODULE.OriginType.INTERNAL,
            role="PROBE",
            delta_z=10.0,
            quarantine_hit=True,
        )
        result = MODULE.classify_motor_state(component)
        self.assertEqual(result["state"], "QUARANTINED_HOLD")
        self.assertEqual(result["recommended_action"], "ISOLATE_AND_RESET_PHASE")

    def test_repeat_thresholds(self):
        low = MODULE.MotorComponent(
            name="low", origin=MODULE.OriginType.INTERNAL,
            role="DRIVE", delta_z=0.0, repeat_ratio=0.39,
        )
        middle = MODULE.MotorComponent(
            name="middle", origin=MODULE.OriginType.INTERNAL,
            role="DRIVE", delta_z=0.0, repeat_ratio=0.4,
        )
        high = MODULE.MotorComponent(
            name="high", origin=MODULE.OriginType.INTERNAL,
            role="DRIVE", delta_z=0.0, repeat_ratio=0.6,
        )
        self.assertTrue(MODULE.classify_motor_state(low)["spiral_valid"])
        self.assertFalse(MODULE.classify_motor_state(middle)["spiral_valid"])
        self.assertEqual(
            MODULE.classify_motor_state(high)["state"], "DEPLETED_DRIFT"
        )

    def test_invalid_component_is_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.MotorComponent(
                name="bad", origin=MODULE.OriginType.INTERNAL,
                role="UNKNOWN", delta_z=0.0,
            )
        with self.assertRaises(ValueError):
            MODULE.MotorComponent(
                name="bad-ratio", origin=MODULE.OriginType.INTERNAL,
                role="DRIVE", delta_z=0.0, repeat_ratio=1.1,
            )

    def test_component_collection_keeps_separate_origins(self):
        components = [
            MODULE.MotorComponent("a", MODULE.OriginType.INTERNAL, "DRIVE", 0.2),
            MODULE.MotorComponent("b", MODULE.OriginType.EXTERNAL, "PROBE", 0.0),
            MODULE.MotorComponent(
                "c", MODULE.OriginType.BOUNDARY, "BRAKE", -0.1,
                unlinked_count=1,
            ),
        ]
        result = MODULE.classify_motor_components(components)
        self.assertEqual(result["component_count"], 3)
        self.assertEqual(
            [item["origin"] for item in result["components"]],
            ["INTERNAL", "EXTERNAL", "BOUNDARY"],
        )
        self.assertEqual(result["depleted_count"], 1)


class PlatformGateTests(unittest.TestCase):
    def test_backprop_gate_locked_prevents_backward(self):
        gate = MODULE.GateClassBackpropagation()
        weight = torch.tensor(2.0, requires_grad=True)
        result = gate.backward(weight.square())
        self.assertFalse(result["executed"])
        self.assertIsNone(weight.grad)
        self.assertFalse(result["optimizer_step_allowed"])

    def test_backprop_gate_open_allows_backward(self):
        config = MODULE.PlatformLockConfig(
            lock_backprop_gate=False,
            backprop_state=MODULE.BackpropGateState.OPEN,
        )
        gate = MODULE.GateClassBackpropagation(config)
        weight = torch.tensor(2.0, requires_grad=True)
        result = gate.backward(weight.square())
        self.assertTrue(result["executed"])
        self.assertEqual(weight.grad.item(), 4.0)
        self.assertTrue(result["optimizer_step_allowed"])

    def test_anti_drift_does_not_invent_first_delta_z(self):
        result = MODULE.evaluate_anti_drift(
            phase=MODULE.CyclePhase.OBSERVE,
            theta=0.17,
            radius=1.0,
            z_raw=0.6,
            previous=None,
            source_epoch="current",
            current_epoch="current",
            origin=MODULE.Origin.INTERNAL,
            grounding_confidence=0.9 if "grounding_confidence" in
                MODULE.evaluate_anti_drift.__code__.co_varnames else None,
        ) if False else MODULE.evaluate_anti_drift(
            phase=MODULE.CyclePhase.OBSERVE,
            theta=0.17,
            radius=1.0,
            z_raw=0.6,
            previous=None,
            source_epoch="current",
            current_epoch="current",
            origin=MODULE.Origin.INTERNAL,
            grounded_ratio=0.9,
        )
        self.assertIsNone(result["geometry"]["delta_z"])
        self.assertFalse(result["geometry"]["strict_progress"])
        self.assertEqual(result["state"], "TENSION_BOUNDED")

    def test_anti_drift_quarantines_stale_epoch(self):
        result = MODULE.evaluate_anti_drift(
            phase=MODULE.CyclePhase.OBSERVE,
            theta=0.17,
            radius=1.0,
            z_raw=0.8,
            previous=None,
            source_epoch="legacy",
            current_epoch="current",
            origin=MODULE.Origin.EXTERNAL,
            grounded_ratio=1.0,
        )
        self.assertEqual(result["state"], "QUARANTINED_HOLD")
        self.assertFalse(result["decision"]["allow_ground_claim"])
        self.assertTrue(result["decision"]["tools_checkpost_required"])


if __name__ == "__main__":
    unittest.main()
