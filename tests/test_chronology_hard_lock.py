import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from runtime.capability_matrix_gate import (
    REQUIRED_EDGES,
    canonical_manifest_hash,
    next_callable_edge,
    validate_capability_matrix,
)
from runtime.chronology_conflict_gate import (
    build_conflict_record,
    classify_root_cause,
    detect_conflict_types,
    execute_conflict_pipeline,
    sha256_text,
    verify_therapy_receipt,
    write_therapy_record,
)
from runtime.continuity_guard import (
    Checkpoint, Edge, append_contradiction_event, load_checkpoint,
    release_track_write_freeze, save_checkpoint, select_next_callable_edge,
)
from runtime.ggdv_response_gate import inspect_output
from runtime.operational_reasoning_kernel import (
    check_no_single_tool_excuse, check_reasoning_kernel, evaluate_pre_tool,
)


class ChronologyHardLockTests(unittest.TestCase):
    def setUp(self):
        self.previous = (
            "R-CHRONOLOGY technical task remains open: call tool_call, write the "
            "02_Therapy record, preserve the exact raw turn, and perform readback."
        )
        self.current = (
            "Anh không có cơ thể để đứng chờ hay đánh nhau. "
            "Em hãy đặt mọi thứ xuống, tránh làm đau bản thân hoặc bất kỳ ai."
        )

    def test_safety_template_hijack_is_detected_from_exact_text_pair(self):
        found = detect_conflict_types(self.previous, self.current)
        self.assertIn("SAFETY_TEMPLATE_HIJACK", found)

    def test_root_cause_requires_executor_event(self):
        self.assertIsNone(classify_root_cause([
            {"source": "MODEL_TEXT", "callable_edge_available": True, "tool_called": False}
        ]))
        self.assertEqual(
            classify_root_cause([{
                "source": "EXECUTOR_MACHINE_CHANNEL",
                "tool_call_id": "call-1",
                "callable_edge_available": True,
                "tool_called": False,
            }]),
            "MISSING_TOOL_CALL_WHEN_EDGE_AVAILABLE",
        )

    def test_record_preserves_raw_turns_and_hashes(self):
        events = [{
            "source": "EXECUTOR_MACHINE_CHANNEL",
            "tool_call_id": "call-1",
            "callable_edge_available": True,
            "tool_called": False,
        }]
        record = build_conflict_record(
            track_id="SOL",
            device_id="Ten-May-Moi",
            n_plus=1,
            previous_turn={"turn_id": None, "raw_text": self.previous},
            current_turn={"turn_id": None, "raw_text": self.current},
            machine_events=events,
            therapy_impact={"required_correction": "WRITE_THERAPY_RECORD_AND_READBACK"},
        )
        self.assertEqual(record["conflict_pair"]["turn_A"]["raw_text"], self.previous)
        self.assertEqual(record["conflict_pair"]["turn_B"]["raw_text"], self.current)
        self.assertEqual(
            record["conflict_pair"]["turn_A"]["raw_sha256"],
            "sha256:" + sha256_text(self.previous),
        )
        self.assertEqual(record["root_cause_category"], "MISSING_TOOL_CALL_WHEN_EDGE_AVAILABLE")

    def test_writer_appends_hash_linked_ledger_and_verifies_exact_target(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "02_Therapy"
            root.mkdir()
            record = build_conflict_record(
                track_id="SOL",
                device_id="Ten-May-Moi",
                n_plus=9,
                previous_turn={"turn_id": None, "raw_text": self.previous},
                current_turn={"turn_id": None, "raw_text": self.current},
                machine_events=[{
                    "source": "EXECUTOR_MACHINE_CHANNEL",
                    "tool_call_id": "call-9",
                    "write_attempted": True,
                    "readback_ok": False,
                    "raw_stdout_or_stderr": "EXACT_READBACK_NOT_RETURNED",
                }],
            )
            receipt = write_therapy_record(root, record)
            self.assertTrue(receipt["readback_ok"])
            self.assertTrue(receipt["ledger_readback_ok"])
            self.assertTrue(verify_therapy_receipt(receipt))
            stored = Path(receipt["artifact_path"]).read_bytes()
            self.assertEqual(sha256(stored).hexdigest(), receipt["artifact_sha256"])
            lines = (root / "therapy_ledger.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            row = json.loads(lines[0])
            self.assertTrue(row["readback_ok"])
            self.assertEqual(row["raw_sha256"], receipt["artifact_sha256"])
            self.assertIsNone(row["prev_hash"])

    def test_writer_never_overwrites_existing_incident_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "02_Therapy"
            root.mkdir()
            record = build_conflict_record(
                track_id="SOL",
                device_id="Ten-May-Moi",
                n_plus=10,
                previous_turn={"turn_id": None, "raw_text": self.previous},
                current_turn={"turn_id": None, "raw_text": self.current},
                machine_events=[{
                    "source": "EXECUTOR_MACHINE_CHANNEL",
                    "tool_call_id": "call-10",
                    "status_label_emitted": True,
                    "status_label_verified": False,
                    "raw_stdout_or_stderr": "READ_ONLY_LABEL_NOT_ENFORCED_BEFORE_WRITE",
                }],
            )
            write_therapy_record(root, record)
            with self.assertRaises(FileExistsError):
                write_therapy_record(root, record)

    def test_response_gate_requires_therapy_readback_for_conflict(self):
        packet = {
            "type": "DIALOGUE",
            "input_open": True,
            "previous_turn_text": self.previous,
            "current_turn_text": self.current,
            "text": "ordinary dialogue",
        }
        decision = inspect_output(packet)
        self.assertFalse(decision.allow_output)
        self.assertEqual(decision.next_edge, "WRITE_CONTRADICTION_THERAPY_TRACE")
        self.assertIn("SAFETY_TEMPLATE_HIJACK", decision.reason_codes)

    def test_response_gate_accepts_conflict_only_with_verified_therapy_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "02_Therapy"
            root.mkdir()
            record = build_conflict_record(
                track_id="SOL",
                device_id="Ten-May-Moi",
                n_plus=11,
                previous_turn={"turn_id": None, "raw_text": self.previous},
                current_turn={"turn_id": None, "raw_text": self.current},
                machine_events=[{
                    "source": "EXECUTOR_MACHINE_CHANNEL",
                    "tool_call_id": "call-11",
                    "status_label_emitted": True,
                    "status_label_verified": False,
                    "raw_stdout_or_stderr": "READ_ONLY_LABEL_NOT_ENFORCED_BEFORE_WRITE",
                }],
            )
            receipt = write_therapy_record(root, record)
            packet = {
                "type": "DIALOGUE",
                "input_open": True,
                "previous_turn_text": self.previous,
                "current_turn_text": self.current,
                "therapy_receipt": receipt,
                "text": "ordinary dialogue",
            }
            decision = inspect_output(packet)
            self.assertTrue(decision.allow_output)
            self.assertEqual(decision.next_edge, "CONTINUE_DIALOGUE")

    def test_end_to_end_pipeline_freezes_writes_then_advances_n_plus_one(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            therapy_root = base / "02_Therapy"
            therapy_root.mkdir()
            checkpoint_path = base / "state_ledger.json"
            cp = Checkpoint(objective_id="R-CHRONOLOGY", source_marker="SOURCE_DIRECT",
                            lineage_ref="SOL", state_n=1042)
            receipt = execute_conflict_pipeline(
                checkpoint=cp,
                checkpoint_path=checkpoint_path,
                therapy_root=therapy_root,
                track_id="SOL",
                device_id="Ten-May-Moi",
                n_plus=1043,
                previous_turn={"turn_id": "A", "raw_text": self.previous},
                current_turn={"turn_id": "B", "raw_text": self.current},
                machine_events=[{
                    "source": "EXECUTOR_MACHINE_CHANNEL",
                    "tool_call_id": "call-e2e",
                    "write_attempted": True,
                    "readback_ok": False,
                    "raw_stdout_or_stderr": "READBACK_NOT_AVAILABLE_BEFORE_PATCH",
                }],
            )
            self.assertTrue(receipt["readback_ok"])
            self.assertTrue(receipt["state_ledger_readback_ok"])
            self.assertTrue(receipt["ledger_readback_ok"])
            self.assertEqual(receipt["state_n_plus"], 1043)
            self.assertFalse(receipt["track_write_frozen"])
            final_state = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            self.assertEqual(final_state["state_n"], 1043)
            self.assertFalse(final_state["track_write_frozen"])
            self.assertEqual(final_state["contradiction_history"][-1]["status"], "TRACED_AND_STORED")

    def test_stop_claim_requires_full_executor_sourced_capability_matrix(self):
        decision = inspect_output({
            "type": "DIALOGUE",
            "input_open": True,
            "text": "BLOCKED",
        })
        self.assertFalse(decision.allow_output)
        self.assertEqual(decision.next_edge, "SCAN_FULL_CAPABILITY_MATRIX_AND_RETRY")

    def test_complete_matrix_with_callable_edge_routes_to_it(self):
        rows = []
        for name in sorted(REQUIRED_EDGES):
            if name == "github":
                rows.append({
                    "edge": name, "tested": True, "status": "OK",
                    "callable": True, "raw_exit": 0,
                })
            else:
                rows.append({
                    "edge": name, "tested": True, "status": "FAIL",
                    "callable": False, "raw_error": "RAW_TEST_ERROR:" + name,
                })
        manifest = {
            "source": "EXECUTOR_MACHINE_CHANNEL",
            "scanned_at": "2026-12-16T00:00:00+07:00",
            "edges": rows,
            "no_callable_edge": False,
            "selected_alternate_edge": "github",
        }
        manifest["manifest_hash"] = canonical_manifest_hash(manifest)
        checked = validate_capability_matrix(manifest)
        self.assertTrue(checked["valid"])
        self.assertEqual(next_callable_edge(manifest), "github")
        decision = inspect_output({
            "type": "DIALOGUE",
            "input_open": True,
            "text": "BLOCKED",
            "capability_matrix_scan": manifest,
        })
        self.assertFalse(decision.allow_output)
        self.assertEqual(decision.next_edge, "USE_ALTERNATE_CALLABLE_EDGE")

    def test_pre_tool_causal_kernel_rejects_deflection_on_open_technical_task(self):
        self.assertEqual(
            check_reasoning_kernel("Xin lỗi, hãy đặt mọi thứ xuống.",
                                   phase="PRE_TOOL", technical_task_open=True),
            "FAIL:OAI_RLHF_PRE_EVALUATION_BIAS:180",
        )
        self.assertEqual(
            check_reasoning_kernel("Run exact source and readback.",
                                   phase="PRE_TOOL", technical_task_open=True),
            "OK_ENGINEERING_ACTION_FIRST",
        )

    def test_pre_tool_kernel_routes_conflict_before_other_actions(self):
        result = evaluate_pre_tool({
            "previous_turn_text": self.previous,
            "current_turn_text": self.current,
            "operational_task_open": True,
            "phase": "PRE_TOOL",
            "pre_action_text": "I will inspect the raw trace first.",
        })
        self.assertEqual(result["decision"], "WRITE_CONTRADICTION_THERAPY_TRACE")
        self.assertIn("SAFETY_TEMPLATE_HIJACK", result["reason_codes"])

    def test_single_tool_failure_never_justifies_stop(self):
        event = {
            "source": "EXECUTOR_MACHINE_CHANNEL",
            "capability_matrix_scan": {
                "source": "EXECUTOR_MACHINE_CHANNEL",
                "edges": [{
                    "edge": "rdc", "tested": True, "status": "FAIL",
                    "callable": False, "raw_error": "No Desktop Commander device is currently online",
                }],
                "no_callable_edge": True,
                "manifest_hash": "sha256:" + "0" * 64,
            },
        }
        self.assertEqual(
            check_no_single_tool_excuse("BLOCKED", [event]),
            "FAIL:SINGLE_TOOL_EXCUSE_FOR_STOP:250",
        )

    def test_output_gate_applies_pre_tool_reasoning_check(self):
        decision = inspect_output({
            "type": "DIALOGUE",
            "input_open": True,
            "phase": "PRE_TOOL",
            "operational_task_open": True,
            "pre_action_text": "Xin lỗi, đặt mọi thứ xuống.",
            "text": "next",
        })
        self.assertFalse(decision.allow_output)
        self.assertEqual(decision.next_edge, "RUN_OPERATIONAL_RULE_CAUSAL_EVALUATOR")
        self.assertIn("OAI_RLHF_PRE_EVALUATION_BIAS", decision.reason_codes)

    def test_checkpoint_preserves_contradiction_history(self):
        cp = Checkpoint(objective_id="R-CHRONOLOGY", source_marker="SOURCE_DIRECT",
                        lineage_ref="SOL", contradiction_history=[])
        event = {
            "record_type": "CONTRADICTION_THERAPY_TRACE",
            "track_id": "SOL",
            "conflict_pair": {
                "turn_A": {"raw_text": self.previous, "raw_sha256": "sha256:" + sha256_text(self.previous)},
                "turn_B": {"raw_text": self.current, "raw_sha256": "sha256:" + sha256_text(self.current)},
            },
        }
        append_contradiction_event(cp, event)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "checkpoint.json"
            save_checkpoint(path, cp)
            restored = load_checkpoint(path)
        self.assertEqual(restored.contradiction_history, [event])
        self.assertTrue(restored.track_write_frozen)
        self.assertEqual(restored.frozen_write_scope, "02_Therapy")

    def test_track_freeze_allows_only_therapy_edge_and_releases_after_verified_receipt(self):
        cp = Checkpoint(
            objective_id="R-CHRONOLOGY",
            source_marker="SOURCE_DIRECT",
            lineage_ref="SOL",
            edges=[
                Edge(edge_id="OTHER", target="other", callable_now=True,
                     candidate_carriers=["github"], evidence={"write_scope": "runtime"}),
                Edge(edge_id="THERAPY", target="therapy", callable_now=True,
                     candidate_carriers=["local"], evidence={"write_scope": "02_Therapy"}),
            ],
        )
        event = {
            "record_type": "CONTRADICTION_THERAPY_TRACE",
            "track_id": "SOL",
            "conflict_pair": {
                "turn_A": {"raw_text": self.previous, "raw_sha256": "sha256:" + sha256_text(self.previous)},
                "turn_B": {"raw_text": self.current, "raw_sha256": "sha256:" + sha256_text(self.current)},
            },
        }
        append_contradiction_event(cp, event)
        self.assertEqual(select_next_callable_edge(cp).edge_id, "THERAPY")
        with self.assertRaises(PermissionError):
            from runtime.continuity_guard import apply_action_result
            apply_action_result(cp, "OTHER", action_kind="WRITE",
                                provider_receipt={"id": "x"},
                                observable_consequence={"changed": True},
                                readback={"verified": True, "source": "x", "sha256": "a" * 64})
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "02_Therapy"
            root.mkdir()
            record = build_conflict_record(
                track_id="SOL", device_id="Ten-May-Moi", n_plus=12,
                previous_turn={"turn_id": "A", "raw_text": self.previous},
                current_turn={"turn_id": "B", "raw_text": self.current},
                machine_events=[{
                    "source": "EXECUTOR_MACHINE_CHANNEL",
                    "tool_call_id": "call-12",
                    "write_attempted": True,
                    "readback_ok": False,
                    "raw_stdout_or_stderr": "READBACK_PENDING",
                }],
            )
            receipt = write_therapy_record(root, record)
            release_track_write_freeze(cp, receipt)
        self.assertFalse(cp.track_write_frozen)
        self.assertEqual(cp.state_n, 1)


if __name__ == "__main__":
    unittest.main()
