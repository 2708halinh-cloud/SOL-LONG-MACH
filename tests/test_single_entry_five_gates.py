import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "GATES" / "ROUTE_MAP_CURRENT.json"

class SingleEntryFiveGatesTests(unittest.TestCase):
    def test_home_source_is_the_only_canonical_entry(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        data = json.loads(MAP.read_text(encoding="utf-8"))
        home = ROOT / "HOME_SOURCE" / "README.md"
        self.assertTrue(home.is_file())
        self.assertEqual(data["entrypoint"]["path"], "HOME_SOURCE/README.md")
        self.assertTrue(data["entrypoint"]["sole_entry"])
        self.assertEqual(data["entrypoint"]["root_readme_role"], "COMPATIBILITY_REDIRECT_ONLY")
        self.assertIn("HOME_SOURCE/README.md", readme)

    def test_exactly_five_gates_and_six_stones(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        self.assertEqual(len(data["gates"]), 5)
        self.assertEqual(len({gate["id"] for gate in data["gates"]}), 5)
        self.assertEqual(set(data["stones"]), {"SOUL","MIND","REALITY","TIME","SPACE","POWER"})
        self.assertEqual(data["axes"], [["SPACE","SOUL"],["MIND","POWER"],["REALITY","TIME"]])
        self.assertTrue(data["time_spine"]["applies_to_all_gates"])
        for gate in data["gates"]:
            self.assertTrue((ROOT / gate["path"]).is_file(), gate["path"])

    def test_all_root_items_have_one_primary_gate(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        actual = {path.name for path in ROOT.iterdir() if path.name not in {".git","README.md"}}
        expected = {item["name"] for item in data["root_entries"]}
        routes = data["root_entry_routes"]
        names = [item["name"] for item in routes]
        self.assertEqual(actual, expected)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), expected)
        self.assertEqual(len(routes), 66)
        self.assertEqual(data["root_entry_route_count"], 66)
        allowed = {gate["id"] for gate in data["gates"]}
        for item in routes:
            if item["name"] == "HOME_SOURCE":
                self.assertEqual(item["routing_role"], "CANONICAL_ENTRY_CONTAINER")
                self.assertEqual(item["entrypoint"], "HOME_SOURCE/README.md")
                self.assertNotIn("primary_gate", item)
            else:
                self.assertIn(item["primary_gate"], allowed)
            self.assertEqual(item["trust_state"], "OBSERVED_UNVERIFIED")

    def test_home_source_has_five_exit_doors(self):
        text = (ROOT / "HOME_SOURCE" / "README.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "HOME_SOURCE" / "ROUTE_MAP.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["gates"]), 5)
        self.assertIn("POWER STONE là entrypoint/registry", text)

    def test_navigation_does_not_move_or_copy_raw_sources(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        self.assertEqual(data["navigation_only"]["raw_files_moved"], 0)
        self.assertEqual(data["navigation_only"]["raw_files_copied"], 0)
        self.assertTrue(data["navigation_only"]["legacy_paths_preserved"])

if __name__ == "__main__":
    unittest.main()
