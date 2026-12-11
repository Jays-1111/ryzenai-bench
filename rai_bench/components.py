from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import dataclass
from pathlib import Path


DEFAULT_REQUIRED_DIRS = ("LLM", "quicktest")
DEFAULT_OPTIONAL_FILES = (
    "env.yaml",
    "requirements.txt",
    "onnxruntime_genai_directml_ryzenai-0.11.2-cp312-cp312-win_amd64.whl",
    "model_generate-1.7.1-py3-none-any.whl",
)


@dataclass(frozen=True)
class SdkComponentLayout:
    root: Path
    version: str
    version_dir: Path
    sdk_dir: Path
    manifest_path: Path


def build_sdk_component_layout(project_root: Path, version: str) -> SdkComponentLayout:
    version_dir = project_root / "components" / "ryzenai" / version
    return SdkComponentLayout(
        root=project_root,
        version=version,
        version_dir=version_dir,
        sdk_dir=version_dir / "sdk",
        manifest_path=version_dir / "component_manifest.json",
    )


def is_component_sdk_dir(path: Path) -> bool:
    return (path / "LLM" / "example").exists()


def resolve_sdk_dir(project_root: Path, version: str, fallback: Path) -> Path:
    layout = build_sdk_component_layout(project_root.resolve(), version)
    if is_component_sdk_dir(layout.sdk_dir):
        return layout.sdk_dir.resolve()
    return fallback.resolve()


def import_sdk_components(
    source_sdk_dir: Path,
    project_root: Path,
    version: str,
    include_deployment: bool = True,
    overwrite: bool = True,
) -> SdkComponentLayout:
    layout = build_sdk_component_layout(project_root, version)
    layout.sdk_dir.mkdir(parents=True, exist_ok=True)

    copied_entries: list[str] = []
    dirs = list(DEFAULT_REQUIRED_DIRS)
    if include_deployment:
        dirs.append("deployment")

    for dirname in dirs:
        source = source_sdk_dir / dirname
        destination = layout.sdk_dir / dirname
        if not source.exists():
            continue
        if destination.exists() and overwrite:
            shutil.rmtree(destination)
        shutil.copytree(source, destination, dirs_exist_ok=True)
        copied_entries.append(dirname)

    for filename in DEFAULT_OPTIONAL_FILES:
        source = source_sdk_dir / filename
        if not source.exists():
            continue
        shutil.copy2(source, layout.sdk_dir / filename)
        copied_entries.append(filename)

    manifest = {
        "component_type": "ryzenai-sdk",
        "version": version,
        "source_sdk_dir": str(source_sdk_dir),
        "sdk_dir": str(layout.sdk_dir),
        "copied_entries": copied_entries,
        "include_deployment": include_deployment,
    }
    layout.manifest_path.parent.mkdir(parents=True, exist_ok=True)
    layout.manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return layout


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage project-local RyzenAI SDK components.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_parser = subparsers.add_parser("import", help="Import an installed RyzenAI SDK into components/.")
    import_parser.add_argument("--version", default="1.7.1")
    import_parser.add_argument("--source", default="C:/Program Files/RyzenAI/1.7.1")
    import_parser.add_argument("--project-root", default=".")
    import_parser.add_argument("--without-deployment", action="store_true")

    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    if args.command == "import":
        layout = import_sdk_components(
            Path(args.source),
            Path(args.project_root),
            args.version,
            include_deployment=not args.without_deployment,
        )
        print(f"Imported RyzenAI {args.version} components to {layout.sdk_dir}")
        print(f"Manifest: {layout.manifest_path}")


if __name__ == "__main__":
    main()
