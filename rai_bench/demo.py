from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .reporting import RegressionThresholds, compare_against_baseline, render_csv, render_markdown
from .storage import ResultRecord, append_jsonl, build_artifact_layout, insert_result


@dataclass(frozen=True)
class DemoOutputs:
    raw_jsonl: Path
    sqlite_db: Path
    markdown_report: Path
    csv_report: Path


def _demo_records() -> tuple[ResultRecord, ...]:
    common_hardware = {
        "apu": "STX",
        "os": "Windows 11",
        "npu_driver": "32.0.203.280",
        "power_mode": "Best Performance",
    }
    return (
        ResultRecord(
            run_id="demo-run",
            attempt_id="phi-17",
            status="pass",
            sdk_version="1.7",
            model_name="example-token-fusion",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"ttft_ms": 910.0, "prefill_tps": 118.4, "decode_tps": 42.0, "total_ms": 3950.0},
            hardware=common_hardware,
        ),
        ResultRecord(
            run_id="demo-run",
            attempt_id="phi-171",
            status="pass",
            sdk_version="1.7.1",
            model_name="example-token-fusion",
            runner="model_chat",
            prompt_tokens=1024,
            output_tokens=128,
            metrics={"ttft_ms": 820.0, "prefill_tps": 126.8, "decode_tps": 45.5, "total_ms": 3600.0},
            hardware=common_hardware,
        ),
        ResultRecord(
            run_id="demo-run",
            attempt_id="hybrid-17",
            status="pass",
            sdk_version="1.7",
            model_name="example-hybrid",
            runner="model_benchmark",
            prompt_tokens=2048,
            output_tokens=128,
            metrics={"ttft_ms": 760.0, "tokens_per_sec": 50.0, "avg_token_latency_ms": 20.0, "total_ms": 3180.0},
            hardware=common_hardware,
        ),
        ResultRecord(
            run_id="demo-run",
            attempt_id="hybrid-171",
            status="pass",
            sdk_version="1.7.1",
            model_name="example-hybrid",
            runner="model_benchmark",
            prompt_tokens=2048,
            output_tokens=128,
            metrics={"ttft_ms": 790.0, "tokens_per_sec": 46.0, "avg_token_latency_ms": 21.7, "total_ms": 3420.0},
            hardware=common_hardware,
        ),
    )


def run_demo(root: Path) -> DemoOutputs:
    records = _demo_records()
    layout = build_artifact_layout(root, run_id="demo-run", attempt_id="demo")
    markdown_report = root / "reports" / "demo-report.md"
    csv_report = root / "reports" / "demo-report.csv"

    for record in records:
        append_jsonl(layout.raw_jsonl, record)
        insert_result(layout.sqlite_db, record)

    comparisons = [
        compare_against_baseline(records[0], records[1], thresholds=RegressionThresholds(warning_pct=5.0, regression_pct=10.0)),
        compare_against_baseline(records[2], records[3], thresholds=RegressionThresholds(warning_pct=5.0, regression_pct=10.0)),
    ]
    markdown_report.parent.mkdir(parents=True, exist_ok=True)
    markdown_report.write_text(render_markdown(comparisons), encoding="utf-8")
    csv_report.write_text(render_csv(comparisons), encoding="utf-8")

    return DemoOutputs(
        raw_jsonl=layout.raw_jsonl,
        sqlite_db=layout.sqlite_db,
        markdown_report=markdown_report,
        csv_report=csv_report,
    )


def main() -> None:
    outputs = run_demo(Path("demo_output"))
    print("Demo artifacts written:")
    print(f"- raw_jsonl: {outputs.raw_jsonl}")
    print(f"- sqlite_db: {outputs.sqlite_db}")
    print(f"- markdown_report: {outputs.markdown_report}")
    print(f"- csv_report: {outputs.csv_report}")


if __name__ == "__main__":
    main()
