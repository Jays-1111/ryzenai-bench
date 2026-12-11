import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.components import (
    build_sdk_component_layout,
    import_sdk_components,
    resolve_sdk_dir,
)
from rai_bench.real_171 import build_default_sdk_manifest


class ComponentStoreTests(unittest.TestCase):
    def test_build_sdk_component_layout_uses_project_local_versioned_path(self):
        layout = build_sdk_component_layout(Path("project"), "1.7.1")

        self.assertEqual(layout.sdk_dir, Path("project/components/ryzenai/1.7.1/sdk"))
        self.assertEqual(layout.manifest_path, Path("project/components/ryzenai/1.7.1/component_manifest.json"))

    def test_import_sdk_components_copies_selected_dirs_and_writes_manifest(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            (source / "LLM" / "example").mkdir(parents=True)
            (source / "quicktest").mkdir()
            (source / "deployment").mkdir()
            (source / "LLM" / "example" / "model_chat.py").write_text("# chat", encoding="utf-8")
            (source / "quicktest" / "quicktest.py").write_text("# quicktest", encoding="utf-8")
            (source / "deployment" / "runtime.dll").write_text("dll", encoding="utf-8")
            (source / "env.yaml").write_text("name: ryzen-ai-1.7.1", encoding="utf-8")

            layout = import_sdk_components(source, root / "project", "1.7.1", include_deployment=True)

            self.assertTrue((layout.sdk_dir / "LLM" / "example" / "model_chat.py").exists())
            self.assertTrue((layout.sdk_dir / "quicktest" / "quicktest.py").exists())
            self.assertTrue((layout.sdk_dir / "deployment" / "runtime.dll").exists())
            manifest = json.loads(layout.manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["version"], "1.7.1")
            self.assertIn("deployment", manifest["copied_entries"])

    def test_resolve_sdk_dir_prefers_project_component_over_default(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            local_sdk = root / "components" / "ryzenai" / "1.7.1" / "sdk"
            (local_sdk / "LLM" / "example").mkdir(parents=True)

            resolved = resolve_sdk_dir(root, "1.7.1", fallback=Path("C:/Program Files/RyzenAI/1.7.1"))

            self.assertEqual(resolved, local_sdk)

    def test_real_171_manifest_prefers_project_component_dir(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            local_sdk = root / "components" / "ryzenai" / "1.7.1" / "sdk"
            (local_sdk / "LLM" / "example").mkdir(parents=True)

            sdk = build_default_sdk_manifest(project_root=root)

            self.assertEqual(sdk.install_path, str(local_sdk))

    def test_real_171_manifest_uses_absolute_component_dir_for_relative_project_root(self):
        sdk = build_default_sdk_manifest(project_root=".")

        self.assertTrue(Path(sdk.install_path).is_absolute())


if __name__ == "__main__":
    unittest.main()
