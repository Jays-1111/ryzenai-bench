from __future__ import annotations

import argparse
import csv
import json
import re
import time
from dataclasses import dataclass, replace
from io import StringIO
from pathlib import Path
from typing import Callable, Iterable

from .config import BenchmarkCase, HostProfile, SdkManifest
from .platform import conda_env_vars, default_conda_root, resolve_conda_python as platform_resolve_conda_python, rewrite_python_argv
from .dashboard_export import dashboard_record_from_result, write_dashboard_data_js
from .execution import CommandExecutor, CompletedCommand, execute_benchmark_case, persist_attempt, run_subprocess_streaming
from .model_catalog import build_model_store_path, download_model
from .preflight import evaluate_preflight
from .real_171 import build_default_sdk_manifest, detect_host_profile, load_model_manifest_from_dir, write_preflight_result
from .runners import CommandSpec
from .storage import build_artifact_layout
from .storage import ResultRecord


@dataclass(frozen=True)
class SuiteModel:
    repo_id: str
    alias: str
    local_dir: str | None = None


@dataclass(frozen=True)
class SuiteConfig:
    name: str
    sdk_version: str
    models: tuple[SuiteModel, ...]
    cases: tuple[BenchmarkCase, ...]
    auto_download: bool = True
    metrics: tuple[str, ...] = ()


@dataclass(frozen=True)
class SuiteAttempt:
    model: SuiteModel
    case: BenchmarkCase
    attempt_id: str


def load_suite_config(source: Path | dict[str, object]) -> SuiteConfig:
    if isinstance(source, Path):
        data = json.loads(source.read_text(encoding="utf-8"))
    else:
        data = source
    models = tuple(
        SuiteModel(
            repo_id=str(item["repo_id"]),
            alias=str(item.get("alias") or _alias_from_repo(str(item["repo_id"]))),
            local_dir=None if item.get("local_dir") is None else str(item["local_dir"]),
        )
        for item in data.get("models", [])  # type: ignore[union-attr]
    )
    cases = tuple(
        BenchmarkCase(
            name=str(item["name"]),
            runner=str(item["runner"]),
            prompt_file=str(item.get("prompt_file", "")),
            prompt_tokens=int(item["prompt_tokens"]),
            output_tokens=int(item["output_tokens"]),
            repeats=int(item.get("repeats", 1)),
            warmups=int(item.get("warmups", 0)),
        )
        for item in data.get("cases", [])  # type: ignore[union-attr]
    )
    return SuiteConfig(
        name=str(data["name"]),
        sdk_version=str(data.get("sdk_version", "1.7.1")),
        models=models,
        cases=cases,
        auto_download=bool(data.get("auto_download", True)),
        metrics=tuple(data.get("metrics", ())),  # type: ignore[arg-type]
    )


def expand_suite_attempts(
    suite: SuiteConfig,
    only_models: Iterable[str] = (),
    only_cases: Iterable[str] = (),
) -> tuple[SuiteAttempt, ...]:
    model_filter = set(only_models)
    case_filter = set(only_cases)
    attempts: list[SuiteAttempt] = []
    for model in suite.models:
        if model_filter and model.alias not in model_filter and model.repo_id not in model_filter:
            continue
        for case in suite.cases:
            if case_filter and case.name not in case_filter:
                continue
            attempts.append(SuiteAttempt(model=model, case=case, attempt_id=f"{model.alias}-{case.name}"))
    return tuple(attempts)


def write_suite_dashboard_export(output_path: Path, records: Iterable[ResultRecord]) -> None:
    dashboard_records = [dashboard_record_from_result(record) for record in records if record.status == "pass"]
    write_dashboard_data_js(output_path, dashboard_records)


def resolve_suite_model_dir(
    project_root: Path,
    version: str,
    repo_id: str,
    auto_download: bool = True,
    local_dir: str | None = None,
    downloader=download_model,
) -> Path:
    if local_dir:
        return Path(local_dir)
    model_dir = build_model_store_path(project_root, version, repo_id)
    if _is_usable_model_dir(model_dir):
        return model_dir.resolve()
    if auto_download:
        downloaded = downloader(
            repo_id,
            project_root=project_root,
            version=version,
            force_download=model_dir.exists(),
        ).resolve()
        if not _is_usable_model_dir(downloaded):
            raise RuntimeError(f"Downloaded model is incomplete: {downloaded}")
        return downloaded
    return model_dir.resolve()


