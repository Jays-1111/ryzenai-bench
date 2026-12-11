from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MvpScope:
    os_family: str
    sdk_versions: tuple[str, ...]
    supported_apus: tuple[str, ...]
    model_family: str
    runners: tuple[str, ...]


@dataclass(frozen=True)
class SdkManifest:
    version: str
    install_path: str
    conda_env: str
    oga_version: str
    llm_example_dir: str
    runners: dict[str, str] = field(default_factory=dict)
    model_collections: tuple[str, ...] = ()
    known_breaking_changes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModelManifest:
    name: str
    local_path: str
    family: str
    execution_mode: str
    compatible_sdk_versions: tuple[str, ...]
    context_length: int
    source: str = "local"
    revision: str | None = None


@dataclass(frozen=True)
class BenchmarkCase:
    name: str
    runner: str
    prompt_file: str
    prompt_tokens: int
    output_tokens: int
    repeats: int
    warmups: int
    prompt_text: str = ""
    image_file: str = ""
    video_file: str = ""


@dataclass(frozen=True)
class HostProfile:
    name: str
    os_family: str
    apu_type: str
    os_build: str | None = None
    npu_driver: str | None = None
    gpu_driver: str | None = None
    power_mode: str | None = None
    cpu_name: str = ""


def mvp_scope() -> MvpScope:
    return MvpScope(
        os_family="windows",
        sdk_versions=("1.7", "1.7.1", "1.8.0", "1.9.0"),
        supported_apus=("STX", "KRK"),
        model_family="oga",
        runners=("model_benchmark", "model_chat", "vlm_run", "vlm_benchmark", "ryzenai_server", "lemonade_api"),
    )


def validate_sdk_manifest(manifest: SdkManifest) -> list[str]:
    errors: list[str] = []
    if not manifest.version:
        errors.append("missing_sdk_version")
    if not manifest.install_path:
        errors.append("missing_install_path")
    if not manifest.oga_version:
        errors.append("missing_oga_version")
    if not manifest.llm_example_dir:
        errors.append("missing_llm_example_dir")
    if not manifest.runners:
        errors.append("missing_runners")
    for runner_name, runner_path in manifest.runners.items():
        if runner_name not in mvp_scope().runners:
            errors.append(f"unsupported_runner:{runner_name}")
        if not runner_path:
            errors.append(f"missing_runner_path:{runner_name}")
    return errors


def validate_model_manifest(manifest: ModelManifest) -> list[str]:
    errors: list[str] = []
    if manifest.family != mvp_scope().model_family:
        errors.append("unsupported_model_family")
    if manifest.execution_mode not in {
        "hybrid",
        "npu_token_fusion",
        "npu_full_fusion",
        "npu_basic",
        "npu_eager",
    }:
        errors.append("unsupported_execution_mode")
    if not manifest.compatible_sdk_versions:
        errors.append("missing_compatible_sdk_versions")
    if manifest.context_length < 0:
        errors.append("invalid_context_length")
    return errors


def validate_benchmark_case(case: BenchmarkCase, model: ModelManifest) -> list[str]:
    errors: list[str] = []
    if case.runner not in mvp_scope().runners:
        errors.append("unsupported_runner")
    if case.prompt_tokens < 0 or case.output_tokens < 0:
        errors.append("negative_token_count")
    total_tokens = case.prompt_tokens + case.output_tokens
    if model.execution_mode == "npu_full_fusion" and total_tokens > 4096:
        errors.append("total_tokens_exceed_full_fusion_limit")
    if model.context_length and total_tokens > model.context_length:
        errors.append("total_tokens_exceed_model_context_length")
    if case.repeats < 1:
        errors.append("invalid_repeats")
    if case.warmups < 0:
        errors.append("invalid_warmups")
    return errors


def validate_host_profile(profile: HostProfile, require_oga_npu: bool) -> list[str]:
    errors: list[str] = []
    if profile.os_family != "windows":
        errors.append("unsupported_os_family")
    if require_oga_npu and profile.apu_type not in mvp_scope().supported_apus:
        errors.append("unsupported_apu_for_oga_npu")
    return errors


def load_sdk_manifest(data: dict[str, object]) -> SdkManifest:
    return SdkManifest(
        version=str(data["version"]),
        install_path=str(data["install_path"]),
        conda_env=str(data["conda_env"]),
        oga_version=str(data["oga_version"]),
        llm_example_dir=str(data["llm_example_dir"]),
        runners=dict(data.get("runners", {})),  # type: ignore[arg-type]
        model_collections=tuple(data.get("model_collections", ())),  # type: ignore[arg-type]
        known_breaking_changes=tuple(data.get("known_breaking_changes", ())),  # type: ignore[arg-type]
    )


def load_model_manifest(data: dict[str, object]) -> ModelManifest:
    return ModelManifest(
        name=str(data["name"]),
        local_path=str(data["local_path"]),
        family=str(data["family"]),
        execution_mode=str(data["execution_mode"]),
        compatible_sdk_versions=tuple(data["compatible_sdk_versions"]),  # type: ignore[arg-type]
        context_length=int(data["context_length"]),
        source=str(data.get("source", "local")),
        revision=None if data.get("revision") is None else str(data["revision"]),
    )


def load_benchmark_case(data: dict[str, object]) -> BenchmarkCase:
    return BenchmarkCase(
        name=str(data["name"]),
        runner=str(data["runner"]),
        prompt_file=str(data["prompt_file"]),
        prompt_tokens=int(data["prompt_tokens"]),
        output_tokens=int(data["output_tokens"]),
        repeats=int(data["repeats"]),
        warmups=int(data["warmups"]),
        prompt_text=str(data.get("prompt_text", "")),
        image_file=str(data.get("image_file", "")),
        video_file=str(data.get("video_file", "")),
    )


def load_host_profile(data: dict[str, object]) -> HostProfile:
    return HostProfile(
        name=str(data["name"]),
        os_family=str(data["os_family"]),
        apu_type=str(data["apu_type"]),
        os_build=None if data.get("os_build") is None else str(data["os_build"]),
        npu_driver=None if data.get("npu_driver") is None else str(data["npu_driver"]),
        gpu_driver=None if data.get("gpu_driver") is None else str(data["gpu_driver"]),
        power_mode=None if data.get("power_mode") is None else str(data["power_mode"]),
        cpu_name=str(data.get("cpu_name") or ""),
    )
