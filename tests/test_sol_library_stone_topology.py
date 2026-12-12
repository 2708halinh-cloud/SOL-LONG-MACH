"""Prevent unauthorized third SPACE root and broken boot pointers."""
import json
import unittest
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "CHATGPT_LIBRARY" / "SOL LONG MẠCH - HẬU THIÊN TĨNH"
CORE = LIB / "COMPUTER_KHÍ💜BRAIN_OS_POWER"
SPACE = CORE / "EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE"

class LibraryStoneTopologyTests(unittest.TestCase):
    def test_two_github_library_roots(self):
        # BRAIN_WAVE_LOGS is an existing, explicitly named log carrier, not a
        # third SPACE root. Preserve it while guarding the canonical two roots.
        roots = {p.name for p in LIB.iterdir() if p.is_dir()}
        canonical = {"COMPUTER_KHÍ💜BRAIN_OS_POWER", "OS_WORK"}
        allowed_log_roots = {"BRAIN_WAVE_LOGS"}
        allowed_logical_roots = {"Tools"}
        self.assertTrue(canonical.issubset(roots), roots)
        self.assertLessEqual(roots, canonical | allowed_log_roots | allowed_logical_roots)
        self.assertFalse((LIB / "SPACE_STONE_WORKSPACE").exists())
        if "BRAIN_WAVE_LOGS" in roots:
            self.assertTrue((LIB / "BRAIN_WAVE_LOGS" / "README_TOKEN_OBSERVABILITY.md").is_file())

    def test_no_case_insensitive_tracked_path_collisions(self):
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        paths = [p for p in result.stdout.decode("utf-8").split("\\0") if p]
        seen = {}
        collisions = []
        for path in paths:
            key = path.casefold()
            previous = seen.get(key)
            if previous is not None and previous != path:
                collisions.append((previous, path))
            else:
                seen[key] = path
        self.assertEqual(
            collisions,
            [],
            "Case-insensitive path collisions break Windows checkouts",
        )

    def test_tools_logical_mount_facade(self):
        tools_root = LIB / "Tools"
        self.assertTrue(tools_root.is_dir())
        readme_path = tools_root / "README.md"
        self.assertTrue(readme_path.is_file())
        contract = readme_path.read_text(encoding="utf-8")
        self.assertIn("MOUNT_POINT_SPEC / HARD_LOCK", contract)
        self.assertIn("logical root of the operational toolchain", contract)
        self.assertIn("OS_WORK/tools/", contract)
        self.assertTrue((LIB / "OS_WORK" / "tools").is_dir())
        for namespace in ("_Plugins", "_skills", "_Mcp", "_Trình duyệt"):
            self.assertTrue((tools_root / namespace / "README.md").is_file(), namespace)

    def test_computer_five_stones_and_one_agents(self):
        self.assertEqual({p.name for p in CORE.iterdir()},
            {"AGENTS.md", "BRIDGE_TIME_TÓC🟢MỘC_TIME",
             "CORE_PLACES_INDEX_MÁU_🔴_HỎA_REALITY",
             "EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE",
             "INBOX_INPUT_PROJECTS_DA🟡KIM_MIND",
             "MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL"})

    def test_memory_archive_has_no_parallel_root_and_routes_to_existing_executors(self):
        # An archive created at repository root repeats the exact structural
        # error observed on 2026-10-20, even when its script itself is valid.
        root_aliases = [p.name for p in ROOT.iterdir()
                        if p.is_dir() and p.name.casefold().startswith(("memory_achive", "memory_archive"))]
        self.assertEqual(root_aliases, [], "Do not create a second memory archive at repo root")
        soul = CORE / "MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL"
        reg = json.loads((soul / "FORMAT_REGISTRY.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["canonical_branch"], soul.relative_to(ROOT).as_posix())
        for key in ("executor", "inspect_readonly_companion"):
            path = ROOT / reg[key]
            self.assertTrue(path.is_file(), "Broken archive tool pointer: " + key)
            self.assertEqual(path.parent, LIB / "OS_WORK" / ".sandbox-bin")
        for format_name in ("ALL", "7Z", "BZ2", "GZ", "JAR", "LR", "RAR", "TAR", "XZ", "ZIP"):
            self.assertTrue((soul / format_name).is_dir(), format_name)

    def test_all_eight_moved_space_files(self):
        names = ["README.md","RESET_REENTRY_EVIDENCE_GATE_20261016.md","SOL_TOPOLOGY_PLANETS_SPACES_PATHS_SURFACES_POINTS_CARRIERS_5D_20261016.md","SPACE_MAP.json","SPACE_STONE_DROPBOX_SPACE_2026-10-16_04.md","SPACE_STONE_GITHUB_SPACE_2026-10-16_03.md","SPACE_STONE_GOOGLE_CLOUD_SPACE_2026-10-16_05.md","SPACE_STONE_WORKSPACE.code-workspace"]
        for name in names:
            self.assertTrue((SPACE / name).is_file(), name)
        data = json.loads((SPACE / "SPACE_MAP.json").read_text(encoding="utf-8"))
        self.assertEqual(data["workspace_folder"], SPACE.relative_to(ROOT).as_posix())
        self.assertIn("SPACE_STONE_WORKSPACE", data["legacy_workspace_folder"])

    def test_boot_and_time_do_not_route_to_deleted_space_root(self):
        boot = (ROOT / "runtime" / "tesseract_agent_boot.py").read_text(encoding="utf-8")
        time = (CORE / "BRIDGE_TIME_TÓC🟢MỘC_TIME" / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("HẬU THIÊN TĨNH/SPACE_STONE_WORKSPACE/",boot)
        self.assertIn("EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE/SOL_TOPOLOGY_PLANETS",boot)
        self.assertIn("../EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE/",time)

if __name__ == "__main__":
    unittest.main()
