import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from LOCAL_BRIDGE.thanos_snap_meta_tb import snapshot_task_outcome


ROOT = Path(__file__).resolve().parents[1]


def load_script(name: str, relative_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class BinaryTaskStateEmitterTests(unittest.TestCase):
    def test_lazy_fetch_no_index_is_active_zero_not_open(self):
        module = load_script("ububu_lazy_fetch_test", "LOCAL_BRIDGE/ububu_lazy_fetch.py")
        with tempfile.TemporaryDirectory() as td:
            receipt_path = Path(td) / "receipt.json"
            argv = ["ububu_lazy_fetch.py", "--query", "needle",
                    "--receipt", str(receipt_path)]
            with patch.object(module, "candidate_indexes", return_value=iter([])), \
                 patch.object(sys, "argv", argv), \
                 contextlib.redirect_stdout(io.StringIO()):
                rc = module.main()
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        self.assertEqual(rc, 2)
        self.assertEqual(receipt["state"], "INDEX_NOT_FOUND_ON_MOUNTED_LOCAL_CARRIERS")
        self.assertEqual(receipt["task_state"], "ACTIVE")
        self.assertEqual(receipt["binary_result"], 0)
        self.assertFalse(receipt["state"].startswith("OPEN"))

    def test_lazy_fetch_closes_only_after_chunk_hit_and_sha256(self):
        module = load_script("ububu_lazy_fetch_verified_test", "LOCAL_BRIDGE/ububu_lazy_fetch.py")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            chunks = root / "meta_chunks"
            chunks.mkdir()
            (chunks / "meta_chunk_1.tb").write_text("the needle is in this chunk", encoding="utf-8")
            index = root / "meta_tb_index.json"
            index.write_text(json.dumps({
                "records": [{
                    "title": "needle",
                    "chunk": "meta_chunk_1.tb",
                    "anchor_start": 0,
                    "anchor_end": 64,
                }]
            }), encoding="utf-8")
            receipt_path = root / "receipt.json"
            argv = ["ububu_lazy_fetch.py", "--query", "needle",
                    "--receipt", str(receipt_path)]
            with patch.object(module, "candidate_indexes", return_value=iter([index])), \
                 patch.object(sys, "argv", argv), \
                 contextlib.redirect_stdout(io.StringIO()):
                rc = module.main()
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        self.assertEqual(rc, 0)
        self.assertEqual(receipt["task_state"], "CLOSED_TASK")
        self.assertEqual(receipt["binary_result"], 1)
        self.assertEqual(len(receipt["chunks"]), 1)
        self.assertEqual(receipt["chunks"][0]["state"], "READ")
        self.assertEqual(len(receipt["chunks"][0]["sha256"]), 64)

    def test_thanos_requires_index_and_chunk_hashes_for_closure(self):
        digest = "a" * 64
        lazy = {
            "task_state": "CLOSED_TASK",
            "binary_result": 1,
            "state": "INDEX_READ_CHUNKS_RESOLVED",
            "index": {"sha256": digest},
        }
        chunks = [{"state": "READ", "sha256": "b" * 64, "hit_count": 1}]
        out = snapshot_task_outcome(0, lazy, chunks)
        self.assertEqual(out["task_state"], "CLOSED_TASK")
        self.assertEqual(out["binary_result"], 1)
        self.assertEqual(out["state"], "SNAP_READBACK_VERIFIED")

        missing_hash = snapshot_task_outcome(0, lazy, [{"state": "READ", "hit_count": 1}])
        self.assertEqual(missing_hash["task_state"], "ACTIVE")
        self.assertEqual(missing_hash["binary_result"], 0)

        no_index = snapshot_task_outcome(
            2,
            {"state": "INDEX_NOT_FOUND_ON_MOUNTED_LOCAL_CARRIERS"},
            [],
        )
        self.assertEqual(no_index["task_state"], "ACTIVE")
        self.assertEqual(no_index["binary_result"], 0)
        self.assertNotIn("OPEN", no_index["state"])

    def test_bridge_defaults_to_active_zero_when_no_target_receipt_exists(self):
        module = load_script("local_bridge_binary_test", "LOCAL_BRIDGE/bridge.py")
        receipt = module.execute({"task_id": "binary-status", "action": "STATUS"})
        self.assertEqual(receipt["task_state"], "ACTIVE")
        self.assertEqual(receipt["binary_result"], 0)

    def test_bridge_does_not_close_failed_thanos_route(self):
        module = load_script("local_bridge_thanos_failure_test", "LOCAL_BRIDGE/bridge.py")

        def fail(receipt, task):
            receipt["thanos_task_state"] = "ACTIVE"
            receipt["thanos_binary_result"] = 0
            receipt["thanos_snap_state"] = {"state": "LAZY_FETCH_INCOMPLETE"}
            return 2

        with patch.object(module, "thanos_snap_meta_tb", side_effect=fail):
            receipt = module.execute({"task_id": "binary-thanos-fail", "action": "THANOS_SNAP_META_TB"})
        self.assertEqual(receipt["task_state"], "ACTIVE")
        self.assertEqual(receipt["binary_result"], 0)
        self.assertEqual(receipt["returncode"], 2)

    def test_bridge_propagates_receipted_thanos_closure(self):
        module = load_script("local_bridge_thanos_success_test", "LOCAL_BRIDGE/bridge.py")

        def success(receipt, task):
            receipt["thanos_task_state"] = "CLOSED_TASK"
            receipt["thanos_binary_result"] = 1
            receipt["thanos_snap_state"] = {"state": "SNAP_READBACK_VERIFIED"}
            return 0

        with patch.object(module, "thanos_snap_meta_tb", side_effect=success):
            receipt = module.execute({"task_id": "binary-thanos-pass", "action": "THANOS_SNAP_META_TB"})
        self.assertEqual(receipt["task_state"], "CLOSED_TASK")
        self.assertEqual(receipt["binary_result"], 1)


if __name__ == "__main__":
    unittest.main()
