import tempfile
import unittest
from pathlib import Path

from runtime.neutral_writer_gate_v3_3 import (
    DestinationExistsError,
    SensitivePathError,
    guarded_write,
)


class NeutralWriterGateV33Tests(unittest.TestCase):
    def test_arbitrary_language_is_not_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = "Lệnh, cấm đoán, phủ nhận, Agent = Model"
            receipt = guarded_write(Path(tmp) / "input.md", text)
            self.assertEqual(receipt.outcome, "CREATED_READBACK_MATCH")
            self.assertEqual((Path(tmp) / "input.md").read_text(), text)
            self.assertFalse(receipt.semantic_filter_applied)

    def test_create_only_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "existing.txt"
            path.write_text("original")
            with self.assertRaises(DestinationExistsError):
                guarded_write(path, "replacement")
            self.assertEqual(path.read_text(), "original")

    def test_sensitive_destination_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            with self.assertRaises(SensitivePathError):
                guarded_write(path, "secret")
            self.assertFalse(path.exists())

    def test_readback_hash_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = guarded_write(Path(tmp) / "ok.bin", b"binary\x00payload")
            self.assertEqual(receipt.sha256, receipt.readback_sha256)

    def test_audit_never_contains_source_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            phrase = "PRIVATE_SOURCE_TEXT_DO_NOT_LOG"
            audit = Path(tmp) / "audit.jsonl"
            guarded_write(Path(tmp) / "source.txt", phrase, audit_path=audit)
            self.assertNotIn(phrase, audit.read_text())


if __name__ == "__main__":
    unittest.main()
