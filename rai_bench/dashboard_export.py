from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

from .platform import normalize_cpu_name
from .storage import ResultRecord


def extract_base_model_name(full_model_name: str) -> str:
    result = full_model_name.replace("_", "-")
    result = re.sub(r"Qwen-(\d)", r"Qwen\1", result, flags=re.IGNORECASE)
    suffix_patterns = (
        r"-awq-quant-onnx-ryzenai-1\.[0-9]-hybrid$",
        r"-awq-quant-onnx-hybrid$",
        r"-onnx-ryzenai-1\.[0-9]-hybrid$",
        r"-onnx-ryzenai-hybrid$",
        r"-onnx-ryzenai-npu$",
        r"-onnx-hybrid$",
        r"-onnx-npu$",
        r"-onnx$",
    )
    for pattern in suffix_patterns:
        stripped = re.sub(pattern, "", result, flags=re.IGNORECASE)
        if stripped != result:
            result = stripped
            break
    if "-awq-" in result.lower():
        result = result[: result.lower().find("-awq-")]
    if "-onnx-" in result.lower():
        result = result[: result.lower().find("-onnx-")]
    return result.rstrip("-_")


def dashboard_record_from_result(record: ResultRecord) -> dict[str, object]:
    metrics = record.metrics
    token_speed = metrics.get("decode_tps") or metrics.get("tokens_per_sec") or 0.0
    memory_mb = metrics.get("peak_working_set_mb") or metrics.get("peak_private_bytes_mb") or 0.0
    tested_at = _tested_at_from_record(record)
    return {
        "model": record.model_name,
        "baseModel": extract_base_model_name(record.model_name),
        "mode": _dashboard_mode(record.model_name),
        "cpu": _dashboard_cpu(record.hardware),
        "platform": _dashboard_cpu(record.hardware),
        "version": record.sdk_version,
        "status": record.status,
        "attemptId": record.attempt_id,
        "testedAt": tested_at,
        "prompt": int(metrics.get("actual_prompt_tokens") or record.prompt_tokens),
        "output": int(metrics.get("actual_output_tokens") or record.output_tokens),
        "ttft": round((metrics.get("ttft_ms") or 0.0) / 1000.0, 2),
        "tokenSpeed": round(token_speed, 2),
        "e2e": round((metrics.get("total_ms") or 0.0) / 1000.0, 2),
        "memory": round(memory_mb / 1024.0, 2),
    }


def _tested_at_from_record(record: ResultRecord) -> str:
    if str(record.created_at or "").strip():
        return str(record.created_at).strip()
    match = re.search(r"(?<!\d)(\d{8})-(\d{6})(?!\d)", record.run_id or "")
    if not match:
        return ""
    day, clock = match.group(1), match.group(2)
    return f"{day[0:4]}-{day[4:6]}-{day[6:8]} {clock[0:2]}:{clock[2:4]}:{clock[4:6]}"


def render_dashboard_data_js(records: Iterable[dict[str, object]]) -> str:
    payload = json.dumps(list(records), indent=2)
    return (
        "// AMD Ryzen AI LLM Performance Data - Auto-generated from rai_bench\n"
        "// Supports: NPU + Hybrid modes\n"
        f"const LLM_DATA = {{ allData: {payload} }};\n\n"
        "if (typeof module !== 'undefined' && module.exports) {\n"
        "  module.exports = LLM_DATA;\n"
        "}\n"
    )


def write_dashboard_data_js(output_path: Path, records: Iterable[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_dashboard_data_js(records), encoding="utf-8")


def _dashboard_mode(model_name: str) -> str:
    return "Hybrid" if "hybrid" in model_name.lower() else "NPU"


def _dashboard_cpu(hardware: dict[str, object]) -> str:
    cpu = normalize_cpu_name(str(hardware.get("cpu_name") or ""))
    if cpu:
        return cpu
    return "未识别"
