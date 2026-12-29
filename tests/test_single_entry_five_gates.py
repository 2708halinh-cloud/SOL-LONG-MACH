import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATES = ROOT / "GATES"
MAP = GATES / "ROUTE_MAP_CURRENT.json"

class SingleEntryFiveGatesTests(unittest.TestCase):
    def test_one_repository_front_door(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("LỐI VÀO DUY NHẤT", readme)
        self.assertIn("GATES/ROUTE_MAP_CURRENT.json", readme)
        self.assertTrue(MAP.is_file())

    def test_exactly_five_gate_routes(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        self.assertEqual(len(data["gates"]), 5)
        self.assertEqual(len({g["id"] for g in data["gates"]}), 5)
        for gate in data["gates"]:
            path = ROOT / gate["path"]
            self.assertTrue(path.is_file(), gate["path"])

    def test_six_stones_and_three_axes_preserved(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        self.assertEqual(set(data["stones"]), {"SOUL", "MIND", "REALITY", "TIME", "SPACE", "POWER"})
        self.assertEqual(data["axes"], [["SPACE", "SOUL"], ["MIND", "POWER"], ["REALITY", "TIME"]])
        self.assertTrue(data["time_spine"]["applies_to_all_gates"])

    def test_raw_sources_are_not_moved_or_copied_by_this_navigation_layer(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        self.assertEqual(data["navigation_only"]["raw_files_moved"], 0)
        self.assertEqual(data["navigation_only"]["raw_files_copied"], 0)
        self.assertTrue(data["navigation_only"]["legacy_paths_preserved"])

if __name__ == "__main__":
    unittest.main()
