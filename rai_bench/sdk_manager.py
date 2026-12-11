from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .sdk_registry import SdkVersionDescriptor


@dataclass(frozen=True)
class SdkDetectionSnapshot:
    sdk_version: str
    status: str
    install_path: str | None
    oga_version: str
    conda_env: str
    runners: dict[str, str]
    modalities: tuple[str, ...]
    blockers: tuple[str, ...]
    installers: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def detect_sdk(project_root: Path, descriptor: SdkVersionDescriptor) -> SdkDetectionSnapshot:
    install_path = _resolve_install_path(project_root, descriptor)
    installers = tuple(str(path) for path in find_installers(project_root, descriptor.version))
    if install_path is None:
        return SdkDetectionSnapshot(
            sdk_version=descriptor.version,
            status="missing",
            install_path=None,
            oga_version=descriptor.oga_version,
            conda_env=descriptor.conda_env,
            runners={name: "missing" for name in descriptor.runners},
            modalities=(),
            blockers=("sdk_install_path",),
            installers=installers,
        )

    runners: dict[str, str] = {}
    blockers: list[str] = []
    modality_set: set[str] = set()
    for name, runner in descriptor.runners.items():
        runner_path = install_path / runner.path
        if runner_path.exists():
            runners[name] = "ready"
            modality_set.update(runner.modalities)
        else:
            runners[name] = "missing"
            if runner.required:
                blockers.append(f"runner:{name}")
    status = "ready" if not blockers else "blocked"
    return SdkDetectionSnapshot(
        sdk_version=descriptor.version,
        status=status,
        install_path=str(install_path),
        oga_version=descriptor.oga_version,
        conda_env=descriptor.conda_env,
        runners=runners,
        modalities=tuple(sorted(modality_set)),
        blockers=tuple(blockers),
        installers=installers,
    )


def find_installers(project_root: Path, version: str) -> tuple[Path, ...]:
    installer_dir = project_root / "installers" / "ryzenai" / version
    if not installer_dir.exists():
        return ()
    installers = [
        path
        for path in installer_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".msi", ".exe"}
    ]
    return tuple(sorted(installers, key=lambda path: path.name.lower()))


def _resolve_install_path(project_root: Path, descriptor: SdkVersionDescriptor) -> Path | None:
    for candidate in descriptor.install_candidates:
        path = Path(candidate)
        if not path.is_absolute():
            path = project_root / path
        manifest_sdk_dir = _sdk_dir_from_component_manifest(path, project_root)
        if manifest_sdk_dir is not None and manifest_sdk_dir.exists():
            return manifest_sdk_dir
        if _looks_like_sdk_root(path, descriptor):
            return path
    return None


def _looks_like_sdk_root(path: Path, descriptor: SdkVersionDescriptor) -> bool:
    if not path.exists():
        return False
    if not (path / descriptor.llm_example_dir).exists():
        return False
    return True


def _sdk_dir_from_component_manifest(component_dir: Path, project_root: Path) -> Path | None:
    manifest_path = component_dir / "component_manifest.json"
    if not manifest_path.exists():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    sdk_dir = manifest.get("sdk_dir")
    if not sdk_dir:
        return None
    path = Path(str(sdk_dir))
    if not path.is_absolute():
        path = project_root / path
    return path
