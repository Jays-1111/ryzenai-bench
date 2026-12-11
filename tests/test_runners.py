import unittest

from rai_bench.config import BenchmarkCase, ModelManifest, SdkManifest
from rai_bench.runners import (
    build_command,
    build_model_benchmark_command,
    build_model_chat_command,
    build_vlm_benchmark_command,
    build_vlm_run_command,
    classify_runner_error,
    parse_model_benchmark_output,
    parse_model_chat_timings,
    parse_vlm_benchmark_output,
    parse_vlm_output,
)


class RunnerTests(unittest.TestCase):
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
                "vlm_benchmark": "LLM/example/vlm/vlm_benchmark.py",
                "vlm_run": "LLM/example/vlm/vlm_run.py",
            },
        )
        self.model = ModelManifest(
            name="phi",
            local_path="D:/models/phi",
            family="oga",
            execution_mode="npu_token_fusion",
            compatible_sdk_versions=("1.7.1",),
            context_length=16000,
        )

    def test_model_benchmark_command_uses_sdk_runner_and_token_lengths(self):
        case = BenchmarkCase(
            name="bench",
            runner="model_benchmark",
            prompt_file="prompts/amd_genai_prompt.txt",
            prompt_tokens=1024,
            output_tokens=128,
            repeats=3,
            warmups=1,
        )

        command = build_model_benchmark_command(self.sdk, self.model, case)

        self.assertEqual(command.argv[0], "python")
        self.assertTrue(command.argv[1].endswith("model_benchmark_wrapper.py"))
        self.assertIn("--sdk-path", command.argv)
        self.assertIn("C:/Program Files/RyzenAI/1.7.1", command.argv)
        self.assertIn("-i", command.argv)
        self.assertIn("D:/models/phi", command.argv)
        self.assertIn("--prompt_file", command.argv)
        self.assertIn("prompts/amd_genai_prompt.txt", command.argv)
        self.assertIn("-l", command.argv)
        self.assertIn("1024", command.argv)
        self.assertIn("-g", command.argv)
        self.assertIn("128", command.argv)
        self.assertIn("-r", command.argv)
        self.assertIn("3", command.argv)
        self.assertIn("-w", command.argv)
        self.assertIn("1", command.argv)

    def test_model_benchmark_command_rejects_zero_synthetic_prompt_length(self):
        case = BenchmarkCase(
            name="bench",
            runner="model_benchmark",
            prompt_file="",
            prompt_tokens=0,
            output_tokens=128,
            repeats=1,
            warmups=0,
        )

        with self.assertRaises(ValueError):
            build_model_benchmark_command(self.sdk, self.model, case)

    def test_model_chat_command_enables_timings_and_context_window(self):
        case = BenchmarkCase(
            name="chat",
            runner="model_chat",
            prompt_file="prompts/long.txt",
            prompt_tokens=16000,
            output_tokens=128,
            repeats=3,
            warmups=1,
        )

        command = build_model_chat_command(self.sdk, self.model, case)

        self.assertEqual(command.argv[:2], ["python", "C:/Program Files/RyzenAI/1.7.1/LLM/example/model_chat.py"])
        self.assertIn("--timings", command.argv)
        self.assertIn("-mpt", command.argv)
        self.assertIn("16000", command.argv)
        self.assertEqual(command.env["RYZEN_AI_INSTALLATION_PATH"], "C:/Program Files/RyzenAI/1.7.1")

    def test_model_chat_command_rejects_zero_prompt_length(self):
        case = BenchmarkCase(
            name="chat",
            runner="model_chat",
            prompt_file="prompts/long.txt",
            prompt_tokens=0,
            output_tokens=128,
            repeats=3,
            warmups=1,
        )

        with self.assertRaises(ValueError):
            build_model_chat_command(self.sdk, self.model, case)

    def test_parse_model_chat_timings_extracts_ttft_and_tps(self):
        output = """
        Time to first token: 814.2 ms
        Prompt tokens per second: 123.4
        Decode tokens per second: 45.6
        Total time: 3.21 s
        """

        metrics = parse_model_chat_timings(output)

        self.assertEqual(metrics["ttft_ms"], 814.2)
        self.assertEqual(metrics["prefill_tps"], 123.4)
        self.assertEqual(metrics["decode_tps"], 45.6)
        self.assertEqual(metrics["total_ms"], 3210.0)

    def test_parse_model_chat_timings_extracts_real_171_output_format(self):
        output = (
            "Prompt length: 73, New tokens: 716, Time to first: 0.15s, "
            "Prompt tokens per second: 484.39 tps, New tokens per second: 111.88 tps"
        )

        metrics = parse_model_chat_timings(output)

        self.assertEqual(metrics["ttft_ms"], 150.0)
        self.assertEqual(metrics["prefill_tps"], 484.39)
        self.assertEqual(metrics["decode_tps"], 111.88)

    def test_parse_model_benchmark_output_accepts_common_metric_labels(self):
        output = """
        TTFT: 701 ms
        TPS: 52.3 tokens/s
        Average token latency: 19.1 ms
        Total latency: 3150 ms
        """

        metrics = parse_model_benchmark_output(output)

        self.assertEqual(metrics["ttft_ms"], 701.0)
        self.assertEqual(metrics["tokens_per_sec"], 52.3)
        self.assertEqual(metrics["avg_token_latency_ms"], 19.1)
        self.assertEqual(metrics["total_ms"], 3150.0)

    def test_parse_model_benchmark_output_accepts_cpp_benchmark_format(self):
        output = """
        Batch size: 1, prompt tokens: 14183, tokens to generate: 128
        Prompt processing (time to first token):
            avg (us):       5.66418e+06
            avg (tokens/s): 2.82477
        Token generation:
            avg (tokens/s): 42.5
        E2E generation (entire generation loop):
            avg (ms):       5664.31
        Peak working set size (bytes): 4253634560
        """

        metrics = parse_model_benchmark_output(output)

        self.assertEqual(metrics["ttft_ms"], 5664.18)
        self.assertEqual(metrics["prefill_tps"], 2.82477)
        self.assertEqual(metrics["decode_tps"], 42.5)
        self.assertEqual(metrics["total_ms"], 5664.31)
        self.assertAlmostEqual(metrics["peak_working_set_mb"], 4056.58203125)
        self.assertEqual(metrics["actual_prompt_tokens"], 14183.0)
        self.assertEqual(metrics["actual_output_tokens"], 128.0)

    def test_parse_model_benchmark_output_accepts_oga_1_9_peak_format(self):
        output = """
        Batch size: 1, prompt tokens: 128, tokens to generate: 32
        Prompt processing (time to first token):
            avg (us):       458709
            avg (tokens/s): 279.044
        Token generation:
            avg (tokens/s): 38.1477
        E2E generation (entire generation loop):
            avg (ms):       1271.57
        Peak working set size: 4919660544 bytes (4.58 GB)
        """

        metrics = parse_model_benchmark_output(output)

        self.assertAlmostEqual(metrics["ttft_ms"], 458.709)
        self.assertEqual(metrics["prefill_tps"], 279.044)
        self.assertEqual(metrics["decode_tps"], 38.1477)
        self.assertEqual(metrics["total_ms"], 1271.57)
        self.assertAlmostEqual(metrics["peak_working_set_mb"], 4919660544 / (1024.0 * 1024.0))
        self.assertEqual(metrics["actual_prompt_tokens"], 128.0)
        self.assertEqual(metrics["actual_output_tokens"], 32.0)

    def test_classify_runner_error_maps_context_length_errors(self):
        stderr = "Error: input + output tokens exceed context_length"

        self.assertEqual(classify_runner_error(return_code=1, stderr=stderr), "invalid_context_length")

    def test_classify_runner_error_maps_user_cancelled_runs(self):
        self.assertEqual(classify_runner_error(return_code=1, stderr="cancelled by user"), "cancelled")

    def test_build_command_dispatches_by_case_runner(self):
        case = BenchmarkCase(
            name="chat",
            runner="model_chat",
            prompt_file="prompts/short.txt",
            prompt_tokens=128,
            output_tokens=64,
            repeats=1,
            warmups=1,
        )

        command = build_command(self.sdk, self.model, case)

        self.assertEqual(command.argv[0], "python")
        self.assertIn("model_chat.py", command.argv[1])

    def test_vlm_run_command_uses_image_and_prompt_text(self):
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

        command = build_vlm_run_command(self.sdk, self.model, case)

        self.assertEqual(command.argv[:2], ["python", "C:/Program Files/RyzenAI/1.7.1/LLM/example/vlm/vlm_run.py"])
        self.assertIn("-m", command.argv)
        self.assertIn("D:/models/phi", command.argv)
        self.assertIn("-i", command.argv)
        self.assertIn("assets/vlm/images/sample.jpg", command.argv)
        self.assertIn("-p", command.argv)
        self.assertIn("Describe this image.", command.argv)
        self.assertIn("--max_tokens", command.argv)
        self.assertIn("64", command.argv)

    def test_parse_vlm_output_extracts_elapsed_seconds(self):
        metrics = parse_vlm_output("Output: a cat\nTotal time: 2.5 s\n")

        self.assertEqual(metrics["total_ms"], 2500.0)

    def test_vlm_benchmark_command_uses_image_prompt_and_iterations(self):
        case = BenchmarkCase(
            name="vlm-bench",
            runner="vlm_benchmark",
            prompt_file="",
            prompt_tokens=0,
            output_tokens=64,
            repeats=3,
            warmups=1,
            prompt_text="Describe this image.",
            image_file="assets/vlm/images/sample.jpg",
        )

        command = build_vlm_benchmark_command(self.sdk, self.model, case)

        self.assertEqual(command.argv[:2], ["python", "C:/Program Files/RyzenAI/1.7.1/LLM/example/vlm/vlm_benchmark.py"])
        self.assertIn("-i", command.argv)
        self.assertIn("assets/vlm/images/sample.jpg", command.argv)
        self.assertIn("-p", command.argv)
        self.assertIn("Describe this image.", command.argv)
        self.assertIn("--max_tokens", command.argv)
        self.assertIn("64", command.argv)
        self.assertIn("-n", command.argv)
        self.assertIn("3", command.argv)
        self.assertIn("-w", command.argv)
        self.assertIn("1", command.argv)

    def test_parse_vlm_benchmark_output_extracts_perf_metrics(self):
        output = """
        VLM BENCHMARK RESULTS
        Preprocessing Time (image processing):
          Average:      12.50 ms
        Time To First Token (TTFT):
          Average:     701.20 ms
        Token Generation (excluding first token):
          Average:      18.30 ms/token
          TPS:          54.64 tokens/sec
        End-to-End Time (Preprocessing + TTFT + Token Gen):
          Average:    1885.00 ms
        """

        metrics = parse_vlm_benchmark_output(output)

        self.assertEqual(metrics["preprocessing_ms"], 12.5)
        self.assertEqual(metrics["ttft_ms"], 701.2)
        self.assertEqual(metrics["decode_tps"], 54.64)
        self.assertEqual(metrics["total_ms"], 1885.0)


if __name__ == "__main__":
    unittest.main()
