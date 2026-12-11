from __future__ import annotations

import argparse
import json
import subprocess
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable

from .sdk_registry import get_sdk_descriptor


COLLECTIONS = {
    "hybrid": "https://huggingface.co/api/collections/amd/ryzen-ai-171-hybrid",
    "npu_16k": "https://huggingface.co/api/collections/amd/ryzen-ai-171-npu-16k",
    "npu_4k": "https://huggingface.co/api/collections/amd/ryzen-ai-171-npu-4k",
    "npu_lfm2": "https://huggingface.co/api/collections/amd/ryzen-ai-171-npu-lfm2-models",
}

QWEN3_LEGACY_17_HYBRID_REPOS = (
    "amd/Qwen3-1.7B-awq-quant-onnx-hybrid",
    "amd/Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid",
    "amd/Qwen3-8B-awq-quant-onnx-ryzenai-1.7-hybrid",
    "amd/Qwen3-14B-onnx-ryzenai-1.7-hybrid",
)

VLM_18_REPOS = (
    "amd/VideoChat-Flash-Qwen2_5-7B_InternVideo2-1B_rai_1.8.0_npu_16K",
    "amd/Qwen3-VL-4B-Instruct_rai_1.8.0_npu_16K",
)


@dataclass(frozen=True)
class ModelCatalogEntry:
    repo_id: str
    collection: str
    execution_mode: str
    context_limit: int | None
    local_dir: str
    model_type: str = "llm"
    input_modalities: tuple[str, ...] = ("text",)
    supported_runners: tuple[str, ...] = ("model_chat", "model_benchmark")
    downloads: int | None = None
    likes: int | None = None
    last_modified: str | None = None


def build_model_store_path(project_root: Path, version: str, repo_id: str) -> Path:
    return project_root / "models" / "ryzenai" / version / repo_id.replace("/", "__")


def parse_collection_payload(
    payload: dict[str, object],
    collection_key: str,
    project_root: Path = Path("."),
    version: str = "1.7.1",
) -> tuple[ModelCatalogEntry, ...]:
    entries: list[ModelCatalogEntry] = []
    for item in payload.get("items", []):
        if not isinstance(item, dict) or item.get("repoType") != "model":
            continue
        repo_id = str(item["id"])
        model_type = _model_type_for_repo(repo_id)
        entries.append(
            ModelCatalogEntry(
                repo_id=repo_id,
                collection=collection_key,
                execution_mode=_execution_mode_for_collection(collection_key),
                context_limit=_context_limit_for_collection(collection_key),
                local_dir=str(build_model_store_path(project_root, version, repo_id)),
                model_type=model_type,
                input_modalities=_input_modalities_for_model_type(model_type),
                supported_runners=_supported_runners_for_model_type(model_type),
                downloads=_optional_int(item.get("downloads")),
                likes=_optional_int(item.get("likes")),
                last_modified=None if item.get("lastModified") is None else str(item["lastModified"]),
            )
        )
    return tuple(entries)


def fetch_collection(
    collection_key: str,
    project_root: Path,
    version: str = "1.7.1",
    opener: Callable[..., object] | None = None,
) -> tuple[ModelCatalogEntry, ...]:
    url = _collections_for_version(project_root, version)[collection_key]
    active_opener = opener or urllib.request.urlopen
    with active_opener(url, timeout=60) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return parse_collection_payload(payload, collection_key, project_root=project_root, version=version)


def fetch_all_collections(
    project_root: Path,
    version: str = "1.7.1",
    opener: Callable[..., object] | None = None,
) -> tuple[ModelCatalogEntry, ...]:
    entries: list[ModelCatalogEntry] = []
    for key in _collections_for_version(project_root, version):
        entries.extend(fetch_collection(key, project_root=project_root, version=version, opener=opener))
    if version == "1.7.1":
        entries.extend(extra_qwen3_entries(project_root=project_root, version=version))
    if version.startswith("1.8"):
        entries.extend(extra_vlm_entries(project_root=project_root, version=version))
    return _dedupe_entries(entries)


