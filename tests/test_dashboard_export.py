import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.dashboard_export import (
    dashboard_record_from_result,
    extract_base_model_name,
    write_dashboard_data_js,
)
from rai_bench.performance_export import (
    STANDARD_PERFORMANCE_FIELDS,
    build_standard_rows,
    render_standard_csv,
    summarize_latest_pass_records,
)
from rai_bench.storage import ResultRecord


class DashboardExportTests(unittest.TestCase):
    def test_extract_base_model_name_matches_dashboard_convention(self):
        self.assertEqual(
            extract_base_model_name("Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid"),
            "Qwen3-4B",
        )
        self.assertEqual(
            extract_base_model_name("Qwen2.5-3B-Instruct-onnx-ryzenai-npu"),
            "Qwen2.5-3B-Instruct",
        )

    def test_dashboard_record_maps_metrics_to_dashboard_fields(self):
        record = ResultRecord(
            run_id="run-1",
            attempt_id="qwen3-4b-short",
            status="pass",
            sdk_version="1.7.1",
            model_name="Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid",
            runner="model_benchmark",
            prompt_tokens=128,
            output_tokens=32,
            metrics={
                "ttft_ms": 850.0,
                "tokens_per_sec": 42.5,
                "total_ms": 2100.0,
                "peak_working_set_mb": 3328.0,
                "actual_prompt_tokens": 14183.0,
                "actual_output_tokens": 128.0,
            },
            hardware={"platform": "Strix Point"},
        )

        dashboard_record = dashboard_record_from_result(record)

        self.assertEqual(dashboard_record["mode"], "Hybrid")
        self.assertEqual(dashboard_record["version"], "1.7.1")
        self.assertEqual(dashboard_record["prompt"], 14183)
        self.assertEqual(dashboard_record["output"], 128)
        self.assertEqual(dashboard_record["ttft"], 0.85)
        self.assertEqual(dashboard_record["tokenSpeed"], 42.5)
        self.assertEqual(dashboard_record["e2e"], 2.1)
        self.assertEqual(dashboard_record["memory"], 3.25)
        self.assertEqual(dashboard_record["cpu"], "未识别")
        self.assertEqual(dashboard_record["platform"], "未识别")

    def test_dashboard_record_uses_processor_name(self):
        record = ResultRecord(
            run_id="run-1",
            attempt_id="llama",
            status="pass",
            sdk_version="1.9.0",
            model_name="Llama-3.2-1B_rai_1.9.0_npu",
            runner="model_benchmark",
            prompt_tokens=128,
            output_tokens=32,
            hardware={"cpu_name": "  AMD   Ryzen AI 9 HX 370  ", "apu_type": "STX", "platform": "Strix Point"},
        )

        dashboard_record = dashboard_record_from_result(record)

        self.assertEqual(dashboard_record["cpu"], "AMD Ryzen AI 9 HX 370")
        self.assertEqual(dashboard_record["platform"], "AMD Ryzen AI 9 HX 370")

    def test_dashboard_record_exposes_tested_at_from_created_at_or_run_id(self):
        with_created = ResultRecord(
            run_id="run-1",
            attempt_id="a",
            status="pass",
            sdk_version="1.9.0",
            model_name="Hy-MT2",
            runner="model_benchmark",
            prompt_tokens=128,
            output_tokens=32,
            created_at="2026-12-11 16:53:39",
        )
        from_run_id = ResultRecord(
            run_id="dashboard-Hy-MT2-1.8B_rai_1.9.0_npu-20261211-165339-5a6b5e76",
            attempt_id="b",
            status="pass",
            sdk_version="1.9.0",
            model_name="Hy-MT2",
            runner="model_benchmark",
            prompt_tokens=128,
            output_tokens=32,
        )

        self.assertEqual(dashboard_record_from_result(with_created)["testedAt"], "2026-12-11 16:53:39")
        self.assertEqual(dashboard_record_from_result(from_run_id)["testedAt"], "2026-12-11 16:53:39")

    def test_write_dashboard_data_js_outputs_llm_data_all_data(self):
        with TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "dashboard-data.js"
            write_dashboard_data_js(output_path, [{"model": "A", "baseModel": "A"}])

            text = output_path.read_text(encoding="utf-8")
            payload = text.split("const LLM_DATA = { allData: ", 1)[1].split(" };\n", 1)[0]

            self.assertIn("const LLM_DATA = { allData:", text)
            self.assertEqual(json.loads(payload)[0]["model"], "A")

    def test_standard_export_maps_result_record_to_schema_v1(self):
        record = ResultRecord(
            run_id="run-1",
            attempt_id="attempt-1",
            status="pass",
            sdk_version="1.8.0",
            model_name="amd/Qwen3-1.7B_rai_1.8.0_npu_16K",
            runner="model_benchmark",
            prompt_tokens=4096,
            output_tokens=128,
            metrics={
                "ttft_ms": 3850.0,
                "prefill_tps": 1062.88,
                "decode_tps": 16.52,
                "total_ms": 11540.0,
                "peak_working_set_mb": 4413.44,
                "actual_prompt_tokens": 4096,
                "actual_output_tokens": 128,
            },
            hardware={"platform": "Strix Point", "oga_version": "0.14.0"},
            artifacts={"stdout_log": "stdout.txt", "stderr_log": "stderr.txt"},
        )

        rows = build_standard_rows([record], record_type="raw_attempt")
        csv_text = render_standard_csv(rows)

        self.assertEqual(list(rows[0].keys()), STANDARD_PERFORMANCE_FIELDS)
        self.assertEqual(rows[0]["schema_version"], "1")
        self.assertEqual(rows[0]["data_source"], "automation")
        self.assertEqual(rows[0]["record_type"], "raw_attempt")
        self.assertEqual(rows[0]["status"], "pass")
        self.assertEqual(rows[0]["ttft_s"], 3.85)
        self.assertEqual(rows[0]["decode_tps"], 16.52)
        self.assertIn("schema_version,data_source,record_type", csv_text)

    def test_standard_summary_keeps_latest_pass_per_model_shape(self):
        old = ResultRecord("run-old", "old", "pass", "1.8.0", "amd/Foo", "model_benchmark", 1024, 128)
        new = ResultRecord("run-new", "new", "pass", "1.8.0", "amd/Foo", "model_benchmark", 1024, 128)
        failed = ResultRecord("run-fail", "fail", "fail", "1.8.0", "amd/Foo", "model_benchmark", 1024, 128)

        summary = summarize_latest_pass_records([new, failed, old])

        self.assertEqual([record.attempt_id for record in summary], ["new"])


if __name__ == "__main__":
    unittest.main()
