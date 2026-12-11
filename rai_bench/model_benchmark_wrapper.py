from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _copy_file_replace(source: Path, destination: Path, retries: int = 6) -> None:
    """Copy a file, retrying through transient WinError 32 locks after cancel."""
    last_error: OSError | None = None
    for attempt in range(retries):
        try:
            shutil.copy2(source, destination)
            return
        except PermissionError as exc:
            last_error = exc
            # A cancelled previous run may still be releasing model_benchmark.exe.
            time.sleep(0.35 * (attempt + 1))
        except OSError as exc:
            # Windows sometimes surfaces sharing violations as plain OSError.
            if getattr(exc, "winerror", None) != 32 and not isinstance(exc, PermissionError):
                raise
            last_error = exc
            time.sleep(0.35 * (attempt + 1))
    if destination.exists() and destination.stat().st_size > 0:
        # Reuse the already-copied binary if the dying process still holds it.
        return
    if last_error is not None:
        raise last_error


def _copy_deployment_files(source: Path, destination: Path) -> None:
    if not source.exists():
        return
    for item in source.iterdir():
        target = destination / item.name
        if item.is_dir():
            if target.exists():
                try:
                    shutil.rmtree(target)
                except OSError:
                    # Keep the existing tree if a cancelled process still locks files.
                    continue
            try:
                shutil.copytree(item, target)
            except OSError:
                if not target.exists():
                    raise
        else:
            _copy_file_replace(item, target)


def prepare_workdir(sdk_path: Path) -> Path:
    workdir = Path(tempfile.gettempdir()) / "rai_bench_model_benchmark" / sdk_path.name
    workdir.mkdir(parents=True, exist_ok=True)
    example_dir = sdk_path / "LLM" / "example"
    _copy_file_replace(example_dir / "model_benchmark.exe", workdir / "model_benchmark.exe")
    prompt_file = example_dir / "amd_genai_prompt.txt"
    if prompt_file.exists():
        _copy_file_replace(prompt_file, workdir / prompt_file.name)
    _copy_deployment_files(sdk_path / "deployment", workdir)
    return workdir


def _stream_process(argv: list[str], cwd: Path, env: dict[str, str]) -> int:
    """Run model_benchmark.exe and forward every output line to this process stdout."""
    process = subprocess.Popen(
        argv,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    return int(process.wait())


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare RyzenAI model_benchmark.exe dependencies and run it.")
    parser.add_argument("--sdk-path", required=True)
    args, benchmark_args = parser.parse_known_args()
    if benchmark_args[:1] == ["--"]:
        benchmark_args = benchmark_args[1:]

    sdk_path = Path(args.sdk_path)
    print(f"[model_benchmark] preparing workdir for SDK {sdk_path.name}", flush=True)
    workdir = prepare_workdir(sdk_path)
    print(f"[model_benchmark] workdir ready: {workdir}", flush=True)
    env = os.environ.copy()
    env["RYZEN_AI_INSTALLATION_PATH"] = str(sdk_path)
    env["PATH"] = os.pathsep.join([str(workdir), str(sdk_path / "deployment"), env.get("PATH", "")])
    env.setdefault("PYTHONUNBUFFERED", "1")
    print(f"[model_benchmark] launching model_benchmark.exe {' '.join(benchmark_args)}", flush=True)
    return _stream_process([str(workdir / "model_benchmark.exe"), *benchmark_args], workdir, env)


if __name__ == "__main__":
    sys.exit(main())
