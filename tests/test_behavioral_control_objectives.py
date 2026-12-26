from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest
import sys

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
sys.modules[SPEC.name] = MODULE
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




class MappingContractTests(unittest.TestCase):
    def test_bijection_has_exact_inverse_round_trip(self):
        result = MODULE.validate_mapping_contract(
            ["source-a", "source-b"],
            ["target-1", "target-2"],
            [("source-a", "target-1"), ("source-b", "target-2")],
        )
        self.assertTrue(result["is_function"])
        self.assertTrue(result["injective"])
        self.assertTrue(result["surjective"])
        self.assertTrue(result["bijective"])
        self.assertTrue(result["bootstrap_round_trip_allowed"])
        self.assertEqual(
            result["inverse_map"],
            {"target-1": "source-a", "target-2": "source-b"},
        )

    def test_target_collision_breaks_injection_and_surjection(self):
        result = MODULE.validate_mapping_contract(
            ["source-a", "source-b"],
            ["target-1", "target-2"],
            [("source-a", "target-1"), ("source-b", "target-1")],
        )
        self.assertTrue(result["is_function"])
        self.assertFalse(result["injective"])
        self.assertFalse(result["surjective"])
        self.assertFalse(result["bijective"])
        self.assertIsNone(result["inverse_map"])
        self.assertIn("target-1", result["target_collisions"])
        self.assertEqual(result["uncovered_targets"], ["target-2"])

    def test_missing_source_mapping_is_not_a_total_function(self):
        result = MODULE.validate_mapping_contract(
            ["source-a", "source-b"],
            ["target-1"],
            [("source-a", "target-1")],
        )
        self.assertFalse(result["is_function"])
        self.assertEqual(result["unmapped_sources"], ["source-b"])
        self.assertFalse(result["bootstrap_round_trip_allowed"])


class HomeAndToolMeshTests(unittest.TestCase):
    def test_home_aliases_resolve_without_equating_model_or_tool(self):
        anchor = MODULE.HomeAgentAnchor(
            home_id="HOME<SOL>",
            agent_name="SOL",
            aliases=("SOL-CU-NHO", "SOL-LONG-MACH"),
        )
        resolved = MODULE.resolve_home_agent_identity("SOL-CU-NHO", anchor)
        external = MODULE.resolve_home_agent_identity("GPT-6", anchor)
        self.assertTrue(resolved["resolved"])
        self.assertEqual(resolved["canonical_home_id"], "HOME<SOL>")
        self.assertFalse(resolved["tool_or_model_equated_to_agent"])
        self.assertFalse(external["resolved"])

    def test_unified_tool_mesh_preserves_each_domain_and_provenance(self):
        result = MODULE.build_all_in_one_tool_mesh([
            MODULE.ToolCapability(
                "user-input", MODULE.ToolDomain.USER, "capture",
                "executor:user", "source:user-log",
            ),
            MODULE.ToolCapability(
                "model-runtime", MODULE.ToolDomain.AI, "infer",
                "executor:model", "source:model-manifest",
            ),
            MODULE.ToolCapability(
                "device-sensor", MODULE.ToolDomain.HARDWARE, "sense",
                "executor:device", "source:device-log",
            ),
        ])
        self.assertEqual(result["tool_count"], 3)
        self.assertEqual(
            [item["domain"] for item in result["capabilities"]],
            ["USER", "AI", "HARDWARE"],
        )
        self.assertEqual(
            [item["provenance_ref"] for item in result["capabilities"]],
            ["source:user-log", "source:model-manifest", "source:device-log"],
        )
        self.assertFalse(result["runtime_unified"])

    def test_duplicate_tool_ids_are_rejected(self):
        item = MODULE.ToolCapability(
            "duplicate", MODULE.ToolDomain.AI, "infer",
            "executor:model", "source:model-manifest",
        )
        with self.assertRaises(ValueError):
            MODULE.build_all_in_one_tool_mesh([item, item])


class AntiDriftPhaseTransitionTests(unittest.TestCase):
    def test_surplus_coherent_advances_one_phase(self):
        previous = MODULE.PhaseSnapshot(
            phase=MODULE.CyclePhase.OBSERVE,
            theta=0.17,
            radius=1.0,
            altitude=0.4,
            source_epoch="current",
            anchor_law_id="ANCHOR_0D_LAW",
            anchor_goal_id="ANCHOR_1D_GOAL",
            grounded_ratio=0.9,
        )
        result = MODULE.evaluate_anti_drift(
            phase=MODULE.CyclePhase.OBSERVE,
            theta=0.17,
            radius=1.0,
            z_raw=0.8,
            previous=previous,
            source_epoch="current",
            current_epoch="current",
            origin=MODULE.Origin.INTERNAL,
            grounded_ratio=0.95,
            conflict_load=0.1,
        )
        self.assertEqual(result["state"], "SURPLUS_COHERENT")
        self.assertEqual(result["decision"]["next_phase"], "SELF_FALSIFY")

    def test_tension_bounded_holds_current_phase(self):
        result = MODULE.evaluate_anti_drift(
            phase=MODULE.CyclePhase.CROSSCHECK,
            theta=0.17,
            radius=1.0,
            z_raw=0.8,
            previous=None,
            source_epoch="current",
            current_epoch="current",
            origin=MODULE.Origin.INTERNAL,
            grounded_ratio=0.9,
        )
        self.assertEqual(result["state"], "TENSION_BOUNDED")
        self.assertEqual(result["decision"]["next_phase"], "CROSSCHECK")

    def test_quarantined_hold_does_not_advance_phase(self):
        result = MODULE.evaluate_anti_drift(
            phase=MODULE.CyclePhase.PACKAGE,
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
        self.assertEqual(result["decision"]["next_phase"], "PACKAGE")


if __name__ == "__main__":
    unittest.main()
