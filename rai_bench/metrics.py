from __future__ import annotations

from pathlib import Path

from .config import ModelManifest
from .platform import process_memory_mb as platform_process_memory_mb


def directory_size_mb(path: Path) -> float:
    total_bytes = 0
    for item in path.rglob("*"):
        if item.is_file():
            total_bytes += item.stat().st_size
    return round(total_bytes / (1024 * 1024), 3)


def collect_static_model_metrics(model: ModelManifest) -> dict[str, float]:
    return {
        "model_size_mb": directory_size_mb(Path(model.local_path)),
        "model_context_length": float(model.context_length),
    }


def process_memory_mb(pid: int) -> dict[str, float | None]:
    return platform_process_memory_mb(pid)