def _is_usable_model_dir(model_dir: Path) -> bool:
    config_path = model_dir / "genai_config.json"
    if not model_dir.exists() or not config_path.exists():
        return False
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    decoder = config.get("model", {}).get("decoder", {})
    if not isinstance(decoder, dict):
        return True
    filename = decoder.get("filename")
    if filename and not (model_dir / str(filename)).exists():
        return False
    if filename and _looks_like_external_data_is_missing(model_dir / str(filename)):
        return False
    session_options = decoder.get("session_options", {})
    if isinstance(session_options, dict):
        external_data_file = session_options.get("external_data_file")
        if external_data_file:
            external_data_path = model_dir / str(external_data_file)
            if not external_data_path.exists():
                return False
            if _has_missing_nested_bin_reference(external_data_path, model_dir):
                return False
    return True


def _looks_like_external_data_is_missing(onnx_path: Path) -> bool:
    data_path = Path(str(onnx_path) + ".data")
    if data_path.exists():
        return False
    try:
        return onnx_path.stat().st_size < 10 * 1024 * 1024
    except OSError:
        return False


def _has_missing_nested_bin_reference(source_path: Path, model_dir: Path) -> bool:
    try:
        with source_path.open("rb") as handle:
            sample = handle.read(8 * 1024 * 1024)
    except OSError:
        return False
    for match in re.finditer(rb"([A-Za-z0-9_.-]+\.bin)", sample):
        referenced = match.group(1).decode("ascii", errors="ignore")
        if referenced == source_path.name:
            continue
        if not (model_dir / referenced).exists():
            return True
    return False


def render_suite_summary_csv(records: Iterable[ResultRecord]) -> str:
    output = StringIO()
    fieldnames = [
        "model",
        "baseModel",
        "mode",
        "platform",
        "version",
        "prompt",
        "output",
        "ttft",
        "tokenSpeed",
        "e2e",
        "memory",
        "status",
        "attempt_id",
        "runner",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for record in records:
        row = dashboard_record_from_result(record)
        row["status"] = record.status
        row["attempt_id"] = record.attempt_id
        row["runner"] = record.runner
        writer.writerow(row)
    return output.getvalue()


def run_suite(
    suite: SuiteConfig,
    project_root: Path,
    output_root: Path,
    sdk: SdkManifest | None = None,
    host: HostProfile | None = None,
    executor: CommandExecutor | None = None,
    only_models: Iterable[str] = (),
    only_cases: Iterable[str] = (),
    stream_logs: bool = False,
    timeout_seconds: int = 1800,
    dashboard_data_js: Path | None = None,
    event_logger: Callable[[str], None] | None = None,
) -> tuple[ResultRecord, ...]:
    active_sdk = sdk or build_default_sdk_manifest(project_root=project_root)
    active_host = host or detect_host_profile()
    records: list[ResultRecord] = []
    run_id = suite.name
    _reset_suite_raw_results(output_root, run_id)

    for suite_attempt in expand_suite_attempts(suite, only_models=only_models, only_cases=only_cases):
        if event_logger:
            event_logger(f"resolving model {suite_attempt.model.repo_id}")
        active_executor = executor or _conda_streaming_executor(
            active_sdk.conda_env,
            stream_logs=stream_logs,
            prefix=suite_attempt.attempt_id,
        )
        model_dir = resolve_suite_model_dir(
            project_root,
            suite.sdk_version,
            suite_attempt.model.repo_id,
            auto_download=suite.auto_download,
            local_dir=suite_attempt.model.local_dir,
        )
        if event_logger:
            event_logger(f"model ready: {model_dir}")
        prepare_model_runtime_config(model_dir, active_sdk)
        model = load_model_manifest_from_dir(model_dir, sdk_version=suite.sdk_version)
        model = replace(model, name=suite_attempt.model.repo_id.split("/", 1)[-1])
        case = _effective_case(suite_attempt.case, active_sdk)
        case = _clamp_case_to_model_context(case, model.context_length, event_logger=event_logger)
        layout = build_artifact_layout(output_root, run_id, suite_attempt.attempt_id)
        if event_logger:
            event_logger(f"running preflight for {suite_attempt.attempt_id}")
        preflight = evaluate_preflight.from_manifests(active_host, active_sdk, model)
        write_preflight_result(
            output_root / "artifacts" / "logs" / run_id / f"{suite_attempt.attempt_id}.preflight.json",
            preflight.to_dict(),
        )
        if not preflight.ready:
            records.append(
                ResultRecord(
                    run_id=run_id,
                    attempt_id=suite_attempt.attempt_id,
                    status="preflight_blocked",
                    sdk_version=active_sdk.version,
                    model_name=model.name,
                    runner=case.runner,
                    prompt_tokens=case.prompt_tokens,
                    output_tokens=case.output_tokens,
                    hardware=active_host.__dict__,
                    artifacts={"preflight_json": str(layout.preflight_json)},
                    created_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                )
            )
            if stream_logs:
                print(f"[{suite_attempt.attempt_id}] preflight_blocked", flush=True)
            continue

        command_result: CompletedCommand | None = None

        def capturing_executor(command: CommandSpec, timeout: int) -> CompletedCommand:
            nonlocal command_result
            if event_logger:
                event_logger(f"starting command: {' '.join(command.argv)}")
            command_result = active_executor(command, timeout)
            return command_result

        record = execute_benchmark_case(
            active_sdk,
            model,
            case,
            run_id=run_id,
            attempt_id=suite_attempt.attempt_id,
            executor=capturing_executor,
            timeout_seconds=timeout_seconds,
        )
        assert command_result is not None
        record = replace(
            record,
            hardware=active_host.__dict__,
            artifacts={
                "stdout_log": str(layout.stdout_log),
                "stderr_log": str(layout.stderr_log),
                "raw_jsonl": str(layout.raw_jsonl),
                "sqlite_db": str(layout.sqlite_db),
            },
        )
        persist_attempt(layout, record, command_result)
        records.append(record)
        if event_logger:
            event_logger(_format_attempt_result(record, layout.stderr_log))
        if stream_logs:
            print(_format_attempt_result(record, layout.stderr_log), flush=True)

    reports_dir = output_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / f"{run_id}-summary.csv").write_text(render_suite_summary_csv(records), encoding="utf-8")
    dashboard_output = dashboard_data_js or reports_dir / f"{run_id}-dashboard-data.js"
    write_suite_dashboard_export(dashboard_output, records)
    return tuple(records)


