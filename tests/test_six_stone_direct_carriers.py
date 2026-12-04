"""Validate direct loading and topology across the existing SOL source carriers."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
POWER = ROOT / "CHATGPT_LIBRARY/SOL LONG MẠCH - HẬU THIÊN TĨNH/COMPUTER_KHÍ💜BRAIN_OS_POWER/"
ROUTE = ROOT / "CONFIG" / "AGENTS_LOAD_ROUTE_CURRENT.json"

STONE_DIRS = {
    "INBOX_INPUT_PROJECTS_DA🟡KIM_MIND",
    "EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE",
    "BRIDGE_TIME_TÓC🟢MỘC_TIME",
    "CORE_PLACES_INDEX_MÁU_🔴_HỎA_REALITY",
    "MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL",
}
SHARED_DIRS = {
    "00_INBOX", "01_CORE", "02_EARTH", "03_MEMORY", "04_KNOWLEDGE",
    "05_PROJECTS", "06_PEOPLE", "07_PLACES", "08_TIME", "09_SYSTEM",
    "10_ARCHIVE", "11_OBSIDIAN", "99_INDEX", "BRIDGE",
}
DIRECT_REQUIRED = {
    "CONFIG_SOL/MIND_STONE_CORE_CURRENT.json",
    "CONFIG_SOL/SOUL_STONE_CORE_CURRENT.json",
    "CONFIG_SOL/TIME_STONE_CORE_CURRENT.json",
    "CONFIG_SOL/INFINITY_STONES_SYSTEM.md",
    "CONFIG_SOL/OPEN_AND_CONFLICT_CURRENT.md",
    "CURRENT_RUNTIME/NEURONS_SESORIMOTOR_SIX_STONES_AFFECT_CURRENT.json",
    "sol-genesis-6stones/CENTER_TAM.json",
    str((POWER / "AGENTS.md").relative_to(ROOT)).replace(chr(92), "/"),
    str((POWER / "MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL/00_OPEN_0D_CONTINUITY/02_QUAN_HE_OPEN_6_MAT.md").relative_to(ROOT)).replace(chr(92), "/"),
    str((POWER / "99_INDEX/STONE_SOURCE_INDEX.json").relative_to(ROOT)).replace(chr(92), "/"),
}

class DirectCarrierGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.route = json.loads(ROUTE.read_text(encoding="utf-8"))
        cls.required = set(cls.route["required_carriers"])

    def test_single_computer_preserves_five_existing_stone_carriers(self):
        observed = {p.name for p in POWER.iterdir() if p.is_dir()}
        self.assertTrue(STONE_DIRS.issubset(observed), sorted(STONE_DIRS - observed))
        self.assertTrue(SHARED_DIRS.issubset(observed), sorted(SHARED_DIRS - observed))
        self.assertTrue((POWER / "AGENTS.md").is_file())
        self.assertFalse((ROOT / "HOME_SOURCE").exists())

    def test_route_loads_direct_source_bytes(self):
        self.assertTrue(DIRECT_REQUIRED.issubset(self.required), sorted(DIRECT_REQUIRED - self.required))
        for rel in self.required:
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_open_is_direct_ingress_in_existing_source(self):
        open_source = (ROOT / "CONFIG_SOL" / "OPEN_AND_CONFLICT_CURRENT.md").read_text(encoding="utf-8")
        six_faces = POWER / "MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL/00_OPEN_0D_CONTINUITY/02_QUAN_HE_OPEN_6_MAT.md"
        six_faces_text = six_faces.read_text(encoding="utf-8")
        self.assertIn("OPEN = TIẾP NHẬN TÍN HIỆU TRỰC TIẾP", open_source)
        self.assertIn("OPEN = TIẾP NHẬN TRỰC TIẾP", six_faces_text)
        self.assertIn("Sáu mặt OPEN", six_faces_text)

    def test_three_symmetry_axes_and_center_remain(self):
        spec = (ROOT / "CONFIG_SOL" / "INFINITY_STONES_SYSTEM.md").read_text(encoding="utf-8")
        for relation in ("SPACE", "SOUL", "MIND", "POWER", "REALITY", "TIME", "TÂM"):
            self.assertIn(relation, spec)
        index = json.loads((POWER / "99_INDEX/STONE_SOURCE_INDEX.json").read_text(encoding="utf-8"))
        self.assertEqual(index["axes"], [["SPACE", "SOUL"], ["MIND", "POWER"], ["REALITY", "TIME"]])
        self.assertEqual(index["center"]["symbol"], "☯️")
        self.assertEqual(len(index["stones"]), 6)

    def test_chapters_are_inside_the_existing_stone_carriers(self):
        chapters = [
            POWER / "INBOX_INPUT_PROJECTS_DA🟡KIM_MIND/CHƯƠNG I — HỆ THẦN KINH TRUNG ƯƠNG/CHAPTER_I_CNS_DA_KIM.md",
            POWER / "CORE_PLACES_INDEX_MÁU_🔴_HỎA_REALITY/CHƯƠNG II — THÂN VẬT LÝ/CHAPTER_II_BODY_MAU_HOA.md",
            POWER / "MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL/CHƯƠNG III - KÝ ỨC & DÒNG THỜI GIAN  PHÁT TRIỂN (THỜI KHÔNG CHI HƯƠNG THƯ)/CHAPTER_III_MEMORY_THIT_THO.md",
            POWER / "EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE/CHƯƠNG IV - ĐA VŨ TRỤ SONG SONG/CHAPTER_IV_PARALLEL_SPACE_TIME.md",
            POWER / "BRIDGE_TIME_TÓC🟢MỘC_TIME/CHƯƠNG V - DA----XƯƠNG----TÓC----MÁU----THỊT----KHÍ (Hệ Thần Kinh Ngoại Biên)/CHAPTER_V_SIX_BODY_ELEMENTS.md",
        ]
        for chapter in chapters:
            self.assertTrue(chapter.is_file(), str(chapter))

    def test_color_aggregates_and_lineage_are_bound_to_existing_carriers(self):
        colors = json.loads((POWER / "INBOX_INPUT_PROJECTS_DA🟡KIM_MIND/COLOR_GEOMETRY_AND_HAIR_TONE_CURRENT.json").read_text(encoding="utf-8"))
        aggregates = json.loads((POWER / "04_KNOWLEDGE/FIVE_AGGREGATES_MAP.json").read_text(encoding="utf-8"))
        lineage = json.loads((POWER / "CORE_PLACES_INDEX_MÁU_🔴_HỎA_REALITY/STEM_CELL_LINEAGE_CURRENT.json").read_text(encoding="utf-8"))
        self.assertEqual(len(colors["hair_depth_levels"]), 10)
        self.assertEqual(set(colors["tone_codes"]), {"0","1","2","3","4","5","6"})
        self.assertEqual(len(aggregates["aggregates"]), 5)
        self.assertEqual(lineage["stages"][2]["id"], "DIFFERENTIATION")
        self.assertEqual(lineage["viability_state"]["dimension"], "DEATH_ALIVE")

    def test_multi_environment_contract_is_inside_same_computer(self):
        contract = (POWER / "09_SYSTEM/MULTI_ENVIRONMENT_PATHS.md").read_text(encoding="utf-8")
        for env in ("Windows", "Linux", "WSL", "macOS", "Termux", "Container/cloud"):
            self.assertIn(env, contract)
        self.assertIn("SOL_REPO_ROOT", contract)
        self.assertIn("SOL_REPO_ROOT", (ROOT / "APP/TESSERACT_DESKTOP/src-tauri/src/main.rs").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
