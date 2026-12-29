from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "HOME_SOURCE" / "DOORS" / "02_SOUL" / "MEMORY_CORE"
INGEST = CORE / "ingest.py"
SEED = CORE / "seed_registry.py"
VERIFY = CORE / "verify.py"
CONTROL_LOOP = CORE / "control_loop.py"
SCHEMA = CORE / "schema.sql"
ACTORS = ROOT / "HOME_SOURCE" / "ACTORS" / "ACTOR_REGISTRY.json"
PLATFORMS = ROOT / "HOME_SOURCE" / "DOORS" / "04_SPACE" / "PLATFORM_REGISTRY.json"
LEXICON = ROOT / "HOME_SOURCE" / "DOORS" / "01_MIND" / "USER_LANGUAGE_REGISTRY_CANDIDATES.json"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        check=False,
        text=True,
        capture_output=True,
        encoding="utf-8",
    )


class MemoryCoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="sol-memory-core-")
        self.base = Path(self.temp.name)
        self.db = self.base / "memory.sqlite"
        self.source = self.base / "source.jsonl"
        row = {
            "conversation_id": "fixture-conversation-001",
            "title": "Minimal importer fixture",
            "mapping": {
                "fixture-message-001": {
                    "parent": None,
                    "message": {
                        "id": "fixture-message-001",
                        "author": {"role": "user", "name": "user"},
                        "create_time": 1784486250.0,
                        "content": {
                            "content_type": "text",
                            "parts": ["Exact fixture text; do not normalize away."],
                        },
                    },
                }
            },
        }
        self.raw_line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        self.source.write_text(self.raw_line + "\n", encoding="utf-8")

        initialized = run(str(INGEST), "init", "--db", str(self.db), "--schema", str(SCHEMA))
        self.assertEqual(initialized.returncode, 0, initialized.stderr or initialized.stdout)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db)
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def test_schema_and_open_semantics_are_explicit(self) -> None:
        with self.connect() as conn:
            version = conn.execute(
                "SELECT value FROM schema_meta WHERE key='schema_version'"
            ).fetchone()
            open_semantics = conn.execute(
                "SELECT value FROM schema_meta WHERE key='open_semantics'"
            ).fetchone()
            trust_default = conn.execute(
                "SELECT value FROM schema_meta WHERE key='effective_trust_default'"
            ).fetchone()
            self.assertEqual(version[0], "1.1.0")
            self.assertEqual(open_semantics[0], "LOOP_ACTIONS_LOOP")
            self.assertEqual(trust_default[0], "UNVERIFIED_PENDING_SOURCE_RECONCILIATION")

    def test_old_schema_is_not_rewritten_in_place(self) -> None:
        old_db = self.base / "old-memory.sqlite"
        with sqlite3.connect(old_db) as conn:
            conn.execute("CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            conn.execute("INSERT INTO schema_meta(key,value) VALUES('schema_version','1.0.0')")
        result = run(str(INGEST), "init", "--db", str(old_db), "--schema", str(SCHEMA))
        self.assertEqual(result.returncode, 2)
        self.assertIn("SCHEMA_VERSION_MISMATCH", result.stderr)
        with sqlite3.connect(old_db) as conn:
            version = conn.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()
            table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='control_loop_records'"
            ).fetchone()
        self.assertEqual(version[0], "1.0.0")
        self.assertIsNone(table)

    def test_control_loop_recorder_validates_open_and_reads_back(self) -> None:
        seeded = run(
            str(SEED), "--db", str(self.db),
            "--actors", str(ACTORS),
            "--platforms", str(PLATFORMS),
        )
        self.assertEqual(seeded.returncode, 0, seeded.stderr or seeded.stdout)

        record = {
            "loop_record_id": "fixture-loop-001",
            "cycle_id": "fixture-cycle-001",
            "actor_id": "SOL",
            "stamp_band": "STAMP_LIVE",
            "tense_slot": 1,
            "phase_tag": "ALPHA-RUNTIME",
            "action_loop_state": "OPEN",
            "force_state": "OPEN",
            "open_semantics": "LOOP-ACTIONS-LOOP",
            "objective_target": {"goal": "fixture-target"},
            "observed_state": {"state": "fixture-observation"},
            "deviation": {"distance": 0.2},
            "loss_token_units": 17,
            "loss_response": {"action": "cleanup"},
            "reward": {"reinforce": True},
            "activation": {"threshold": 0.7},
            "optimizer_update": {"path_revision": "fixture-revision"},
            "regularization": {"prune": []},
            "route_action": {"action": "record-only"},
            "state_before": {"state": "before"},
            "state_during": {"state": "during"},
            "state_after": {"state": "after"},
            "trust_state": "UNVERIFIED_PENDING_SOURCE_RECONCILIATION",
        }
        record_file = self.base / "control-loop.json"
        record_file.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        result = run(str(CONTROL_LOOP), "--db", str(self.db), "--record", str(record_file))
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["status"], "APPENDED_AND_READBACK_MATCHED")
        self.assertEqual(receipt["action_loop_state"], "OPEN")
        self.assertEqual(receipt["force_state"], "OPEN")
        self.assertEqual(receipt["loss_token_units"], 17)
        self.assertFalse(receipt["runtime_action_executed"])
        self.assertFalse(receipt["model_weights_updated"])
        self.assertFalse(receipt["external_tokens_charged"])

        with self.connect() as conn:
            row = conn.execute(
                "SELECT stamp_band,phase_tag,action_loop_state,force_state,open_semantics,loss_token_units "
                "FROM control_loop_records WHERE loop_record_id='fixture-loop-001'"
            ).fetchone()
            self.assertEqual(row, (
                "STAMP_LIVE","ALPHA-RUNTIME","OPEN","OPEN","LOOP-ACTIONS-LOOP",17
            ))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE control_loop_records SET loss_token_units=0 WHERE loop_record_id='fixture-loop-001'"
                )
            conn.rollback()

        invalid = dict(record)
        invalid["loop_record_id"] = "fixture-loop-invalid-open"
        invalid.pop("open_semantics")
        invalid_file = self.base / "control-loop-invalid.json"
        invalid_file.write_text(json.dumps(invalid), encoding="utf-8")
        rejected = run(str(CONTROL_LOOP), "--db", str(self.db), "--record", str(invalid_file))
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("OPEN requires open_semantics", rejected.stderr)

    def test_control_loop_rejects_unknown_phase_and_sensitive_payload(self) -> None:
        seeded = run(
            str(SEED), "--db", str(self.db),
            "--actors", str(ACTORS),
            "--platforms", str(PLATFORMS),
        )
        self.assertEqual(seeded.returncode, 0, seeded.stderr or seeded.stdout)
        record = {
            "loop_record_id": "fixture-loop-invalid-phase",
            "cycle_id": "fixture-cycle-invalid",
            "actor_id": "SOL",
            "phase_tag": "ALPHA_RUNTIME",
            "action_loop_state": "ACTIVE",
            "force_state": "TRUE",
            "objective_target": {},
            "observed_state": {},
            "state_before": {},
            "state_during": {},
            "state_after": {},
        }
        record_file = self.base / "control-loop-phase.json"
        record_file.write_text(json.dumps(record), encoding="utf-8")
        rejected = run(str(CONTROL_LOOP), "--db", str(self.db), "--record", str(record_file))
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("phase_tag", rejected.stderr)

        record["loop_record_id"] = "fixture-loop-sensitive"
        record["phase_tag"] = "ALPHA-RUNTIME"
        record["observed_state"] = {"access_token": "not-for-storage"}
        record_file.write_text(json.dumps(record), encoding="utf-8")
        rejected = run(str(CONTROL_LOOP), "--db", str(self.db), "--record", str(record_file))
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("Sensitive field", rejected.stderr)

    def test_registry_seeding_keeps_actor_and_provider_separate(self) -> None:
        seeded = run(
            str(SEED), "--db", str(self.db),
            "--actors", str(ACTORS),
            "--platforms", str(PLATFORMS),
            "--lexicon", str(LEXICON),
        )
        self.assertEqual(seeded.returncode, 0, seeded.stderr or seeded.stdout)
        result = json.loads(seeded.stdout)
        self.assertEqual(result["aliases_auto_merged"], 0)
        self.assertGreater(result["language_terms_inserted"], 0)
        self.assertEqual(result["langbrand_profiles_inserted"], 1)
        self.assertTrue(result["lexicon_source_id"])
        with self.connect() as conn:
            actors = {r[0] for r in conn.execute("SELECT actor_id FROM actors")}
            platforms = {r[0] for r in conn.execute("SELECT platform_id FROM platforms")}
            self.assertIn("HUMAN_HALINH", actors)
            self.assertIn("MINH", actors)
            self.assertIn("SOL", actors)
            self.assertIn("MEI", actors)
            self.assertIn("XIANG", actors)
            self.assertIn("DEEPSEEK", platforms)
            self.assertNotIn("DEEPSEEK", actors)
            language = dict(conn.execute("SELECT exact_token, definition_state FROM lexicon_terms"))
            self.assertEqual(language["LANGBRAND"], "USER_DIRECT_CURRENT_TURN")
            self.assertEqual(language["THEATH"], "UNRESOLVED_NOT_INTERPRETED")
            self.assertEqual(language["LOSS"], "USER_DIRECT_CURRENT_TURN")
            self.assertEqual(language["REWARD / OBJECTIVE FUNCTION"], "USER_DIRECT_CURRENT_TURN")
            self.assertEqual(language["COACHING"], "USER_DIRECT_CURRENT_TURN")
            self.assertEqual(language["COACHEE"], "USER_DIRECT_CURRENT_TURN")
            loss = conn.execute(
                "SELECT user_definition FROM lexicon_terms WHERE exact_token='LOSS' ORDER BY created_at_utc DESC LIMIT 1"
            ).fetchone()[0]
            self.assertIn("PHẠT TIÊU TỐN TOKENS", loss)
            langbrand = conn.execute("SELECT profile_name, owner_actor_id FROM langbrand_profiles").fetchone()
            self.assertEqual(langbrand, ("LANGBRAND", "HUMAN_HALINH"))

    def test_import_hashes_source_and_preserves_unknown_speaker(self) -> None:
        imported = run(
            str(INGEST), "ingest-jsonl",
            "--db", str(self.db),
            "--file", str(self.source),
            "--platform", "OPENAI_CHATGPT",
            "--source-ref", "fixture://conversation-001",
        )
        self.assertEqual(imported.returncode, 0, imported.stderr or imported.stdout)
        result = json.loads(imported.stdout)
        expected_hash = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.assertEqual(result["sha256"], expected_hash)
        self.assertEqual(result["jsonl_records"], 1)
        self.assertEqual(result["message_nodes"], 1)

        with self.connect() as conn:
            source = conn.execute(
                "SELECT sha256, byte_size, import_status FROM source_objects"
            ).fetchone()
            raw = conn.execute(
                "SELECT raw_payload, raw_payload_sha256 FROM raw_records"
            ).fetchone()
            message = conn.execute(
                "SELECT raw_text, actor_id, parent_platform_message_id FROM messages"
            ).fetchone()
            self.assertEqual(source[0], expected_hash)
            self.assertEqual(source[1], len(self.source.read_bytes()))
            self.assertEqual(source[2], "INGESTED")
            self.assertEqual(raw[0], self.raw_line)
            self.assertEqual(raw[1], hashlib.sha256(self.raw_line.encode("utf-8")).hexdigest())
            self.assertEqual(message[0], "Exact fixture text; do not normalize away.")
            self.assertEqual(
                message[1],
                "UNRESOLVED::OPENAI_CHATGPT::user::user",
            )
            self.assertIsNone(message[2])

    def test_raw_and_derived_memory_records_are_append_only(self) -> None:
        imported = run(
            str(INGEST), "ingest-jsonl",
            "--db", str(self.db),
            "--file", str(self.source),
            "--platform", "OPENAI_CHATGPT",
            "--source-ref", "fixture://append-only",
        )
        self.assertEqual(imported.returncode, 0, imported.stderr or imported.stdout)
        with self.connect() as conn:
            for statement in (
                "UPDATE raw_records SET raw_payload='changed'",
                "DELETE FROM raw_records",
                "UPDATE messages SET raw_text='changed'",
                "DELETE FROM messages",
            ):
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(statement)
                conn.rollback()

    def test_verifier_reads_back_database_and_source(self) -> None:
        imported = run(
            str(INGEST), "ingest-jsonl",
            "--db", str(self.db),
            "--file", str(self.source),
            "--platform", "OPENAI_CHATGPT",
            "--source-ref", "fixture://verify",
        )
        self.assertEqual(imported.returncode, 0, imported.stderr or imported.stdout)
        verified = run(str(VERIFY), "--db", str(self.db), "--source", str(self.source))
        self.assertEqual(verified.returncode, 0, verified.stderr or verified.stdout)
        result = json.loads(verified.stdout)
        self.assertEqual(result["database_integrity"], "TRUE")
        self.assertEqual(result["foreign_key_violations"], 0)
        self.assertEqual(result["source_readbacks"][0]["status"], "READBACK_VERIFIED_FOR_THIS_FILE")
        self.assertEqual(result["full_corpus_completeness"], "NOT_ASSERTED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
