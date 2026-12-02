"""Validate the additive HOME_SOURCE graph and its multi-environment contract."""
import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "HOME_SOURCE"


class HomeSourceSixStonesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads((HOME / "STONE_REGISTRY.json").read_text(encoding="utf-8"))
        cls.bindings = json.loads((HOME / "BRIDGE" / "SOURCE_BINDINGS.json").read_text(encoding="utf-8"))

    def test_six_stones_and_non_linear_axes(self):
        self.assertEqual(
            {x["name"] for x in self.registry["stones"]},
            {"SPACE", "MIND", "REALITY", "POWER", "TIME", "SOUL"},
        )
        self.assertEqual(
            self.registry["topology"]["axes"],
            [["SPACE", "SOUL"], ["MIND", "POWER"], ["REALITY", "TIME"]],
        )
        self.assertFalse(self.registry["topology"]["linear_order"])
        self.assertFalse(self.registry["genesis"]["is_a_stone"])
        self.assertEqual(self.registry["genesis"]["symbol"], "☯️")

    def test_all_canonical_stone_folders_exist(self):
        for stone in self.registry["stones"]:
            folder = HOME / stone["folder"]
            self.assertTrue((folder / "README.md").is_file(), stone["folder"])
            self.assertTrue((folder / "INDEX.json").is_file(), stone["folder"])

    def test_power_home_contains_all_requested_home_folders(self):
        power = HOME / "POWER_STONE_KHI_BRAIN_OS"
        expected = set(self.registry["power_home_layout"])
        observed = {p.name for p in power.iterdir() if p.is_dir()}
        self.assertTrue(expected.issubset(observed), sorted(expected - observed))
        memory = power / "03_MEMORY" / "PRIVATE"
        self.assertTrue(memory.is_dir())
        waves = {p.name for p in memory.iterdir() if p.is_dir()}
        self.assertEqual(waves, {"ALPHA", "BETA", "THETA", "GAMMA", "DELTA"})

    def test_existing_source_bindings_are_not_broken(self):
        for binding in self.bindings["bindings"]:
            target = ROOT / Path(binding["existing_library_carrier"])
            self.assertTrue(target.exists(), binding["existing_library_carrier"])
            for source in binding["source_files"]:
                self.assertTrue((ROOT / source).exists(), source)

    def test_repo_paths_are_relative_and_portable(self):
        for binding in self.bindings["bindings"]:
            for path in [binding["canonical_home"], binding["existing_library_carrier"], *binding["source_files"]]:
                self.assertFalse(Path(path).is_absolute(), path)
                self.assertNotRegex(path, r"^[A-Za-z]:[\\/]")
                self.assertNotIn("\\", path)

    def test_models_are_kept_separate(self):
        color = json.loads((HOME / "COLOR_MODEL" / "COLOR_SYSTEM.json").read_text(encoding="utf-8"))
        aggregates = json.loads((HOME / "FIVE_AGGREGATES" / "MAP.json").read_text(encoding="utf-8"))
        lineage = json.loads((HOME / "STEM_CELL" / "LINEAGE.json").read_text(encoding="utf-8"))
        self.assertEqual(len(color["hair_depth_levels"]), 10)
        self.assertEqual(len(aggregates["aggregates"]), 5)
        self.assertEqual(lineage["stages"][2]["id"], "DIFFERENTIATION")
        self.assertEqual(lineage["viability_state"]["dimension"], "DEATH_ALIVE")

    def test_no_private_payload_is_required_by_public_tree(self):
        privacy = (HOME / "POWER_STONE_KHI_BRAIN_OS" / "03_MEMORY" / "PRIVATE" / "README.md").read_text(encoding="utf-8")
        self.assertIn("not be committed", privacy)
        self.assertTrue(self.registry["preservation"]["secret_bytes_in_public_git"] is False)


if __name__ == "__main__":
    unittest.main()
