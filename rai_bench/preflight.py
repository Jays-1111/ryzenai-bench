from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .config import HostProfile, ModelManifest, SdkManifest, validate_host_profile

MIN_NPU_DRIVER = (32, 0, 203, 280)


@dataclass(frozen=True)
class PreflightCheck:
    name: str
    status: str
    message: str
    required: bool = True

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "status": self.status,
            "message": self.message,
            "required": self.required,
        }


@dataclass(frozen=True)
class PreflightResult:
    ready: bool
    checks: tuple[PreflightCheck, ...]
    blockers: tuple[str, ...]
    warnings: tuple[str, ...]
    snapshot: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "ready": self.ready,
            "checks": [check.to_dict() for check in self.checks],
            "blockers": list(self.blockers),
            "warnings": list(self.warnings),
            "snapshot": self.snapshot,
        }


def evaluate_preflight(checks: Iterable[PreflightCheck]) -> PreflightResult:
    collected = tuple(checks)
    blockers = tuple(check.name for check in collected if check.required and check.status == "fail")
    warnings = tuple(check.name for check in collected if check.status == "warn")
    return PreflightResult(
        ready=not blockers,
        checks=collected,
        blockers=blockers,
        warnings=warnings,
        snapshot={},
    )


def _pass_or_fail(name: str, ok: bool, message: str) -> PreflightCheck:
    return PreflightCheck(name=name, status="pass" if ok else "fail", message=message)


def from_manifests(host: HostProfile, sdk: SdkManifest, model: ModelManifest) -> PreflightResult:
    sdk_root = Path(sdk.install_path)
    model_root = Path(model.local_path)
    checks: list[PreflightCheck] = []

    host_errors = validate_host_profile(host, require_oga_npu=True)
    checks.append(
        _pass_or_fail(
            "host_profile",
            not host_errors,
            "Host profile supports OGA NPU testing" if not host_errors else ",".join(host_errors),
        )
    )
    checks.append(_pass_or_fail("sdk_install_path", sdk_root.exists(), str(sdk_root)))

    for runner_name, relative_path in sdk.runners.items():
        runner_path = sdk_root / relative_path
        checks.append(_pass_or_fail(f"runner:{runner_name}", runner_path.exists(), str(runner_path)))

    checks.append(_pass_or_fail("model_path", model_root.exists(), str(model_root)))
    checks.append(
        _pass_or_fail(
            "model_genai_config",
            (model_root / "genai_config.json").exists(),
            str(model_root / "genai_config.json"),
        )
    )
    checks.extend(_model_file_checks(model_root))

    result = evaluate_preflight(checks)
    return PreflightResult(
        ready=result.ready,
        checks=result.checks,
        blockers=result.blockers,
        warnings=result.warnings,
        snapshot={
            "host": host.__dict__,
            "sdk": {
                "version": sdk.version,
                "install_path": sdk.install_path,
                "oga_version": sdk.oga_version,
            },
            "model": {
                "name": model.name,
                "execution_mode": model.execution_mode,
                "context_length": model.context_length,
            },
        },
    )


evaluate_preflight.from_manifests = from_manifests  # type: ignore[attr-defined]


def _model_file_checks(model_root: Path) -> list[PreflightCheck]:
    config_path = model_root / "genai_config.json"
    if not config_path.exists():
        return []
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return [_pass_or_fail("model_genai_config_json", False, f"invalid json: {config_path}")]
    decoder = config.get("model", {}).get("decoder", {})
    if not isinstance(decoder, dict):
        return []
    checks: list[PreflightCheck] = []
    filename = decoder.get("filename")
    if filename:
        path = model_root / str(filename)
        checks.append(_pass_or_fail("model_decoder_file", path.exists(), str(path)))
    session_options = decoder.get("session_options", {})
    if isinstance(session_options, dict):
        external_data_file = session_options.get("external_data_file")
        if external_data_file:
            path = model_root / str(external_data_file)
            checks.append(_pass_or_fail("model_external_data_file", path.exists(), str(path)))
    return checks


def parse_apu_type_from_pnputil(output: str) -> str | None:
    normalized = output.upper()
    if "PCI\\VEN_1022&DEV_1502&REV_00" in normalized:
        return "PHX/HPT"
    if "PCI\\VEN_1022&DEV_17F0&REV_20" in normalized:
        return "KRK"
    if any(
        hardware_id in normalized
        for hardware_id in (
            "PCI\\VEN_1022&DEV_17F0&REV_00",
            "PCI\\VEN_1022&DEV_17F0&REV_10",
            "PCI\\VEN_1022&DEV_17F0&REV_11",
        )
    ):
        return "STX"
    return None


def _parse_version(version: str) -> tuple[int, ...] | None:
    if not version:
        return None
    parts: list[int] = []
    for item in version.split("."):
        if not item.isdigit():
            return None
        parts.append(int(item))
    return tuple(parts)


def is_npu_driver_supported(version: str) -> bool:
    parsed = _parse_version(version)
    if parsed is None:
        return False
    padded = parsed + (0,) * (len(MIN_NPU_DRIVER) - len(parsed))
    return padded >= MIN_NPU_DRIVER
