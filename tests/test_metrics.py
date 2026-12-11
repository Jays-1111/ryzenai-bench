import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.config import ModelManifest
from rai_bench.metrics import collect_static_model_metrics, directory_size_mb


class MetricsTests(unittest.TestCase):
    def test_directory_size_mb_sums_files_recursively(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "a.bin").write_bytes(b"a" * 1024 * 1024)
            nested = root / "nested"
            nested.mkdir()
            (nested / "b.bin").write_bytes(b"b" * 512 * 1024)

            self.assertEqual(directory_size_mb(root), 1.5)

    def test_collect_static_model_metrics_includes_size_and_context(self):
        with TemporaryDirectory() as temp_dir:
            model_dir = Path(temp_dir)
            (model_dir / "weights.bin").write_bytes(b"x" * 1024)
            model = ModelManifest(
                name="model",
                local_path=str(model_dir),
                family="oga",
                execution_mode="hybrid",
                compatible_sdk_versions=("1.7.1",),
                context_length=16000,
            )

            metrics = collect_static_model_metrics(model)

            self.assertEqual(metrics["model_context_length"], 16000)
            self.assertGreater(metrics["model_size_mb"], 0)


if __name__ == "__main__":
    unittest.main()
