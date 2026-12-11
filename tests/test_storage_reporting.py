import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.reporting import (
    RegressionThresholds,
    compare_against_baseline,
    render_csv,
    render_markdown,
)
from rai_bench.storage import (
    ArtifactLayout,
    ResultRecord,
    append_jsonl,
    build_artifact_layout,
    delete_results,
    initialize_sqlite,
    insert_result,
    load_results,
)


class StorageReportingTests(unittest.TestCase):
    def test_append_jsonl_writes_one_record_per_line(self):
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "results.jsonl"
            record = ResultRecord(
                run_id="run-1",
                attempt_id="attempt-1",
                status="pass",
                sdk_version="1.7.1",
                model_name="phi",
                runner="model_chat",
                prompt_tokens=1024,
                output_tokens=128,
                metrics={"decode_tps": 50.0},
            )

            append_jsonl(path, record)

            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0])["metrics"]["decode_tps"], 50.0)

    def test_initialize_sqlite_and_insert_result(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "results.sqlite"
            initialize_sqlite(db_path)
            insert_result(
                db_path,
                ResultRecord(
                    run_id="run-1",
                    attempt_id="attempt-1",
                    status="pass",
                    sdk_version="1.7.1",
                    model_name="phi",
                    runner="model_chat",
                    prompt_tokens=1024,
                    output_tokens=128,
                    metrics={"decode_tps": 50.0, "ttft_ms": 800.0},
                ),
            )

            connection = sqlite3.connect(db_path)
            try:
                row = connection.execute(
                    "select sdk_version, model_name, decode_tps, ttft_ms from run_attempts"
                ).fetchone()
            finally:
                connection.close()

            self.assertEqual(row, ("1.7.1", "phi", 50.0, 800.0))

    def test_load_results_reads_result_records_from_sqlite(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "results.sqlite"
            record = ResultRecord(
                run_id="run-1",
                attempt_id="attempt-1",
                status="pass",
                sdk_version="1.7.1",
                model_name="phi",
                runner="model_chat",
                prompt_tokens=128,
                output_tokens=32,
                metrics={"decode_tps": 50.0, "ttft_ms": 800.0},
                hardware={"apu_type": "STX"},
                artifacts={"stdout_log": "out.txt"},
            )
            insert_result(db_path, record)

            loaded = load_results(db_path)

            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0], record)

    def test_delete_results_removes_selected_attempt_ids(self):
        with TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "results.sqlite"
            for attempt_id in ("keep-1", "drop-1", "drop-2"):
                insert_result(
                    db_path,
                    ResultRecord(
                        run_id="run-1",
                        attempt_id=attempt_id,
                        status="pass",
                        sdk_version="1.7.1",
                        model_name="phi",
                        runner="model_chat",
                        prompt_tokens=128,
                        output_tokens=32,
                        metrics={"decode_tps": 50.0},
                    ),
                )

            deleted = delete_results(db_path, ["drop-1", "drop-2", "missing"])
            remaining = load_results(db_path)

            self.assertEqual(deleted, 2)
            self.assertEqual([item.attempt_id for item in remaining], ["keep-1"])

    def test_build_artifact_layout_places_raw_db_and_logs_under_results_root(self):
        layout = build_artifact_layout(Path("out"), run_id="run-1", attempt_id="attempt-1")

        self.assertIsInstance(layout, ArtifactLayout)
        self.assertEqual(layout.raw_jsonl, Path("out/results/raw/run-1.jsonl"))
        self.assertEqual(layout.sqlite_db, Path("out/results/db/rai_bench.sqlite"))
        self.assertEqual(layout.stdout_log, Path("out/artifacts/logs/run-1/attempt-1.stdout.txt"))
        self.assertEqual(layout.stderr_log, Path("out/artifacts/logs/run-1/attempt-1.stderr.txt"))
        self.assertEqual(layout.preflight_json, Path("out/artifacts/logs/run-1/preflight.json"))

    def test_compare_against_baseline_marks_decode_tps_regression(self):
        baseline = ResultRecord(
            run_id="base",
            attempt_id="a",
            status="pass",
            sdk_version="1.7",
            model_name="phi",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"decode_tps": 100.0, "ttft_ms": 800.0},
        )
        candidate = ResultRecord(
            run_id="candidate",
            attempt_id="b",
            status="pass",
            sdk_version="1.7.1",
            model_name="phi",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"decode_tps": 88.0, "ttft_ms": 820.0},
        )

        comparison = compare_against_baseline(baseline, candidate)

        self.assertEqual(comparison.status, "regression")
        self.assertEqual(comparison.decode_tps_change_pct, -12.0)

    def test_render_reports_include_status_and_environment_keys(self):
        baseline = ResultRecord(
            run_id="base",
            attempt_id="a",
            status="pass",
            sdk_version="1.7",
            model_name="phi",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"decode_tps": 100.0, "ttft_ms": 800.0},
        )
        candidate = ResultRecord(
            run_id="candidate",
            attempt_id="b",
            status="pass",
            sdk_version="1.7.1",
            model_name="phi",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"decode_tps": 96.0, "ttft_ms": 790.0},
        )
        comparison = compare_against_baseline(baseline, candidate)

        markdown = render_markdown([comparison])
        csv_text = render_csv([comparison])

        self.assertIn("RyzenAI OGA 性能对比报告", markdown)
        self.assertIn("phi", markdown)
        self.assertIn("warning", csv_text)

    def test_compare_against_baseline_accepts_custom_thresholds(self):
        baseline = ResultRecord(
            run_id="base",
            attempt_id="a",
            status="pass",
            sdk_version="1.7",
            model_name="phi",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"decode_tps": 100.0, "ttft_ms": 800.0},
        )
        candidate = ResultRecord(
            run_id="candidate",
            attempt_id="b",
            status="pass",
            sdk_version="1.7.1",
            model_name="phi",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"decode_tps": 97.0, "ttft_ms": 800.0},
        )

        comparison = compare_against_baseline(
            baseline,
            candidate,
            thresholds=RegressionThresholds(warning_pct=2.0, regression_pct=5.0),
        )

        self.assertEqual(comparison.status, "warning")


if __name__ == "__main__":
    unittest.main()