def _reset_suite_raw_results(output_root: Path, run_id: str) -> None:
    raw_jsonl = output_root / "results" / "raw" / f"{run_id}.jsonl"
    if raw_jsonl.exists():
        raw_jsonl.unlink()


def _format_attempt_result(record: ResultRecord, stderr_log: Path) -> str:
    metrics = record.metrics
    summary = f"[{record.attempt_id}] {record.status}"
    if record.status == "pass":
        timing_parts = []
        if "ttft_ms" in metrics:
            timing_parts.append(f"ttft={metrics['ttft_ms']:.2f}ms")
        if "decode_tps" in metrics:
            timing_parts.append(f"decode={metrics['decode_tps']:.2f}tps")
        elif "tokens_per_sec" in metrics:
            timing_parts.append(f"tokens={metrics['tokens_per_sec']:.2f}tps")
        if "total_ms" in metrics:
            timing_parts.append(f"total={metrics['total_ms']:.2f}ms")
        if timing_parts:
            summary = f"{summary} " + " ".join(timing_parts)
    else:
        summary = f"{summary} stderr={stderr_log}"
        try:
            lines = [line.strip() for line in stderr_log.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
        except OSError:
            lines = []
        if lines:
            summary = f"{summary} detail={' | '.join(lines[-8:])}"
    return summary


def prepare_model_runtime_config(model_dir: Path, sdk: SdkManifest) -> None:
    config_path = model_dir / "genai_config.json"
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding="utf-8"))
        decoder = config.get("model", {}).get("decoder", {})
        if isinstance(decoder, dict):
            session_options = decoder.get("session_options", {})
            if isinstance(session_options, dict):
                custom_ops_library = session_options.get("custom_ops_library")
                if custom_ops_library and not Path(str(custom_ops_library)).is_absolute():
                    deployment_custom_ops = Path(sdk.install_path) / "deployment" / str(custom_ops_library)
                    if deployment_custom_ops.exists():
                        session_options["custom_ops_library"] = str(deployment_custom_ops)
                        config_path.write_text(json.dumps(config, indent=4), encoding="utf-8")
    _ensure_compatible_chat_template(model_dir)


def _ensure_compatible_chat_template(model_dir: Path) -> None:
    jinja_path = model_dir / "chat_template.jinja"
    if jinja_path.exists():
        return
    tokenizer_config_path = model_dir / "tokenizer_config.json"
    if not tokenizer_config_path.exists():
        return
    tokenizer_config = json.loads(tokenizer_config_path.read_text(encoding="utf-8"))
    template = tokenizer_config.get("chat_template")
    if not isinstance(template, str) or not template:
        return
    normalized = (
        template.replace("messages[0].role", "messages[0]['role']")
        .replace("messages[0].content", "messages[0]['content']")
        .replace("message.role", "message['role']")
        .replace("message.content", "message['content']")
    )
    jinja_path.write_text(normalized, encoding="utf-8")


def _effective_case(case: BenchmarkCase, sdk: SdkManifest) -> BenchmarkCase:
    if case.prompt_file:
        return case
    needs_prompt_file = case.runner == "model_chat" or (
        case.runner == "model_benchmark" and sdk.version.startswith("1.7")
    )
    if not needs_prompt_file:
        return case
    return replace(case, prompt_file=str(Path(sdk.install_path) / "LLM" / "example" / "amd_genai_prompt.txt"))


