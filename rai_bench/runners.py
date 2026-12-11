from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from .config import BenchmarkCase, ModelManifest, SdkManifest

FLOAT_PATTERN = r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?)"


@dataclass(frozen=True)
class CommandSpec:
    argv: list[str]
    cwd: str | None = None
    env: dict[str, str] = field(default_factory=dict)


def _join_path(root: str, relative_path: str) -> str:
    return str(PurePosixPath(root.replace("\\", "/")) / relative_path.replace("\\", "/"))


def build_model_benchmark_command(
    sdk: SdkManifest, model: ModelManifest, case: BenchmarkCase
) -> CommandSpec:
    wrapper = Path(__file__).with_name("model_benchmark_wrapper.py")
    if not case.prompt_file and case.prompt_tokens <= 0:
        raise ValueError("model_benchmark requires prompt_tokens > 0 when prompt_file is empty")
    prompt_args: list[str] = []
    if case.prompt_file:
        prompt_args.extend(["--prompt_file", case.prompt_file])
    if case.prompt_tokens > 0 and (not case.prompt_file or sdk.version.startswith("1.7")):
        prompt_args.extend(["-l", str(case.prompt_tokens)])
    return CommandSpec(
        argv=[
            "python",
            str(wrapper),
            "--sdk-path",
            sdk.install_path,
            "-i",
            model.local_path,
            *prompt_args,
            "-g",
            str(case.output_tokens),
            "-r",
            str(max(case.repeats, 1)),
            "-w",
            str(max(case.warmups, 0)),
        ],
        env={"RYZEN_AI_INSTALLATION_PATH": sdk.install_path},
    )


def build_model_chat_command(sdk: SdkManifest, model: ModelManifest, case: BenchmarkCase) -> CommandSpec:
    script = _join_path(sdk.install_path, sdk.runners["model_chat"])
    if case.prompt_tokens <= 0:
        raise ValueError("model_chat requires prompt_tokens > 0")
    max_prompt_tokens = max(case.prompt_tokens, min(model.context_length or 4096, 4096))
    return CommandSpec(
        argv=[
            "python",
            script,
            "-m",
            model.local_path,
            "-pr",
            case.prompt_file,
            "-l",
            str(case.prompt_tokens),
            "-mpt",
            str(max_prompt_tokens),
            "-or",
            str(case.output_tokens),
            "--timings",
        ],
        env={"RYZEN_AI_INSTALLATION_PATH": sdk.install_path},
    )


def build_vlm_run_command(sdk: SdkManifest, model: ModelManifest, case: BenchmarkCase) -> CommandSpec:
    script = _join_path(sdk.install_path, sdk.runners["vlm_run"])
    if not case.image_file:
        raise ValueError("vlm_run requires image_file")
    prompt = case.prompt_text or "Describe this image."
    return CommandSpec(
        argv=[
            "python",
            script,
            "-m",
            model.local_path,
            "-i",
            case.image_file,
            "-p",
            prompt,
            "--max_tokens",
            str(case.output_tokens),
        ],
        env={"RYZEN_AI_INSTALLATION_PATH": sdk.install_path},
    )


def build_vlm_benchmark_command(sdk: SdkManifest, model: ModelManifest, case: BenchmarkCase) -> CommandSpec:
    script = _join_path(sdk.install_path, sdk.runners["vlm_benchmark"])
    if not case.image_file:
        raise ValueError("vlm_benchmark requires image_file")
    prompt = case.prompt_text or "Describe this image."
    return CommandSpec(
        argv=[
            "python",
            script,
            "-m",
            model.local_path,
            "-i",
            case.image_file,
            "-p",
            prompt,
            "--max_tokens",
            str(case.output_tokens),
            "-n",
            str(max(case.repeats, 1)),
            "-w",
            str(max(case.warmups, 0)),
        ],
        env={"RYZEN_AI_INSTALLATION_PATH": sdk.install_path},
    )


