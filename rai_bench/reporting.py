from __future__ import annotations

import csv
from dataclasses import dataclass
from io import StringIO

from .storage import ResultRecord


@dataclass(frozen=True)
class ComparisonResult:
    baseline: ResultRecord
    candidate: ResultRecord
    status: str
    decode_tps_change_pct: float | None
    ttft_change_pct: float | None


@dataclass(frozen=True)
class RegressionThresholds:
    warning_pct: float = 0.0
    regression_pct: float = 10.0


def _pct_change(baseline: float | None, candidate: float | None) -> float | None:
    if baseline in (None, 0) or candidate is None:
        return None
    return round(((candidate - baseline) / baseline) * 100.0, 2)


def compare_against_baseline(
    baseline: ResultRecord,
    candidate: ResultRecord,
    regression_threshold_pct: float = 10.0,
    thresholds: RegressionThresholds | None = None,
) -> ComparisonResult:
    active_thresholds = thresholds or RegressionThresholds(
        warning_pct=0.0,
        regression_pct=regression_threshold_pct,
    )
    decode_change = _pct_change(
        baseline.metrics.get("decode_tps") or baseline.metrics.get("tokens_per_sec"),
        candidate.metrics.get("decode_tps") or candidate.metrics.get("tokens_per_sec"),
    )
    ttft_change = _pct_change(baseline.metrics.get("ttft_ms"), candidate.metrics.get("ttft_ms"))

    status = "pass"
    if decode_change is not None:
        if decode_change <= -active_thresholds.regression_pct:
            status = "regression"
        elif decode_change <= -active_thresholds.warning_pct:
            status = "warning"
    if ttft_change is not None:
        if ttft_change >= active_thresholds.regression_pct:
            status = "regression"
        elif ttft_change >= active_thresholds.warning_pct and status == "pass":
            status = "warning"

    return ComparisonResult(
        baseline=baseline,
        candidate=candidate,
        status=status,
        decode_tps_change_pct=decode_change,
        ttft_change_pct=ttft_change,
    )


def render_markdown(comparisons: list[ComparisonResult]) -> str:
    lines = [
        "# RyzenAI OGA 性能对比报告",
        "",
        "| Model | Runner | Tokens | Baseline SDK | Candidate SDK | Decode TPS Change | TTFT Change | Status |",
        "| --- | --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for item in comparisons:
        token_shape = f"{item.candidate.prompt_tokens}+{item.candidate.output_tokens}"
        decode = "" if item.decode_tps_change_pct is None else f"{item.decode_tps_change_pct:.2f}%"
        ttft = "" if item.ttft_change_pct is None else f"{item.ttft_change_pct:.2f}%"
        lines.append(
            "| "
            + " | ".join(
                [
                    item.candidate.model_name,
                    item.candidate.runner,
                    token_shape,
                    item.baseline.sdk_version,
                    item.candidate.sdk_version,
                    decode,
                    ttft,
                    item.status,
                ]
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def render_csv(comparisons: list[ComparisonResult]) -> str:
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "model",
            "runner",
            "prompt_tokens",
            "output_tokens",
            "baseline_sdk",
            "candidate_sdk",
            "decode_tps_change_pct",
            "ttft_change_pct",
            "status",
        ]
    )
    for item in comparisons:
        writer.writerow(
            [
                item.candidate.model_name,
                item.candidate.runner,
                item.candidate.prompt_tokens,
                item.candidate.output_tokens,
                item.baseline.sdk_version,
                item.candidate.sdk_version,
                item.decode_tps_change_pct,
                item.ttft_change_pct,
                item.status,
            ]
        )
    return output.getvalue()