def _clamp_case_to_model_context(
    case: BenchmarkCase,
    max_sequence: int,
    event_logger: Callable[[str], None] | None = None,
) -> BenchmarkCase:
    """Keep prompt+output inside genai search.max_length with 1-token headroom.

    model_benchmark with -l N often materializes Input_shape N+1. Exceeding
    search.max_length triggers DynamicPad "No valid dynamic shape found".
    """
    if max_sequence <= 1:
        return case
    budget = max_sequence - 1
    output_tokens = max(1, min(case.output_tokens, budget - 1))
    prompt_tokens = max(1, min(case.prompt_tokens, budget - output_tokens))
    if prompt_tokens == case.prompt_tokens and output_tokens == case.output_tokens:
        return case
    if event_logger:
        event_logger(
            "clamped tokens "
            f"{case.prompt_tokens}+{case.output_tokens} -> {prompt_tokens}+{output_tokens} "
            f"(model max_length={max_sequence})"
        )
    return replace(case, prompt_tokens=prompt_tokens, output_tokens=output_tokens)


def _conda_streaming_executor(conda_env: str, stream_logs: bool, prefix: str | None = None) -> CommandExecutor:
    def execute(command: CommandSpec, timeout_seconds: int) -> CompletedCommand:
        env = dict(command.env)
        env.update(_conda_env_vars(conda_env))
        argv = _rewrite_for_conda_env(command.argv, conda_env)
        wrapped = CommandSpec(
            argv=argv,
            cwd=command.cwd,
            env=env,
        )
        return run_subprocess_streaming(
            wrapped,
            timeout_seconds,
            stream_logs=stream_logs,
            prefix=prefix,
            stream_filter=_concise_runner_stream_filter if stream_logs else None,
        )

    return execute


def _concise_runner_stream_filter(stream_name: str, line: str) -> str | None:
    clean_line = _strip_ansi(line)
    text = clean_line.strip()
    if not text:
        return None
    if stream_name == "stdout":
        if text.startswith("Model loaded in"):
            return clean_line
        if text.startswith("Prompt length:"):
            return clean_line
        return None
    if "DEPRECATED session option" in text:
        return None
    if text.startswith("RuntimeError:"):
        return clean_line
    return None


def _strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def resolve_conda_python(conda_env: str, conda_root: Path | None = None) -> Path:
    return platform_resolve_conda_python(conda_env, conda_root)


def _default_conda_root() -> Path:
    return default_conda_root()


def _rewrite_for_conda_env(argv: list[str], conda_env: str) -> list[str]:
    return rewrite_python_argv(argv, conda_env)


def _conda_env_vars(conda_env: str) -> dict[str, str]:
    return conda_env_vars(conda_env)


def _alias_from_repo(repo_id: str) -> str:
    return repo_id.split("/", 1)[-1].lower().replace("_", "-")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run configured RyzenAI 1.7.1 benchmark suites.")
    parser.add_argument("--config", default="configs/suites/qwen-smoke.json")
    parser.add_argument("--suite", help="Shortcut suite name, currently maps to configs/suites/<suite>.json")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--output-root", default="real_output")
    parser.add_argument("--only-model", action="append", default=[])
    parser.add_argument("--only-case", action="append", default=[])
    parser.add_argument("--stream-logs", action="store_true")
    parser.add_argument("--timeout-seconds", type=int, default=1800)
    parser.add_argument("--dashboard-data-js")
    parser.add_argument("--dry-run", action="store_true")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    project_root = Path(args.project_root).resolve()
    output_root = Path(args.output_root).resolve()
    config_path = project_root / "configs" / "suites" / f"{args.suite}.json" if args.suite else Path(args.config)
    suite = load_suite_config(config_path)
    attempts = expand_suite_attempts(suite, only_models=args.only_model, only_cases=args.only_case)
    print(f"Loaded suite {suite.name}: {len(attempts)} attempts")
    for attempt in attempts:
        print(
            f"- {attempt.attempt_id}: {attempt.model.repo_id} "
            f"{attempt.case.runner} {attempt.case.prompt_tokens}+{attempt.case.output_tokens}"
        )
    if args.dry_run:
        return
    records = run_suite(
        suite,
        project_root=project_root,
        output_root=output_root,
        only_models=args.only_model,
        only_cases=args.only_case,
        stream_logs=args.stream_logs,
        timeout_seconds=args.timeout_seconds,
        dashboard_data_js=None if args.dashboard_data_js is None else Path(args.dashboard_data_js),
    )
    passed = sum(1 for record in records if record.status == "pass")
    print(f"Completed suite {suite.name}: {passed}/{len(records)} passed")
    print(f"Summary CSV: {output_root / 'reports' / f'{suite.name}-summary.csv'}")
    print(f"Dashboard data: {output_root / 'reports' / f'{suite.name}-dashboard-data.js'}")


if __name__ == "__main__":
    main()