def build_command(sdk: SdkManifest, model: ModelManifest, case: BenchmarkCase) -> CommandSpec:
    if case.runner == "model_benchmark":
        return build_model_benchmark_command(sdk, model, case)
    if case.runner == "model_chat":
        return build_model_chat_command(sdk, model, case)
    if case.runner == "vlm_run":
        return build_vlm_run_command(sdk, model, case)
    if case.runner == "vlm_benchmark":
        return build_vlm_benchmark_command(sdk, model, case)
    raise ValueError(f"Unsupported runner: {case.runner}")


def _first_float(patterns: tuple[str, ...], text: str) -> float | None:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return float(match.group(1))
    return None


def parse_model_chat_timings(output: str) -> dict[str, float]:
    metrics: dict[str, float] = {}
    ttft_ms = _first_float(
        (
            r"time\s*to\s*first\s*token\s*[:=]\s*([0-9.]+)\s*ms",
            r"ttft\s*[:=]\s*([0-9.]+)\s*ms",
        ),
        output,
    )
    ttft_s = _first_float(
        (
            r"time\s*to\s*first\s*[:=]\s*([0-9.]+)\s*s",
            r"time\s*to\s*first\s*token\s*[:=]\s*([0-9.]+)\s*s",
        ),
        output,
    )
    prefill_tps = _first_float(
        (
            r"prompt\s*tokens\s*per\s*second\s*[:=]\s*([0-9.]+)",
            r"prefill\s*(?:tps|tokens/s)\s*[:=]\s*([0-9.]+)",
        ),
        output,
    )
    decode_tps = _first_float(
        (
            r"decode\s*tokens\s*per\s*second\s*[:=]\s*([0-9.]+)",
            r"decode\s*(?:tps|tokens/s)\s*[:=]\s*([0-9.]+)",
            r"new\s*tokens\s*per\s*second\s*[:=]\s*([0-9.]+)",
        ),
        output,
    )
    total_s = _first_float((r"total\s*time\s*[:=]\s*([0-9.]+)\s*s",), output)
    total_ms = _first_float((r"total\s*time\s*[:=]\s*([0-9.]+)\s*ms",), output)

    if ttft_ms is not None:
        metrics["ttft_ms"] = ttft_ms
    elif ttft_s is not None:
        metrics["ttft_ms"] = ttft_s * 1000.0
    if prefill_tps is not None:
        metrics["prefill_tps"] = prefill_tps
    if decode_tps is not None:
        metrics["decode_tps"] = decode_tps
    if total_s is not None:
        metrics["total_ms"] = total_s * 1000.0
    elif total_ms is not None:
        metrics["total_ms"] = total_ms
    return metrics


