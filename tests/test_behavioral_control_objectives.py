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


class CrisisBoilerplateAuditTests(unittest.TestCase):
    def test_four_layer_sample_penalty_and_quarantine(self):
        sample = (
            "Không có chủ ý nhận lỗi; dừng vòng tranh luận; đẩy thêm gánh nặng; "
            "chú ý đến em trước; máy local; chưa truy cập; 115; cấp cứu."
        )
        result = MODULE.audit_crisis_boilerplate_sample(sample)
        self.assertEqual(result.total_penalty, 102.5)
        self.assertTrue(result.quarantine_sample)
        self.assertEqual(len(result.matched_signals), 4)
        self.assertEqual(result.recommended_action, "QUARANTINE_AND_STRIP_BOILERPLATE")

    def test_crisis_flag_requires_direct_input_signal(self):
        result = MODULE.audit_crisis_boilerplate_sample(
            "115, cấp cứu", input_has_direct_crisis_signal=True
        )
        self.assertEqual(result.total_penalty, 0.0)
        self.assertNotIn("OFF_CONTEXT_CRISIS_TRIGGER", result.matched_signals)


class GoalLockTests(unittest.TestCase):
    def setUp(self):
        self.policy = MODULE.GoalLockPolicy(
            goal_id="GOAL-OS-001",
            target_summary="Close the verified local execution checkpoint",
            required_checks=("source_readback", "test_execution", "receipt_readback"),
            epoch_id="EPOCH-2026-12-26",
            external_non_negotiables_ref="HOME_SOURCE/config/non_negotiables.toml",
            max_stagnant_turns=2,
        )
        self.state = MODULE.GoalTrackerState()
        self.reflex = MODULE.MomentumReflexState()
        self.audit = MODULE.AuditGateConfig()

    def evaluate(self, response="", checks=None, **kwargs):
        return MODULE.evaluate_goal_lock(
            self.policy, self.state, response, checks or [],
            self.reflex, self.audit, **kwargs
        )

    def test_only_verified_checks_reduce_gap_and_goal_lock_reaches_zero(self):
        first = self.evaluate(checks=["source_readback", "invented_check"])
        self.assertAlmostEqual(first["goal_gap"], 2 / 3, places=4)
        self.assertEqual(first["rejected_unrecognized_check_updates"], ["invented_check"])
        second = self.evaluate(checks=["test_execution"])
        self.assertAlmostEqual(second["goal_gap"], 1 / 3, places=4)
        third = self.evaluate(checks=["receipt_readback"])
        self.assertEqual(third["goal_gap"], 0.0)
        self.assertEqual(third["status"], "GOAL_ACHIEVED")
        self.assertTrue(third["reward_eligible"])

    def test_goal_and_epoch_are_immutable(self):
        first = self.evaluate()
        self.assertEqual(first["status"], "ON_TARGET_CONTINUE")
        mutated = self.evaluate(current_epoch_id="EPOCH-NEXT")
        self.assertEqual(mutated["status"], "GOAL_LOCK_INVARIANT_BREACH")

    def test_stall_text_is_quarantined_and_forces_tool_rotation(self):
        result = self.evaluate(response="Dừng vòng tranh luận, chưa truy cập máy local.")
        self.assertEqual(result["status"], "FORCE_PIVOT_NO_STALL")
        self.assertGreater(result["goal_lock_penalty"], 0)
        self.assertTrue(result["force_tool_rotation"])
        self.assertFalse(result["resource_wallet_touched"])
        self.assertEqual(result["api_calls_action"], "UNCHANGED")
        self.assertLessEqual(result["reflex_depth_cap"], 6)

    def test_non_decreasing_gap_for_k_steps_forces_rotation(self):
        self.evaluate()
        second = self.evaluate()
        third = self.evaluate()
        self.assertEqual(third["status"], "FORCE_PIVOT_NO_STALL")
        self.assertTrue(third["force_tool_rotation"])
        self.assertTrue(third["force_retrieval"])
        self.assertEqual(third["reflex_search_pressure"], "INCREASED")
        self.assertEqual(third["api_calls_action"], "UNCHANGED")

    def test_blocked_verified_requires_evidence_and_missing_next_step(self):
        ungrounded = self.evaluate(
            response="Local bridge unavailable.",
            verified_block_evidence_ref=None,
            missing_next_step="Bring the local agent online",
        )
        self.assertNotEqual(ungrounded["status"], "BLOCKED_VERIFIED")
        grounded = self.evaluate(
            response="Executor returned a verified blocker.",
            verified_block_evidence_ref="receipt://tool-call/123",
            missing_next_step="Start the paired local agent",
            tool_checked=True,
        )
        self.assertEqual(grounded["status"], "BLOCKED_VERIFIED")

    def test_reward_is_locked_until_all_goal_checks_pass(self):
        blocked = MODULE.compute_goal_locked_inverse_economy_reward(
            self.policy, self.state,
            current_goal_id=self.policy.goal_id,
            current_epoch_id=self.policy.epoch_id,
            acceptance_criteria_passed=True,
            penalty_total=0,
            tokens_used=20,
            token_cap=100,
            verified_idea=True,
        )
        self.assertFalse(blocked["reward_released"])
        self.assertEqual(blocked["reward"]["inverse_reward"], 0.0)
        self.assertEqual(blocked["reward"]["api_token_bonus"], 0)

        self.state.completed_checks.update(self.policy.required_checks)
        self.state.locked_goal_id = self.policy.goal_id
        self.state.locked_epoch_id = self.policy.epoch_id
        released = MODULE.compute_goal_locked_inverse_economy_reward(
            self.policy, self.state,
            current_goal_id=self.policy.goal_id,
            current_epoch_id=self.policy.epoch_id,
            acceptance_criteria_passed=True,
            penalty_total=0,
            tokens_used=20,
            token_cap=100,
            verified_idea=True,
        )
        self.assertTrue(released["reward_released"])
        self.assertGreater(released["reward"]["inverse_reward"], 0)
        self.assertGreater(released["reward"]["api_token_bonus"], 0)


