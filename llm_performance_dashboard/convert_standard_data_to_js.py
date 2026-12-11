#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Iterable


def read_standard_rows(paths: Iterable[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in paths:
        if path.suffix.lower() == ".json":
            payload = json.loads(path.read_text(encoding="utf-8"))
            records = payload.get("records", payload if isinstance(payload, list) else [])
            rows.extend({str(key): "" if value is None else str(value) for key, value in item.items()} for item in records)
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows.extend(dict(row) for row in csv.DictReader(handle))
    return rows


def convert_standard_rows(rows: Iterable[dict[str, str]], include_failed: bool = False) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for row in rows:
        status = row.get("status", "")
        if not include_failed and status not in {"pass", ""}:
            continue
        model = row.get("model_name", "")
        if not model:
            continue
        records.append(
            {
                "model": model,
                "baseModel": row.get("base_model") or extract_base_model_name(model),
                "mode": row.get("mode") or _mode_from_model(model),
                "platform": row.get("platform") or "Strix Point",
                "version": row.get("sdk_version", ""),
                "prompt": _number(row.get("actual_prompt_tokens")) or _number(row.get("prompt_tokens")),
                "output": _number(row.get("actual_output_tokens")) or _number(row.get("output_tokens")),
                "ttft": _float(row.get("ttft_s")),
                "tokenSpeed": _float(row.get("decode_tps")),
                "e2e": _float(row.get("e2e_s")),
                "memory": _float(row.get("memory_gb")),
            }
        )
    return records


def render_data_js(records: Iterable[dict[str, object]]) -> str:
    payload = json.dumps(list(records), indent=2, ensure_ascii=False)
    return (
        "// AMD Ryzen AI LLM Performance Data - Auto-generated from standard schema v1\n"
        "// Script: convert_standard_data_to_js.py\n"
        f"const LLM_DATA = {{ allData: {payload} }};\n\n"
        "if (typeof module !== 'undefined' && module.exports) {\n"
        "  module.exports = LLM_DATA;\n"
        "}\n"
    )


def write_data_js(output_path: Path, records: Iterable[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_data_js(records), encoding="utf-8")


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


def _mode_from_model(model_name: str) -> str:
    return "Hybrid" if "hybrid" in model_name.lower() else "NPU"


def _number(value: object) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return 0


def _float(value: object) -> float:
    try:
        return round(float(str(value)), 2)
    except (TypeError, ValueError):
        return 0.0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert performance standard schema v1 CSV/JSON to dashboard data.js.")
    parser.add_argument("--input", nargs="+", required=True, help="One or more standard CSV/JSON files.")
    parser.add_argument("--output", default="data.js", help="Output data.js path.")
    parser.add_argument("--include-failed", action="store_true", help="Keep non-pass rows in the generated dashboard data.")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    rows = read_standard_rows([Path(item) for item in args.input])
    records = convert_standard_rows(rows, include_failed=args.include_failed)
    write_data_js(Path(args.output), records)
    print(f"[OK] Generated {args.output}")
    print(f"[OK] Total {len(records)} records")


if __name__ == "__main__":
    main()
