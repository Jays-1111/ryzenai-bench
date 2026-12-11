from __future__ import annotations

import csv
import json
import time
from io import StringIO
from pathlib import Path
from typing import Iterable

from .dashboard_export import dashboard_record_from_result, extract_base_model_name
from .storage import ResultRecord


STANDARD_PERFORMANCE_FIELDS = [
    "schema_version",
    "data_source",
    "record_type",
    "created_at",
    "published",
    "sdk_version",
    "oga_version",
    "model_name",
    "base_model",
    "model_type",
    "mode",
    "platform",
    "runner",
    "test_type",
    "profile",
    "status",
    "prompt_tokens",
    "output_tokens",
    "actual_prompt_tokens",
    "actual_output_tokens",
    "repeats",
    "warmups",
    "ttft_s",
    "prefill_tps",
    "decode_tps",
    "e2e_s",
    "memory_gb",
    "run_id",
    "attempt_id",
    "stdout_log",
    "stderr_log",
    "flow_log",
    "notes",
]


def standard_row_from_result(
    record: ResultRecord,
    record_type: str = "raw_attempt",
    data_source: str = "automation",
    created_at: str | None = None,
    published: bool = False,
) -> dict[str, object]:
    metrics = record.metrics
    dashboard = dashboard_record_from_result(record)
    artifacts = record.artifacts
    return {
        "schema_version": "1",
        "data_source": data_source,
        "record_type": record_type,
        "created_at": created_at or _timestamp(),
        "published": _bool_text(published),
        "sdk_version": record.sdk_version,
        "oga_version": str(record.hardware.get("oga_version", "")),
        "model_name": record.model_name,
        "base_model": str(dashboard.get("baseModel") or extract_base_model_name(record.model_name)),
        "model_type": _model_type(record),
        "mode": str(dashboard.get("mode") or _mode_from_model(record.model_name)),
        "platform": str(dashboard.get("platform") or ""),
        "runner": record.runner,
        "test_type": "performance" if "benchmark" in record.runner else "functional",
        "profile": str(metrics.get("profile", "custom")),
        "status": _standard_status(record.status),
        "prompt_tokens": record.prompt_tokens,
        "output_tokens": record.output_tokens,
        "actual_prompt_tokens": _int_or_empty(metrics.get("actual_prompt_tokens")),
        "actual_output_tokens": _int_or_empty(metrics.get("actual_output_tokens")),
        "repeats": _int_or_empty(metrics.get("repeats")),
        "warmups": _int_or_empty(metrics.get("warmups")),
        "ttft_s": _round_or_empty((metrics.get("ttft_ms") or 0.0) / 1000.0 if metrics.get("ttft_ms") is not None else None),
        "prefill_tps": _round_or_empty(metrics.get("prefill_tps")),
        "decode_tps": _round_or_empty(metrics.get("decode_tps") or metrics.get("tokens_per_sec")),
        "e2e_s": _round_or_empty((metrics.get("total_ms") or 0.0) / 1000.0 if metrics.get("total_ms") is not None else None),
        "memory_gb": _round_or_empty((metrics.get("peak_working_set_mb") or 0.0) / 1024.0 if metrics.get("peak_working_set_mb") is not None else None),
        "run_id": record.run_id,
        "attempt_id": record.attempt_id,
        "stdout_log": str(artifacts.get("stdout_log", "")),
        "stderr_log": str(artifacts.get("stderr_log", "")),
        "flow_log": str(artifacts.get("flow_log", "")),
        "notes": str(metrics.get("notes", "")),
    }


def build_standard_rows(
    records: Iterable[ResultRecord],
    record_type: str = "raw_attempt",
    data_source: str = "automation",
) -> list[dict[str, object]]:
    selected = list(records)
    if record_type in {"summary", "customer_report"}:
        selected = summarize_latest_pass_records(selected)
    created_at = _timestamp()
    return [
        standard_row_from_result(
            record,
            record_type=record_type,
            data_source=data_source,
            created_at=created_at,
            published=False,
        )
        for record in selected
    ]


def summarize_latest_pass_records(records: Iterable[ResultRecord]) -> list[ResultRecord]:
    rows: list[ResultRecord] = []
    seen: set[tuple[object, ...]] = set()
    for record in records:
        if record.status != "pass":
            continue
        dashboard = dashboard_record_from_result(record)
        key = (
            record.sdk_version,
            record.model_name,
            record.runner,
            dashboard.get("mode"),
            dashboard.get("platform"),
            record.prompt_tokens,
            record.output_tokens,
        )
        if key in seen:
            continue
        seen.add(key)
        rows.append(record)
    return rows


def render_standard_csv(rows: Iterable[dict[str, object]]) -> str:
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=STANDARD_PERFORMANCE_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({field: row.get(field, "") for field in STANDARD_PERFORMANCE_FIELDS})
    return output.getvalue()


def render_standard_json(rows: Iterable[dict[str, object]]) -> str:
    payload = {
        "schema_version": "1",
        "records": [{field: row.get(field, "") for field in STANDARD_PERFORMANCE_FIELDS} for row in rows],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def write_standard_export(output_dir: Path, rows: list[dict[str, object]], record_type: str, data_format: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    name = _export_name(record_type)
    suffix = "json" if data_format == "json" else "csv"
    output_path = output_dir / f"performance_standard_v1_{name}.{suffix}"
    content = render_standard_json(rows) if suffix == "json" else render_standard_csv(rows)
    output_path.write_text(content, encoding="utf-8")
    return output_path


def _export_name(record_type: str) -> str:
    return {
        "raw_attempt": "raw",
        "summary": "summary",
        "customer_report": "customer",
    }.get(record_type, record_type)


def _timestamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _standard_status(status: str) -> str:
    return {"pass": "pass", "fail": "fail", "blocked": "blocked"}.get(status, status or "fail")


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def _mode_from_model(model_name: str) -> str:
    return "Hybrid" if "hybrid" in model_name.lower() else "NPU"


def _model_type(record: ResultRecord) -> str:
    if record.runner.startswith("vlm_"):
        return "vlm"
    lowered = record.model_name.lower()
    return "vlm" if "-vl-" in lowered or "_vl_" in lowered or "videochat" in lowered else "llm"


def _int_or_empty(value: object) -> int | str:
    if value in (None, ""):
        return ""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return ""


def _round_or_empty(value: object) -> float | str:
    if value in (None, ""):
        return ""
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return ""
