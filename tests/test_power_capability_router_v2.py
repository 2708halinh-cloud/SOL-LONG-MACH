"""Exercises SOL capability-routing choices without pretending connectors executed."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / (
    "CHATGPT_LIBRARY/SOL LONG MẠCH - HẬU THIÊN TĨNH/"
    "OS_WORK/tools/Chuỗi công cụ/_Plugins/Power_Router_V2/power_capability_router.py"
)
spec = importlib.util.spec_from_file_location("power_capability_router_v2", SOURCE)
router = importlib.util.module_from_spec(spec)
spec.loader.exec_module(router)


class PowerCapabilityRouterTests(unittest.TestCase):
    def check_route(self, term, target):
        result = router.route(term, ROOT)
        self.assertIn(target, [x["capability_id"] for x in result["candidates"]])
        self.assertEqual(result["entrypoint"], "_Plugins")
        self.assertEqual(result["return_to"], "_Plugins")
        tools_root = ROOT / router.ROOT_REL
        registry = json.loads((tools_root / router.REGISTRY).read_text(encoding="utf-8"))
        expected_back_edge = (
            (tools_root / router.LEGACY).is_file()
            and (tools_root / registry["prior_router"]).is_file()
        )
        self.assertEqual(result["cycle_closed_by_metadata"], expected_back_edge)
        self.assertEqual(result["back_edge_observed_in_checkout"], expected_back_edge)
        self.assertFalse(result["action_executed"])
        self.assertIsNone(result["provider_receipt"])
        self.assertIsNone(result["readback"])
        self.assertTrue(all(not x["provider_callable_verified_this_run"]
                            for x in result["candidates"]))
        self.assertNotEqual(result["next_action"], "OPEN")

    def test_master_skill(self):
        self.check_route("The Master Flatform tạo Agent Skill", "master-flatform")

    def test_ggdv_template(self):
        self.check_route("GGDV Template Creator provenance", "ggdv-template-creator")

    def test_x_time(self):
        self.check_route("X-TiMe Multi-Agent AI Platform", "x-time-multi-agent")

    def test_generative_ai(self):
        self.check_route("Công cụ AI tạo sinh", "generative-ai")

    def test_azure(self):
        self.check_route("Azure DevOps pipelines", "azure-devops")

    def test_call_tools(self):
        self.check_route("Call_Tools phi năng lực", "call-tools")

    def test_smithery(self):
        self.check_route("smithery.ai MPC toolbox", "smithery-mpc")

    def test_brightdata(self):
        self.check_route("brightdata browser", "brightdata-browser")

    def test_github(self):
        self.check_route("Github sửa repository", "github")

    def test_tomorrow(self):
        self.check_route("Tomorrow.io Weather", "tomorrow-weather")

    def test_storage_sync(self):
        self.check_route("Dropbox đồng bộ ChatGPT Library", "storage-sync")

    def test_router_label_is_legitimate_alias(self):
        self.check_route("bộ định tuyến công cụ", "call-tools")

    def test_route_discovery_does_not_require_a_personal_device(self):
        result = router.route("Github sửa repository", ROOT)
        self.assertFalse(result["execution_device"]["required_for_route_discovery"])
        self.assertFalse(result["execution_device"]["personal_device_used"])
        self.assertEqual(result["required_carriers"], ["INDEPENDENT_PROVIDER"])
        self.assertFalse(result["personal_device_required"])
        candidate = next(x for x in result["candidates"] if x["capability_id"] == "github")
        self.assertEqual(candidate["required_carrier"], "INDEPENDENT_PROVIDER")
        self.assertFalse(candidate["personal_device_required"])

    def test_android_requirement_is_scoped_to_android_intent(self):
        result = router.route("@XIAOMI GHI CHÚ", ROOT)
        candidate = next(x for x in result["candidates"] if x["capability_id"] == "xiaomi-notes-android-intent")
        self.assertEqual(candidate["required_carrier"], "AUTHORIZED_ANDROID_DEVICE")
        self.assertFalse(candidate["personal_device_required"])
        self.assertFalse(result["execution_device"]["required_for_route_discovery"])

    def test_windows_requirement_is_scoped_to_windows_intent(self):
        result = router.route("Remote Desktop Connection RDP", ROOT)
        candidate = next(x for x in result["candidates"] if x["capability_id"] == "remote-desktop-connection-windows")
        self.assertEqual(candidate["required_carrier"], "AUTHORIZED_WINDOWS_HOST")
        self.assertFalse(candidate["personal_device_required"])
        self.assertFalse(result["execution_device"]["required_for_route_discovery"])

    def test_unknown_keeps_concrete_discovery(self):
        item = router.route("Lập danh mục các hiện tượng thiên văn chưa có bộ gọi phù hợp", ROOT)
        self.assertEqual(item["candidates"], [])
        self.assertEqual(item["next_action"], "DISCOVER_SKILLS_AND_PROVIDER_CAPABILITIES")
        self.assertFalse(item["execution_device"]["required_for_route_discovery"])
        self.assertEqual(item["required_carriers"], [])
        self.assertFalse(item["personal_device_required"])
        self.assertEqual(item["return_to"], "_Plugins")
        self.assertEqual(item["never_terminal_label_only"], "OPEN_REQUIRES_NEXT_ACTION")

    def test_portable_library_mirror_never_fakes_back_edge(self):
        # GitHub-only manifest and return pointer may not exist in personal Library.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tools_root = root / router.ROOT_REL
            target = tools_root / router.REGISTRY
            target.parent.mkdir(parents=True)
            current = SOURCE.parent
            shutil.copy2(current / "POWER_CAPABILITY_ROUTES_V2.json", target)
            shutil.copy2(ROOT / router.ROOT_REL / router.SKILL_POLICY,
                         tools_root / router.SKILL_POLICY)
            output = router.route("GGDV Template Creator", root)
            self.assertEqual(output["candidates"][0]["capability_id"], "ggdv-template-creator")
            self.assertEqual(output["return_to"], "_Plugins")
            self.assertFalse(output["back_edge_observed_in_checkout"])
            self.assertFalse(output["cycle_closed_by_metadata"])
            self.assertFalse(output["action_executed"])
            self.assertIsNone(output["provider_receipt"])

    def test_refuse_empty_task(self):
        with self.assertRaises(ValueError):
            router.route("", ROOT)


if __name__ == "__main__":
    unittest.main()
