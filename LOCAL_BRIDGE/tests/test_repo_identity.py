import json
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_DIR = REPO_ROOT / "LOCAL_BRIDGE" / "runtime" / "ggdv-sensorimotor-motor-bridge" / "server"
sys.path.insert(0, str(SERVER_DIR))
import runtime_core


class RepositoryIdentityTests(unittest.TestCase):
    def test_accepts_canonical_https_origin(self):
        self.assertTrue(runtime_core.is_sol_repo_origin("https://github.com/2708halinh-cloud/SOL-LONG-MACH.git"))

    def test_accepts_canonical_scp_origin(self):
        self.assertTrue(runtime_core.is_sol_repo_origin("git@github.com:2708halinh-cloud/SOL-LONG-MACH.git"))

    def test_accepts_historical_https_origin(self):
        self.assertTrue(runtime_core.is_sol_repo_origin("https://github.com/2708halinh-cloud/Open-ai-bot.git"))

    def test_rejects_a_different_repository(self):
        self.assertFalse(runtime_core.is_sol_repo_origin("https://github.com/2708halinh-cloud/x-time-web.git"))

    def test_bootstrap_and_install_search_both_names(self):
        bootstrap = (REPO_ROOT / "LOCAL_BRIDGE" / "bootstrap_once.ps1").read_text(encoding="utf-8")
        installer = (REPO_ROOT / "LOCAL_BRIDGE" / "install_from_windows.ps1").read_text(encoding="utf-8")
        for source in (bootstrap, installer):
            self.assertIn("SOL-LONG-MACH", source)
            self.assertIn("Open-ai-bot", source)
        self.assertIn("https://github.com/2708halinh-cloud/SOL-LONG-MACH.git", installer)

    def test_autostart_and_selfhosted_workflow_use_canonical_and_legacy_paths(self):
        autostart = (REPO_ROOT / "LOCAL_BRIDGE" / "runtime" / "ggdv-sensorimotor-motor-bridge" / "scripts" / "autostart-sol.ps1").read_text(encoding="utf-8")
        workflow = (REPO_ROOT / ".github" / "workflows" / "local-unify-selfhosted.yml").read_text(encoding="utf-8")
        self.assertIn("SOL-LONG-MACH", autostart)
        self.assertIn("Open-ai-bot", autostart)
        self.assertIn("2708halinh-cloud/SOL-LONG-MACH:LOCAL_BRIDGE/runtime/ggdv-sensorimotor-motor-bridge", workflow)
        self.assertIn("Open-ai-bot", workflow)  # Preserve the historical source alias in the receipt.

    def test_desktop_agent_loader_uses_environment_and_ancestor_discovery(self):
        source = (REPO_ROOT / "APP" / "TESSERACT_DESKTOP" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        self.assertIn('std::env::var("SOL_REPO_ROOT")', source)
        self.assertIn('candidates.push(PathBuf::from(root).join("AGENTS.md"))', source)
        self.assertIn("for ancestor in cwd.ancestors()", source)
        self.assertIn("candidates.push(ancestor.join(\"AGENTS.md\"))", source)

        # Machine-specific drive-letter paths were intentionally removed.
        self.assertNotIn(r"G:\OS_Workspace\SOL-LONG-MACH\AGENTS.md", source)
        self.assertNotIn(r"G:\OS_Workspace\Open-ai-bot\AGENTS.md", source)

    def test_remote_agent_loader_uses_repository_default_branch(self):
        source = (REPO_ROOT / "APP" / "TESSERACT_DESKTOP" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        self.assertIn('https://api.github.com/repos/{repo}', source)
        self.assertIn('metadata["default_branch"]', source)
        self.assertIn('raw.githubusercontent.com/{repo}/{default_branch}', source)


    def test_desktop_current_route_pointer_reaches_input_contract_and_roots_source(self):
        pointer_path = REPO_ROOT / "CONFIG" / "AGENTS_LOAD_ROUTE_CURRENT.json"
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        route_path = REPO_ROOT / pointer["route"]
        self.assertTrue(route_path.is_file())
        route = json.loads(route_path.read_text(encoding="utf-8"))
        self.assertIn("input_ingress_contract", route)
        self.assertIn(
            "CONFIG_SOL/ROOTS_PROVIDER_CARRIERS_CURRENT.json",
            route["required_carriers"],
        )
        self.assertEqual(
            route["conditional_carriers"]["roots_provider"]["required"],
            "CONFIG_SOL/ROOTS_PROVIDER_CARRIERS_CURRENT.json",
        )


if __name__ == "__main__":
    unittest.main()
