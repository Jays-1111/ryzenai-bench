import unittest
import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.sdk_manager import detect_sdk, find_installers
from rai_bench.sdk_registry import get_sdk_descriptor


class SdkManagerTests(unittest.TestCase):
    def test_detect_sdk_reports_missing_when_no_install_candidate_exists(self):
        with TemporaryDirectory() as temp_dir:
            descriptor = replace(
                get_sdk_descriptor("1.8.0", Path(temp_dir)),
                install_candidates=("components/ryzenai/1.8.0",),
            )

            snapshot = detect_sdk(Path(temp_dir), descriptor)

            self.assertEqual(snapshot.status, "missing")
            self.assertIn("sdk_install_path", snapshot.blockers)

    def test_detect_sdk_ignores_empty_component_slot(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "components" / "ryzenai" / "1.8.0").mkdir(parents=True)
            descriptor = replace(
                get_sdk_descriptor("1.8.0", root),
                install_candidates=("components/ryzenai/1.8.0",),
            )

            snapshot = detect_sdk(root, descriptor)

            self.assertEqual(snapshot.status, "missing")
            self.assertIsNone(snapshot.install_path)

    def test_detect_sdk_reports_runner_capabilities_for_fake_180_sdk(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "components" / "ryzenai" / "1.8.0"
            (sdk_dir / "LLM" / "example" / "vlm").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# model chat", encoding="utf-8")
            (sdk_dir / "LLM" / "example" / "model_benchmark.exe").write_text("exe", encoding="utf-8")
            (sdk_dir / "LLM" / "example" / "vlm" / "vlm_run.py").write_text("# vlm run", encoding="utf-8")
            descriptor = replace(
                get_sdk_descriptor("1.8.0", root),
                install_candidates=("components/ryzenai/1.8.0",),
            )

            snapshot = detect_sdk(root, descriptor)

            self.assertEqual(snapshot.status, "ready")
            self.assertEqual(snapshot.runners["model_chat"], "ready")
            self.assertEqual(snapshot.runners["vlm_run"], "ready")
            self.assertEqual(snapshot.runners["vlm_benchmark"], "missing")
            self.assertNotIn("runner:vlm_benchmark", snapshot.blockers)

    def test_detect_sdk_uses_component_manifest_sdk_dir(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            component_dir = root / "components" / "ryzenai" / "1.7.1"
            sdk_dir = component_dir / "sdk"
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# model chat", encoding="utf-8")
            (component_dir / "component_manifest.json").write_text(
                json.dumps({"sdk_dir": str(sdk_dir), "version": "1.7.1"}),
                encoding="utf-8",
            )
            descriptor = get_sdk_descriptor("1.7.1", root)

            snapshot = detect_sdk(root, descriptor)

            self.assertEqual(snapshot.status, "ready")
            self.assertEqual(Path(snapshot.install_path), sdk_dir)

    def test_find_installers_returns_msi_and_exe_under_version_dir(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            installer_dir = root / "installers" / "ryzenai" / "1.8.0"
            installer_dir.mkdir(parents=True)
            (installer_dir / "RyzenAI-1.8.0.msi").write_text("", encoding="utf-8")
            (installer_dir / "readme.txt").write_text("", encoding="utf-8")

            installers = find_installers(root, "1.8.0")

            self.assertEqual(tuple(path.name for path in installers), ("RyzenAI-1.8.0.msi",))


if __name__ == "__main__":
    unittest.main()
