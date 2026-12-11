import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.batch_171 import (
    _clamp_case_to_model_context,
    _concise_runner_stream_filter,
    _effective_case,
    expand_suite_attempts,
    load_suite_config,
    prepare_model_runtime_config,
    render_suite_summary_csv,
    resolve_suite_model_dir,
    resolve_conda_python,
    run_suite,
    write_suite_dashboard_export,
)
from rai_bench.config import BenchmarkCase, HostProfile, SdkManifest
from rai_bench.execution import CompletedCommand
from rai_bench.model_catalog import build_model_store_path
from rai_bench.storage import ResultRecord


class BatchSuiteTests(unittest.TestCase):
    def test_clamp_case_to_model_context_reserves_headroom_for_input_shape(self):
        case = BenchmarkCase(
            name="bench",
            runner="model_benchmark",
            prompt_file="",
            prompt_tokens=4096,
            output_tokens=128,
            repeats=1,
            warmups=0,
        )
        clamped = _clamp_case_to_model_context(case, 4096)
        self.assertEqual(clamped.prompt_tokens, 3967)
        self.assertEqual(clamped.output_tokens, 128)
        self.assertEqual(_clamp_case_to_model_context(case, 131072).prompt_tokens, 4096)

    def test_effective_case_keeps_model_benchmark_synthetic_prompt_length(self):
        sdk = SdkManifest(
            version="1.8.0",
            install_path="C:/sdk",
            conda_env="ryzen-ai-1.8.0",
            oga_version="0.14.0",
            llm_example_dir="LLM/example",
            runners={},
        )
        case = BenchmarkCase(
            name="bench",
            runner="model_benchmark",
            prompt_file="",
            prompt_tokens=64,
            output_tokens=64,
            repeats=1,
            warmups=0,
        )

        effective = _effective_case(case, sdk)

        self.assertEqual(effective.prompt_file, "")
        self.assertEqual(effective.prompt_tokens, 64)

    def test_effective_case_adds_prompt_file_for_171_model_benchmark(self):
        sdk = SdkManifest(
            version="1.7.1",
            install_path="C:/sdk",
            conda_env="ryzen-ai-1.7.1",
            oga_version="0.11.2",
            llm_example_dir="LLM/example",
            runners={},
        )
        case = BenchmarkCase(
            name="bench",
            runner="model_benchmark",
            prompt_file="",
            prompt_tokens=1024,
            output_tokens=128,
            repeats=1,
            warmups=1,
        )

        effective = _effective_case(case, sdk)

        self.assertEqual(Path(effective.prompt_file), Path("C:/sdk/LLM/example/amd_genai_prompt.txt"))
        self.assertEqual(effective.prompt_tokens, 1024)

    def test_effective_case_adds_default_prompt_file_for_model_chat(self):
        sdk = SdkManifest(
            version="1.8.0",
            install_path="C:/sdk",
            conda_env="ryzen-ai-1.8.0",
            oga_version="0.14.0",
            llm_example_dir="LLM/example",
            runners={},
        )
        case = BenchmarkCase(
            name="chat",
            runner="model_chat",
            prompt_file="",
            prompt_tokens=64,
            output_tokens=64,
            repeats=1,
            warmups=0,
        )

        effective = _effective_case(case, sdk)

        self.assertEqual(Path(effective.prompt_file), Path("C:/sdk/LLM/example/amd_genai_prompt.txt"))

    def test_concise_runner_stream_filter_hides_generated_text_and_repeated_warnings(self):
        self.assertIsNone(_concise_runner_stream_filter("stdout", "Output: <think> gibberish\n"))
        self.assertIsNone(
            _concise_runner_stream_filter(
                "stderr",
                "DEPRECATED session option was used (config_entries): use 'session_options' directly instead.\n",
            )
        )
        self.assertIsNone(
            _concise_runner_stream_filter(
                "stderr",
                "\x1b[1;31m2026-07-08 [E:onnxruntime] Exception during initialization: "
                "Readfile from prefill.bin failed: 6\x1b[m\n",
            )
        )
        self.assertEqual(
            _concise_runner_stream_filter(
                "stdout",
                "Prompt length: 136, New tokens: 32, Time to first: 0.35s, "
                "Prompt tokens per second: 389.35 tps, New tokens per second: 26.05 tps\n",
            ),
            "Prompt length: 136, New tokens: 32, Time to first: 0.35s, "
            "Prompt tokens per second: 389.35 tps, New tokens per second: 26.05 tps\n",
        )
        self.assertEqual(
            _concise_runner_stream_filter(
                "stderr",
                "\x1b[1;31mRuntimeError: Exception during initialization: Readfile from prefill.bin failed: 6\x1b[m\n",
            ),
            "RuntimeError: Exception during initialization: Readfile from prefill.bin failed: 6\n",
        )

    def test_load_suite_config_reads_models_and_cases(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "suite.json"
            config_path.write_text(
                json.dumps(
                    {
                        "name": "qwen-smoke",
                        "sdk_version": "1.7.1",
                        "auto_download": True,
                        "models": [
                            {
                                "repo_id": "amd/Qwen3-1.7B-awq-quant-onnx-hybrid",
                                "alias": "qwen3-1.7b-hybrid",
                            }
                        ],
                        "cases": [
                            {
                                "name": "short-128-32",
                                "runner": "model_benchmark",
                                "prompt_tokens": 128,
                                "output_tokens": 32,
                                "repeats": 1,
                                "warmups": 0,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            suite = load_suite_config(config_path)

            self.assertEqual(suite.name, "qwen-smoke")
            self.assertEqual(suite.models[0].alias, "qwen3-1.7b-hybrid")
            self.assertEqual(suite.cases[0].prompt_tokens, 128)

    def test_qwen_smoke_suite_uses_171_qwen25_npu_model(self):
        suite = load_suite_config(Path("configs/suites/qwen-smoke.json"))

        qwen25_npu = next(model for model in suite.models if model.alias == "qwen2.5-3b-npu")
        self.assertEqual(qwen25_npu.repo_id, "amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K")

    def test_expand_suite_attempts_supports_model_filter(self):
        suite = load_suite_config(
            {
                "name": "qwen-smoke",
                "sdk_version": "1.7.1",
                "models": [
                    {"repo_id": "amd/A", "alias": "a"},
                    {"repo_id": "amd/B", "alias": "b"},
                ],
                "cases": [
                    {
                        "name": "short",
                        "runner": "model_benchmark",
                        "prompt_tokens": 128,
                        "output_tokens": 32,
                        "repeats": 1,
                        "warmups": 0,
                    }
                ],
            }
        )

        attempts = expand_suite_attempts(suite, only_models=("b",))

        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].model.alias, "b")
        self.assertEqual(attempts[0].attempt_id, "b-short")

    def test_write_suite_dashboard_export_writes_dashboard_js(self):
        with TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "dashboard-data.js"
            write_suite_dashboard_export(
                output,
                [
                    ResultRecord(
                        run_id="run",
                        attempt_id="a",
                        status="pass",
                        sdk_version="1.7.1",
                        model_name="Qwen2.5-3B-Instruct-onnx-ryzenai-npu",
                        runner="model_benchmark",
                        prompt_tokens=128,
                        output_tokens=32,
                        metrics={
                            "ttft_ms": 500.0,
                            "tokens_per_sec": 20.0,
                            "total_ms": 1800.0,
                            "peak_working_set_mb": 4096.0,
                        },
                    )
                ],
            )

            text = output.read_text(encoding="utf-8")
            self.assertIn("LLM_DATA", text)
            self.assertIn("Qwen2.5-3B-Instruct", text)

    def test_resolve_suite_model_dir_prefers_existing_project_store(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            repo_id = "amd/Qwen3-1.7B-awq-quant-onnx-hybrid"
            model_dir = build_model_store_path(project_root, "1.7.1", repo_id)
            model_dir.mkdir(parents=True)

            resolved = resolve_suite_model_dir(project_root, "1.7.1", repo_id, auto_download=False)

            self.assertEqual(resolved, model_dir)

    def test_resolve_suite_model_dir_redownloads_incomplete_existing_dir(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(project_root, "1.7.1", repo_id)
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text(
                json.dumps({"model": {"decoder": {"filename": "model.onnx"}}}),
                encoding="utf-8",
            )
            calls = []

            def fake_downloader(repo_id, project_root, version, force_download=False):
                calls.append((repo_id, project_root, version))
                (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")
                return model_dir

            resolved = resolve_suite_model_dir(
                project_root,
                "1.7.1",
                repo_id,
                auto_download=True,
                downloader=fake_downloader,
            )

            self.assertEqual(resolved, model_dir)
            self.assertEqual(calls, [(repo_id, project_root, "1.7.1")])

    def test_resolve_suite_model_dir_redownloads_small_onnx_without_data_file(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(project_root, "1.7.1", repo_id)
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text(
                json.dumps({"model": {"decoder": {"filename": "model.onnx"}}}),
                encoding="utf-8",
            )
            (model_dir / "model.onnx").write_text("tiny", encoding="utf-8")
            calls = []

            def fake_downloader(repo_id, project_root, version, force_download=False):
                calls.append(force_download)
                (model_dir / "model.onnx.data").write_text("data", encoding="utf-8")
                return model_dir

            resolved = resolve_suite_model_dir(
                project_root,
                "1.7.1",
                repo_id,
                auto_download=True,
                downloader=fake_downloader,
            )

            self.assertEqual(resolved, model_dir.resolve())
            self.assertEqual(calls, [True])

    def test_resolve_suite_model_dir_accepts_required_decoder_and_external_data(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            repo_id = "amd/Foo"
            model_dir = build_model_store_path(project_root, "1.7.1", repo_id)
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text(
                json.dumps(
                    {
                        "model": {
                            "decoder": {
                                "filename": "model.onnx",
                                "session_options": {"external_data_file": "model.pb.bin"},
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            (model_dir / "model.onnx").write_text("onnx", encoding="utf-8")
            (model_dir / "model.pb.bin").write_text("bin", encoding="utf-8")

            resolved = resolve_suite_model_dir(project_root, "1.7.1", repo_id, auto_download=False)

            self.assertEqual(resolved, model_dir.resolve())

    def test_resolve_suite_model_dir_redownloads_external_data_with_missing_nested_bin(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            repo_id = "amd/Qwen-NPU"
            model_dir = build_model_store_path(project_root, "1.7.1", repo_id)
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text(
                json.dumps(
                    {
                        "model": {
                            "decoder": {
                                "filename": "fusion.onnx",
                                "session_options": {"external_data_file": "prefill.pb.bin"},
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            (model_dir / "fusion.onnx").write_text("onnx", encoding="utf-8")
            (model_dir / "fusion.onnx.data").write_bytes(b"fusion-data")
            (model_dir / "prefill.pb.bin").write_bytes(b"metadata location prefill.bin")
            calls = []

            def fake_downloader(repo_id, project_root, version, force_download=False):
                calls.append(force_download)
                (model_dir / "prefill.bin").write_bytes(b"weights")
                return model_dir

            resolved = resolve_suite_model_dir(
                project_root,
                "1.7.1",
                repo_id,
                auto_download=True,
                downloader=fake_downloader,
            )

            self.assertEqual(resolved, model_dir.resolve())
            self.assertEqual(calls, [True])

    def test_prepare_model_runtime_config_rewrites_custom_ops_to_sdk_deployment(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            model_dir = root / "model"
            deployment_dir = root / "sdk" / "deployment"
            model_dir.mkdir()
            deployment_dir.mkdir(parents=True)
            (deployment_dir / "onnx_custom_ops.dll").write_text("dll", encoding="utf-8")
            config_path = model_dir / "genai_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "model": {
                            "decoder": {
                                "session_options": {"custom_ops_library": "onnx_custom_ops.dll"}
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(root / "sdk"),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )

            prepare_model_runtime_config(model_dir, sdk)

            config = json.loads(config_path.read_text(encoding="utf-8"))
            custom_ops = config["model"]["decoder"]["session_options"]["custom_ops_library"]
            self.assertEqual(custom_ops, str(deployment_dir / "onnx_custom_ops.dll"))

    def test_prepare_model_runtime_config_writes_compatible_chat_template(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            model_dir = root / "model"
            deployment_dir = root / "sdk" / "deployment"
            model_dir.mkdir()
            deployment_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text("{}", encoding="utf-8")
            (model_dir / "tokenizer_config.json").write_text(
                json.dumps(
                    {
                        "chat_template": (
                            "{%- if messages[0].role == 'system' %}"
                            "{{ messages[0].content }}"
                            "{%- endif %}"
                            "{%- for message in messages %}"
                            "{{ message.role }}: {{ message.content }}"
                            "{%- endfor %}"
                        )
                    }
                ),
                encoding="utf-8",
            )
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(root / "sdk"),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_chat": "LLM/example/model_chat.py"},
            )

            prepare_model_runtime_config(model_dir, sdk)

            template = (model_dir / "chat_template.jinja").read_text(encoding="utf-8")
            self.assertIn("messages[0]['role']", template)
            self.assertIn("message['content']", template)

    def test_render_suite_summary_csv_uses_dashboard_field_names(self):
        csv_text = render_suite_summary_csv(
            [
                ResultRecord(
                    run_id="run",
                    attempt_id="a",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid",
                    runner="model_benchmark",
                    prompt_tokens=128,
                    output_tokens=32,
                    metrics={"ttft_ms": 500.0, "tokens_per_sec": 20.0, "total_ms": 1800.0},
                )
            ]
        )

        self.assertIn("model,baseModel,mode,platform,version,prompt,output,ttft,tokenSpeed,e2e,memory,status", csv_text)
        self.assertIn("Qwen3-4B", csv_text)

    def test_run_suite_persists_results_and_dashboard_export(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir) / "project"
            output_root = Path(temp_dir) / "out"
            sdk_root = Path(temp_dir) / "sdk"
            runner = sdk_root / "LLM" / "example" / "model_benchmark.exe"
            runner.parent.mkdir(parents=True)
            runner.write_text("", encoding="utf-8")
            model_dir = project_root / "models" / "ryzenai" / "1.7.1" / "amd__A"
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text('{"model": {"context_length": 16000}}', encoding="utf-8")
            suite = load_suite_config(
                {
                    "name": "suite",
                    "sdk_version": "1.7.1",
                    "auto_download": False,
                    "models": [{"repo_id": "amd/A", "alias": "a", "local_dir": str(model_dir)}],
                    "cases": [
                        {
                            "name": "short",
                            "runner": "model_benchmark",
                            "prompt_tokens": 128,
                            "output_tokens": 32,
                            "repeats": 1,
                            "warmups": 0,
                        }
                    ],
                }
            )
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_root),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_benchmark": "LLM/example/model_benchmark.exe"},
            )

            records = run_suite(
                suite,
                project_root=project_root,
                output_root=output_root,
                sdk=sdk,
                host=HostProfile(name="local", os_family="windows", apu_type="STX"),
                executor=lambda command, timeout: CompletedCommand(
                    return_code=0,
                    stdout="TPS: 20\nTTFT: 500 ms\nTotal latency: 1800 ms\n",
                    stderr="",
                    elapsed_ms=1800.0,
                    peak_working_set_mb=4096.0,
                ),
            )

            self.assertEqual(len(records), 1)
            self.assertTrue((output_root / "results" / "raw" / "suite.jsonl").exists())
            self.assertTrue((output_root / "reports" / "suite-summary.csv").exists())
            self.assertTrue((output_root / "reports" / "suite-dashboard-data.js").exists())

    def test_run_suite_replaces_raw_jsonl_for_same_suite_run(self):
        with TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir) / "project"
            output_root = Path(temp_dir) / "out"
            sdk_root = Path(temp_dir) / "sdk"
            runner = sdk_root / "LLM" / "example" / "model_benchmark.exe"
            runner.parent.mkdir(parents=True)
            runner.write_text("", encoding="utf-8")
            model_dir = project_root / "models" / "ryzenai" / "1.7.1" / "amd__A"
            model_dir.mkdir(parents=True)
            (model_dir / "genai_config.json").write_text('{"model": {"context_length": 16000}}', encoding="utf-8")
            suite = load_suite_config(
                {
                    "name": "suite",
                    "sdk_version": "1.7.1",
                    "auto_download": False,
                    "models": [{"repo_id": "amd/A", "alias": "a", "local_dir": str(model_dir)}],
                    "cases": [
                        {
                            "name": "short",
                            "runner": "model_benchmark",
                            "prompt_tokens": 128,
                            "output_tokens": 32,
                            "repeats": 1,
                            "warmups": 0,
                        }
                    ],
                }
            )
            sdk = SdkManifest(
                version="1.7.1",
                install_path=str(sdk_root),
                conda_env="ryzen-ai-1.7.1",
                oga_version="0.11.2",
                llm_example_dir="LLM/example",
                runners={"model_benchmark": "LLM/example/model_benchmark.exe"},
            )
            executor = lambda command, timeout: CompletedCommand(
                return_code=0,
                stdout="TPS: 20\nTTFT: 500 ms\nTotal latency: 1800 ms\n",
                stderr="",
                elapsed_ms=1800.0,
            )

            run_suite(
                suite,
                project_root=project_root,
                output_root=output_root,
                sdk=sdk,
                host=HostProfile(name="local", os_family="windows", apu_type="STX"),
                executor=executor,
            )
            run_suite(
                suite,
                project_root=project_root,
                output_root=output_root,
                sdk=sdk,
                host=HostProfile(name="local", os_family="windows", apu_type="STX"),
                executor=executor,
            )

            raw_jsonl = output_root / "results" / "raw" / "suite.jsonl"
            self.assertEqual(len(raw_jsonl.read_text(encoding="utf-8").splitlines()), 1)

    def test_resolve_conda_python_uses_miniconda_env_layout(self):
        root = Path("C:/Users/devtech/miniconda3")

        resolved = resolve_conda_python("ryzen-ai-1.7.1", conda_root=root)

        self.assertEqual(resolved, root / "envs" / "ryzen-ai-1.7.1" / "python.exe")


if __name__ == "__main__":
    unittest.main()
