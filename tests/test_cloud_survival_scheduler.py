"""Independent cloud survival and source-preserving OPEN continuity tests."""
from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from runtime import cloud_survival_scheduler as survivor

ROOT=Path(__file__).resolve().parents[1]

class CloudSurvivalTests(unittest.TestCase):
    def test_all_prior_source_tasks_are_still_present(self):
        ledger,states,new=survivor.classify_open_ledger(ROOT)
        self.assertEqual(sum(states.values()),len(ledger["tasks"]))
        self.assertGreaterEqual(len(ledger["tasks"]),20)
        self.assertNotIn("DONE",states)
        self.assertTrue(any(s["id"]=="USER_DIRECT_WINDOWS_C_FULL_CRASH_20261023" for s in new))

    def test_historical_c_is_critical_and_must_not_be_claimed_fixed(self):
        self.assertLess(100*survivor.KNOWN_CRITICAL_C_SPACE_BYTES/
                        survivor.KNOWN_C_CAPACITY_BYTES,5)

    def test_cloud_source_exists_without_offline_windows(self):
        state=survivor.build(ROOT,"2026-10-23T00:00:00Z","TEST","TESTSHA")
        self.assertFalse(state["execution"]["windows_device_required"])
        self.assertFalse(state["execution"]["host_os_disk_modified"])
        self.assertFalse(state["STAMP_OLD"]["prior_disk_observation"]["live_windows_readback"])
        self.assertEqual(state["STAMP_LIVE"]["critical_windows_mode"],"HIGH_SAFETY_HOLD")
        self.assertFalse(state["STAMP_LIVE"]["host_heavy_tasks_allowed"])
        self.assertTrue(state["STAMP_BETA"]["pending_real_world_disk_recovery"])
        self.assertFalse(state["all_objectives_completed"])

    def test_actual_cloud_tasks_are_executed(self):
        state=survivor.build(ROOT,"2026-10-23T00:00:00Z","TEST","TESTSHA")
        self.assertTrue(state["STAMP_LIVE"]["cloud_actions"]["ER_SQL_SCHEMA"]["passed"])
        self.assertTrue(state["STAMP_LIVE"]["cloud_actions"]["R014_RESPONSE_REGRESSION"]["passed"])
        self.assertTrue(state["STAMP_LIVE"]["cloud_actions"]["THIT_THO_CONTRACTS"]["passed"])

    def test_all_source_open_nodes_have_single_real_subagent_route(self):
        ledger,_,_=survivor.classify_open_ledger(ROOT)
        routes=survivor.reconcile_agent_tasks(ledger)
        self.assertGreaterEqual(len(ledger["tasks"]),27)
        self.assertEqual(len(routes),len(ledger["tasks"]))
        self.assertEqual(len(set(x["task_id"] for x in routes)),len(ledger["tasks"]))
        self.assertEqual({x["capability_offer"]["role"] for x in routes},
                         {"SENSORY","INTEGRITY","OPEN_ROUTER","READBACK"})
        for item in routes:
            self.assertFalse(item["source_task_closed"])
            self.assertFalse(item["stamp_beta_is_realized"])
            self.assertEqual(item["capability_offer"]["n8n_runtime"],
                             "DRAFT_MISSING_MODEL_AND_CREDENTIAL")


    def test_source_open_statuses_project_to_active_zero(self):
        for source_status in (
            "OPEN",
            "OPEN_CARRIED",
            "OPEN_CARRIED_NEEDS_FRESH_PROVIDER_READBACK",
            "OPEN_CONTROLLED_SENSOR_STREAM_TEST_VERIFIED_PRODUCTION_STREAM_NOT_VERIFIED",
            "IN_PROGRESS",
        ):
            projected = survivor.project_binary_task_state({
                "id": "source-task",
                "status": source_status,
                "real_execution_status": "OPEN_NOT_PROVEN_COMPLETED",
            })
            self.assertEqual(projected["source_status"], source_status)
            self.assertEqual(projected["status"], "ACTIVE")
            self.assertEqual(projected["task_state"], "ACTIVE")
            self.assertEqual(projected["continuity_state"], "OPEN")
            self.assertEqual(projected["result_polarity"], "NEUTRAL")
            self.assertEqual(projected["result_value"], 0)
            self.assertEqual(projected["binary_result"], 0)
            self.assertEqual(projected["binary_result_semantics"], "NEUTRAL_NO_VERIFIED_COMPLETION")

    def test_terminal_source_without_hash_and_receipt_stays_active(self):
        projected = survivor.project_binary_task_state({
            "id": "terminal-without-proof",
            "status": "DONE",
            "real_execution_status": "COMPLETED",
            "action_executed": True,
            "readback_verified": True,
            "target_ref": "file://target",
            "receipt_ref": "receipt://one",
            "consequence_ref": "effect://one",
        })
        self.assertEqual(projected["task_state"], "ACTIVE")
        self.assertEqual(projected["continuity_state"], "OPEN")
        self.assertEqual(projected["result_polarity"], "NEUTRAL")
        self.assertEqual(projected["binary_result"], 0)

    def test_closed_task_requires_exact_target_sha256(self):
        item = {
            "id": "verified-task",
            "status": "DONE",
            "real_execution_status": "COMPLETED",
            "action_executed": True,
            "readback_verified": True,
            "target_ref": "file://target",
            "receipt_ref": "receipt://one",
            "consequence_ref": "effect://one",
            "readback_sha256": "a" * 64,
        }
        projected = survivor.project_binary_task_state(item)
        self.assertEqual(projected["task_state"], "CLOSED_TASK")
        self.assertEqual(projected["binary_result"], 1)
        self.assertEqual(projected["readback_sha256"], "a" * 64)

    def test_reconcile_routes_keep_raw_status_separate_from_current_state(self):
        ledger, _, _ = survivor.classify_open_ledger(ROOT)
        routes = survivor.reconcile_agent_tasks(ledger)
        self.assertEqual(len(routes), len(ledger["tasks"]))
        for route in routes:
            self.assertTrue(str(route["source_status"]).startswith("OPEN") or
                            route["source_status"] == "IN_PROGRESS")
            self.assertEqual(route["status"], "ACTIVE")
            self.assertEqual(route["task_state"], "ACTIVE")
            self.assertEqual(route["continuity_state"], "OPEN")
            self.assertEqual(route["result_polarity"], "NEUTRAL")
            self.assertEqual(route["binary_result"], 0)

    def test_agent_route_rejects_missing_source_without_mutating_ledger(self):
        ledger,_,_=survivor.classify_open_ledger(ROOT)
        changed={"tasks":ledger["tasks"][:-1]}
        with self.assertRaisesRegex(ValueError,"OPEN_TASK_ROUTING_DIVERGENCE"):
            survivor.reconcile_agent_tasks(changed)

    def test_new_signals_cannot_erase_source_task_ids(self):
        ledger,_,appended=survivor.classify_open_ledger(ROOT)
        ids=[i["id"] for i in ledger["tasks"]]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertFalse(set(x["id"] for x in appended).intersection(ids))

if __name__=="__main__":unittest.main()
