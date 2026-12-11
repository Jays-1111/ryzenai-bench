from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable

from .config import BenchmarkCase, ModelManifest, SdkManifest
from .metrics import collect_static_model_metrics, process_memory_mb
from .runners import (
    CommandSpec,
    build_command,
    classify_runner_error,
    parse_model_benchmark_output,
    parse_model_chat_timings,
    parse_vlm_benchmark_output,
    parse_vlm_output,
)
from .storage import ArtifactLayout, ResultRecord, append_jsonl, insert_result


def terminate_process_tree(process: subprocess.Popen, grace_seconds: float = 2.0) -> None:
    """Kill a process and its children so Windows file locks are released.

    Cancelling only the Python wrapper leaves model_benchmark.exe alive, which
    keeps model_benchmark.exe / DLL copies locked and breaks the next run.
    """
    if process.poll() is not None:
        return
    pid = process.pid
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            text=True,
            check=False,
        )
    else:
        try:
            process.kill()
        except OSError:
            pass
    deadline = time.perf_counter() + grace_seconds
    while process.poll() is None and time.perf_counter() < deadline:
        time.sleep(0.05)
    if process.poll() is None:
        try:
            process.kill()
        except OSError:
            pass
        try:
            process.wait(timeout=grace_seconds)
        except Exception:
            pass
    # Give Windows a beat to drop file handles after the tree exits.
    time.sleep(0.35)


@dataclass(frozen=True)
class CompletedCommand:
    return_code: int
    stdout: str
    stderr: str
    elapsed_ms: float
    peak_working_set_mb: float | None = None
    peak_private_bytes_mb: float | None = None


CommandExecutor = Callable[[CommandSpec, int], CompletedCommand]
StreamFilter = Callable[[str, str], str | None]


def run_subprocess(command: CommandSpec, timeout_seconds: int) -> CompletedCommand:
    env = os.environ.copy()
    env.update(command.env)
    start = time.perf_counter()
    completed = subprocess.run(
        command.argv,
        cwd=command.cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_seconds,
        check=False,
    )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return CompletedCommand(
        return_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        elapsed_ms=elapsed_ms,
    )


def run_subprocess_streaming(
    command: CommandSpec,
    timeout_seconds: int,
    stream_logs: bool = False,
    prefix: str | None = None,
    stream_filter: StreamFilter | None = None,
    stream_callback: Callable[[str, str], None] | None = None,
    cancel_callback: Callable[[], bool] | None = None,
) -> CompletedCommand:
    env = os.environ.copy()
    env.update(command.env)
    start = time.perf_counter()
    process = subprocess.Popen(
        command.argv,
        cwd=command.cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    stdout_parts: list[str] = []
    stderr_parts: list[str] = []
    label = f"[{prefix}] " if prefix else ""

    def read_stream(stream_name: str, stream, sink: list[str], target) -> None:
        assert stream is not None
        for line in stream:
            sink.append(line)
            if stream_callback:
                stream_callback(stream_name, line)
            if stream_logs:
                display_line = stream_filter(stream_name, line) if stream_filter else line
                if display_line is None:
                    continue
                target.write(f"{label}{display_line}")
                target.flush()

    stdout_thread = threading.Thread(target=read_stream, args=("stdout", process.stdout, stdout_parts, sys.stdout))
    stderr_thread = threading.Thread(target=read_stream, args=("stderr", process.stderr, stderr_parts, sys.stderr))
    stdout_thread.start()
    stderr_thread.start()
    peak_working_set_mb: float | None = None
    peak_private_bytes_mb: float | None = None
    cancelled = False

    try:
        while process.poll() is None:
            if cancel_callback and cancel_callback():
                cancelled = True
                terminate_process_tree(process)
                break
            if time.perf_counter() - start > timeout_seconds:
                terminate_process_tree(process)
                break
            memory = process_memory_mb(process.pid)
            working_set = memory.get("working_set_mb")
            private_bytes = memory.get("private_bytes_mb")
            if working_set is not None:
                peak_working_set_mb = max(peak_working_set_mb or 0.0, working_set)
            if private_bytes is not None:
                peak_private_bytes_mb = max(peak_private_bytes_mb or 0.0, private_bytes)
            time.sleep(0.25)
    finally:
        if process.poll() is None:
            terminate_process_tree(process)
        return_code = process.wait()
        for stream in (process.stdout, process.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        stdout_thread.join(timeout=5)
        stderr_thread.join(timeout=5)

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return CompletedCommand(
        return_code=return_code,
        stdout="".join(stdout_parts),
        stderr="".join(stderr_parts) + ("\ncancelled by user\n" if cancelled else ""),
        elapsed_ms=elapsed_ms,
        peak_working_set_mb=peak_working_set_mb,
        peak_private_bytes_mb=peak_private_bytes_mb,
    )


def _parse_metrics(case: BenchmarkCase, completed: CompletedCommand) -> dict[str, float]:
    if case.runner == "model_benchmark":
        metrics = parse_model_benchmark_output(completed.stdout)
    elif case.runner == "model_chat":
        metrics = parse_model_chat_timings(completed.stdout)
    elif case.runner == "vlm_run":
        metrics = parse_vlm_output(completed.stdout)
    elif case.runner == "vlm_benchmark":
        metrics = parse_vlm_benchmark_output(completed.stdout)
    else:
        metrics = {}
    metrics.setdefault("total_ms", round(completed.elapsed_ms, 3))
    if completed.peak_working_set_mb is not None:
        metrics.setdefault("peak_working_set_mb", completed.peak_working_set_mb)
    if completed.peak_private_bytes_mb is not None:
        metrics.setdefault("peak_private_bytes_mb", completed.peak_private_bytes_mb)
    return metrics


def execute_benchmark_case(
    sdk: SdkManifest,
    model: ModelManifest,
    case: BenchmarkCase,
    run_id: str,
    attempt_id: str,
    executor: CommandExecutor = run_subprocess,
    timeout_seconds: int = 1800,
) -> ResultRecord:
    command = build_command(sdk, model, case)
    completed = executor(command, timeout_seconds)
    metrics = _parse_metrics(case, completed)
    metrics.update(collect_static_model_metrics(model))
    status = "pass" if completed.return_code == 0 else classify_runner_error(completed.return_code, completed.stderr)
    return ResultRecord(
        run_id=run_id,
        attempt_id=attempt_id,
        status=status or "runtime_crash",
        sdk_version=sdk.version,
        model_name=model.name,
        runner=case.runner,
        prompt_tokens=case.prompt_tokens,
        output_tokens=case.output_tokens,
        metrics=metrics,
        hardware={},
        artifacts={},
        created_at=time.strftime("%Y-%m-%d %H:%M:%S"),
    )


def persist_attempt(layout: ArtifactLayout, attempt: ResultRecord, completed: CompletedCommand) -> None:
    layout.stdout_log.parent.mkdir(parents=True, exist_ok=True)
    layout.stdout_log.write_text(completed.stdout, encoding="utf-8")
    layout.stderr_log.write_text(completed.stderr, encoding="utf-8")
    append_jsonl(layout.raw_jsonl, attempt)
    insert_result(layout.sqlite_db, attempt)