def _dedupe_entries(entries: Iterable[ModelCatalogEntry]) -> tuple[ModelCatalogEntry, ...]:
    seen: set[str] = set()
    unique: list[ModelCatalogEntry] = []
    for entry in entries:
        if entry.repo_id in seen:
            continue
        seen.add(entry.repo_id)
        unique.append(entry)
    return tuple(unique)


def _collections_for_version(project_root: Path, version: str) -> dict[str, str]:
    try:
        return dict(get_sdk_descriptor(version, project_root).collections)
    except ValueError:
        if version == "1.7.1":
            return COLLECTIONS
        raise


def extra_qwen3_entries(project_root: Path, version: str = "1.7.1") -> tuple[ModelCatalogEntry, ...]:
    return tuple(
        ModelCatalogEntry(
            repo_id=repo_id,
            collection="qwen3_legacy_1.7_hybrid",
            execution_mode="hybrid",
            context_limit=16000,
            local_dir=str(build_model_store_path(project_root, version, repo_id)),
        )
        for repo_id in QWEN3_LEGACY_17_HYBRID_REPOS
    )


def extra_vlm_entries(project_root: Path, version: str = "1.8.0") -> tuple[ModelCatalogEntry, ...]:
    return tuple(
        ModelCatalogEntry(
            repo_id=repo_id,
            collection="vlm_seed",
            execution_mode="npu_token_fusion",
            context_limit=16000,
            local_dir=str(build_model_store_path(project_root, version, repo_id)),
            model_type="vlm",
            input_modalities=("text", "image"),
            supported_runners=("vlm_run", "vlm_benchmark"),
        )
        for repo_id in VLM_18_REPOS
    )


def write_catalog(output_path: Path, entries: Iterable[ModelCatalogEntry]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "models": [asdict(entry) for entry in entries],
    }
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def render_catalog_markdown(entries: Iterable[ModelCatalogEntry], version: str = "1.7.1") -> str:
    grouped: dict[str, list[ModelCatalogEntry]] = {}
    for entry in entries:
        grouped.setdefault(entry.collection, []).append(entry)

    lines = [
        f"# RyzenAI {version} Supported Model Catalog",
        "",
        f"模型会下载到 `models/ryzenai/{version}/<repo-id>`，其中 `/` 会替换为 `__`。",
        "",
        "选择模型后可运行：",
        "",
        "```powershell",
        f"python -m rai_bench.model_catalog download <repo_id> --project-root . --version {version}",
        "```",
        "",
    ]
    if version == "1.7.1":
        lines[3:3] = [
            "",
            "`qwen3_legacy_1.7_hybrid` 不是 1.7.1 collection 成员，而是 AMD 官方 RyzenAI 1.7 hybrid Qwen3 仓库，作为兼容扩展列出。",
        ]
    for collection in sorted(grouped):
        collection_entries = sorted(grouped[collection], key=lambda item: item.repo_id.lower())
        lines.append(f"## {collection}")
        lines.append("")
        lines.append("| # | Repo ID | Type | Modalities | Runners | Mode | Context | Local Dir |")
        lines.append("| ---: | --- | --- | --- | --- | --- | ---: | --- |")
        for index, entry in enumerate(collection_entries, start=1):
            context = "" if entry.context_limit is None else str(entry.context_limit)
            lines.append(
                f"| {index} | `{entry.repo_id}` | `{entry.model_type}` | `{','.join(entry.input_modalities)}` | "
                f"`{','.join(entry.supported_runners)}` | `{entry.execution_mode}` | {context} | `{entry.local_dir}` |"
            )
        lines.append("")
    return "\n".join(lines)


SnapshotDownloader = Callable[..., str]


