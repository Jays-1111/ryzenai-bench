import unittest
import json
import time
import threading
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.config import HostProfile, SdkManifest
from rai_bench.dashboard_server import (
    BatchJobSpec,
    DashboardJobRunner,
    build_compatibility_matrix,
    build_dashboard_suite,
    check_dashboard_environment,
    create_server,
    load_dashboard_models,
    normalize_token_groups,
    parse_model_input,
    resolve_dashboard_model_reference,
    resolve_dashboard_runner,
    _command_script,
)
from rai_bench.execution import CompletedCommand
from rai_bench.model_catalog import build_model_store_path
from rai_bench.storage import ResultRecord, insert_result


class DashboardServerTests(unittest.TestCase):
    def test_command_script_prefers_python_or_exe_entrypoint(self):
        self.assertEqual(_command_script(["python", "rai_bench/model_benchmark_wrapper.py", "-l", "128"]), "rai_bench/model_benchmark_wrapper.py")
        self.assertEqual(_command_script(["C:/sdk/model_benchmark.exe", "-l", "128"]), "C:/sdk/model_benchmark.exe")

    def _write_isolated_sdk_config(self, root: Path, version: str = "1.8.0") -> None:
        config_dir = root / "configs" / "sdk"
        config_dir.mkdir(parents=True)
        payload = {
            "version": version,
            "oga_version": "0.14.0",
            "install_candidates": [f"components/ryzenai/{version}"],
            "conda_env": f"ryzen-ai-{version}",
            "llm_example_dir": "LLM/example",
            "runners": {
                "model_chat": {
                    "path": "LLM/example/model_chat.py",
                    "adapter": "model_chat_v180",
                    "case_types": ["functional"],
                    "modalities": ["text"],
                    "required": True,
                },
                "vlm_run": {
                    "path": "LLM/example/vlm/vlm_run.py",
                    "adapter": "vlm_run_v180",
                    "case_types": ["functional"],
                    "modalities": ["text", "image"],
                    "required": False,
                },
            },
        }
        (config_dir / f"ryzenai-{version}.json").write_text(json.dumps(payload), encoding="utf-8")

    def test_parse_model_input_accepts_repo_id_and_huggingface_url(self):
        self.assertEqual(parse_model_input("amd/Foo"), "amd/Foo")
        self.assertEqual(parse_model_input("https://huggingface.co/amd/Foo"), "amd/Foo")
        self.assertEqual(parse_model_input("https://huggingface.co/amd/Foo/tree/main"), "amd/Foo")
        self.assertEqual(parse_model_input("https://huggingface.co/amd/Foo?x=1"), "amd/Foo")

    def test_normalize_token_groups_dedupes_and_keeps_order(self):
        groups = normalize_token_groups(
            prompt_tokens=128,
            output_tokens=32,
            repeats=1,
            warmups=0,
            token_groups=[
                {"prompt_tokens": 1024, "output_tokens": 128, "repeats": 1, "warmups": 1, "label": "debug"},
                {"prompt_tokens": 1024, "output_tokens": 128, "repeats": 1, "warmups": 1, "label": "dup"},
                {"prompt_tokens": 16000, "output_tokens": 128, "repeats": 3, "warmups": 1, "label": "long-context"},
            ],
        )

        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0].label, "debug")
        self.assertEqual(groups[0].prompt_tokens, 1024)
        self.assertEqual(groups[1].label, "long-context")
        self.assertEqual(groups[1].prompt_tokens, 16000)

    def test_build_dashboard_suite_creates_single_model_cases(self):
        suite = build_dashboard_suite(
            repo_id="amd/Foo",
            runner="model_chat",
            prompt_tokens=128,
            output_tokens=32,
            sdk_version="1.7.1",
        )

        self.assertEqual(suite.name, "dashboard-Foo")
        self.assertEqual(suite.models[0].repo_id, "amd/Foo")
        self.assertEqual(suite.models[0].alias, "Foo")
        self.assertEqual(suite.cases[0].name, "interactive-128-32")
        self.assertEqual(suite.cases[0].runner, "model_chat")

    def test_build_dashboard_suite_preserves_vlm_inputs(self):
        suite = build_dashboard_suite(
            repo_id="amd/Qwen3-VL-4B-Instruct",
            runner="vlm_run",
            prompt_tokens=0,
            output_tokens=64,
            sdk_version="1.8.0",
            prompt_text="Describe this image.",
            image_file="assets/vlm/images/sample.jpg",
        )

        self.assertEqual(suite.sdk_version, "1.8.0")
        self.assertEqual(suite.cases[0].runner, "vlm_run")
        self.assertEqual(suite.cases[0].prompt_text, "Describe this image.")
        self.assertEqual(suite.cases[0].image_file, "assets/vlm/images/sample.jpg")

    def test_build_dashboard_suite_uses_model_benchmark_iteration_defaults(self):
        suite = build_dashboard_suite(
            repo_id="amd/Qwen3-1.7B_rai_1.8.0_npu_16K",
            runner="model_benchmark",
            prompt_tokens=1024,
            output_tokens=128,
            sdk_version="1.8.0",
        )

        self.assertEqual(suite.cases[0].prompt_file, "")
        self.assertEqual(suite.cases[0].repeats, 5)
        self.assertEqual(suite.cases[0].warmups, 1)

    def test_build_dashboard_suite_accepts_explicit_benchmark_iterations(self):
        suite = build_dashboard_suite(
            repo_id="amd/Qwen3-1.7B_rai_1.8.0_npu_16K",
            runner="model_benchmark",
            prompt_tokens=128,
            output_tokens=128,
            sdk_version="1.8.0",
            repeats=1,
            warmups=0,
        )

        self.assertEqual(suite.cases[0].repeats, 1)
        self.assertEqual(suite.cases[0].warmups, 0)

    def test_resolve_dashboard_runner_uses_catalog_model_capabilities(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            catalog_path = root / "models" / "ryzenai" / "1.8.0" / "catalog.json"
            catalog_path.parent.mkdir(parents=True)
            catalog_path.write_text(
                json.dumps(
                    {
                        "models": [
                            {
                                "repo_id": "amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K",
                                "supported_runners": ["vlm_run", "vlm_benchmark"],
                            },
                            {
                                "repo_id": "amd/Qwen2.5_3B_Instruct_rai_1.8.0_npu_4K",
                                "supported_runners": ["model_chat", "model_benchmark"],
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                resolve_dashboard_runner(root, "1.8.0", "amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K", "auto_functional"),
                "vlm_run",
            )
            self.assertEqual(
                resolve_dashboard_runner(root, "1.8.0", "amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K", "auto_performance"),
                "vlm_benchmark",
            )
            self.assertEqual(
                resolve_dashboard_runner(root, "1.8.0", "amd/Qwen2.5_3B_Instruct_rai_1.8.0_npu_4K", "auto_performance"),
                "model_benchmark",
            )

    def test_resolve_dashboard_model_reference_accepts_downloaded_local_dir(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            model_dir = root / "models" / "ryzenai" / "1.8.0" / "amd__Qwen3-1.7B_rai_1.8.0_npu_16K"
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text(json.dumps({"model": {}}), encoding="utf-8")
            catalog_path = root / "models" / "ryzenai" / "1.8.0" / "catalog.json"
            catalog_path.write_text(
                json.dumps(
                    {
                        "models": [
                            {
                                "repo_id": "amd/Qwen3-1.7B_rai_1.8.0_npu_16K",
                                "local_dir": "models/ryzenai/1.8.0/amd__Qwen3-1.7B_rai_1.8.0_npu_16K",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            reference = resolve_dashboard_model_reference(root, "1.8.0", str(model_dir))

            self.assertEqual(reference.repo_id, "amd/Qwen3-1.7B_rai_1.8.0_npu_16K")
            self.assertEqual(Path(reference.local_dir or ""), model_dir.resolve())

    def test_check_dashboard_environment_blocks_unsupported_host(self):
        with TemporaryDirectory() as temp_dir:
            sdk_dir = Path(temp_dir) / "sdk"
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )

            result = check_dashboard_environment(
                project_root=Path(temp_dir),
                sdk=sdk,
                host=HostProfile(name="bad", os_family="windows", apu_type="PHX/HPT"),
            )

            self.assertFalse(result["ready"])
            self.assertIn("host_profile", result["blockers"])

    def test_check_dashboard_environment_requires_only_selected_runner(self):
        with TemporaryDirectory() as temp_dir:
            sdk_dir = Path(temp_dir) / "sdk"
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={
                    "model_chat": "LLM/example/model_chat.py",
                    "model_benchmark": "LLM/example/model_benchmark.exe",
                },
            )

            result = check_dashboard_environment(
                project_root=Path(temp_dir),
                sdk=sdk,
                host=HostProfile(name="stx", os_family="windows", apu_type="STX"),
                runner="model_chat",
            )

            self.assertTrue(result["ready"])
            self.assertNotIn("runner:model_benchmark", result["blockers"])

    def test_job_runner_records_status_and_results_with_injected_executor(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "sdk"
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(root, "1.7.1", repo_id)
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )

            def fake_executor(command, timeout):
                return CompletedCommand(
                    return_code=0,
                    stdout=(
                        "Prompt length: 128, New tokens: 32, Time to first: 0.5s, "
                        "Prompt tokens per second: 300 tps, New tokens per second: 25 tps\n"
                    ),
                    stderr="",
                    elapsed_ms=2500.0,
                    peak_working_set_mb=2048.0,
                )

            runner = DashboardJobRunner(
                project_root=root,
                output_root=root / "out",
                sdk=sdk,
                host=HostProfile(name="stx", os_family="windows", apu_type="STX"),
                executor=fake_executor,
            )

            job = runner.run_once(
                model_input=repo_id,
                runner="model_chat",
                prompt_tokens=128,
                output_tokens=32,
            )

            self.assertEqual(job["status"], "completed")
            self.assertEqual(job["records"][0]["status"], "pass")
            self.assertTrue(job["events"])

    def test_job_runner_cancel_marks_running_job_for_cancellation(self):
        with TemporaryDirectory() as temp_dir:
            runner = DashboardJobRunner(project_root=Path(temp_dir), output_root=Path(temp_dir) / "out")
            job = runner._create_job("amd/Foo", "model_chat", 128, 32, "1.8.0")
            runner._set_status(job.job_id, "running", "running benchmark")

            cancelled = runner.cancel(job.job_id)

            self.assertTrue(cancelled["cancel_requested"])
            self.assertEqual(cancelled["status"], "cancelling")

    def test_job_runner_writes_structured_event_log(self):
        with TemporaryDirectory() as temp_dir:
            output_root = Path(temp_dir) / "out"
            runner = DashboardJobRunner(project_root=Path(temp_dir), output_root=output_root)
            job = runner._create_job("amd/Foo", "model_chat", 128, 32, "1.8.0")
            runner._set_status(job.job_id, "running", "running benchmark")

            event_log = output_root / "events" / "dashboard.jsonl"
            events = [json.loads(line) for line in event_log.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(events[0]["event_type"], "job_created")
            self.assertEqual(events[-1]["event_type"], "job_status")
            self.assertEqual(events[-1]["job_id"], job.job_id)

    def test_job_runner_runs_batch_specs_serially(self):
        with TemporaryDirectory() as temp_dir:
            runner = DashboardJobRunner(project_root=Path(temp_dir), output_root=Path(temp_dir) / "out")
            first = runner._create_job("amd/A", "model_benchmark", 1024, 128, "1.8.0")
            second = runner._create_job("amd/B", "model_benchmark", 1024, 128, "1.8.0")
            order = []

            def fake_run_job(job_id, model_input, runner_name, prompt_tokens, output_tokens, sdk_version, prompt_text, image_file, local_dir=None, repeats=None, warmups=None, mode="test"):
                order.append((job_id, model_input, repeats, warmups, mode))

            runner._run_job = fake_run_job  # type: ignore[method-assign]
            runner._run_many_serial(
                [
                    BatchJobSpec(first.job_id, "amd/A", "model_benchmark", 1024, 128, "1.8.0", "", "", None, 1, 1, "test"),
                    BatchJobSpec(second.job_id, "amd/B", "model_benchmark", 1024, 128, "1.8.0", "", "", None, 1, 1, "download"),
                ]
            )

            self.assertEqual(
                order,
                [
                    (first.job_id, "amd/A", 1, 1, "test"),
                    (second.job_id, "amd/B", 1, 1, "download"),
                ],
            )

    def test_job_runner_loads_history_from_sqlite(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            db_path = output_root / "results" / "db" / "rai_bench.sqlite"
            insert_result(
                db_path,
                ResultRecord(
                    run_id="old-run",
                    attempt_id="old-attempt",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Foo",
                    runner="model_chat",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"decode_tps": 25.0, "ttft_ms": 500.0, "total_ms": 2000.0},
                ),
            )

            runner = DashboardJobRunner(project_root=root, output_root=output_root)

            results = runner.list_results()
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["record"]["attempt_id"], "old-attempt")
            self.assertEqual(results[0]["dashboard"]["tokenSpeed"], 25.0)

    def test_job_runner_deletes_history_results(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            db_path = output_root / "results" / "db" / "rai_bench.sqlite"
            insert_result(
                db_path,
                ResultRecord(
                    run_id="old-run",
                    attempt_id="keep-attempt",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Foo",
                    runner="model_chat",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"decode_tps": 25.0},
                ),
            )
            insert_result(
                db_path,
                ResultRecord(
                    run_id="old-run",
                    attempt_id="drop-attempt",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Bar",
                    runner="model_chat",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"decode_tps": 20.0},
                ),
            )
            runner = DashboardJobRunner(project_root=root, output_root=output_root)

            deleted = runner.delete_results(["drop-attempt"])

            self.assertEqual(deleted["deleted_count"], 1)
            remaining = runner.list_results()
            self.assertEqual(len(remaining), 1)
            self.assertEqual(remaining[0]["record"]["attempt_id"], "keep-attempt")

    def test_job_runner_deletes_finished_run_and_process_dirs(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            runner = DashboardJobRunner(project_root=root, output_root=output_root)
            job = runner._create_job("amd/Foo", "model_chat", 128, 32, "1.7.1")
            run_id = f"dashboard-Foo-20260101-120000-{job.job_id[:8]}"
            runner._set_run_id(job.job_id, run_id)
            runner._set_status(job.job_id, "completed", "benchmark finished")

            artifact_dir = output_root / "artifacts" / "logs" / run_id
            artifact_dir.mkdir(parents=True)
            (artifact_dir / "stdout.txt").write_text("ok", encoding="utf-8")
            raw_jsonl = output_root / "results" / "raw" / f"{run_id}.jsonl"
            raw_jsonl.parent.mkdir(parents=True)
            raw_jsonl.write_text("{}\n", encoding="utf-8")
            report = output_root / "reports" / f"{run_id}-dashboard-data.js"
            report.parent.mkdir(parents=True)
            report.write_text("window.DATA=[]", encoding="utf-8")
            flow_log = Path(job.flow_log)
            flow_log.parent.mkdir(parents=True, exist_ok=True)
            flow_log.write_text("flow\n", encoding="utf-8")

            deleted = runner.delete_job(job.job_id)

            self.assertEqual(deleted["deleted_count"], 1)
            self.assertEqual(runner.list_jobs(), [])
            self.assertFalse(artifact_dir.exists())
            self.assertFalse(raw_jsonl.exists())
            self.assertFalse(report.exists())
            self.assertFalse(flow_log.exists())

    def test_job_runner_clear_finished_also_removes_orphan_process_dirs(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            runner = DashboardJobRunner(project_root=root, output_root=output_root)
            job = runner._create_job("amd/Foo", "model_chat", 128, 32, "1.7.1")
            runner._set_run_id(job.job_id, "dashboard-Foo-keep")
            runner._set_status(job.job_id, "completed", "done")
            keep_dir = output_root / "artifacts" / "logs" / "dashboard-Foo-keep"
            keep_dir.mkdir(parents=True)
            orphan_dir = output_root / "artifacts" / "logs" / "dashboard-Old-orphan"
            orphan_dir.mkdir(parents=True)
            (orphan_dir / "stdout.txt").write_text("old", encoding="utf-8")
            orphan_report = output_root / "reports" / "dashboard-Old-orphan-summary.csv"
            orphan_report.parent.mkdir(parents=True)
            orphan_report.write_text("x", encoding="utf-8")

            cleared = runner.clear_finished_jobs()

            self.assertEqual(cleared["deleted_jobs"], 1)
            self.assertEqual(runner.list_jobs(), [])
            self.assertFalse(keep_dir.exists())
            self.assertFalse(orphan_dir.exists())
            self.assertFalse(orphan_report.exists())

    def test_job_runner_clear_all_jobs_removes_active_and_finished(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            runner = DashboardJobRunner(project_root=root, output_root=output_root)
            finished = runner._create_job("amd/Foo", "model_chat", 128, 32, "1.7.1")
            active = runner._create_job("amd/Bar", "model_chat", 128, 32, "1.7.1")
            runner._set_status(finished.job_id, "completed", "done")
            runner._set_status(active.job_id, "running", "running")

            cleared = runner.clear_all_jobs()

            self.assertEqual(cleared["deleted_jobs"], 2)
            self.assertEqual(runner.list_jobs(), [])

    def test_job_runner_download_mode_skips_benchmark_when_model_present(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(root, "1.7.1", repo_id)
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")
            runner = DashboardJobRunner(project_root=root, output_root=root / "out")

            job = runner.run_once(
                model_input=repo_id,
                runner="model_chat",
                prompt_tokens=128,
                output_tokens=32,
                mode="download",
            )

            self.assertEqual(job["mode"], "download")
            self.assertEqual(job["status"], "completed")
            self.assertEqual(Path(job["model_dir"]), model_dir.resolve())
            self.assertEqual(job["records"], [])

    def test_job_runner_test_mode_blocks_when_model_missing(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "sdk"
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )
            runner = DashboardJobRunner(
                project_root=root,
                output_root=root / "out",
                sdk=sdk,
                host=HostProfile(name="stx", os_family="windows", apu_type="STX"),
            )

            job = runner.run_once(
                model_input="amd/Missing",
                runner="model_chat",
                prompt_tokens=128,
                output_tokens=32,
                mode="test",
            )

            self.assertEqual(job["status"], "blocked")
            self.assertIn("model not downloaded", job["events"][-1])

    def test_load_dashboard_models_filters_testable_npu_models(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            catalog_path = root / "models" / "ryzenai" / "1.7.1" / "catalog.json"
            catalog_path.parent.mkdir(parents=True)
            catalog_path.write_text(
                json.dumps(
                    {
                        "models": [
                            {
                                "repo_id": "amd/NPU4K",
                                "collection": "npu_4k",
                                "execution_mode": "npu_full_fusion",
                                "context_limit": 4096,
                                "local_dir": "models/ryzenai/1.7.1/amd__NPU4K",
                            },
                            {
                                "repo_id": "amd/NPU16K",
                                "collection": "npu_16k",
                                "execution_mode": "npu_token_fusion",
                                "context_limit": 16000,
                                "local_dir": "models/ryzenai/1.7.1/amd__NPU16K",
                            },
                            {
                                "repo_id": "amd/LFM2",
                                "collection": "npu_lfm2",
                                "execution_mode": "npu_lfm2",
                                "context_limit": None,
                                "local_dir": "models/ryzenai/1.7.1/amd__LFM2",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            payload = load_dashboard_models(root, prompt_tokens=128, output_tokens=32)

            repo_ids = [item["repo_id"] for item in payload["testable_npu_models"]]
            self.assertEqual(repo_ids, ["amd/NPU4K", "amd/NPU16K"])
            self.assertEqual(payload["groups"]["npu_4k"][0]["repo_id"], "amd/NPU4K")
            self.assertEqual(payload["groups"]["npu_16k"][0]["repo_id"], "amd/NPU16K")

    def test_build_compatibility_matrix_reports_sdk_rows(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._write_isolated_sdk_config(root)

            matrix = build_compatibility_matrix(root)

            self.assertEqual(matrix["rows"][0]["sdk_version"], "1.8.0")
            self.assertIn("runners", matrix["rows"][0])

    def test_job_runner_uses_unique_run_and_attempt_ids_for_repeated_runs(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "sdk"
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(root, "1.7.1", repo_id)
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )
            executor = lambda command, timeout: CompletedCommand(
                return_code=0,
                stdout=(
                    "Prompt length: 128, New tokens: 32, Time to first: 0.5s, "
                    "Prompt tokens per second: 300 tps, New tokens per second: 25 tps\n"
                ),
                stderr="",
                elapsed_ms=2500.0,
            )
            runner = DashboardJobRunner(
                project_root=root,
                output_root=root / "out",
                sdk=sdk,
                host=HostProfile(name="stx", os_family="windows", apu_type="STX"),
                executor=executor,
            )

            first = runner.run_once(repo_id, "model_chat", 128, 32)
            second = runner.run_once(repo_id, "model_chat", 128, 32)

            first_record = first["records"][0]
            second_record = second["records"][0]
            self.assertNotEqual(first_record["run_id"], second_record["run_id"])
            self.assertNotEqual(first_record["attempt_id"], second_record["attempt_id"])

    def test_job_runner_blocks_selected_missing_sdk_version(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._write_isolated_sdk_config(root)
            runner = DashboardJobRunner(
                project_root=root,
                output_root=root / "out",
                host=HostProfile(name="stx", os_family="windows", apu_type="STX"),
            )

            job = runner.run_once("amd/Qwen3-VL-4B-Instruct", "vlm_run", 0, 64, sdk_version="1.8.0")

            self.assertEqual(job["status"], "blocked")
            self.assertIn("sdk_install_path", job["events"][-1])

    def test_http_server_serves_dashboard_page(self):
        with TemporaryDirectory() as temp_dir:
            server = create_server(
                project_root=Path(temp_dir),
                output_root=Path(temp_dir) / "out",
                host="127.0.0.1",
                port=0,
            )
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as response:
                    body = response.read().decode("utf-8")
            finally:
                server.shutdown()
                server.server_close()

            self.assertIn("Live Test Dashboard", body)
            self.assertIn("imageUpload", body)

    def test_http_upload_image_saves_project_asset(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            server = create_server(project_root=root, output_root=root / "out", host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            boundary = "----rai-bench-test"
            body = (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="image"; filename="sample.jpg"\r\n'
                "Content-Type: image/jpeg\r\n"
                "\r\n"
            ).encode("utf-8") + b"fake-jpeg-bytes" + f"\r\n--{boundary}--\r\n".encode("utf-8")
            try:
                port = server.server_address[1]
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/assets/upload",
                    data=body,
                    method="POST",
                    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
                )
                with urllib.request.urlopen(request, timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            saved_path = root / payload["image_file"]
            self.assertEqual(response.status, 201)
            self.assertEqual(payload["filename"], "sample.jpg")
            self.assertEqual(saved_path.read_bytes(), b"fake-jpeg-bytes")

    def test_http_results_api_returns_persisted_history(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            insert_result(
                output_root / "results" / "db" / "rai_bench.sqlite",
                ResultRecord(
                    run_id="old-run",
                    attempt_id="old-attempt",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Foo",
                    runner="model_chat",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"decode_tps": 25.0, "ttft_ms": 500.0, "total_ms": 2000.0},
                ),
            )
            server = create_server(project_root=root, output_root=output_root, host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/results", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            self.assertEqual(payload["results"][0]["record"]["attempt_id"], "old-attempt")
            self.assertEqual(payload["results"][0]["dashboard"]["tokenSpeed"], 25.0)

    def test_http_results_delete_api_removes_selected_records(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            db_path = output_root / "results" / "db" / "rai_bench.sqlite"
            insert_result(
                db_path,
                ResultRecord(
                    run_id="old-run",
                    attempt_id="keep-attempt",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Foo",
                    runner="model_chat",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"decode_tps": 25.0},
                ),
            )
            insert_result(
                db_path,
                ResultRecord(
                    run_id="old-run",
                    attempt_id="drop-attempt",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Bar",
                    runner="model_chat",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"decode_tps": 20.0},
                ),
            )
            server = create_server(project_root=root, output_root=output_root, host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/results/delete",
                    data=json.dumps({"attempt_ids": ["drop-attempt"]}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(request, timeout=5) as response:
                    deleted = json.loads(response.read().decode("utf-8"))
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/results", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            self.assertEqual(deleted["deleted_count"], 1)
            self.assertEqual(len(payload["results"]), 1)
            self.assertEqual(payload["results"][0]["record"]["attempt_id"], "keep-attempt")

    def test_http_export_api_writes_standard_summary_csv(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            insert_result(
                output_root / "results" / "db" / "rai_bench.sqlite",
                ResultRecord(
                    run_id="old-run",
                    attempt_id="old-attempt",
                    status="pass",
                    sdk_version="1.8.0",
                    model_name="amd/Foo_rai_1.8.0_npu_16K",
                    runner="model_benchmark",
                    prompt_tokens=1024,
                    output_tokens=128,
                    metrics={"decode_tps": 25.0, "ttft_ms": 500.0, "total_ms": 2000.0},
                ),
            )
            server = create_server(project_root=root, output_root=output_root, host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/export?record_type=summary&format=csv", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            output_path = Path(payload["path"])
            self.assertEqual(payload["record_count"], 1)
            self.assertEqual(output_path.name, "performance_standard_v1_summary.csv")
            self.assertIn("schema_version,data_source,record_type", output_path.read_text(encoding="utf-8"))

    def test_http_logs_api_returns_flow_log_paths(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            server = create_server(project_root=root, output_root=root / "out", host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/logs", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            self.assertIn("dashboard-flow.log", payload["flow_log"])
            self.assertIn("dashboard.jsonl", payload["event_log"])
            self.assertIn("flow_tail", payload)
            self.assertTrue(payload["features"]["multi_token_groups"])

    def test_http_requests_and_frontend_events_write_flow_log(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output_root = root / "out"
            server = create_server(project_root=root, output_root=output_root, host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/logs", timeout=5):
                    pass
                body = json.dumps({"action": "start_run_clicked", "detail": {"model": "amd/Foo"}}).encode("utf-8")
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/events",
                    data=body,
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(request, timeout=5) as response:
                    self.assertEqual(response.status, 202)
            finally:
                server.shutdown()
                server.server_close()

            flow_log = (output_root / "logs" / "dashboard-flow.log").read_text(encoding="utf-8")
            self.assertIn("http_request", flow_log)
            self.assertIn("frontend_event", flow_log)
            self.assertIn("start_run_clicked", flow_log)
            self.assertNotIn("GET /api/runs", flow_log)

    def test_http_models_api_returns_catalog_models(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            catalog_path = root / "models" / "ryzenai" / "1.7.1" / "catalog.json"
            catalog_path.parent.mkdir(parents=True)
            catalog_path.write_text(
                json.dumps(
                    {
                        "models": [
                            {
                                "repo_id": "amd/NPU4K",
                                "collection": "npu_4k",
                                "execution_mode": "npu_full_fusion",
                                "context_limit": 4096,
                                "local_dir": "models/ryzenai/1.7.1/amd__NPU4K",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            server = create_server(project_root=root, output_root=root / "out", host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/models?prompt_tokens=128&output_tokens=32", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            self.assertEqual(payload["testable_npu_models"][0]["repo_id"], "amd/NPU4K")

    def test_http_models_api_filters_versioned_vlm_catalog(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            catalog_path = root / "models" / "ryzenai" / "1.8.0" / "catalog.json"
            catalog_path.parent.mkdir(parents=True)
            catalog_path.write_text(
                json.dumps(
                    {
                        "models": [
                            {
                                "repo_id": "amd/Qwen3-VL-4B-Instruct",
                                "collection": "vlm_seed",
                                "execution_mode": "npu_token_fusion",
                                "context_limit": 16000,
                                "local_dir": "models/ryzenai/1.8.0/amd__Qwen3-VL-4B-Instruct",
                                "model_type": "vlm",
                                "input_modalities": ["text", "image"],
                                "supported_runners": ["vlm_run"],
                            },
                            {
                                "repo_id": "amd/TextModel",
                                "collection": "hybrid",
                                "execution_mode": "hybrid",
                                "context_limit": 16000,
                                "local_dir": "models/ryzenai/1.8.0/amd__TextModel",
                                "model_type": "llm",
                                "input_modalities": ["text"],
                                "supported_runners": ["model_chat"],
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            server = create_server(project_root=root, output_root=root / "out", host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/models?version=1.8.0&type=vlm", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            self.assertEqual([item["repo_id"] for item in payload["models"]], ["amd/Qwen3-VL-4B-Instruct"])
            self.assertEqual(payload["models"][0]["model_type"], "vlm")

    def test_http_sdks_api_returns_detected_versions(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            server = create_server(project_root=root, output_root=root / "out", host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/sdks", timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            versions = {sdk["sdk_version"] for sdk in payload["sdks"]}
            self.assertIn("1.7.1", versions)
            self.assertIn("1.8.0", versions)

    def test_http_sdk_detail_api_returns_installers(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._write_isolated_sdk_config(root)
            installer_dir = root / "installers" / "ryzenai" / "1.8.0"
            installer_dir.mkdir(parents=True)
            (installer_dir / "RyzenAI-1.8.0.msi").write_text("", encoding="utf-8")
            server = create_server(project_root=root, output_root=root / "out", host="127.0.0.1", port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_address[1]
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/sdks/1.8.0", timeout=5) as response:
                    detail = json.loads(response.read().decode("utf-8"))
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/sdks/1.8.0/installers", timeout=5) as response:
                    installers = json.loads(response.read().decode("utf-8"))
            finally:
                server.shutdown()
                server.server_close()

            self.assertEqual(detail["sdk_version"], "1.8.0")
            self.assertEqual(detail["status"], "missing")
            self.assertEqual(Path(installers["installers"][0]).name, "RyzenAI-1.8.0.msi")

    def test_job_runner_submit_many_creates_jobs_for_each_model(self):
        with TemporaryDirectory() as temp_dir:
            runner = DashboardJobRunner(
                project_root=Path(temp_dir),
                output_root=Path(temp_dir) / "out",
                host=HostProfile(name="bad", os_family="windows", apu_type="PHX/HPT"),
            )

            jobs = runner.submit_many(["amd/A", "amd/B"], runner="model_chat", prompt_tokens=128, output_tokens=32)

            self.assertEqual(len(jobs), 2)
            self.assertEqual({job["repo_id"] for job in jobs}, {"amd/A", "amd/B"})
            deadline = time.time() + 5
            while time.time() < deadline:
                statuses = {job["status"] for job in runner.list_jobs()}
                if statuses <= {"blocked", "failed", "completed", "cancelled"}:
                    break
                time.sleep(0.01)
            self.assertLess(time.time(), deadline)

    def test_job_runner_submit_many_expands_token_groups_model_major(self):
        with TemporaryDirectory() as temp_dir:
            runner = DashboardJobRunner(
                project_root=Path(temp_dir),
                output_root=Path(temp_dir) / "out",
                host=HostProfile(name="bad", os_family="windows", apu_type="PHX/HPT"),
            )
            order: list[tuple[str, int, int]] = []

            def fake_run_job(
                job_id,
                model_input,
                runner_name,
                prompt_tokens,
                output_tokens,
                sdk_version,
                prompt_text,
                image_file,
                local_dir=None,
                repeats=None,
                warmups=None,
                mode="test",
            ):
                order.append((model_input, prompt_tokens, output_tokens))
                runner._set_status(job_id, "completed", "done")

            runner._run_job = fake_run_job  # type: ignore[method-assign]
            jobs = runner.submit_many(
                ["amd/A", "amd/B"],
                runner="model_chat",
                prompt_tokens=128,
                output_tokens=32,
                token_groups=[
                    {"prompt_tokens": 1024, "output_tokens": 128, "repeats": 1, "warmups": 1, "label": "debug"},
                    {"prompt_tokens": 16000, "output_tokens": 128, "repeats": 3, "warmups": 1, "label": "long-context"},
                ],
            )

            self.assertEqual(len(jobs), 4)
            self.assertEqual(
                [(job["repo_id"], job["prompt_tokens"], job["output_tokens"], job["group_label"]) for job in jobs],
                [
                    ("amd/A", 1024, 128, "debug"),
                    ("amd/A", 16000, 128, "long-context"),
                    ("amd/B", 1024, 128, "debug"),
                    ("amd/B", 16000, 128, "long-context"),
                ],
            )
            deadline = time.time() + 5
            while time.time() < deadline and len(order) < 4:
                time.sleep(0.01)
            self.assertEqual(
                order,
                [
                    ("amd/A", 1024, 128),
                    ("amd/A", 16000, 128),
                    ("amd/B", 1024, 128),
                    ("amd/B", 16000, 128),
                ],
            )

    def test_job_runner_multi_group_results_keep_matching_tokens(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sdk_dir = root / "sdk"
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(root, "1.7.1", repo_id)
            (sdk_dir / "LLM" / "example").mkdir(parents=True)
            (sdk_dir / "LLM" / "example" / "model_chat.py").write_text("# script", encoding="utf-8")
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_dir),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )

            def fake_executor(command, timeout):
                return CompletedCommand(
                    return_code=0,
                    stdout=(
                        "Prompt length: 128, New tokens: 32, Time to first: 0.5s, "
                        "Prompt tokens per second: 300 tps, New tokens per second: 25 tps\n"
                    ),
                    stderr="",
                    elapsed_ms=2500.0,
                    peak_working_set_mb=2048.0,
                )

            runner = DashboardJobRunner(
                project_root=root,
                output_root=root / "out",
                sdk=sdk,
                host=HostProfile(name="stx", os_family="windows", apu_type="STX"),
                executor=fake_executor,
            )
            jobs = runner.submit_many(
                [repo_id],
                runner="model_chat",
                prompt_tokens=128,
                output_tokens=32,
                token_groups=[
                    {"prompt_tokens": 128, "output_tokens": 32, "repeats": 1, "warmups": 0, "label": "g1"},
                    {"prompt_tokens": 256, "output_tokens": 64, "repeats": 1, "warmups": 0, "label": "g2"},
                ],
            )
            deadline = time.time() + 10
            while time.time() < deadline:
                statuses = [runner.get_job(job["job_id"])["status"] for job in jobs]
                if all(status in {"completed", "failed", "blocked", "cancelled"} for status in statuses):
                    break
                time.sleep(0.02)
            live = [runner.get_job(job["job_id"]) for job in jobs]
            self.assertEqual([job["status"] for job in live], ["completed", "completed"])
            self.assertEqual(live[0]["records"][0]["prompt_tokens"], 128)
            self.assertEqual(live[0]["records"][0]["output_tokens"], 32)
            self.assertEqual(live[1]["records"][0]["prompt_tokens"], 256)
            self.assertEqual(live[1]["records"][0]["output_tokens"], 64)
            results = runner.list_results()
            shapes = {(row["record"]["prompt_tokens"], row["record"]["output_tokens"]) for row in results}
            self.assertEqual(shapes, {(128, 32), (256, 64)})
            dashboard_shapes = {(row["dashboard"]["prompt"], row["dashboard"]["output"]) for row in results}
            # dashboard prompt/output prefer actual_* metrics when present; still must cover both jobs.
            self.assertEqual(len(dashboard_shapes), 2)


if __name__ == "__main__":
    unittest.main()
