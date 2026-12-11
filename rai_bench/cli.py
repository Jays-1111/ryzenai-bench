from __future__ import annotations

import argparse
import json
from pathlib import Path

from .dashboard_server import build_compatibility_matrix, load_dashboard_models, parse_model_input
from .sdk_manager import detect_sdk
from .sdk_registry import get_sdk_descriptor


def _project_root(value: str) -> Path:
    return Path(value).resolve()


def cmd_env(args: argparse.Namespace) -> int:
    root = _project_root(args.project_root)
    descriptor = get_sdk_descriptor(args.sdk_version, root)
    snapshot = detect_sdk(root, descriptor)
    print(json.dumps(snapshot.to_dict(), indent=2, ensure_ascii=False))
    return 0 if snapshot.status == "ready" else 1


def cmd_models(args: argparse.Namespace) -> int:
    root = _project_root(args.project_root)
    payload = load_dashboard_models(
        root,
        version=args.sdk_version,
        prompt_tokens=args.prompt_tokens,
        output_tokens=args.output_tokens,
        model_type=args.model_type,
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def cmd_compat(args: argparse.Namespace) -> int:
    root = _project_root(args.project_root)
    print(json.dumps(build_compatibility_matrix(root), indent=2, ensure_ascii=False))
    return 0


def cmd_parse_model(args: argparse.Namespace) -> int:
    print(parse_model_input(args.model))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RyzenAI Bench unified CLI")
    parser.add_argument("--project-root", default=".")
    subparsers = parser.add_subparsers(dest="command", required=True)

    env = subparsers.add_parser("env", help="Detect SDK/device readiness")
    env.add_argument("--sdk-version", default="1.8.0")
    env.set_defaults(func=cmd_env)

    models = subparsers.add_parser("models", help="List dashboard model catalog")
    models.add_argument("--sdk-version", default="1.8.0")
    models.add_argument("--prompt-tokens", type=int, default=1024)
    models.add_argument("--output-tokens", type=int, default=128)
    models.add_argument("--model-type")
    models.set_defaults(func=cmd_models)

    compat = subparsers.add_parser("compat", help="Show SDK compatibility matrix")
    compat.set_defaults(func=cmd_compat)

    parse_model = subparsers.add_parser("parse-model", help="Normalize model repo or Hugging Face URL")
    parse_model.add_argument("model")
    parse_model.set_defaults(func=cmd_parse_model)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