def download_model(
    repo_id: str,
    project_root: Path,
    version: str = "1.7.1",
    method: str = "hf",
    downloader: SnapshotDownloader | None = None,
    force_download: bool = False,
) -> Path:
    destination = build_model_store_path(project_root, version, repo_id)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if method == "git":
        _download_model_with_git(repo_id, destination)
        return destination
    if method != "hf":
        raise ValueError(f"Unsupported download method: {method}")
    active_downloader = downloader or _load_snapshot_downloader()
    active_downloader(
        repo_id=repo_id,
        repo_type="model",
        local_dir=str(destination),
        force_download=force_download,
    )
    return destination


def _download_model_with_git(repo_id: str, destination: Path) -> None:
    if destination.exists():
        subprocess.run(["git", "-C", str(destination), "pull", "--ff-only"], check=True)
    else:
        subprocess.run(["git", "lfs", "install"], check=False)
        subprocess.run(["git", "clone", f"https://huggingface.co/{repo_id}", str(destination)], check=True)


def _load_snapshot_downloader() -> SnapshotDownloader:
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError(
            "huggingface_hub is required for fast model downloads. Install it with: "
            "python -m pip install huggingface_hub"
        ) from exc
    return snapshot_download


def _execution_mode_for_collection(collection_key: str) -> str:
    if collection_key == "hybrid":
        return "hybrid"
    if collection_key == "npu_4k":
        return "npu_full_fusion"
    if collection_key == "npu_lfm2":
        return "npu_lfm2"
    if collection_key == "npu":
        return "npu_token_fusion"
    return "npu_token_fusion"


def _context_limit_for_collection(collection_key: str) -> int | None:
    if collection_key == "npu_4k":
        return 4096
    if collection_key in {"npu_16k", "hybrid", "npu"}:
        return 16000
    return None


def _model_type_for_repo(repo_id: str) -> str:
    lowered = repo_id.lower()
    if (
        "gemma-3-4b" in lowered
        or "videochat" in lowered
        or "internvideo" in lowered
        or "-vl-" in lowered
        or "_vl_" in lowered
    ):
        return "vlm"
    return "llm"


def _input_modalities_for_model_type(model_type: str) -> tuple[str, ...]:
    if model_type == "vlm":
        return ("text", "image")
    return ("text",)


def _supported_runners_for_model_type(model_type: str) -> tuple[str, ...]:
    if model_type == "vlm":
        return ("vlm_run", "vlm_benchmark")
    return ("model_chat", "model_benchmark")


def _optional_int(value: object) -> int | None:
    if value is None:
        return None
    return int(value)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch and download RyzenAI model catalogs.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    refresh = subparsers.add_parser("refresh", help="Fetch RyzenAI 1.7.1 supported model catalog.")
    refresh.add_argument("--project-root", default=".")
    refresh.add_argument("--version", default="1.7.1")

    download = subparsers.add_parser("download", help="Download a selected model into the project model store.")
    download.add_argument("repo_id")
    download.add_argument("--project-root", default=".")
    download.add_argument("--version", default="1.7.1")
    download.add_argument("--method", choices=("hf", "git"), default="hf")

    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    project_root = Path(args.project_root)
    if args.command == "refresh":
        entries = fetch_all_collections(project_root=project_root, version=args.version)
        output_path = project_root / "models" / "ryzenai" / args.version / "catalog.json"
        write_catalog(output_path, entries)
        markdown_path = project_root / "models" / "ryzenai" / args.version / "catalog.md"
        markdown_path.write_text(render_catalog_markdown(entries, version=args.version), encoding="utf-8")
        print(f"Wrote {len(entries)} models to {output_path}")
        print(f"Wrote model selection guide to {markdown_path}")
    elif args.command == "download":
        destination = download_model(args.repo_id, project_root=project_root, version=args.version, method=args.method)
        print(f"Downloaded {args.repo_id} to {destination}")


if __name__ == "__main__":
    main()
