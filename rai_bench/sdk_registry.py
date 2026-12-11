from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunnerDescriptor:
    name: str
    path: str
    adapter: str
    case_types: tuple[str, ...]
    modalities: tuple[str, ...]
    required: bool = False


@dataclass(frozen=True)
class SdkVersionDescriptor:
    version: str
    oga_version: str
    install_candidates: tuple[str, ...]
    conda_env: str
    llm_example_dir: str
    runners: dict[str, RunnerDescriptor]
    collections: dict[str, str]
    breaking_changes: tuple[str, ...]


def load_sdk_registry(project_root: Path) -> dict[str, SdkVersionDescriptor]:
    config_dir = _resolve_config_dir(project_root)
    descriptors: dict[str, SdkVersionDescriptor] = {}
    if not config_dir.exists():
        return descriptors
    for config_path in sorted(config_dir.glob("ryzenai-*.json")):
        descriptor = load_sdk_descriptor(config_path)
        descriptors[descriptor.version] = descriptor
    return descriptors


def _resolve_config_dir(project_root: Path) -> Path:
    project_config = project_root / "configs" / "sdk"
    if project_config.exists():
        return project_config
    package_root = Path(__file__).resolve().parents[1]
    return package_root / "configs" / "sdk"


def get_sdk_descriptor(version: str, project_root: Path) -> SdkVersionDescriptor:
    registry = load_sdk_registry(project_root)
    try:
        return registry[version]
    except KeyError as exc:
        raise ValueError(f"Unsupported RyzenAI SDK version: {version}") from exc


def load_sdk_descriptor(config_path: Path) -> SdkVersionDescriptor:
    data = json.loads(config_path.read_text(encoding="utf-8"))
    runners = {
        name: RunnerDescriptor(
            name=name,
            path=str(item["path"]),
            adapter=str(item.get("adapter", name)),
            case_types=tuple(item.get("case_types", ())),  # type: ignore[arg-type]
            modalities=tuple(item.get("modalities", ())),  # type: ignore[arg-type]
            required=bool(item.get("required", False)),
        )
        for name, item in dict(data.get("runners", {})).items()
    }
    return SdkVersionDescriptor(
        version=str(data["version"]),
        oga_version=str(data["oga_version"]),
        install_candidates=tuple(data.get("install_candidates", ())),  # type: ignore[arg-type]
        conda_env=str(data["conda_env"]),
        llm_example_dir=str(data.get("llm_example_dir", "LLM/example")),
        runners=runners,
        collections={str(key): str(value) for key, value in dict(data.get("collections", {})).items()},
        breaking_changes=tuple(data.get("breaking_changes", ())),  # type: ignore[arg-type]
    )
