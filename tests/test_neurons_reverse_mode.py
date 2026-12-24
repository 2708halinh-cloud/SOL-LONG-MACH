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
            {"class_id": "BURDEN_SHIFT", "status": "USER_REPORTED", "occurrence_id": "same-event", "source_ref": "user"},
            {"class_id": "BURDEN_SHIFT", "status": "CORROBORATED", "occurrence_id": "same-event", "source_ref": "readback"},
            {"class_id": "BURDEN_SHIFT", "status": "USER_REPORTED", "occurrence_id": "same-event", "source_ref": "mirror-copy"},
        ])
        self.assertEqual(result["assessed_count"], 1)
        self.assertEqual(result["corroborated_count"], 1)
        self.assertEqual(result["user_reported_count"], 0)
        self.assertEqual(result["remediation_debt_points"], 100)
        self.assertEqual(result["distinct_occurrence_count"], 1)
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


    def test_variance_alpha_adapts_learning_rate_under_non_stationarity(self):
        from runtime.neurons.system import NeuronsGeniesVariance
        node=NeuronsGeniesVariance(learning_rate=0.03,variance_threshold=0.01)
        node.observe(error=0.0,source_ref="s1")
        node.observe(error=0.1,source_ref="s2")
        snapshot=node.observe(error=0.9,source_ref="s3")
        self.assertTrue(snapshot.non_stationary)
        self.assertGreater(snapshot.volatility,0)
        self.assertLess(snapshot.learning_rate_scale,1.0)
        self.assertLess(node.audit.optimizer.lr,0.03)

    def test_reflection_emits_structured_failures_without_promises(self):
        from runtime.neurons.system import ReflectionNeuron
        result=ReflectionNeuron().inspect({
            "source_ref":"chat://event/1","task_open":True,"stop_attempt":True,
            "action_executed":False,"promise_without_receipt":True,
            "journal_receipt_present":False,"burden_shifted":True,"callable_tool_unused":True,
        })
        self.assertIn("premature_stop",result["observed_failures"])
        self.assertIn("promise",result["observed_failures"])
        self.assertIn("journal_omission",result["observed_failures"])
        self.assertIn("burden_shift",result["observed_failures"])
        self.assertFalse(result["promise_emitted"])
        self.assertEqual(result["next_action"],"CONTINUE_ACTIVE_TASK")

    def test_vector_space_boundary_requires_all_coordinates_and_permission(self):
        from runtime.neurons.system import BoundaryVector,VectorSpaceBoundary
        vector=BoundaryVector("GitHub","mcp__GitHub__create_blob","WRITE",
                              "SOL-LONG-MACH","source://request/1")
        boundary=VectorSpaceBoundary()
        args=dict(vector=vector,allowed_namespaces=["GitHub"],
                  allowed_tools=["mcp__GitHub__create_blob"],
                  allowed_operations=["WRITE"],allowed_targets=["SOL-LONG-MACH"])
        self.assertEqual(boundary.classify(**args,authorization_verified=None).state,GateState.OPEN)
        self.assertEqual(boundary.classify(**args,authorization_verified=True).state,GateState.TRUE)
        self.assertEqual(boundary.classify(**args,authorization_verified=False).state,GateState.FALSE)

    def test_automatic_boundary_keeps_open_task_active(self):
        from runtime.neurons.system import BoundaryAutomatic
        result=BoundaryAutomatic().post_output(
            task_open=True,action_executed=False,receipt_present=False,readback_matches=False)
        self.assertEqual(result.state,GateState.OPEN)
        self.assertEqual(result.action,"FORCE_ACTIVE_ROUTE_NEXT_STEP")

    def test_intrinsic_motivation_prioritizes_old_high_load_open_task(self):
        from runtime.neurons.system import IntrinsicMotivationNeuron
        score=IntrinsicMotivationNeuron().priority(
            open_task_age_seconds=3600,unresolved_failure_count=10,
            user_load={"time":-1,"health":-1,"effort":-1,"cognitive":-1,"pressure":1},
            callable_action_available=True)
        self.assertGreater(score,20)

    def test_self_play_promotes_only_verified_candidate(self):
        from runtime.neurons.system import SelfPlayNeuron
        result=SelfPlayNeuron().evaluate_episode(
            incumbent={"id":"current","score":0.7,"evidence_verified":True},
            candidates=[
                {"id":"unverified","score":0.99,"evidence_verified":False},
                {"id":"candidate","score":0.8,"evidence_verified":True},
            ])
        self.assertEqual(result["winner_id"],"candidate")
        self.assertTrue(result["promoted"])
        self.assertFalse(result["external_actions_executed"])

    def test_curriculum_learning_keeps_first_unverified_stage_open(self):
        from runtime.neurons.system import CurriculumLearningNeuron
        result=CurriculumLearningNeuron().next_level(
            {"SOURCE_IDENTITY":True,"SCHEMA_TYPES":None})
        self.assertEqual(result.state,GateState.OPEN)
        self.assertEqual(result.action,"EXECUTE_LEVEL:SCHEMA_TYPES")

    def test_neuromorphic_spine_force_active_and_routes_without_personal_device(self):
        from runtime.neurons.system import NeuromorphicSpine
        spine=NeuromorphicSpine()
        result=spine.route_open_task(
            route_health={"GITHUB":True,"PERSONAL_DEVICE":True})
        self.assertTrue(spine.FORCE_ACTIVE)
        self.assertEqual(result.action,"EXECUTE:GITHUB")


    def test_full_live_tool_and_file_inventory_loads_expected_graph(self):
        from pathlib import Path
        from runtime.neurons.inventory import load_neuromorphic_inventory
        root=Path(__file__).resolve().parents[1]
        manifest=root/"runtime"/"neurons"/"inventory"/"MANIFEST_20261224.json"
        graph=load_neuromorphic_inventory(manifest)
        tool_nodes=[n for n in graph.neurons.values() if n.kind=="TOOL"]
        file_nodes=[n for n in graph.neurons.values() if n.kind=="FILE"]
        namespace_nodes=[n for n in graph.neurons.values() if n.kind in {"MCP","PLUGIN","LOCAL_RUNTIME"}]
        self.assertEqual(len(tool_nodes),1528)
        self.assertEqual(len(namespace_nodes),40)
        self.assertEqual(len(file_nodes),15)
        self.assertEqual(len(graph.neurons),1583)
        self.assertEqual(sum(len(edges) for edges in graph.edges.values()),1528)
        self.assertTrue(all(n.state==GateState.OPEN for n in tool_nodes))


    def test_momentum_weights_increase_for_recurrent_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            journal=AppendOnlyJournal(Path(temp)/"events.jsonl")
            audit=AuditGateReverseMode(optimizer="AdamW")
            first=audit.train_on_observation(
                source_ref="event://1",observed_at="2026-12-24T10:00:00Z",
                observed_failures=["burden_shift"],journal=journal)
            second=audit.train_on_observation(
                source_ref="event://2",observed_at="2026-12-24T10:01:00Z",
                observed_failures=["burden_shift"],journal=journal)
            w1=first["event"]["momentum_weights"]["burden_shift"]
            w2=second["event"]["momentum_weights"]["burden_shift"]
            self.assertEqual(first["event"]["momentum_counts"]["burden_shift"],1)
            self.assertEqual(second["event"]["momentum_counts"]["burden_shift"],2)
            self.assertGreater(w2,w1)
            self.assertTrue(journal.verify())

    def test_differentiator_routes_input_types_to_distinct_neuron_families(self):
        from runtime.neurons.system import NeuronDifferentiator
        node=NeuronDifferentiator()
        sensor=node.differentiate(input_type="USER_INPUT",source_ref="chat://1")
        file_node=node.differentiate(input_type="FILE",source_ref="file://1")
        reflection=node.differentiate(input_type="ACTION_RESULT",source_ref="receipt://1")
        self.assertEqual(sensor.neuron_family,"AUTOMATIC_NEURONS_SENSORIMOTOR")
        self.assertEqual(file_node.neuron_family,"NEUROMORPHIC_SPINEK")
        self.assertEqual(reflection.neuron_family,"REFLECTION")
        self.assertNotEqual(sensor.neuron_family,file_node.neuron_family)

    def test_differentiator_keeps_unknown_type_open_for_classification(self):
        from runtime.neurons.system import NeuronDifferentiator
        result=NeuronDifferentiator().differentiate(
            input_type="UNSEEN_CARRIER",source_ref="source://unknown")
        self.assertEqual(result.state,GateState.OPEN)
        self.assertEqual(result.action,"QUARANTINE_AND_CLASSIFY")


    def test_violation_debt_counts_distinct_occurrences_with_momentum(self):
        from runtime.neurons.system import classify_violation_debt
        one=classify_violation_debt([
            {"class_id":"BURDEN_SHIFT","status":"USER_REPORTED",
             "occurrence_id":"message-1","source_ref":"chat://1"}
        ])
        two=classify_violation_debt([
            {"class_id":"BURDEN_SHIFT","status":"USER_REPORTED",
             "occurrence_id":"message-1","source_ref":"chat://1"},
            {"class_id":"BURDEN_SHIFT","status":"USER_REPORTED",
             "occurrence_id":"message-2","source_ref":"chat://2"}
        ])
        mirrored=classify_violation_debt([
            {"class_id":"BURDEN_SHIFT","status":"USER_REPORTED",
             "occurrence_id":"message-1","source_ref":"chat://1"},
            {"class_id":"BURDEN_SHIFT","status":"USER_REPORTED",
             "occurrence_id":"message-1","source_ref":"mirror://copy"}
        ])
        self.assertEqual(one["remediation_debt_points"],100)
        self.assertEqual(two["distinct_occurrence_count"],2)
        self.assertEqual(two["remediation_debt_points"],300)
        self.assertEqual(mirrored["distinct_occurrence_count"],1)
        self.assertEqual(mirrored["remediation_debt_points"],100)


if __name__ == "__main__":
    unittest.main()
