from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Iterable

from .components import resolve_sdk_dir
from .config import BenchmarkCase, HostProfile, ModelManifest, SdkManifest
from .execution import CompletedCommand, execute_benchmark_case, persist_attempt
from .platform import conda_env_vars, host_name, os_family_name, read_cpu_name, read_pci_device_ids, resolve_conda_python, rewrite_python_argv
from .preflight import evaluate_preflight, parse_apu_type_from_pnputil
from .storage import build_artifact_layout


DEFAULT_SDK_DIR = Path("C:/Program Files/RyzenAI/1.7.1")
DEFAULT_PROJECT_ROOT = Path.cwd()


def build_default_sdk_manifest(
    install_path: str | Path | None = None,
    project_root: str | Path | None = None,
) -> SdkManifest:
    if install_path:
        path = Path(install_path)
    else:
        fallback = Path(os.environ.get("RYZEN_AI_INSTALLATION_PATH") or DEFAULT_SDK_DIR)
        path = resolve_sdk_dir(Path(project_root or DEFAULT_PROJECT_ROOT), "1.7.1", fallback)
    return SdkManifest(
        version="1.7.1",
        install_path=str(path),
        conda_env="ryzen-ai-1.7.1",
        oga_version="0.11.2",
        llm_example_dir="LLM/example",
        runners={
            "model_benchmark": "LLM/example/model_benchmark.exe",
            "model_chat": "LLM/example/model_chat.py",
        },
    )


def discover_oga_models(
    search_roots: Iterable[Path] | None = None,
    project_root: str | Path | None = None,
) -> tuple[Path, ...]:
    active_project_root = Path(project_root or DEFAULT_PROJECT_ROOT)
    roots = tuple(
        search_roots
        or (
            active_project_root / "models" / "ryzenai" / "1.7.1",
            Path.home() / ".cache" / "huggingface" / "hub",
            Path("C:/sj/RyzenAI"),
        )
    )
    found: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        for config_path in root.rglob("genai_config.json"):
            model_dir = config_path.parent
            normalized = str(model_dir).lower()
            if "ryzenai" in normalized and model_dir not in found:
                found.append(model_dir)
    return tuple(sorted(found, key=lambda path: _model_priority(path, active_project_root)))


def _model_priority(path: Path, project_root: Path = DEFAULT_PROJECT_ROOT) -> tuple[int, int, str]:
    lowered = str(path).lower()
    in_project_store = _is_relative_to(path, project_root / "models" / "ryzenai" / "1.7.1")
    location_rank = 0 if in_project_store else 1
    if "smollm" in lowered:
        return (location_rank, 0, lowered)
    if "135m" in lowered:
        return (location_rank, 1, lowered)
    if "deepseek" in lowered or "1.5b" in lowered:
        return (location_rank, 2, lowered)
    if "gpt-oss" in lowered:
        return (location_rank, 5, lowered)
    return (location_rank, 3, lowered)


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def read_genai_max_sequence_length(model_dir: Path) -> int | None:
    """Return the effective runtime sequence limit from genai_config.json.

    Prefer search.max_length when present: NPU graphs often ship a smaller
    max_length than model.context_length, and exceeding it yields
    DynamicPad "No valid dynamic shape found".
    """
    config_path = model_dir / "genai_config.json"
    if not config_path.is_file():
        return None
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(config, dict):
        return None
    model_ctx = config.get("model", {})
    search = config.get("search", {})
    context_length = 0
    if isinstance(model_ctx, dict) and model_ctx.get("context_length") is not None:
        try:
            context_length = int(model_ctx.get("context_length") or 0)
        except (TypeError, ValueError):
            context_length = 0
    search_max = None
    if isinstance(search, dict) and search.get("max_length") is not None:
        try:
            search_max = int(search.get("max_length"))
        except (TypeError, ValueError):
            search_max = None
    if search_max is not None and search_max > 0:
        if context_length <= 0:
            return search_max
        return min(context_length, search_max)
    if context_length > 0:
        return context_length
    return None


def load_model_manifest_from_dir(model_dir: Path, sdk_version: str = "1.7.1") -> ModelManifest:
    config = json.loads((model_dir / "genai_config.json").read_text(encoding="utf-8"))
    context_length = read_genai_max_sequence_length(model_dir) or int(
        config.get("model", {}).get("context_length", 0) or 0
    )
    execution_mode = _infer_execution_mode(model_dir, config)
    return ModelManifest(
        name=model_dir.name,
        local_path=str(model_dir),
        family="oga",
        execution_mode=execution_mode,
        compatible_sdk_versions=(sdk_version,),
        context_length=context_length,
        source="local",
    )


