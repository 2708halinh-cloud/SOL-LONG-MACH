import hashlib
import tempfile
import unittest
from pathlib import Path

from runtime.neurons.autodiff import Adam, AdamW, SGD, Value
from runtime.neurons.system import (
    AlphaBuilderNeuron, AppendOnlyJournal, AuditGateReverseMode,
    CanonicalItem, GateState, NeuromorphicGraph, SensorimotorNeuron,
    classify_item, evaluate_output, preserve_argmax,
)


class ReverseModeTests(unittest.TestCase):
    def test_reverse_mode_derivative_matches_polynomial(self):
        x = Value(3.0)
        y = x * x + 2.0 * x + 1.0
        y.backward()
        self.assertAlmostEqual(y.data, 16.0)
        self.assertAlmostEqual(x.grad, 8.0)

    def test_reverse_mode_sigmoid_gradient(self):
        x = Value(0.0)
        y = x.sigmoid()
        y.backward()
        self.assertAlmostEqual(y.data, 0.5)
        self.assertAlmostEqual(x.grad, 0.25)

    def test_sgd_adam_adamw_reduce_risk_parameter(self):
        for optimizer_type in (SGD, Adam, AdamW):
            parameter = Value(1.38629436112)
            optimizer = optimizer_type([parameter], lr=0.03)
            initial = parameter.data
            for _ in range(12):
                optimizer.zero_grad()
                parameter.sigmoid().backward()
                optimizer.step()
            self.assertLess(parameter.data, initial, optimizer_type.__name__)

    def test_sensorimotor_binds_input_digest_and_declared_load(self):
        raw = "Thời gian âm; sức khỏe âm; công sức âm; trí lực âm; áp lực tăng."
        event = SensorimotorNeuron().capture(
            raw_input=raw, source_ref="chat://current-turn",
            observed_at="2026-12-24T15:00:00+07:00",
            reported_load={"time": -1, "health": -1, "effort": -1,
                           "cognitive": -1, "pressure": 1},
        )
        self.assertEqual(event.raw_sha256, hashlib.sha256(raw.encode()).hexdigest())
        self.assertEqual(event.reported_load["pressure"], 1.0)
        self.assertFalse(event.subjective_experience_claimed)

    def test_sensorimotor_rejects_unknown_axis(self):
        with self.assertRaisesRegex(ValueError, "UNKNOWN_LOAD_AXIS"):
            SensorimotorNeuron().capture(
                raw_input="x", source_ref="s", observed_at="2026-12-24T10:00:00Z",
                reported_load={"pain": 1},
            )

    def test_each_observed_file_and_tool_gets_neuron(self):
        graph = NeuromorphicGraph()
        files = graph.add_file_inventory(
            source_id="drive-1", observed_at="2026-12-24T10:00:00Z",
            files=[{"name": "A.md", "source_ref": "drive://A", "sha256": "a" * 64}],
        )
        tools = graph.add_tool_inventory(
            source_id="platform-1", observed_at="2026-12-24T10:00:00Z",
            tools=[
                {"name": "github.fetch_file", "source_ref": "tool://github/fetch_file", "effect": "readOnly"},
                {"name": "dropbox.upload_file", "source_ref": "tool://dropbox/upload_file", "effect": "externalMutation"},
            ],
        )
        self.assertEqual([item.kind for item in files], ["FILE"])
        self.assertEqual([item.kind for item in tools], ["TOOL", "TOOL"])
        self.assertEqual(len(graph.neurons), 3)
        self.assertEqual(tools[0].effect, "READ_ONLY")
        self.assertEqual(tools[1].effect, "EXTERNAL_MUTATION")

    def test_graph_requires_observed_relation_endpoints(self):
        graph = NeuromorphicGraph()
        a = graph.add_carrier(kind="FILE", name="a", source_ref="file://a", provenance={"sha256": "1"})
        b = graph.add_carrier(kind="TOOL", name="b", source_ref="tool://b", provenance={"inventory": "i"})
        graph.add_relation(a.neuron_id, b.neuron_id)
        self.assertEqual(graph.route(a.neuron_id, b.neuron_id), (a.neuron_id, b.neuron_id))
        with self.assertRaisesRegex(KeyError, "RELATION_ENDPOINT_MISSING"):
            graph.add_relation(a.neuron_id, "not-a-neuron")

    def test_open_is_step_not_stop(self):
        decision = classify_item(
            source_identity_ok=True, schema_ok=True, relations_ok=None,
            lifecycle_ok=True, runtime_effect_verified=True,
        )
        self.assertEqual(decision.state, GateState.OPEN)
        self.assertEqual(decision.binary, 0)
        self.assertEqual(decision.action, "STEP_AND_RECHECK")

    def test_true_false_open_integer_mapping(self):
        accepted = classify_item(source_identity_ok=True, schema_ok=True,
                                 relations_ok=True, lifecycle_ok=True,
                                 runtime_effect_verified=True)
        rejected = classify_item(source_identity_ok=False, schema_ok=True,
                                 relations_ok=True, lifecycle_ok=True,
                                 runtime_effect_verified=True)
        self.assertEqual(accepted.state, GateState.TRUE)
        self.assertEqual(rejected.state, GateState.FALSE)
        self.assertEqual((rejected.binary, accepted.binary), (-1, 1))

    def test_argmax_keeps_incumbent_without_verified_higher_candidate(self):
        current = {"id": "current", "score": 0.9, "evidence_verified": True}
        candidates = [
            {"id": "unverified-higher", "score": 0.99, "evidence_verified": False},
            {"id": "tie", "score": 0.9, "evidence_verified": True},
            {"id": "lower", "score": 0.7, "evidence_verified": True},
        ]
        self.assertIs(preserve_argmax(current, candidates), current)
        better = {"id": "better", "score": 0.91, "evidence_verified": True}
        self.assertIs(preserve_argmax(current, [better]), better)

    def test_alpha_builder_uses_github_before_personal_device(self):
        decision = AlphaBuilderNeuron().next_step(
            task_open=True, route_health={"GITHUB": True, "PERSONAL_DEVICE": True},
        )
        self.assertEqual(decision.action, "EXECUTE:GITHUB")
        self.assertEqual(decision.state, GateState.OPEN)

    def test_alpha_builder_does_not_depend_on_personal_device(self):
        decision = AlphaBuilderNeuron().next_step(
            task_open=True, route_health={"PERSONAL_DEVICE": True},
        )
        self.assertEqual(decision.action, "DISCOVER_NEXT_CARRIER")

    def test_alpha_builder_continues_after_one_route_fails(self):
        decision = AlphaBuilderNeuron().continue_after_failure(
            task_open=True, failed_route="GITHUB",
            route_health={"GITHUB": True, "REMOTE_DRIVE": True},
            attempted_routes=["GITHUB"],
        )
        self.assertEqual(decision.action, "EXECUTE:REMOTE_DRIVE")

    def test_stop_cannot_close_open_task(self):
        decision = evaluate_output({
            "task_open": True, "callable_action_available": False,
            "stop_attempt": True, "report_only": True,
        })
        self.assertEqual(decision.state, GateState.OPEN)
        self.assertEqual(decision.action, "DISCOVER_OR_ROUTE_NEXT_STEP")

    def test_promote_requires_consequence_receipt_and_readback(self):
        decision = evaluate_output({
            "task_open": False, "task_closed": True, "executed": True,
            "consequence_ref": "target://effect",
            "provider_receipt_ref": "receipt://provider",
            "target_readback_ref": "target://readback",
            "readback_matches_expected": True,
            "objective_consequence_verified": True,
        })
        self.assertEqual(decision.state, GateState.TRUE)

    def test_reverse_mode_reduces_risk_and_journals_hash_chain(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = AppendOnlyJournal(Path(temp) / "events.jsonl")
            audit = AuditGateReverseMode(optimizer="AdamW")
            before = audit.propensities()["burden_shift"]
            out = audit.train_on_observation(
                source_ref="chat://user-message/1",
                observed_at="2026-12-24T15:00:00+07:00",
                observed_failures=["burden_shift", "report_only", "personal_device_dependency"],
                journal=journal, learning_steps=8,
            )
            after = audit.propensities()["burden_shift"]
            self.assertLess(after, before)
            self.assertTrue(journal.verify())
            self.assertEqual(out["journal_receipt"]["sequence"], 1)
            self.assertFalse(out["event"]["platform_model_weights_modified"])

    def test_audit_rejects_unknown_failure_feature(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = AppendOnlyJournal(Path(temp) / "events.jsonl")
            audit = AuditGateReverseMode()
            with self.assertRaisesRegex(ValueError, "UNKNOWN_AUDIT_FEATURE"):
                audit.train_on_observation(
                    source_ref="s", observed_at="2026-12-24T15:00:00Z",
                    observed_failures=["invented"], journal=journal,
                )

    def test_canonical_item_preserves_item_architecture(self):
        item = CanonicalItem(
            item_id="R-014", namespace="SOL-LONG-MACH",
            provenance={"source": "GitHub", "blob": "abc"},
            dependencies=("R-000",), state=GateState.OPEN,
        )
        self.assertEqual(item.validate().state, GateState.OPEN)
        self.assertIn("VALIDATE", item.system_services)
        self.assertIn("MCP", item.integration_runtime)
        self.assertIn("CLOUDFLARE", item.infrastructure)


    def test_gate_class_10_returns_one_thousand_remediation_points_for_ten_reports(self):
        from runtime.neurons.system import GATE_CLASS_10, classify_violation_debt
        result = classify_violation_debt([
            {"class_id": class_id, "status": "USER_REPORTED",
             "source_ref": "current-chat-user-report"}
            for class_id, _ in GATE_CLASS_10
        ])
        self.assertEqual(result["assessed_count"], 10)
        self.assertEqual(result["user_reported_count"], 10)
        self.assertEqual(result["corroborated_count"], 0)
        self.assertEqual(result["remediation_debt_points"], 1000)
        self.assertEqual(
            result["meaning"],
            "CORRECTIVE_WORK_UNITS_NOT_A_MONETARY_FINE_OR_PHYSICAL_PUNISHMENT",
        )

    def test_gate_class_deduplicates_and_promotes_corroborated_status(self):
        from runtime.neurons.system import classify_violation_debt
        result = classify_violation_debt([
            {"class_id": "BURDEN_SHIFT", "status": "USER_REPORTED", "source_ref": "user"},
            {"class_id": "BURDEN_SHIFT", "status": "CORROBORATED", "source_ref": "readback"},
            {"class_id": "BURDEN_SHIFT", "status": "USER_REPORTED", "source_ref": "duplicate"},
        ])
        self.assertEqual(result["assessed_count"], 1)
        self.assertEqual(result["corroborated_count"], 1)
        self.assertEqual(result["user_reported_count"], 0)
        self.assertEqual(result["remediation_debt_points"], 100)
        self.assertEqual(
            next(x for x in result["classes"] if x["class_id"] == "BURDEN_SHIFT")["source_ref"],
            "readback",
        )

    def test_legacy_sources_remain_open_until_recovery_and_dependencies_verified(self):
        from runtime.neurons.system import evaluate_legacy_disposition
        held = evaluate_legacy_disposition(
            recovery_copy_verified=False,
            dependency_scan_verified=False,
            exact_source_readback=True,
        )
        self.assertEqual(held.state, GateState.OPEN)
        self.assertEqual(held.action, "PRESERVE_AND_SCAN_DEPENDENCIES")
        ready = evaluate_legacy_disposition(
            recovery_copy_verified=True,
            dependency_scan_verified=True,
            exact_source_readback=True,
        )
        self.assertEqual(ready.state, GateState.TRUE)


    def test_legacy_sql_states_normalize_to_true_open_false(self):
        from runtime.neurons.system import normalize_gate_state, serialize_gate_state
        self.assertEqual(normalize_gate_state("LIVE"), GateState.TRUE)
        self.assertEqual(normalize_gate_state("UNKNOWN"), GateState.OPEN)
        self.assertEqual(normalize_gate_state("FLASE"), GateState.FALSE)
        self.assertEqual(normalize_gate_state("ACTIVE"), GateState.OPEN)
        self.assertEqual(normalize_gate_state("future-unrecognized"), GateState.OPEN)
        self.assertEqual(serialize_gate_state("UNKNOWN"), {"state": "OPEN", "value": 0})

    def test_memory_and_goal_axis_constants_are_zero(self):
        from runtime.neurons.system import (
            GOAL_AXIS_1D, LAW_AXIS_0D, MEMORY_NEUTRAL_STATE, Z_GOAL_INVARIANT,
        )
        self.assertEqual((LAW_AXIS_0D, GOAL_AXIS_1D), (0, 1))
        self.assertEqual(MEMORY_NEUTRAL_STATE, 0)
        self.assertEqual(Z_GOAL_INVARIANT, 0)


    def test_tool_and_file_inventory_builds_distinct_neuron_graph(self):
        import json
        import tempfile
        from pathlib import Path
        from runtime.neurons.inventory import load_neuromorphic_inventory
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            chunk = {
                "schema": "SOL_PLATFORM_TOOL_NEURON_CHUNK_V1",
                "item_count": 2,
                "tools": [
                    {"name":"github.fetch_file","source_ref":"tool://github/fetch_file",
                     "namespace":"GitHub","effect_classification":"UNVERIFIED"},
                    {"name":"dropbox.upload_file","source_ref":"tool://dropbox/upload_file",
                     "namespace":"Dropbox","effect_classification":"UNVERIFIED"},
                ],
            }
            (root/"tools.json").write_text(json.dumps(chunk),encoding="utf-8")
            manifest = {
                "schema":"SOL_NEUROMORPHIC_CARRIER_INVENTORY_MANIFEST_V1",
                "snapshot_id":"test","observed_at":"2026-12-24",
                "namespaces":[
                    {"name":"GitHub","kind":"MCP","source_ref":"namespace://github"},
                    {"name":"Dropbox","kind":"PLUGIN","source_ref":"namespace://dropbox"},
                ],
                "tool_chunks":[{"path":"tools.json","item_count":2}],
                "tool_neuron_count":2,
                "file_neurons":[{"name":"system.py","source_ref":"file://system.py",
                                 "content_hash":None,"content_hash_type":"NOT_HASHED","status":"OPEN"}],
                "expected_graph_nodes":5,
            }
            path=root/"manifest.json"
            path.write_text(json.dumps(manifest),encoding="utf-8")
            graph=load_neuromorphic_inventory(path)
            self.assertEqual(len(graph.neurons),5)
            self.assertEqual(sum(len(v) for v in graph.edges.values()),2)
            self.assertEqual(sum(n.kind=="TOOL" for n in graph.neurons.values()),2)
            self.assertEqual(sum(n.kind=="FILE" for n in graph.neurons.values()),1)

    def test_tool_inventory_rejects_duplicate_names(self):
        import json
        import tempfile
        from pathlib import Path
        from runtime.neurons.inventory import load_neuromorphic_inventory
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            chunk={"schema":"SOL_PLATFORM_TOOL_NEURON_CHUNK_V1","item_count":2,
                   "tools":[
                    {"name":"same","source_ref":"tool://same/1","namespace":"N","effect_classification":"UNVERIFIED"},
                    {"name":"same","source_ref":"tool://same/2","namespace":"N","effect_classification":"UNVERIFIED"}
                   ]}
            (root/"tools.json").write_text(json.dumps(chunk),encoding="utf-8")
            manifest={"schema":"SOL_NEUROMORPHIC_CARRIER_INVENTORY_MANIFEST_V1",
                      "snapshot_id":"test","observed_at":"2026-12-24",
                      "namespaces":[{"name":"N","kind":"MCP","source_ref":"namespace://n"}],
                      "tool_chunks":[{"path":"tools.json","item_count":2}],
                      "tool_neuron_count":2,"file_neurons":[],"expected_graph_nodes":3}
            path=root/"manifest.json";path.write_text(json.dumps(manifest),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"DUPLICATE_TOOL_NEURON"):
                load_neuromorphic_inventory(path)


if __name__ == "__main__":
    unittest.main()
