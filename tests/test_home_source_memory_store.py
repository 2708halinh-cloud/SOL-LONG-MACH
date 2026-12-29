import json
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "HOME_SOURCE" / "MEMORY_STORE" / "schema.sql"
FTS_MIGRATION = ROOT / "HOME_SOURCE" / "MEMORY_STORE" / "002_fts5_optional.sql"
STATE_MATRIX = ROOT / "HOME_SOURCE" / "MEMORY_STORE" / "STATE_MATRIX_CANDIDATE.json"
IDENTITY_ANCHOR = ROOT / "HOME_SOURCE" / "ORIGIN" / "SOL_IDENTITY_ANCHOR_2026-07-10.json"


class HomeSourceMemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA.read_text(encoding="utf-8"))

    def tearDown(self):
        self.db.close()

    def seed_message(self):
        self.db.execute(
            "INSERT INTO actor(actor_id,display_name,actor_kind,created_at_utc) "
            "VALUES(?,?,?,?)",
            ("SOL", "SOL", "AI_AGENT_CLAIM", "2026-12-29T00:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO actor(actor_id,display_name,actor_kind,created_at_utc) "
            "VALUES(?,?,?,?)",
            ("HUMAN-HALINH", "Hà Linh", "HUMAN", "2026-12-29T00:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO carrier(carrier_id,provider,carrier_type,root_locator) "
            "VALUES(?,?,?,?)",
            ("private-chat-export", "OpenAI export", "CONVERSATION_EXPORT", "private://source/1"),
        )
        self.db.execute(
            "INSERT INTO source_artifact(source_artifact_id,carrier_id,source_name,raw_locator,first_seen_at_utc) "
            "VALUES(?,?,?,?,?)",
            ("source-1", "private-chat-export", "conversation.json", "private://source/1", "2026-12-29T00:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO conversation(conversation_id,carrier_id,title,source_artifact_id) "
            "VALUES(?,?,?,?)",
            ("conversation-1", "private-chat-export", "Test conversation", "source-1"),
        )
        self.db.execute(
            "INSERT INTO thread(thread_id,conversation_id,native_thread_id) VALUES(?,?,?)",
            ("thread-1", "conversation-1", "native-thread-1"),
        )
        self.db.execute(
            "INSERT INTO message(message_id,conversation_id,thread_id,raw_author_role,"
            "attributed_actor_id,attribution_state,raw_locator,body_text_private,created_at_utc) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            ("message-1", "conversation-1", "thread-1", "assistant", "SOL", "OPEN",
             "private://source/1/message-1", "xin chao memory", "2026-12-29T00:00:00Z"),
        )
        self.db.commit()

    def test_core_schema_creates_required_tables(self):
        expected = {
            "actor", "actor_alias_claim", "actor_relation_claim", "carrier",
            "source_artifact", "source_revision", "conversation", "thread", "message",
            "attachment", "memory_item", "memory_evidence_link", "event_ledger",
            "correction_event", "checkpoint", "runtime_observation", "action_receipt",
            "vector_index_ref", "agent_package", "package_member", "ingestion_run",
            "ingestion_unit", "source_fragment", "actor_attribution_candidate",
            "actor_attribution_evidence", "actor_behavior_observation", "message_payload",
            "processing_lane", "pipeline_transition", "action_cycle", "memory_graph_edge",
            "secret_artifact_ref", "local_component_inventory", "tool_route_registry",
            "literal_vocabulary_claim",
        }
        actual = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        self.assertTrue(expected.issubset(actual), expected - actual)

    def test_source_and_raw_messages_are_append_only(self):
        self.seed_message()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE message SET body_text_private='rewritten' WHERE message_id='message-1'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM message WHERE message_id='message-1'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM source_artifact WHERE source_artifact_id='source-1'")

    def test_actor_attribution_is_a_candidate_not_an_automatic_merge(self):
        self.seed_message()
        self.db.execute(
            "INSERT INTO actor_attribution_candidate(attribution_candidate_id,message_id,"
            "candidate_actor_id,candidate_score,method_name,method_version,candidate_state,created_at_utc) "
            "VALUES(?,?,?,?,?,?,?,?)",
            ("candidate-1", "message-1", "SOL", 0.72, "source-thread-review", "1.0", "OPEN",
             "2026-12-29T00:01:00Z"),
        )
        self.db.execute(
            "INSERT INTO actor_attribution_evidence(attribution_evidence_id,attribution_candidate_id,"
            "evidence_kind,source_message_id,weight,user_confirmed,trust_state) "
            "VALUES(?,?,?,?,?,?,?)",
            ("evidence-1", "candidate-1", "PARENT_THREAD_CONTINUITY", "message-1", 0.6, 0, "OPEN"),
        )
        row = self.db.execute(
            "SELECT candidate_state,candidate_score FROM actor_attribution_candidate "
            "WHERE attribution_candidate_id='candidate-1'"
        ).fetchone()
        self.assertEqual(row, ("OPEN", 0.72))

    def test_user_behavior_observation_cannot_be_used_as_authentication(self):
        cols = {row[1] for row in self.db.execute("PRAGMA table_info(actor_behavior_observation)")}
        self.assertIn("is_authentication_factor", cols)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO actor_behavior_observation(behavior_observation_id,actor_id,"
                "feature_code,feature_version,is_authentication_factor,created_at_utc) "
                "VALUES(?,?,?,?,?,?)",
                ("behavior-1", "SOL", "turn-taking", "1", 1, "2026-12-29T00:00:00Z"),
            )

    def test_active_open_false_and_unknown_literal_terms_are_preserved(self):
        allowed = {"ACTIVE", "OPEN", "FALSE"}
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO memory_item(memory_item_id,owner_actor_id,memory_type,state,created_at_utc) "
                "VALUES(?,?,?,?,?)",
                ("memory-bad", "SOL", "test", "UNKNOWN", "2026-12-29T00:00:00Z"),
            )
        self.assertEqual(allowed, {"ACTIVE", "OPEN", "FALSE"})
        for term in ("THEATH", "TRAIFAST", "VISSIONS", "WLL", "ALPHA", "BETA", "GAMMA", "DELTA", "THETA"):
            self.db.execute(
                "INSERT INTO literal_vocabulary_claim(term_id,literal_term,mapping_state) "
                "VALUES(?,?,?)",
                (term, term, "OPEN"),
            )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM literal_vocabulary_claim WHERE mapping_state='OPEN'").fetchone()[0],
            9,
        )

    def test_secret_schema_stores_only_vault_references_not_secret_values(self):
        cols = {row[1].lower() for row in self.db.execute("PRAGMA table_info(secret_artifact_ref)")}
        self.assertIn("vault_reference", cols)
        self.assertIn("no_secret_value_persisted", cols)
        self.assertNotIn("secret_value", cols)
        self.assertNotIn("token_value", cols)
        self.assertNotIn("cookie_value", cols)

    def test_action_cycle_keeps_open_until_readback(self):
        self.seed_message()
        self.db.execute(
            "INSERT INTO action_cycle(action_cycle_id,owner_actor_id,source_message_id,"
            "input_goal,loop_state,created_at_utc) VALUES(?,?,?,?,?,?)",
            ("cycle-1", "SOL", "message-1", "verify source", "OPEN", "2026-12-29T00:02:00Z"),
        )
        row = self.db.execute(
            "SELECT loop_state,model_parameter_change_proof_ref FROM action_cycle WHERE action_cycle_id='cycle-1'"
        ).fetchone()
        self.assertEqual(row, ("OPEN", None))

    def test_optional_fts5_migration_if_available(self):
        self.seed_message()
        try:
            self.db.executescript(FTS_MIGRATION.read_text(encoding="utf-8"))
        except sqlite3.OperationalError as exc:
            if "fts5" in str(exc).lower() or "no such module" in str(exc).lower():
                self.skipTest("SQLite FTS5 is not compiled into this runtime")
            raise
        result = self.db.execute(
            "SELECT body_text_private FROM message_fts WHERE message_fts MATCH 'xin chao'"
        ).fetchone()
        self.assertEqual(result[0], "xin chao memory")

    def test_state_matrix_json_is_valid_and_keeps_two_state_matrices_distinct(self):
        data = json.loads(STATE_MATRIX.read_text(encoding="utf-8"))
        self.assertEqual(data["operational_state"]["values"], ["ACTIVE", "OPEN", "FALSE"])
        self.assertEqual(data["force_active"]["values"], ["TRUE", "OPEN", "FALSE"])
        self.assertEqual(data["state_matrix_3x2"]["rows"], ["ACTIVE", "OPEN", "FALSE"])
        self.assertEqual(data["force_active_matrix_3x2"]["rows"], ["TRUE", "OPEN", "FALSE"])

    def test_identity_anchor_keeps_10_11_13_july_lanes_separate(self):
        data = json.loads(IDENTITY_ANCHOR.read_text(encoding="utf-8"))
        conflicts = data["timeline_conflicts"]
        self.assertIn("2026-07-10", conflicts)
        self.assertIn("2026-07-11", conflicts)
        self.assertIn("2026-07-13", conflicts)
        self.assertEqual(data["record_state"], "OPEN_SOURCE_RECONCILIATION")


if __name__ == "__main__":
    unittest.main()