def _infer_execution_mode(model_dir: Path, config: dict[str, object]) -> str:
    lowered = str(model_dir).lower()
    provider_options = (
        config.get("model", {})
        .get("decoder", {})
        .get("session_options", {})
        .get("provider_options", [])
    )
    ryzenai_options = {}
    if provider_options:
        first = provider_options[0]
        if isinstance(first, dict):
            ryzenai_options = first.get("RyzenAI", {}) or {}
    if "hybrid_opt_free_after_prefill" in ryzenai_options:
        return "hybrid"
    if "full" in lowered:
        return "npu_full_fusion"
    if "npu" in lowered:
        return "npu_token_fusion"
    return "hybrid"


def detect_host_profile() -> HostProfile:
    apu_type = parse_apu_type_from_pnputil(read_pci_device_ids()) or "unknown"
    return HostProfile(
        name=host_name(),
        os_family=os_family_name(),
        apu_type=apu_type,
        cpu_name=read_cpu_name(),
    )


def write_preflight_result(output_path: Path, payload: dict[str, object]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _conda_executor(conda_env: str):
    def execute(command, timeout_seconds: int) -> CompletedCommand:
        start = time.perf_counter()
        env = os.environ.copy()
        env.update(command.env)
        if resolve_conda_python(conda_env).is_file():
            argv = ["conda", "run", "-n", conda_env, *command.argv]
        else:
            env.update(conda_env_vars(conda_env))
            argv = rewrite_python_argv(list(command.argv), conda_env)
        completed = subprocess.run(
            argv,
            cwd=command.cwd,
            env=env,
            capture_output=True,
            text=True,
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

    return execute


def run_real_smoke(args: argparse.Namespace) -> int:
    sdk = build_default_sdk_manifest(args.sdk_dir, args.project_root)
    model_dir = Path(args.model_dir) if args.model_dir else _select_default_model(args.project_root)
    if model_dir is None:
        print("No RyzenAI OGA model found. Pass --model-dir <path containing genai_config.json>.")
        return 2

    model = load_model_manifest_from_dir(model_dir, sdk.version)
    host = detect_host_profile()
    preflight = evaluate_preflight.from_manifests(host, sdk, model)
    output_root = Path(args.output_root)
    preflight_path = output_root / "artifacts" / "logs" / args.run_id / "preflight.json"
    write_preflight_result(preflight_path, preflight.to_dict())

    print(f"SDK: {sdk.install_path}")
    print(f"Model: {model.local_path}")
    print(f"APU: {host.apu_type}")
    print(f"Preflight ready: {preflight.ready}")
    if preflight.blockers:
        print(f"Blockers: {', '.join(preflight.blockers)}")
        return 3
    if args.preflight_only:
        print(f"Preflight JSON: {preflight_path}")
        return 0

    prompt_file = args.prompt_file or str(Path(sdk.install_path) / "LLM" / "example" / "amd_genai_prompt.txt")
    case = BenchmarkCase(
        name="ryzenai-1.7.1-real-smoke",
        runner=args.runner,
        prompt_file=prompt_file,
        prompt_tokens=args.prompt_tokens,
        output_tokens=args.output_tokens,
        repeats=1,
        warmups=0,
    )
    attempt_id = f"{case.runner}-attempt-1"
    layout = build_artifact_layout(output_root, args.run_id, attempt_id)
    command_result = None

    def capturing_executor(command, timeout_seconds: int) -> CompletedCommand:
        nonlocal command_result
        command_result = _conda_executor(sdk.conda_env)(command, timeout_seconds)
        return command_result

    attempt = execute_benchmark_case(
        sdk,
        model,
        case,
        run_id=args.run_id,
        attempt_id=attempt_id,
        executor=capturing_executor,
        timeout_seconds=args.timeout_seconds,
    )
    assert command_result is not None
    persist_attempt(layout, attempt, command_result)
    print(f"Attempt status: {attempt.status}")
    print(f"Metrics: {attempt.metrics}")
    print(f"Raw JSONL: {layout.raw_jsonl}")
    print(f"SQLite: {layout.sqlite_db}")
    print(f"stdout: {layout.stdout_log}")
    print(f"stderr: {layout.stderr_log}")
    return 0 if attempt.status == "pass" else 4


def _select_default_model(project_root: str | Path | None = None) -> Path | None:
    models = discover_oga_models(project_root=project_root)
    return models[0] if models else None


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a real RyzenAI 1.7.1 OGA smoke test.")
    parser.add_argument("--sdk-dir")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--model-dir")
    parser.add_argument("--runner", choices=("model_chat", "model_benchmark"), default="model_chat")
    parser.add_argument("--prompt-file")
    parser.add_argument("--prompt-tokens", type=int, default=128)
    parser.add_argument("--output-tokens", type=int, default=32)
    parser.add_argument("--timeout-seconds", type=int, default=1800)
    parser.add_argument("--output-root", default="real_output")
    parser.add_argument("--run-id", default="ryzenai-1.7.1-real-smoke")
    parser.add_argument("--preflight-only", action="store_true")
    return parser


def main() -> None:
    raise SystemExit(run_real_smoke(build_arg_parser().parse_args()))


if __name__ == "__main__":
    main()
