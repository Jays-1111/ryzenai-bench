import subprocess
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.config import BenchmarkCase, ModelManifest, SdkManifest
from rai_bench.execution import (
    CompletedCommand,
    execute_benchmark_case,
    persist_attempt,
    run_subprocess_streaming,
    terminate_process_tree,
)
from rai_bench.model_benchmark_wrapper import _copy_file_replace
from rai_bench.runners import CommandSpec
from rai_bench.storage import build_artifact_layout


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.sdk = SdkManifest(
            version="1.7.1",
            install_path="C:/Program Files/RyzenAI/1.7.1",
            conda_env="ryzen-ai-1.7.1",
            oga_version="0.11.2",
            llm_example_dir="LLM/example",
            runners={
                "model_benchmark": "LLM/example/model_benchmark.exe",
                "model_chat": "LLM/example/model_chat.py",
                "vlm_run": "LLM/example/vlm/vlm_run.py",
            },
        )
        self.model = ModelManifest(
            name="smollm-hybrid",
            local_path="D:/models/smollm",
            family="oga",
            execution_mode="hybrid",
            compatible_sdk_versions=("1.7.1",),
            context_length=2048,
        )
        self.case = BenchmarkCase(
            name="real-smoke",
            runner="model_chat",
            prompt_file="C:/Program Files/RyzenAI/1.7.1/LLM/example/amd_genai_prompt.txt",
            prompt_tokens=128,
            output_tokens=32,
            repeats=1,
            warmups=0,
        )

    def test_execute_benchmark_case_uses_injected_executor_and_parses_metrics(self):
        calls = []

        def fake_executor(command, timeout_seconds):
            calls.append((command, timeout_seconds))
            return CompletedCommand(
                return_code=0,
                stdout=(
                    "Time to first token: 800 ms\n"
                    "Prompt tokens per second: 120\n"
                    "Decode tokens per second: 40\n"
                    "Total time: 2.5 s\n"
                ),
                stderr="",
                elapsed_ms=2500.0,
            )

        attempt = execute_benchmark_case(
            self.sdk,
            self.model,
            self.case,
            run_id="run-real",
            attempt_id="attempt-1",
            executor=fake_executor,
            timeout_seconds=60,
        )

        self.assertEqual(attempt.status, "pass")
        self.assertEqual(attempt.metrics["decode_tps"], 40.0)
        self.assertEqual(attempt.metrics["total_ms"], 2500.0)
        self.assertEqual(calls[0][1], 60)

    def test_execute_benchmark_case_records_runtime_error(self):
        def fake_executor(command, timeout_seconds):
            return CompletedCommand(
                return_code=1,
                stdout="",
                stderr="Error: input + output tokens exceed context_length",
                elapsed_ms=100.0,
            )

        attempt = execute_benchmark_case(
            self.sdk,
            self.model,
            self.case,
            run_id="run-real",
            attempt_id="attempt-1",
            executor=fake_executor,
            timeout_seconds=60,
        )

        self.assertEqual(attempt.status, "invalid_context_length")
        self.assertEqual(attempt.metrics["total_ms"], 100.0)

    def test_execute_benchmark_case_adds_static_and_process_metrics(self):
        def fake_executor(command, timeout_seconds):
            return CompletedCommand(
                return_code=0,
                stdout="TPS: 25\n",
                stderr="",
                elapsed_ms=2000.0,
                peak_working_set_mb=2048.0,
                peak_private_bytes_mb=1536.0,
            )

        attempt = execute_benchmark_case(
            self.sdk,
            self.model,
            self.case,
            run_id="run-real",
            attempt_id="attempt-1",
            executor=fake_executor,
            timeout_seconds=60,
        )

        self.assertEqual(attempt.metrics["model_context_length"], 2048.0)
        self.assertIn("model_size_mb", attempt.metrics)
        self.assertEqual(attempt.metrics["peak_working_set_mb"], 2048.0)
        self.assertEqual(attempt.metrics["peak_private_bytes_mb"], 1536.0)

    def test_execute_benchmark_case_preserves_runner_peak_memory_metric(self):
        case = BenchmarkCase(
            name="cpp-bench",
            runner="model_benchmark",
            prompt_file="",
            prompt_tokens=128,
            output_tokens=32,
            repeats=1,
            warmups=0,
        )

        def fake_executor(command, timeout_seconds):
            return CompletedCommand(
                return_code=0,
                stdout="Peak working set size (bytes): 4763164672\n",
                stderr="",
                elapsed_ms=2000.0,
                peak_working_set_mb=128.0,
            )

        attempt = execute_benchmark_case(
            self.sdk,
            self.model,
            case,
            run_id="run-real",
            attempt_id="attempt-1",
            executor=fake_executor,
            timeout_seconds=60,
        )

        self.assertAlmostEqual(attempt.metrics["peak_working_set_mb"], 4542.5078125)

    def test_execute_benchmark_case_parses_vlm_elapsed_time(self):
        case = BenchmarkCase(
            name="vlm",
            runner="vlm_run",
            prompt_file="",
            prompt_tokens=0,
            output_tokens=64,
            repeats=1,
            warmups=0,
            prompt_text="Describe this image.",
            image_file="assets/vlm/images/sample.jpg",
        )

        def fake_executor(command, timeout_seconds):
            return CompletedCommand(
                return_code=0,
                stdout="Output: a cat\nTotal time: 2.5 s\n",
                stderr="",
                elapsed_ms=2600.0,
            )

        attempt = execute_benchmark_case(
            self.sdk,
            self.model,
            case,
            run_id="run-vlm",
            attempt_id="attempt-1",
            executor=fake_executor,
            timeout_seconds=60,
        )

        self.assertEqual(attempt.status, "pass")
        self.assertEqual(attempt.metrics["total_ms"], 2500.0)

    def test_persist_attempt_writes_logs_jsonl_and_sqlite(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            layout = build_artifact_layout(root, "run-real", "attempt-1")
            command = CompletedCommand(return_code=0, stdout="ok", stderr="", elapsed_ms=10.0)
            attempt = execute_benchmark_case(
                self.sdk,
                self.model,
                self.case,
                run_id="run-real",
                attempt_id="attempt-1",
                executor=lambda command_spec, timeout_seconds: command,
                timeout_seconds=60,
            )

            persist_attempt(layout, attempt, command)

            self.assertTrue(layout.raw_jsonl.exists())
            self.assertTrue(layout.sqlite_db.exists())
            self.assertEqual(layout.stdout_log.read_text(encoding="utf-8"), "ok")
            self.assertEqual(layout.stderr_log.read_text(encoding="utf-8"), "")

    def test_terminate_process_tree_stops_child_process(self):
        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            self.assertIsNone(child.poll())
            terminate_process_tree(child)
            self.assertIsNotNone(child.poll())
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)

    def test_run_subprocess_streaming_cancel_kills_running_process(self):
        cancelled = {"value": False}

        def cancel_after_start() -> bool:
            if cancelled["value"]:
                return True
            cancelled["value"] = True
            return True

        started = time.perf_counter()
        result = run_subprocess_streaming(
            CommandSpec(argv=[sys.executable, "-c", "import time; time.sleep(30)"], cwd=None, env={}),
            timeout_seconds=20,
            cancel_callback=cancel_after_start,
        )
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, 10)
        self.assertIn("cancelled by user", result.stderr)

    def test_copy_file_replace_reuses_destination_after_permission_errors(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "src.exe"
            destination = root / "dst.exe"
            source.write_bytes(b"new-binary")
            destination.write_bytes(b"old-binary")
            calls = {"count": 0}
            original_copy2 = __import__("shutil").copy2

            def flaky_copy2(src, dst, *args, **kwargs):
                calls["count"] += 1
                if calls["count"] < 3:
                    raise PermissionError(32, "file in use")
                return original_copy2(src, dst, *args, **kwargs)

            import shutil

            shutil.copy2 = flaky_copy2  # type: ignore[method-assign]
            try:
                _copy_file_replace(source, destination, retries=5)
            finally:
                shutil.copy2 = original_copy2  # type: ignore[method-assign]

            self.assertEqual(destination.read_bytes(), b"new-binary")
            self.assertGreaterEqual(calls["count"], 3)


if __name__ == "__main__":
    unittest.main()
