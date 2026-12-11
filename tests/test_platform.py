import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.platform import normalize_cpu_name, prefix_env_vars, read_cpu_name, select_runtime_python


class RuntimePythonTests(unittest.TestCase):
    def test_existing_conda_python_stays_ahead_of_venv(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            conda_python = root / "envs" / "ryzen-ai-1.8.0" / "python.exe"
            bundled_python = root / "python_env" / "ryzen-ai-1.8.0" / "Scripts" / "python.exe"
            conda_python.parent.mkdir(parents=True)
            bundled_python.parent.mkdir(parents=True)
            conda_python.write_text("", encoding="utf-8")
            bundled_python.write_text("", encoding="utf-8")

            selected = select_runtime_python(conda_python, bundled_python)

            self.assertEqual(selected, conda_python)

    def test_venv_python_is_used_when_conda_env_is_absent(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            conda_python = root / "envs" / "ryzen-ai-1.8.0" / "python.exe"
            bundled_python = root / "python_env" / "ryzen-ai-1.8.0" / "Scripts" / "python.exe"
            bundled_python.parent.mkdir(parents=True)
            bundled_python.write_text("", encoding="utf-8")

            selected = select_runtime_python(conda_python, bundled_python)

            self.assertEqual(selected, bundled_python)

    def test_conda_prefix_keeps_library_path(self):
        prefix = Path("C:/miniconda3/envs/ryzen-ai-1.8.0")

        env = prefix_env_vars(prefix, "ryzen-ai-1.8.0", conda_layout=True)

        self.assertEqual(env["CONDA_PREFIX"], str(prefix))
        self.assertIn(str(prefix / "Library" / "bin"), env["PATH"])
        self.assertEqual(env["PYTHONUTF8"], "1")

    def test_venv_prefix_uses_scripts_directory(self):
        prefix = Path("C:/bench/python_env/ryzen-ai-1.8.0")

        env = prefix_env_vars(prefix, "ryzen-ai-1.8.0", conda_layout=False)

        self.assertEqual(env["CONDA_PREFIX"], str(prefix))
        self.assertTrue(env["PATH"].startswith(str(prefix / "Scripts")))
        self.assertNotIn("Library", env["PATH"].split(str(prefix / "Scripts"))[0])

    def test_normalize_cpu_name_collapses_firmware_padding(self):
        self.assertEqual(normalize_cpu_name("  AMD   Ryzen AI 9 HX 370  "), "AMD Ryzen AI 9 HX 370")

    def test_read_cpu_name_returns_processor_string(self):
        name = read_cpu_name()
        self.assertTrue(name)
        self.assertNotIn("  ", name)
