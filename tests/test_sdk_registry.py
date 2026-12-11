import unittest
from pathlib import Path

from rai_bench.sdk_registry import get_sdk_descriptor, load_sdk_registry


class SdkRegistryTests(unittest.TestCase):
    def test_loads_builtin_171_and_180_descriptors(self):
        registry = load_sdk_registry(Path("."))

        self.assertIn("1.7.1", registry)
        self.assertIn("1.8.0", registry)
        self.assertIn("1.9.0", registry)
        self.assertEqual(registry["1.7.1"].oga_version, "0.11.2")
        self.assertEqual(registry["1.8.0"].oga_version, "0.14.0")
        self.assertEqual(registry["1.9.0"].oga_version, "0.18.0")
        self.assertIn("npu", registry["1.9.0"].collections)

    def test_180_descriptor_declares_vlm_runners(self):
        descriptor = get_sdk_descriptor("1.8.0", Path("."))

        self.assertIn("vlm_run", descriptor.runners)
        self.assertIn("text", descriptor.runners["vlm_run"].modalities)
        self.assertIn("image", descriptor.runners["vlm_run"].modalities)
        self.assertIn("functional", descriptor.runners["vlm_run"].case_types)

    def test_190_descriptor_declares_vlm_and_benchmark_runners(self):
        descriptor = get_sdk_descriptor("1.9.0", Path("."))

        self.assertIn("model_benchmark", descriptor.runners)
        self.assertIn("vlm_benchmark", descriptor.runners)
        self.assertEqual(descriptor.conda_env, "ryzen-ai-1.9.0")
        self.assertIn("C:/Program Files/RyzenAI/1.9.0", descriptor.install_candidates)


if __name__ == "__main__":
    unittest.main()