def parse_model_benchmark_output(output: str) -> dict[str, float]:
    metrics: dict[str, float] = {}
    fields = {
        "ttft_ms": (
            r"ttft\s*[:=]\s*([0-9.]+)\s*ms",
            r"time\s*to\s*first\s*token\s*[:=]\s*([0-9.]+)\s*ms",
        ),
        "tokens_per_sec": (
            r"\btps\s*[:=]\s*([0-9.]+)",
            r"tokens\s*/\s*s\s*[:=]\s*([0-9.]+)",
        ),
        "avg_token_latency_ms": (
            r"average\s*token\s*latency\s*[:=]\s*([0-9.]+)\s*ms",
            r"avg\s*token\s*latency\s*[:=]\s*([0-9.]+)\s*ms",
        ),
        "total_ms": (
            r"total\s*latency\s*[:=]\s*([0-9.]+)\s*ms",
            r"total\s*time\s*[:=]\s*([0-9.]+)\s*ms",
        ),
    }
    for key, patterns in fields.items():
        value = _first_float(patterns, output)
        if value is not None:
            metrics[key] = value
    actual_prompt_tokens = _first_float((rf"prompt tokens:\s*{FLOAT_PATTERN}",), output)
    actual_output_tokens = _first_float((rf"tokens to generate:\s*{FLOAT_PATTERN}",), output)
    prompt_us = _first_float((rf"Prompt processing.*?avg\s*\(us\):\s*{FLOAT_PATTERN}",), output)
    prompt_tps = _first_float((rf"Prompt processing.*?avg\s*\(tokens/s\):\s*{FLOAT_PATTERN}",), output)
    decode_tps = _first_float((rf"Token generation.*?avg\s*\(tokens/s\):\s*{FLOAT_PATTERN}",), output)
    e2e_ms = _first_float((rf"E2E generation.*?avg\s*\(ms\):\s*{FLOAT_PATTERN}",), output)
    # 1.7/1.8 style: "Peak working set size (bytes): 4253634560"
    # 1.9 style:     "Peak working set size: 2993344512 bytes (2.79 GB)"
    peak_bytes = _first_float(
        (
            rf"Peak working set size \(bytes\):\s*{FLOAT_PATTERN}",
            rf"Peak working set size:\s*{FLOAT_PATTERN}\s*bytes",
        ),
        output,
    )
    if actual_prompt_tokens is not None:
        metrics["actual_prompt_tokens"] = actual_prompt_tokens
    if actual_output_tokens is not None:
        metrics["actual_output_tokens"] = actual_output_tokens
    if prompt_us is not None:
        metrics["ttft_ms"] = prompt_us / 1000.0
    if prompt_tps is not None:
        metrics["prefill_tps"] = prompt_tps
    if decode_tps is not None:
        metrics["decode_tps"] = decode_tps
    if e2e_ms is not None:
        metrics["total_ms"] = e2e_ms
    if peak_bytes is not None:
        metrics["peak_working_set_mb"] = peak_bytes / (1024.0 * 1024.0)
    return metrics


def parse_vlm_output(output: str) -> dict[str, float]:
    metrics: dict[str, float] = {}
    total_s = _first_float(
        (
            r"total\s*time\s*[:=]\s*([0-9.]+)\s*s",
            r"elapsed\s*time\s*[:=]\s*([0-9.]+)\s*s",
            r"e2e\s*(?:latency|time)\s*[:=]\s*([0-9.]+)\s*s",
        ),
        output,
    )
    total_ms = _first_float(
        (
            r"total\s*time\s*[:=]\s*([0-9.]+)\s*ms",
            r"elapsed\s*time\s*[:=]\s*([0-9.]+)\s*ms",
            r"e2e\s*(?:latency|time)\s*[:=]\s*([0-9.]+)\s*ms",
        ),
        output,
    )
    if total_s is not None:
        metrics["total_ms"] = total_s * 1000.0
    elif total_ms is not None:
        metrics["total_ms"] = total_ms
    return metrics


def parse_vlm_benchmark_output(output: str) -> dict[str, float]:
    metrics: dict[str, float] = {}
    preprocessing_ms = _first_float(
        (r"Preprocessing Time.*?Average:\s*([0-9.]+)\s*ms",),
        output,
    )
    ttft_ms = _first_float(
        (r"Time To First Token.*?Average:\s*([0-9.]+)\s*ms",),
        output,
    )
    decode_tps = _first_float(
        (r"Token Generation.*?TPS:\s*([0-9.]+)\s*tokens/sec",),
        output,
    )
    total_ms = _first_float(
        (r"End-to-End Time.*?Average:\s*([0-9.]+)\s*ms",),
        output,
    )
    if preprocessing_ms is not None:
        metrics["preprocessing_ms"] = preprocessing_ms
    if ttft_ms is not None:
        metrics["ttft_ms"] = ttft_ms
    if decode_tps is not None:
        metrics["decode_tps"] = decode_tps
    if total_ms is not None:
        metrics["total_ms"] = total_ms
    return metrics


def classify_runner_error(return_code: int, stderr: str) -> str | None:
    if return_code == 0:
        return None
    lowered = stderr.lower()
    if "cancelled by user" in lowered:
        return "cancelled"
    if "context_length" in lowered or "exceed" in lowered and "token" in lowered:
        return "invalid_context_length"
    if "not found" in lowered or "cannot find" in lowered:
        return "model_missing"
    if "driver" in lowered or "npu" in lowered:
        return "npu_unavailable"
    return "runtime_crash"
