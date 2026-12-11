"""Check a machine before using RyzenAI Bench.

The default path runs the unit tests and prints SDK, APU, and Python runtime.
``--benchmark`` runs the dashboard debug profile: model_benchmark 1024/128, one
repeat, one warmup.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rai_bench.platform import resolve_conda_python, select_runtime_python, venv_python
from rai_bench.real_171 import detect_host_profile
from rai_bench.sdk_manager import detect_sdk
from rai_bench.sdk_registry import get_sdk_descriptor


def project_root_from_here() -> Path:
    return ROOT


def run_unit_tests(root: Path) -> int:
    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=root,
        check=False,
    )
    return int(completed.returncode)


def print_runtime(conda_env: str) -> None:
    conda_python = resolve_conda_python(conda_env)
    bundled_python = venv_python(conda_env)
    selected = select_runtime_python(conda_python, bundled_python)
    if selected == conda_python:
        source = "conda"
    elif selected == bundled_python:
        source = "python_env"
    else:
        source = "missing"
    print(f"python runtime: {source}")
    print(f"conda python: {conda_python} exists={conda_python.is_file()}")
    print(f"venv python: {bundled_python} exists={bundled_python.is_file()}")


def print_environment(root: Path, sdk_version: str, sdk_dir: str) -> tuple[int, object, object]:
    descriptor = get_sdk_descriptor(sdk_version, root)
    snapshot = detect_sdk(root, descriptor)
    host = detect_host_profile()
    install = Path(sdk_dir) if sdk_dir else (Path(snapshot.install_path) if snapshot.install_path else None)
    print(f"sdk {sdk_version}: {snapshot.status}")
    print(f"sdk path: {install or '-'}")
    print(f"runners: {snapshot.runners}")
    if snapshot.blockers:
        print(f"blockers: {', '.join(snapshot.blockers)}")
    print(f"platform: {host.os_family} {host.apu_type} {host.name}")
    print_runtime(descriptor.conda_env)
    return (0 if snapshot.status == "ready" or sdk_dir else 2), descriptor, install


def run_debug_benchmark(descriptor, install: Path, model_dir: Path) -> int:
    from rai_bench.batch_171 import _conda_streaming_executor, _effective_case
    from rai_bench.config import BenchmarkCase, SdkManifest
    from rai_bench.execution import execute_benchmark_case
    from rai_bench.real_171 import load_model_manifest_from_dir

    sdk = SdkManifest(
        version=descriptor.version,
        install_path=str(install),
        conda_env=descriptor.conda_env,
        oga_version=descriptor.oga_version,
        llm_example_dir=descriptor.llm_example_dir,
        runners={name: runner.path for name, runner in descriptor.runners.items()},
    )
    model = load_model_manifest_from_dir(model_dir, sdk.version)
    case = _effective_case(
        BenchmarkCase(
            name="debug",
            runner="model_benchmark",
            prompt_file="",
            prompt_tokens=1024,
            output_tokens=128,
            repeats=1,
            warmups=1,
        ),
        sdk,
    )
    print("benchmark: debug model_benchmark 1024/128 r1 w1")
    record = execute_benchmark_case(
        sdk,
        model,
        case,
        run_id="verify-debug",
        attempt_id="model_benchmark-1",
        executor=_conda_streaming_executor(sdk.conda_env, stream_logs=True, prefix="debug"),
        timeout_seconds=900,
    )
    print(f"benchmark status: {record.status}")
    print(f"metrics: {record.metrics}")
    return 0 if record.status == "pass" else 3


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify this RyzenAI Bench copy on the current machine.")
    parser.add_argument("--sdk-version", default="1.8.0")
    parser.add_argument("--sdk-dir", default="")
    parser.add_argument("--model-dir", default="")
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--benchmark", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = project_root_from_here()
    print(f"project: {root}")
    print(f"python: {sys.version.split()[0]} {sys.executable}")
    if not args.skip_tests:
        print("unit tests:")
        if run_unit_tests(root) != 0:
            return 1
    status, descriptor, install = print_environment(root, args.sdk_version, args.sdk_dir)
    if args.benchmark:
        if not args.model_dir:
            print("benchmark needs --model-dir")
            return 2
        if install is None or not install.exists():
            print("benchmark needs a detected SDK or --sdk-dir")
            return 2
        return run_debug_benchmark(descriptor, install, Path(args.model_dir))
    print("dashboard: .\\scripts\\run_dashboard.ps1")
    print("python env: .\\scripts\\create_python_env.ps1 -SdkVersion 1.8.0")
    return 0 if status == 0 or not args.benchmark else status


if __name__ == "__main__":
    raise SystemExit(main())
