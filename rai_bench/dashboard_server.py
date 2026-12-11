from __future__ import annotations

import argparse
import json
import mimetypes
import os
import shutil
import threading
import time
import webbrowser
from dataclasses import asdict, dataclass, field, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

from .batch_171 import (
    SuiteConfig,
    SuiteModel,
    _conda_env_vars,
    _rewrite_for_conda_env,
    _is_usable_model_dir,
    resolve_suite_model_dir,
    run_suite,
)
from .config import BenchmarkCase, HostProfile, SdkManifest, validate_host_profile
from .dashboard_export import dashboard_record_from_result
from .event_log import append_event, append_flow_line
from .execution import CommandExecutor, CommandSpec, CompletedCommand, run_subprocess_streaming
from .model_catalog import build_model_store_path
from .performance_export import build_standard_rows, write_standard_export
from .platform import read_cpu_name
from .real_171 import build_default_sdk_manifest, detect_host_profile, read_genai_max_sequence_length
from .sdk_manager import detect_sdk, find_installers
from .sdk_registry import get_sdk_descriptor, load_sdk_registry
from .storage import delete_results, load_results

JOB_MODE_DOWNLOAD = "download"
JOB_MODE_TEST = "test"
VALID_JOB_MODES = {JOB_MODE_DOWNLOAD, JOB_MODE_TEST}
ACTIVE_JOB_STATUSES = {"queued", "checking", "running", "cancelling"}
DASHBOARD_API_VERSION = "2026-12-11-multi-groups"


@dataclass
class DashboardJob:
    job_id: str
    repo_id: str
    status: str
    created_at: float
    updated_at: float
    runner: str
    prompt_tokens: int
    output_tokens: int
    sdk_version: str = "1.7.1"
    mode: str = JOB_MODE_TEST
    events: list[str] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
    records: list[dict[str, object]] = field(default_factory=list)
    dashboard_records: list[dict[str, object]] = field(default_factory=list)
    error: str | None = None
    cancel_requested: bool = False
    flow_log: str = ""
    model_dir: str = ""
    run_id: str = ""
    group_label: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class DashboardModelReference:
    repo_id: str
    local_dir: str | None = None


@dataclass(frozen=True)
class BatchJobSpec:
    job_id: str
    repo_id: str
    runner: str
    prompt_tokens: int
    output_tokens: int
    sdk_version: str
    prompt_text: str
    image_file: str
    local_dir: str | None
    repeats: int | None
    warmups: int | None
    mode: str = JOB_MODE_TEST
    group_label: str = ""


@dataclass(frozen=True)
class TokenGroup:
    prompt_tokens: int
    output_tokens: int
    repeats: int | None = None
    warmups: int | None = None
    label: str = ""


def normalize_token_groups(
    prompt_tokens: int = 128,
    output_tokens: int = 32,
    repeats: int | None = None,
    warmups: int | None = None,
    token_groups: list[object] | None = None,
) -> list[TokenGroup]:
    """Normalize one or more prompt/output groups for dashboard test jobs."""
    if token_groups is None:
        return [
            TokenGroup(
                prompt_tokens=int(prompt_tokens),
                output_tokens=int(output_tokens),
                repeats=repeats,
                warmups=warmups,
            )
        ]
    if not isinstance(token_groups, list) or not token_groups:
        raise ValueError("token_groups must be a non-empty list")
    groups: list[TokenGroup] = []
    seen: set[tuple[object, ...]] = set()
    for item in token_groups:
        if not isinstance(item, dict):
            raise ValueError("token_groups items must be objects")
        group = TokenGroup(
            prompt_tokens=int(item.get("prompt_tokens", prompt_tokens)),
            output_tokens=int(item.get("output_tokens", output_tokens)),
            repeats=int(item["repeats"]) if item.get("repeats") is not None else repeats,
            warmups=int(item["warmups"]) if item.get("warmups") is not None else warmups,
            label=str(item.get("label") or ""),
        )
        if group.prompt_tokens < 0:
            raise ValueError("prompt_tokens must be >= 0")
        if group.output_tokens < 1:
            raise ValueError("output_tokens must be >= 1")
        key = (group.prompt_tokens, group.output_tokens, group.repeats, group.warmups)
        if key in seen:
            continue
        seen.add(key)
        groups.append(group)
    if not groups:
        raise ValueError("token_groups must contain at least one unique group")
    return groups


def parse_model_input(value: str) -> str:
    text = value.strip()
    if not text:
        raise ValueError("model input is required")
    parsed = urlparse(text)
    if parsed.scheme in {"http", "https"} and parsed.netloc.lower() == "huggingface.co":
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) < 2:
            raise ValueError(f"invalid Hugging Face model URL: {value}")
        return f"{parts[0]}/{parts[1]}"
    if "/" not in text:
        raise ValueError("model must be a Hugging Face repo id like amd/Foo or a huggingface.co URL")
    return text.split("?", 1)[0].rstrip("/")


def resolve_dashboard_model_reference(project_root: Path, version: str, value: str) -> DashboardModelReference:
    candidate = _local_model_path(project_root, value)
    if candidate is not None and _is_usable_model_dir(candidate):
        repo_id = _repo_id_for_local_model(project_root, version, candidate) or f"local/{candidate.name}"
        return DashboardModelReference(repo_id=repo_id, local_dir=str(candidate.resolve()))
    return DashboardModelReference(repo_id=parse_model_input(value))


def _local_model_path(project_root: Path, value: str) -> Path | None:
    text = value.strip().strip('"')
    if not text:
        return None
    path = Path(text)
    if not path.is_absolute():
        path = project_root / path
    return path if path.exists() else None


def _repo_id_for_local_model(project_root: Path, version: str, model_dir: Path) -> str | None:
    catalog_path = project_root / "models" / "ryzenai" / version / "catalog.json"
    if not catalog_path.exists():
        return None
    resolved_model_dir = model_dir.resolve()
    payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    for item in payload.get("models", []):
        if not isinstance(item, dict):
            continue
        local_dir = item.get("local_dir")
        if not local_dir:
            continue
        catalog_dir = (project_root / str(local_dir)).resolve()
        if catalog_dir == resolved_model_dir:
            return str(item.get("repo_id", "")) or None
    return None


def build_dashboard_suite(
    repo_id: str,
    runner: str,
    prompt_tokens: int,
    output_tokens: int,
    sdk_version: str = "1.7.1",
    run_id: str | None = None,
    attempt_suffix: str | None = None,
    prompt_text: str = "",
    image_file: str = "",
    local_dir: str | None = None,
    repeats: int | None = None,
    warmups: int | None = None,
    auto_download: bool = False,
) -> SuiteConfig:
    alias = repo_id.split("/", 1)[-1]
    safe_alias = _safe_name(alias)
    suite_name = run_id or f"dashboard-{safe_alias}"
    attempt_alias = f"{safe_alias}-{attempt_suffix}" if attempt_suffix else alias
    is_benchmark = runner in {"model_benchmark", "vlm_benchmark"}
    active_repeats = repeats if repeats is not None else (5 if is_benchmark else 1)
    active_warmups = warmups if warmups is not None else (1 if is_benchmark else 0)
    return SuiteConfig(
        name=suite_name,
        sdk_version=sdk_version,
        models=(SuiteModel(repo_id=repo_id, alias=attempt_alias, local_dir=local_dir),),
        cases=(
            BenchmarkCase(
                name=f"interactive-{prompt_tokens}-{output_tokens}",
                runner=runner,
                prompt_file="",
                prompt_tokens=prompt_tokens,
                output_tokens=output_tokens,
                repeats=active_repeats,
                warmups=active_warmups,
                prompt_text=prompt_text,
                image_file=image_file,
            ),
        ),
        auto_download=auto_download,
    )


AUTO_RUNNER_PREFS = {
    "auto_functional": ("vlm_run", "model_chat"),
    "auto_performance": ("vlm_benchmark", "model_benchmark", "model_chat"),
}


def resolve_dashboard_runner(project_root: Path, version: str, repo_id: str, runner: str) -> str:
    if runner not in AUTO_RUNNER_PREFS:
        return runner

    entry = _catalog_entry_for_repo(project_root, version, repo_id)
    supported = _supported_runners_for_entry(repo_id, entry)
    for candidate in AUTO_RUNNER_PREFS[runner]:
        if candidate in supported:
            return candidate
    if supported:
        return supported[0]
    raise ValueError(f"no supported runner found for {repo_id}")


def _catalog_entry_for_repo(project_root: Path, version: str, repo_id: str) -> dict[str, object] | None:
    catalog_path = project_root / "models" / "ryzenai" / version / "catalog.json"
    if not catalog_path.exists():
        return None
    payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    for item in payload.get("models", []):
        if isinstance(item, dict) and item.get("repo_id") == repo_id:
            return item
    return None


def _supported_runners_for_entry(repo_id: str, entry: dict[str, object] | None) -> list[str]:
    if entry is not None:
        runners = entry.get("supported_runners", [])
        if isinstance(runners, list) and runners:
            return [str(runner) for runner in runners]
    lowered = repo_id.lower()
    if "-vl-" in lowered or "_vl_" in lowered or "videochat" in lowered or "internvideo" in lowered:
        return ["vlm_run", "vlm_benchmark"]
    return ["model_chat", "model_benchmark"]


def check_dashboard_environment(
    project_root: Path,
    sdk: SdkManifest | None = None,
    host: HostProfile | None = None,
    runner: str = "model_chat",
) -> dict[str, object]:
    active_sdk = sdk or build_default_sdk_manifest(project_root=project_root)
    active_host = host or detect_host_profile()
    checks: list[dict[str, object]] = []

    host_errors = validate_host_profile(active_host, require_oga_npu=True)
    checks.append(
        {
            "name": "host_profile",
            "status": "pass" if not host_errors else "fail",
            "message": "Host supports RyzenAI OGA NPU testing" if not host_errors else ",".join(host_errors),
        }
    )
    sdk_root = Path(active_sdk.install_path)
    checks.append({"name": "sdk_install_path", "status": "pass" if sdk_root.exists() else "fail", "message": str(sdk_root)})
    runner_path = active_sdk.runners.get(runner)
    if runner_path is None:
        checks.append({"name": f"runner:{runner}", "status": "fail", "message": "runner is not configured in SDK manifest"})
    else:
        path = sdk_root / runner_path
        checks.append({"name": f"runner:{runner}", "status": "pass" if path.exists() else "fail", "message": str(path)})
    blockers = [check["name"] for check in checks if check["status"] == "fail"]
    return {
        "ready": not blockers,
        "blockers": blockers,
        "checks": checks,
        "snapshot": {
            "host": active_host.__dict__,
            "sdk": {
                "version": active_sdk.version,
                "install_path": active_sdk.install_path,
                "oga_version": active_sdk.oga_version,
            },
        },
    }


def load_dashboard_models(
    project_root: Path,
    version: str = "1.7.1",
    prompt_tokens: int = 128,
    output_tokens: int = 32,
    model_type: str | None = None,
) -> dict[str, object]:
    catalog_path = project_root / "models" / "ryzenai" / version / "catalog.json"
    if not catalog_path.exists():
        return {"models": [], "groups": {}, "testable_npu_models": [], "catalog_path": str(catalog_path)}
    payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    models = [_dashboard_model_entry(project_root, version, item, prompt_tokens, output_tokens) for item in payload.get("models", [])]
    if model_type:
        models = [item for item in models if item["model_type"] == model_type]
    groups: dict[str, list[dict[str, object]]] = {}
    for item in models:
        groups.setdefault(str(item["collection"]), []).append(item)
    testable_npu = [
        item
        for item in models
        if item["collection"] in {"npu_4k", "npu_16k", "npu"}
        and item["testable"]
    ]
    return {
        "models": models,
        "groups": groups,
        "testable_npu_models": testable_npu,
        "catalog_path": str(catalog_path),
    }


def build_compatibility_matrix(project_root: Path) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for descriptor in sorted(load_sdk_registry(project_root).values(), key=lambda item: item.version):
        snapshot = detect_sdk(project_root, descriptor)
        catalog = load_dashboard_models(project_root, version=descriptor.version)
        models = catalog.get("models", [])
        rows.append(
            {
                "sdk_version": descriptor.version,
                "oga_version": descriptor.oga_version,
                "install_path": snapshot.install_path,
                "status": snapshot.status,
                "blockers": snapshot.blockers,
                "runners": snapshot.runners,
                "modalities": snapshot.modalities,
                "model_count": len(models) if isinstance(models, list) else 0,
                "testable_model_count": len(catalog.get("testable_npu_models", [])),
            }
        )
    return {"rows": rows}


def _dashboard_model_entry(
    project_root: Path,
    version: str,
    item: object,
    prompt_tokens: int,
    output_tokens: int,
) -> dict[str, object]:
    if not isinstance(item, dict):
        item = {}
    repo_id = str(item.get("repo_id", ""))
    collection = str(item.get("collection", ""))
    model_type = str(item.get("model_type", "llm"))
    local_dir = item.get("local_dir")
    model_dir = project_root / str(local_dir) if local_dir else project_root / "models" / "ryzenai" / version / repo_id.replace("/", "__")
    downloaded = _is_usable_model_dir(model_dir)
    catalog_limit = item.get("context_limit")
    runtime_limit = read_genai_max_sequence_length(model_dir) if downloaded else None
    context_limit = runtime_limit if runtime_limit is not None else catalog_limit
    total_tokens = prompt_tokens + output_tokens
    token_ok = collection != "npu_4k" or total_tokens <= 4096
    supported_flow = collection in {"hybrid", "npu_4k", "npu_16k", "npu", "qwen3_legacy_1.7_hybrid", "vlm_seed"}
    # Reserve 1 token: model_benchmark Input_shape is often prompt+1 vs search.max_length.
    token_fit = True
    try:
        limit = int(context_limit) if context_limit is not None else 0
    except (TypeError, ValueError):
        limit = 0
    if limit > 1:
        token_fit = total_tokens <= (limit - 1)
    return {
        "repo_id": repo_id,
        "collection": collection,
        "model_type": model_type,
        "input_modalities": item.get("input_modalities", ["text"]),
        "supported_runners": item.get("supported_runners", ["model_chat", "model_benchmark"]),
        "execution_mode": item.get("execution_mode"),
        "context_limit": context_limit,
        "local_dir": str(model_dir),
        "downloaded": downloaded,
        "testable": bool(repo_id and supported_flow and token_ok),
        "reason": "" if supported_flow and token_ok else _model_not_testable_reason(collection, token_ok),
        "token_fit": token_fit,
    }


def _model_not_testable_reason(collection: str, token_ok: bool) -> str:
    if not token_ok:
        return "npu_4k_total_tokens_exceed_4096"
    if collection == "npu_lfm2":
        return "npu_lfm2_uses_non_oga_model_chat_flow"
    return "unsupported_collection"


class DashboardJobRunner:
    def __init__(
        self,
        project_root: Path,
        output_root: Path,
        sdk: SdkManifest | None = None,
        host: HostProfile | None = None,
        executor: CommandExecutor | None = None,
    ) -> None:
        self.project_root = project_root
        self.output_root = output_root
        self.sdk = sdk
        self.host = host
        self.executor = executor
        self._jobs: dict[str, DashboardJob] = {}
        self._lock = threading.Lock()
        self._history_db = output_root / "results" / "db" / "rai_bench.sqlite"
        self._event_log = output_root / "events" / "dashboard.jsonl"
        self._flow_log = output_root / "logs" / "dashboard-flow.log"
        self._job_flow_root = output_root / "logs" / "jobs"
        self._detected_host: HostProfile | None = None

    def _current_host(self) -> HostProfile:
        if self.host is not None:
            if self.host.cpu_name:
                return self.host
            return replace(self.host, cpu_name=read_cpu_name())
        if self._detected_host is None:
            self._detected_host = detect_host_profile()
        return self._detected_host

    def _with_cpu(self, record):
        if str(record.hardware.get("cpu_name") or "").strip():
            return record
        host = self._current_host()
        if host.cpu_name and str(record.hardware.get("name") or "") == host.name:
            hardware = dict(record.hardware)
            hardware["cpu_name"] = host.cpu_name
            return replace(record, hardware=hardware)
        return record

    def list_jobs(self) -> list[dict[str, object]]:
        with self._lock:
            return [job.to_dict() for job in sorted(self._jobs.values(), key=lambda item: item.created_at, reverse=True)]

    def list_results(self) -> list[dict[str, object]]:
        records = [self._with_cpu(record) for record in load_results(self._history_db)]
        return [
            {
                "record": record.to_dict(),
                "dashboard": dashboard_record_from_result(record),
            }
            for record in records
        ]

    def delete_results(self, attempt_ids: list[str]) -> dict[str, object]:
        deleted = delete_results(self._history_db, attempt_ids)
        self._write_event(
            None,
            "delete_results",
            {
                "attempt_ids": list(attempt_ids),
                "deleted_count": deleted,
                "message": f"deleted {deleted} result records",
                "zh_message": f"删除性能测试结果：请求={len(attempt_ids)}，实际删除={deleted}",
            },
        )
        return {"deleted_count": deleted, "attempt_ids": list(attempt_ids)}

    def log_paths(self) -> dict[str, object]:
        return {
            "event_log": str(self._event_log),
            "flow_log": str(self._flow_log),
            "job_flow_root": str(self._job_flow_root),
            "flow_tail": _read_text_tail(self._flow_log, max_lines=120),
            "features": {
                "multi_token_groups": True,
                "api_version": DASHBOARD_API_VERSION,
            },
        }

    def export_results(self, record_type: str = "summary", data_format: str = "csv") -> dict[str, object]:
        if record_type not in {"raw_attempt", "summary", "customer_report"}:
            raise ValueError("record_type must be raw_attempt, summary, or customer_report")
        if data_format not in {"csv", "json"}:
            raise ValueError("format must be csv or json")
        rows = build_standard_rows(
            (self._with_cpu(record) for record in load_results(self._history_db)),
            record_type=record_type,
        )
        output_path = write_standard_export(self.output_root / "exports", rows, record_type, data_format)
        self._write_event(
            None,
            "export_results",
            {
                "record_type": record_type,
                "format": data_format,
                "record_count": len(rows),
                "output_path": str(output_path),
                "message": f"export {record_type} {data_format}",
                "zh_message": f"导出标准性能数据：类型={record_type}，格式={data_format}，记录数={len(rows)}",
            },
        )
        return {"path": str(output_path), "record_type": record_type, "format": data_format, "record_count": len(rows)}

    def list_sdks(self) -> list[dict[str, object]]:
        registry = load_sdk_registry(self.project_root)
        return [
            detect_sdk(self.project_root, descriptor).to_dict()
            for descriptor in sorted(registry.values(), key=lambda item: item.version)
        ]

    def get_sdk(self, version: str) -> dict[str, object]:
        descriptor = get_sdk_descriptor(version, self.project_root)
        return detect_sdk(self.project_root, descriptor).to_dict()

    def get_job(self, job_id: str) -> dict[str, object] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return None if job is None else job.to_dict()

    def cancel(self, job_id: str) -> dict[str, object]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise KeyError(job_id)
            job.cancel_requested = True
            if job.status in {"queued", "checking", "running"}:
                job.status = "cancelling"
                job.events.append("cancelling")
                job.logs.append("cancelling")
            job.updated_at = time.time()
            return job.to_dict()

    def delete_job(self, job_id: str) -> dict[str, object]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise KeyError(job_id)
            if job.status in ACTIVE_JOB_STATUSES:
                job.cancel_requested = True
                job.status = "cancelled"
                job.events.append("cancelled before delete")
                job.updated_at = time.time()
            snapshot = job.to_dict()
            del self._jobs[job_id]
        deleted_paths = self._delete_job_artifacts(snapshot)
        self._write_event(
            None,
            "delete_run",
            {
                "job_id": job_id,
                "run_id": snapshot.get("run_id"),
                "deleted_paths": deleted_paths,
                "message": f"deleted run {job_id}",
                "zh_message": f"删除 Run Status 任务及过程目录：job={job_id}，清理路径数={len(deleted_paths)}",
            },
        )
        return {"job_id": job_id, "deleted_paths": deleted_paths, "deleted_count": 1}

    def clear_finished_jobs(self) -> dict[str, object]:
        with self._lock:
            finished = [
                job.to_dict()
                for job in list(self._jobs.values())
                if job.status not in ACTIVE_JOB_STATUSES
            ]
            for item in finished:
                self._jobs.pop(str(item["job_id"]), None)
        deleted_paths: list[str] = []
        for item in finished:
            deleted_paths.extend(self._delete_job_artifacts(item))
        orphan = self.cleanup_orphan_run_artifacts(keep_run_ids=self._active_run_ids())
        deleted_paths.extend(orphan["deleted_paths"])
        # Deduplicate while preserving order.
        unique_paths = list(dict.fromkeys(deleted_paths))
        self._write_event(
            None,
            "clear_finished_runs",
            {
                "job_count": len(finished),
                "deleted_paths": unique_paths,
                "message": f"cleared {len(finished)} finished runs",
                "zh_message": f"清理已完成 Run Status：任务数={len(finished)}，过程目录/文件数={len(unique_paths)}",
            },
        )
        return {
            "deleted_jobs": len(finished),
            "deleted_paths": unique_paths,
            "orphan_deleted": orphan["deleted_count"],
        }

    def clear_all_jobs(self) -> dict[str, object]:
        with self._lock:
            snapshots = [job.to_dict() for job in list(self._jobs.values())]
            for item in snapshots:
                job = self._jobs.get(str(item["job_id"]))
                if job is not None and job.status in ACTIVE_JOB_STATUSES:
                    job.cancel_requested = True
                self._jobs.pop(str(item["job_id"]), None)
        deleted_paths: list[str] = []
        for item in snapshots:
            deleted_paths.extend(self._delete_job_artifacts(item))
        orphan = self.cleanup_orphan_run_artifacts(keep_run_ids=set())
        deleted_paths.extend(orphan["deleted_paths"])
        unique_paths = list(dict.fromkeys(deleted_paths))
        self._write_event(
            None,
            "clear_all_runs",
            {
                "job_count": len(snapshots),
                "deleted_paths": unique_paths,
                "message": f"cleared all {len(snapshots)} runs",
                "zh_message": f"清空全部 Run Status：任务数={len(snapshots)}，过程目录/文件数={len(unique_paths)}",
            },
        )
        return {
            "deleted_jobs": len(snapshots),
            "deleted_paths": unique_paths,
            "orphan_deleted": orphan["deleted_count"],
        }

    def cleanup_orphan_run_artifacts(self, keep_run_ids: set[str] | None = None) -> dict[str, object]:
        protected = set(keep_run_ids or ())
        protected.update(self._active_run_ids())
        deleted_paths: list[str] = []
        artifact_root = self.output_root / "artifacts" / "logs"
        if artifact_root.exists():
            for path in sorted(artifact_root.iterdir()):
                if not path.is_dir() or not path.name.startswith("dashboard-"):
                    continue
                if path.name in protected:
                    continue
                deleted_paths.extend(_remove_path(path))
                deleted_paths.extend(self._delete_run_sidecar_files(path.name))
        # Also sweep leftover sidecars whose artifact dir is already gone.
        for reports_dir_name in ("reports",):
            reports_dir = self.output_root / reports_dir_name
            if not reports_dir.exists():
                continue
            for path in sorted(reports_dir.glob("dashboard-*")):
                run_id = _run_id_from_report_name(path.name)
                if not run_id or run_id in protected:
                    continue
                deleted_paths.extend(_remove_path(path))
        raw_dir = self.output_root / "results" / "raw"
        if raw_dir.exists():
            for path in sorted(raw_dir.glob("dashboard-*.jsonl")):
                run_id = path.stem
                if run_id in protected:
                    continue
                deleted_paths.extend(_remove_path(path))
        unique_paths = list(dict.fromkeys(deleted_paths))
        return {"deleted_paths": unique_paths, "deleted_count": len(unique_paths)}

    def _active_run_ids(self) -> set[str]:
        with self._lock:
            return {
                job.run_id
                for job in self._jobs.values()
                if job.run_id and job.status in ACTIVE_JOB_STATUSES
            }

    def _delete_job_artifacts(self, job: dict[str, object]) -> list[str]:
        deleted: list[str] = []
        run_id = str(job.get("run_id") or "")
        if not run_id:
            run_id = _run_id_from_job_records(job.get("records"))
        if run_id:
            deleted.extend(_remove_path(self.output_root / "artifacts" / "logs" / run_id))
            deleted.extend(self._delete_run_sidecar_files(run_id))
        flow_log = str(job.get("flow_log") or "")
        if flow_log:
            deleted.extend(_remove_path(Path(flow_log)))
        else:
            job_id = str(job.get("job_id") or "")
            if job_id:
                deleted.extend(_remove_path(self._job_flow_root / f"{job_id}.flow.log"))
        return list(dict.fromkeys(deleted))

    def _delete_run_sidecar_files(self, run_id: str) -> list[str]:
        deleted: list[str] = []
        deleted.extend(_remove_path(self.output_root / "results" / "raw" / f"{run_id}.jsonl"))
        deleted.extend(_remove_path(self.output_root / "reports" / f"{run_id}-summary.csv"))
        deleted.extend(_remove_path(self.output_root / "reports" / f"{run_id}-dashboard-data.js"))
        return deleted

    def submit(
        self,
        model_input: str,
        runner: str,
        prompt_tokens: int,
        output_tokens: int,
        sdk_version: str = "1.7.1",
        prompt_text: str = "",
        image_file: str = "",
        repeats: int | None = None,
        warmups: int | None = None,
        mode: str = JOB_MODE_TEST,
        token_groups: list[object] | None = None,
    ) -> dict[str, object]:
        active_mode = _normalize_job_mode(mode)
        groups = normalize_token_groups(
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            repeats=repeats,
            warmups=warmups,
            token_groups=None if active_mode == JOB_MODE_DOWNLOAD else token_groups,
        )
        if active_mode == JOB_MODE_TEST and len(groups) > 1:
            jobs = self.submit_many(
                model_inputs=[model_input],
                runner=runner,
                prompt_tokens=prompt_tokens,
                output_tokens=output_tokens,
                sdk_version=sdk_version,
                prompt_text=prompt_text,
                image_file=image_file,
                repeats=repeats,
                warmups=warmups,
                mode=active_mode,
                token_groups=[
                    {
                        "prompt_tokens": group.prompt_tokens,
                        "output_tokens": group.output_tokens,
                        "repeats": group.repeats,
                        "warmups": group.warmups,
                        "label": group.label,
                    }
                    for group in groups
                ],
            )
            first = dict(jobs[0])
            first["jobs"] = jobs
            return first
        group = groups[0]
        reference = resolve_dashboard_model_reference(self.project_root, sdk_version, model_input)
        if active_mode == JOB_MODE_DOWNLOAD:
            runner_name = "download"
        else:
            runner_name = resolve_dashboard_runner(self.project_root, sdk_version, reference.repo_id, runner)
        job = self._create_job(
            reference.repo_id,
            runner_name,
            group.prompt_tokens,
            group.output_tokens,
            sdk_version,
            mode=active_mode,
            group_label=group.label,
        )
        thread = threading.Thread(
            target=self._run_job,
            args=(
                job.job_id,
                reference.repo_id,
                runner_name,
                group.prompt_tokens,
                group.output_tokens,
                sdk_version,
                prompt_text,
                image_file,
                reference.local_dir,
                group.repeats,
                group.warmups,
                active_mode,
            ),
            daemon=True,
        )
        thread.start()
        return job.to_dict()

    def submit_many(
        self,
        model_inputs: list[str],
        runner: str,
        prompt_tokens: int,
        output_tokens: int,
        sdk_version: str = "1.7.1",
        prompt_text: str = "",
        image_file: str = "",
        repeats: int | None = None,
        warmups: int | None = None,
        mode: str = JOB_MODE_TEST,
        token_groups: list[object] | None = None,
    ) -> list[dict[str, object]]:
        active_mode = _normalize_job_mode(mode)
        groups = normalize_token_groups(
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            repeats=repeats,
            warmups=warmups,
            token_groups=None if active_mode == JOB_MODE_DOWNLOAD else token_groups,
        )
        if active_mode == JOB_MODE_DOWNLOAD:
            groups = groups[:1]
        specs: list[BatchJobSpec] = []
        jobs: list[dict[str, object]] = []
        # Model-major order: finish every token group for one model before the next model.
        for model_input in model_inputs:
            reference = resolve_dashboard_model_reference(self.project_root, sdk_version, model_input)
            if active_mode == JOB_MODE_DOWNLOAD:
                resolved_runner = "download"
            else:
                resolved_runner = resolve_dashboard_runner(self.project_root, sdk_version, reference.repo_id, runner)
            for group in groups:
                job = self._create_job(
                    reference.repo_id,
                    resolved_runner,
                    group.prompt_tokens,
                    group.output_tokens,
                    sdk_version,
                    mode=active_mode,
                    group_label=group.label,
                )
                specs.append(
                    BatchJobSpec(
                        job_id=job.job_id,
                        repo_id=reference.repo_id,
                        runner=resolved_runner,
                        prompt_tokens=group.prompt_tokens,
                        output_tokens=group.output_tokens,
                        sdk_version=sdk_version,
                        prompt_text=prompt_text,
                        image_file=image_file,
                        local_dir=reference.local_dir,
                        repeats=group.repeats,
                        warmups=group.warmups,
                        mode=active_mode,
                        group_label=group.label,
                    )
                )
                jobs.append(job.to_dict())
        thread = threading.Thread(target=self._run_many_serial, args=(specs,), daemon=True)
        thread.start()
        return jobs

    def _run_many_serial(self, specs: list[BatchJobSpec]) -> None:
        for spec in specs:
            if self._is_cancelled(spec.job_id):
                self._set_status(spec.job_id, "cancelled", "benchmark cancelled before start")
                continue
            self._run_job(
                spec.job_id,
                spec.repo_id,
                spec.runner,
                spec.prompt_tokens,
                spec.output_tokens,
                spec.sdk_version,
                spec.prompt_text,
                spec.image_file,
                spec.local_dir,
                spec.repeats,
                spec.warmups,
                spec.mode,
            )

    def run_once(
        self,
        model_input: str,
        runner: str,
        prompt_tokens: int,
        output_tokens: int,
        sdk_version: str = "1.7.1",
        prompt_text: str = "",
        image_file: str = "",
        repeats: int | None = None,
        warmups: int | None = None,
        mode: str = JOB_MODE_TEST,
    ) -> dict[str, object]:
        active_mode = _normalize_job_mode(mode)
        reference = resolve_dashboard_model_reference(self.project_root, sdk_version, model_input)
        if active_mode == JOB_MODE_DOWNLOAD:
            runner_name = "download"
        else:
            runner_name = resolve_dashboard_runner(self.project_root, sdk_version, reference.repo_id, runner)
        job = self._create_job(
            reference.repo_id,
            runner_name,
            prompt_tokens,
            output_tokens,
            sdk_version,
            mode=active_mode,
        )
        self._run_job(
            job.job_id,
            reference.repo_id,
            runner_name,
            prompt_tokens,
            output_tokens,
            sdk_version,
            prompt_text,
            image_file,
            reference.local_dir,
            repeats,
            warmups,
            active_mode,
        )
        return self.get_job(job.job_id) or job.to_dict()

    def _create_job(
        self,
        repo_id: str,
        runner: str,
        prompt_tokens: int,
        output_tokens: int,
        sdk_version: str,
        mode: str = JOB_MODE_TEST,
        group_label: str = "",
    ) -> DashboardJob:
        now = time.time()
        job_id = uuid4().hex
        active_mode = _normalize_job_mode(mode)
        expected_dir = str(build_model_store_path(self.project_root, sdk_version, repo_id))
        job = DashboardJob(
            job_id=job_id,
            repo_id=repo_id,
            status="queued",
            created_at=now,
            updated_at=now,
            runner=runner,
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            sdk_version=sdk_version,
            mode=active_mode,
            events=["queued"],
            flow_log=str(self._job_flow_root / f"{job_id}.flow.log"),
            model_dir=expected_dir,
            group_label=group_label,
        )
        with self._lock:
            self._jobs[job.job_id] = job
        action = "下载" if active_mode == JOB_MODE_DOWNLOAD else "测试"
        token_text = f"{prompt_tokens}+{output_tokens}"
        label_text = f"，参数组={group_label}" if group_label else ""
        self._write_event(
            job.job_id,
            "job_created",
            {
                "repo_id": repo_id,
                "runner": runner,
                "sdk_version": sdk_version,
                "mode": active_mode,
                "model_dir": expected_dir,
                "prompt_tokens": prompt_tokens,
                "output_tokens": output_tokens,
                "group_label": group_label,
                "message": f"created {active_mode} job for {repo_id} tokens={token_text}",
                "zh_message": f"创建{action}任务：模型={repo_id}，tokens={token_text}{label_text}，mode={active_mode}",
            },
        )
        return job

    def _run_job(
        self,
        job_id: str,
        model_input: str,
        runner: str,
        prompt_tokens: int,
        output_tokens: int,
        sdk_version: str,
        prompt_text: str,
        image_file: str,
        local_dir: str | None = None,
        repeats: int | None = None,
        warmups: int | None = None,
        mode: str = JOB_MODE_TEST,
    ) -> None:
        active_mode = _normalize_job_mode(mode)
        try:
            if self._is_cancelled(job_id):
                self._set_status(job_id, "cancelled", "benchmark cancelled before start")
                return
            if active_mode == JOB_MODE_DOWNLOAD:
                self._run_download_job(job_id, model_input, sdk_version, local_dir)
                return
            self._set_status(job_id, "checking", "checking device and SDK environment")
            repo_id = parse_model_input(model_input)
            resolved_runner = resolve_dashboard_runner(self.project_root, sdk_version, repo_id, runner)
            if resolved_runner != runner:
                runner = resolved_runner
                self._set_runner(job_id, runner)
            active_sdk = self._resolve_sdk_for_run(sdk_version)
            if active_sdk is None:
                descriptor = get_sdk_descriptor(sdk_version, self.project_root)
                snapshot = detect_sdk(self.project_root, descriptor)
                self._set_status(job_id, "blocked", f"environment blocked: {','.join(snapshot.blockers)}")
                return
            self._write_event(
                job_id,
                "sdk_resolved",
                {
                    "sdk_version": active_sdk.version,
                    "sdk_path": active_sdk.install_path,
                    "conda_env": active_sdk.conda_env,
                    "message": f"sdk {active_sdk.version} -> {active_sdk.install_path}",
                    "zh_message": f"解析 SDK：{active_sdk.version} -> {active_sdk.install_path}",
                },
            )
            env = check_dashboard_environment(self.project_root, sdk=active_sdk, host=self.host, runner=runner)
            if not env["ready"]:
                self._set_status(job_id, "blocked", f"environment blocked: {','.join(env['blockers'])}")
                return
            expected_dir = Path(local_dir) if local_dir else build_model_store_path(self.project_root, sdk_version, repo_id)
            if not _is_usable_model_dir(expected_dir):
                self._set_status(
                    job_id,
                    "blocked",
                    f"model not downloaded: {expected_dir}. Click Download first.",
                )
                return
            self._set_model_dir(job_id, str(expected_dir.resolve()))
            run_id = f"dashboard-{_safe_name(repo_id.split('/', 1)[-1])}-{time.strftime('%Y%m%d-%H%M%S')}-{job_id[:8]}"
            self._set_run_id(job_id, run_id)
            self._write_event(
                job_id,
                "model_resolved",
                {
                    "repo_id": repo_id,
                    "local_dir": str(expected_dir),
                    "runner": runner,
                    "message": f"model {repo_id}",
                    "zh_message": f"解析模型：repo={repo_id}，本地路径={expected_dir}",
                },
            )
            suite = build_dashboard_suite(
                repo_id,
                runner,
                prompt_tokens,
                output_tokens,
                sdk_version=sdk_version,
                run_id=run_id,
                attempt_suffix=job_id[:8],
                prompt_text=prompt_text,
                image_file=image_file,
                local_dir=str(expected_dir),
                repeats=repeats,
                warmups=warmups,
                auto_download=False,
            )
            self._write_event(
                job_id,
                "suite_built",
                {
                    "run_id": run_id,
                    "runner": runner,
                    "prompt_tokens": prompt_tokens,
                    "output_tokens": output_tokens,
                    "repeats": repeats,
                    "warmups": warmups,
                    "message": f"suite {run_id}",
                    "zh_message": f"构建测试 suite：run_id={run_id}，runner={runner}，tokens={prompt_tokens}+{output_tokens}",
                },
            )
            self._set_status(job_id, "running", "running benchmark")
            job_executor = self.executor or self._build_logging_executor(job_id, active_sdk)
            records = run_suite(
                suite,
                project_root=self.project_root,
                output_root=self.output_root,
                sdk=active_sdk,
                host=self.host,
                executor=job_executor,
                stream_logs=True,
                only_models=(repo_id,),
                event_logger=lambda message: self._append_log(job_id, message),
            )
            record_dicts = [record.to_dict() for record in records]
            dashboard_records = [dashboard_record_from_result(record) for record in records if record.status == "pass"]
            self._set_records(job_id, record_dicts, dashboard_records)
            failed = [record for record in records if record.status != "pass"]
            if self._is_cancelled(job_id):
                self._set_status(job_id, "cancelled", "benchmark cancelled")
            else:
                self._set_status(job_id, "failed" if failed else "completed", "benchmark finished")
        except Exception as exc:  # pragma: no cover - defensive for UI runtime
            self._set_error(job_id, str(exc))

    def _run_download_job(
        self,
        job_id: str,
        model_input: str,
        sdk_version: str,
        local_dir: str | None = None,
    ) -> None:
        self._set_status(job_id, "running", "downloading model")
        repo_id = parse_model_input(model_input)
        target = Path(local_dir) if local_dir else build_model_store_path(self.project_root, sdk_version, repo_id)
        self._set_model_dir(job_id, str(target))
        self._write_event(
            job_id,
            "download_start",
            {
                "repo_id": repo_id,
                "sdk_version": sdk_version,
                "model_dir": str(target),
                "message": f"download {repo_id} -> {target}",
                "zh_message": f"开始下载模型：{repo_id} -> {target}",
            },
        )
        if _is_usable_model_dir(target):
            resolved = target.resolve()
            self._set_model_dir(job_id, str(resolved))
            self._set_status(job_id, "completed", f"model already downloaded: {resolved}")
            return
        model_dir = resolve_suite_model_dir(
            self.project_root,
            sdk_version,
            repo_id,
            auto_download=True,
            local_dir=None if local_dir is None else str(local_dir),
        )
        if not _is_usable_model_dir(model_dir):
            raise RuntimeError(f"Downloaded model is incomplete: {model_dir}")
        resolved = model_dir.resolve()
        self._set_model_dir(job_id, str(resolved))
        self._write_event(
            job_id,
            "download_finish",
            {
                "repo_id": repo_id,
                "model_dir": str(resolved),
                "message": f"downloaded {repo_id} -> {resolved}",
                "zh_message": f"模型下载完成：{repo_id} -> {resolved}",
            },
        )
        if self._is_cancelled(job_id):
            self._set_status(job_id, "cancelled", "download cancelled")
        else:
            self._set_status(job_id, "completed", f"model downloaded: {resolved}")

    def _resolve_sdk_for_run(self, sdk_version: str) -> SdkManifest | None:
        if self.sdk is not None:
            return self.sdk
        descriptor = get_sdk_descriptor(sdk_version, self.project_root)
        snapshot = detect_sdk(self.project_root, descriptor)
        if snapshot.status != "ready" or snapshot.install_path is None:
            return None
        return SdkManifest(
            version=descriptor.version,
            install_path=snapshot.install_path,
            conda_env=descriptor.conda_env,
            oga_version=descriptor.oga_version,
            llm_example_dir=descriptor.llm_example_dir,
            runners={name: runner.path for name, runner in descriptor.runners.items()},
        )

    def _build_logging_executor(self, job_id: str, sdk: SdkManifest) -> CommandExecutor:
        def execute(command: CommandSpec, timeout_seconds: int) -> CompletedCommand:
            env = dict(command.env)
            env.update(_conda_env_vars(sdk.conda_env))
            argv = _rewrite_for_conda_env(command.argv, sdk.conda_env)
            wrapped = CommandSpec(argv=argv, cwd=command.cwd, env=env)
            script = _command_script(argv)
            self._write_event(
                job_id,
                "command_start",
                {
                    "executable": argv[0] if argv else "",
                    "script": script,
                    "argv": argv,
                    "cwd": str(command.cwd),
                    "timeout_seconds": timeout_seconds,
                    "conda_env": sdk.conda_env,
                    "message": f"run {script or (argv[0] if argv else 'command')}",
                    "zh_message": f"启动 runner 命令：入口={script or (argv[0] if argv else 'command')}",
                },
            )

            def on_stream(stream_name: str, line: str) -> None:
                text = line.rstrip("\r\n")
                if not text:
                    return
                # Print immediately so PowerShell shows runner progress live,
                # even when the job_log event path is busy with other telemetry.
                print(f"[runner|{job_id[:8]}|{stream_name}] {text}", flush=True)
                self._append_log(job_id, f"{stream_name}: {text}")

            result = run_subprocess_streaming(
                wrapped,
                timeout_seconds,
                stream_logs=False,
                stream_callback=on_stream,
                cancel_callback=lambda: self._is_cancelled(job_id),
            )
            self._write_event(
                job_id,
                "command_finish",
                {
                    "script": script,
                    "return_code": result.return_code,
                    "elapsed_ms": round(result.elapsed_ms, 2),
                    "peak_working_set_mb": result.peak_working_set_mb,
                    "message": f"command finished rc={result.return_code}",
                    "zh_message": f"runner 命令结束：返回码={result.return_code}，耗时={round(result.elapsed_ms, 2)}ms",
                },
            )
            return result

        return execute

    def _set_status(self, job_id: str, status: str, event: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.status = status
            job.updated_at = time.time()
            job.events.append(event)
            job.logs.append(event)
            job.logs = job.logs[-200:]
        self._write_event(job_id, "job_status", {"status": status, "message": event, "zh_message": _zh_status_message(status, event)})

    def _set_runner(self, job_id: str, runner: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.runner = runner
            job.updated_at = time.time()
        self._write_event(job_id, "job_runner", {"runner": runner, "zh_message": f"切换实际 runner：{runner}"})

    def _set_model_dir(self, job_id: str, model_dir: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.model_dir = model_dir
            job.updated_at = time.time()

    def _set_run_id(self, job_id: str, run_id: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.run_id = run_id
            job.updated_at = time.time()

    def _is_cancelled(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            return bool(job and job.cancel_requested)

    def _set_records(self, job_id: str, records: list[dict[str, object]], dashboard_records: list[dict[str, object]]) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.records = records
            job.dashboard_records = dashboard_records
            job.updated_at = time.time()
        self._write_event(job_id, "job_records", {"record_count": len(records), "zh_message": f"写入结果记录：{len(records)} 条"})

    def _set_error(self, job_id: str, error: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.status = "failed"
            job.error = error
            job.updated_at = time.time()
            job.events.append(error)
            job.logs.append(error)
            job.logs = job.logs[-200:]
        self._write_event(job_id, "job_error", {"error": error, "zh_message": f"任务失败：{error}"})

    def _append_log(self, job_id: str, message: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.logs.append(f"{time.strftime('%H:%M:%S')} {message}")
            job.logs = job.logs[-200:]
            job.updated_at = time.time()
        self._write_event(job_id, "job_log", {"message": message, "zh_message": _zh_job_log_message(message)})

    def _write_event(self, job_id: str | None, event_type: str, payload: dict[str, object]) -> None:
        event_payload = {"job_id": job_id, **payload} if job_id else dict(payload)
        _echo_console(event_type, event_payload)
        try:
            append_event(self._event_log, event_type, event_payload)
            append_flow_line(self._flow_log, event_type, event_payload)
            if job_id:
                append_flow_line(self._job_flow_root / f"{job_id}.flow.log", event_type, event_payload)
        except OSError:
            # Dashboard runtime should not fail because local telemetry cannot be written.
            pass


class DashboardRequestHandler(BaseHTTPRequestHandler):
    runner: DashboardJobRunner
    static_dir: Path

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        self._start_http_trace("GET", parsed.path)
        if parsed.path == "/api/environment":
            query = parse_qs(parsed.query)
            selected_runner = query.get("runner", ["model_chat"])[0]
            sdk_version = query.get("sdk_version", ["1.7.1"])[0]
            self.runner._write_event(
                None,
                "api_parameters",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "path": parsed.path,
                    "sdk_version": sdk_version,
                    "runner": selected_runner,
                    "message": f"environment check sdk={sdk_version} runner={selected_runner}",
                    "zh_message": f"执行环境检测：SDK={sdk_version}，runner={selected_runner}",
                },
            )
            sdk = self.runner.sdk or self.runner._resolve_sdk_for_run(sdk_version)
            if sdk is None:
                descriptor = get_sdk_descriptor(sdk_version, self.runner.project_root)
                snapshot = detect_sdk(self.runner.project_root, descriptor)
                self._send_json(
                    {
                        "ready": False,
                        "blockers": snapshot.blockers,
                        "checks": [
                            {
                                "name": f"sdk:{sdk_version}",
                                "status": "fail",
                                "message": ",".join(snapshot.blockers) or snapshot.status,
                            }
                        ],
                        "snapshot": {"sdk": snapshot.to_dict()},
                    }
                )
                return
            self._send_json(
                check_dashboard_environment(
                    self.runner.project_root,
                    sdk=sdk,
                    host=self.runner.host,
                    runner=selected_runner,
                )
            )
            return
        if parsed.path == "/api/sdks":
            self._send_json({"sdks": self.runner.list_sdks()})
            return
        if parsed.path == "/api/compatibility":
            self._send_json(build_compatibility_matrix(self.runner.project_root))
            return
        if parsed.path == "/api/logs":
            self._send_json(self.runner.log_paths())
            return
        if parsed.path.startswith("/api/sdks/"):
            parts = [part for part in parsed.path.split("/") if part]
            if len(parts) == 4 and parts[3] == "installers":
                installers = [str(path) for path in find_installers(self.runner.project_root, parts[2])]
                self._send_json({"installers": installers})
                return
            if len(parts) == 3:
                try:
                    self._send_json(self.runner.get_sdk(parts[2]))
                except ValueError as exc:
                    self._send_json({"error": str(exc)}, status=404)
                return
        if parsed.path == "/api/runs":
            self._send_json({"runs": self.runner.list_jobs()})
            return
        if parsed.path.startswith("/api/runs/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            job = self.runner.get_job(job_id)
            self._send_json(job or {"error": "not found"}, status=200 if job else 404)
            return
        if parsed.path == "/api/results":
            self._send_json({"results": self.runner.list_results()})
            return
        if parsed.path == "/api/export":
            query = parse_qs(parsed.query)
            record_type = query.get("record_type", ["summary"])[0]
            data_format = query.get("format", ["csv"])[0]
            try:
                self._send_json(self.runner.export_results(record_type=record_type, data_format=data_format))
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=400)
            return
        if parsed.path == "/api/models":
            query = parse_qs(parsed.query)
            prompt_tokens = int(query.get("prompt_tokens", ["128"])[0])
            output_tokens = int(query.get("output_tokens", ["32"])[0])
            version = query.get("version", ["1.7.1"])[0]
            model_type = query.get("type", [None])[0]
            self.runner._write_event(
                None,
                "api_parameters",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "path": parsed.path,
                    "sdk_version": version,
                    "prompt_tokens": prompt_tokens,
                    "output_tokens": output_tokens,
                    "model_type": model_type,
                    "message": f"load models sdk={version} prompt={prompt_tokens} output={output_tokens}",
                    "zh_message": f"加载模型 catalog：SDK={version}，Prompt={prompt_tokens}，Output={output_tokens}",
                },
            )
            self._send_json(
                load_dashboard_models(
                    self.runner.project_root,
                    version=version,
                    prompt_tokens=prompt_tokens,
                    output_tokens=output_tokens,
                    model_type=model_type,
                )
            )
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        self._start_http_trace("POST", parsed.path)
        if parsed.path.startswith("/api/runs/") and parsed.path.endswith("/cancel"):
            job_id = parsed.path.split("/")[-2]
            self.runner._write_event(None, "api_parameters", {"request_id": getattr(self, "_request_id", ""), "path": parsed.path, "job_id": job_id, "message": f"cancel job {job_id}", "zh_message": f"请求取消任务：{job_id}"})
            try:
                self._send_json(self.runner.cancel(job_id), status=202)
            except KeyError:
                self._send_json({"error": "not found"}, status=404)
            return
        if parsed.path.startswith("/api/runs/") and parsed.path.endswith("/delete"):
            job_id = parsed.path.split("/")[-2]
            self.runner._write_event(
                None,
                "api_parameters",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "path": parsed.path,
                    "job_id": job_id,
                    "message": f"delete job {job_id}",
                    "zh_message": f"请求删除 Run Status 任务：{job_id}",
                },
            )
            try:
                self._send_json(self.runner.delete_job(job_id), status=200)
            except KeyError:
                self._send_json({"error": "not found"}, status=404)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=400)
            return
        if parsed.path == "/api/runs/clear-finished":
            self.runner._write_event(
                None,
                "api_parameters",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "path": parsed.path,
                    "message": "clear finished runs",
                    "zh_message": "请求清理已完成 Run Status 及过程目录",
                },
            )
            self._send_json(self.runner.clear_finished_jobs(), status=200)
            return
        if parsed.path == "/api/runs/clear-all":
            self.runner._write_event(
                None,
                "api_parameters",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "path": parsed.path,
                    "message": "clear all runs",
                    "zh_message": "请求清空全部 Run Status",
                },
            )
            self._send_json(self.runner.clear_all_jobs(), status=200)
            return
        if parsed.path == "/api/runs/batch":
            payload = self._read_json()
            mode = str(payload.get("mode", JOB_MODE_TEST))
            token_groups = payload.get("token_groups")
            self.runner._write_event(
                None,
                "api_parameters",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "path": parsed.path,
                    "sdk_version": payload.get("sdk_version"),
                    "runner": payload.get("runner"),
                    "mode": mode,
                    "model_count": len(payload.get("models", [])) if isinstance(payload.get("models", []), list) else None,
                    "prompt_tokens": payload.get("prompt_tokens"),
                    "output_tokens": payload.get("output_tokens"),
                    "repeats": payload.get("repeats"),
                    "warmups": payload.get("warmups"),
                    "token_group_count": len(token_groups) if isinstance(token_groups, list) else 1,
                    "token_groups": token_groups if isinstance(token_groups, list) else None,
                    "api_version": DASHBOARD_API_VERSION,
                    "message": f"submit batch {mode}",
                    "zh_message": (
                        f"提交批量{'下载' if mode == JOB_MODE_DOWNLOAD else '测试'}请求"
                        f"（api={DASHBOARD_API_VERSION}，参数组="
                        f"{len(token_groups) if isinstance(token_groups, list) else 1}）"
                    ),
                },
            )
            models = payload.get("models", [])
            if not isinstance(models, list):
                self._send_json({"error": "models must be a list"}, status=400)
                return
            try:
                jobs = self.runner.submit_many(
                    model_inputs=[str(item) for item in models],
                    runner=str(payload.get("runner", "model_chat")),
                    prompt_tokens=int(payload.get("prompt_tokens", 128)),
                    output_tokens=int(payload.get("output_tokens", 32)),
                    sdk_version=str(payload.get("sdk_version", "1.7.1")),
                    prompt_text=str(payload.get("prompt_text", "")),
                    image_file=str(payload.get("image_file", "")),
                    repeats=int(payload["repeats"]) if "repeats" in payload else None,
                    warmups=int(payload["warmups"]) if "warmups" in payload else None,
                    mode=mode,
                    token_groups=token_groups if isinstance(token_groups, list) else None,
                )
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
                return
            self._send_json({"jobs": jobs}, status=202)
            return
        if parsed.path == "/api/results/delete":
            payload = self._read_json()
            attempt_ids = payload.get("attempt_ids", [])
            if not isinstance(attempt_ids, list):
                self._send_json({"error": "attempt_ids must be a list"}, status=400)
                return
            result = self.runner.delete_results([str(item) for item in attempt_ids])
            self._send_json(result, status=200)
            return
        if parsed.path == "/api/events":
            payload = self._read_json()
            action = str(payload.get("action", ""))
            self.runner._write_event(
                None,
                "frontend_event",
                {
                    "request_id": getattr(self, "_request_id", ""),
                    "action": action,
                    "detail": payload.get("detail", {}),
                    "message": action,
                    "zh_message": f"前端操作：{_frontend_action_label(action)}",
                },
            )
            self._send_json({"ok": True}, status=202)
            return
        if parsed.path == "/api/assets/upload":
            try:
                self._send_json(self._save_uploaded_image(), status=201)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return
        if parsed.path != "/api/runs":
            self._send_json({"error": "not found"}, status=404)
            return
        payload = self._read_json()
        mode = str(payload.get("mode", JOB_MODE_TEST))
        token_groups = payload.get("token_groups")
        self.runner._write_event(
            None,
            "api_parameters",
            {
                "request_id": getattr(self, "_request_id", ""),
                "path": parsed.path,
                "model": payload.get("model"),
                "sdk_version": payload.get("sdk_version"),
                "runner": payload.get("runner"),
                "mode": mode,
                "prompt_tokens": payload.get("prompt_tokens"),
                "output_tokens": payload.get("output_tokens"),
                "repeats": payload.get("repeats"),
                "warmups": payload.get("warmups"),
                "token_group_count": len(token_groups) if isinstance(token_groups, list) else 1,
                "message": f"submit single {mode}",
                "zh_message": f"提交单模型{'下载' if mode == JOB_MODE_DOWNLOAD else '测试'}请求",
            },
        )
        try:
            job = self.runner.submit(
                model_input=str(payload.get("model", "")),
                runner=str(payload.get("runner", "model_chat")),
                prompt_tokens=int(payload.get("prompt_tokens", 128)),
                output_tokens=int(payload.get("output_tokens", 32)),
                sdk_version=str(payload.get("sdk_version", "1.7.1")),
                prompt_text=str(payload.get("prompt_text", "")),
                image_file=str(payload.get("image_file", "")),
                repeats=int(payload["repeats"]) if "repeats" in payload else None,
                warmups=int(payload["warmups"]) if "warmups" in payload else None,
                mode=mode,
                token_groups=token_groups if isinstance(token_groups, list) else None,
            )
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=400)
            return
        self._send_json(job, status=202)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _read_json(self) -> dict[str, object]:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _save_uploaded_image(self) -> dict[str, object]:
        content_type = self.headers.get("Content-Type", "")
        marker = "boundary="
        if "multipart/form-data" not in content_type or marker not in content_type:
            raise ValueError("expected multipart/form-data upload")
        boundary = content_type.split(marker, 1)[1].strip().strip('"').encode("utf-8")
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            raise ValueError("empty upload")
        body = self.rfile.read(length)
        file_name = ""
        file_content = b""
        for part in body.split(b"--" + boundary):
            if b"\r\n\r\n" not in part:
                continue
            raw_headers, raw_content = part.split(b"\r\n\r\n", 1)
            headers_text = raw_headers.decode("utf-8", errors="ignore")
            if 'name="image"' not in headers_text or "filename=" not in headers_text:
                continue
            file_name = _multipart_filename(headers_text)
            file_content = raw_content.rstrip(b"\r\n")
            break
        if not file_name or not file_content:
            raise ValueError("image file is required")
        suffix = Path(file_name).suffix.lower()
        if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
            raise ValueError("unsupported image type")
        upload_dir = self.runner.project_root / "assets" / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        target = upload_dir / f"{time.strftime('%Y%m%d-%H%M%S')}-{_safe_name(Path(file_name).stem)}{suffix}"
        target.write_bytes(file_content)
        relative_path = target.relative_to(self.runner.project_root)
        return {"image_file": str(relative_path), "filename": file_name, "size_bytes": len(file_content)}

    def _serve_static(self, path: str) -> None:
        requested = "index.html" if path in {"", "/"} else path.lstrip("/")
        static_path = (self.static_dir / requested).resolve()
        if not static_path.is_file() or self.static_dir.resolve() not in static_path.parents:
            self._send_json({"error": "not found"}, status=404)
            return
        content = static_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(static_path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        self.wfile.write(content)
        self._trace_http_response(200)

    def _send_json(self, payload: object, status: int = 200) -> None:
        content = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)
        self._trace_http_response(status)

    def _start_http_trace(self, method: str, path: str) -> None:
        self._request_id = uuid4().hex[:8]
        self._request_started = time.time()
        self._request_path = path
        self._trace_http_enabled = not (method == "GET" and path in {"/api/runs", "/api/results"})
        if not self._trace_http_enabled:
            return
        self.runner._write_event(
            None,
            "http_request",
            {
                "request_id": self._request_id,
                "method": method,
                "path": path,
                "client": self.client_address[0] if self.client_address else "",
                "message": f"{method} {path}",
                "zh_message": f"收到 API/页面请求：{method} {path}",
            },
        )

    def _trace_http_response(self, status: int) -> None:
        if not getattr(self, "_trace_http_enabled", True):
            return
        started = getattr(self, "_request_started", time.time())
        self.runner._write_event(
            None,
            "http_response",
            {
                "request_id": getattr(self, "_request_id", ""),
                "path": getattr(self, "_request_path", ""),
                "status": status,
                "duration_ms": round((time.time() - started) * 1000, 2),
                "message": f"{status} {getattr(self, '_request_path', '')}",
                "zh_message": f"请求处理完成：status={status} path={getattr(self, '_request_path', '')}",
            },
        )


def create_server(project_root: Path, output_root: Path, host: str, port: int) -> ThreadingHTTPServer:
    runner = DashboardJobRunner(project_root=project_root, output_root=output_root)
    static_dir = Path(__file__).with_name("dashboard_static")

    class Handler(DashboardRequestHandler):
        pass

    Handler.runner = runner
    Handler.static_dir = static_dir
    return ThreadingHTTPServer((host, port), Handler)


def _safe_name(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in {"-", "_", "."} else "-" for ch in value).strip("-") or "model"


def _command_script(argv: list[str]) -> str:
    for item in argv:
        suffix = Path(item).suffix.lower()
        if suffix in {".py", ".exe", ".ps1", ".bat", ".cmd"}:
            return item
    return argv[0] if argv else ""


def _zh_status_message(status: str, event: str) -> str:
    running_label = "开始运行测试"
    lowered = event.lower()
    if "download" in lowered:
        running_label = "开始下载模型"
    labels = {
        "queued": "任务进入队列",
        "checking": "检查设备和 SDK 环境",
        "running": running_label,
        "completed": "任务完成",
        "failed": "任务失败",
        "blocked": "任务被环境或配置阻断",
        "cancelled": "任务已取消",
        "cancelling": "正在取消任务",
    }
    return f"{labels.get(status, '任务状态变化')}：{event}"


def _zh_job_log_message(message: str) -> str:
    if message.startswith("resolving model "):
        return f"解析模型输入和本地缓存：{message.removeprefix('resolving model ')}"
    if message.startswith("model ready: "):
        return f"模型已准备完成：{message.removeprefix('model ready: ')}"
    if message.startswith("running preflight for "):
        return f"运行 preflight 检查：{message.removeprefix('running preflight for ')}"
    if message.startswith("starting command: "):
        return f"准备启动实际命令：{message.removeprefix('starting command: ')}"
    if message.startswith("stdout: "):
        return f"runner 标准输出：{message.removeprefix('stdout: ')}"
    if message.startswith("stderr: "):
        return f"runner 标准错误：{message.removeprefix('stderr: ')}"
    if "] pass " in message:
        return f"解析 runner 输出并判定通过：{message}"
    return message


def _normalize_job_mode(mode: str) -> str:
    active = str(mode or JOB_MODE_TEST).strip().lower()
    if active not in VALID_JOB_MODES:
        raise ValueError(f"mode must be one of: {', '.join(sorted(VALID_JOB_MODES))}")
    return active


def _remove_path(path: Path) -> list[str]:
    if not path.exists():
        return []
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()
    return [str(path)]


def _run_id_from_report_name(name: str) -> str:
    for suffix in ("-dashboard-data.js", "-summary.csv"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return ""


def _run_id_from_job_records(records: object) -> str:
    if not isinstance(records, list):
        return ""
    for record in records:
        if not isinstance(record, dict):
            continue
        run_id = str(record.get("run_id") or "")
        if run_id:
            return run_id
        artifacts = record.get("artifacts")
        if isinstance(artifacts, dict):
            for key in ("stdout_log", "stderr_log", "raw_jsonl"):
                value = str(artifacts.get(key) or "")
                if not value:
                    continue
                parts = Path(value).parts
                for index, part in enumerate(parts):
                    if part.startswith("dashboard-") and index + 1 < len(parts):
                        return part
                stem = Path(value).stem
                if stem.startswith("dashboard-"):
                    return stem
    return ""


def _read_text_tail(path: Path, max_lines: int = 120) -> str:
    if not path.exists() or max_lines <= 0:
        return ""
    try:
        # Read only a trailing byte window so /api/logs stays fast as flow logs grow.
        with path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 64_000), os.SEEK_SET)
            chunk = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return ""
    lines = chunk.splitlines()
    if size > 64_000 and lines:
        lines = lines[1:]
    return "\n".join(lines[-max_lines:])


def _echo_console(event_type: str, payload: dict[str, object]) -> None:
    # Keep PowerShell focused on download/test progress, not UI polling noise.
    if event_type in {"http_request", "http_response"}:
        path = str(payload.get("path", ""))
        silent_exact = {"/api/runs", "/api/results", "/api/logs", "/api/events", "/api/sdks", "/"}
        if path in silent_exact or path.endswith((".css", ".js", ".html", ".ico", ".map", ".png", ".svg")):
            return
    if event_type == "frontend_event":
        action = str(payload.get("action") or "")
        if action in {
            "model_filter_changed",
            "model_input_changed",
            "page_loaded",
            "profile_changed",
            "runner_changed",
            "sdk_version_changed",
            "test_kind_changed",
        }:
            return
    if event_type == "job_log":
        message = str(payload.get("message") or "")
        # Runner stdout/stderr already printed live in on_stream.
        if message.startswith("stdout: ") or message.startswith("stderr: "):
            return
    message = payload.get("zh_message") or payload.get("message") or event_type
    job_id = str(payload.get("job_id") or "")
    scope = f"|{job_id[:8]}" if job_id else ""
    print(f"[{event_type}{scope}] {message}", flush=True)


def _frontend_action_label(action: str) -> str:
    labels = {
        "page_loaded": "打开 dashboard 页面",
        "refresh_environment_clicked": "点击刷新环境检测",
        "refresh_sdks_clicked": "点击刷新 SDK",
        "refresh_models_clicked": "点击刷新模型库",
        "sdk_version_changed": "切换 SDK 版本",
        "runner_changed": "切换 runner",
        "test_kind_changed": "切换测试类型",
        "model_input_changed": "修改模型输入",
        "profile_changed": "切换测试 profile",
        "add_token_group_clicked": "加入当前参数组",
        "quick_token_group_clicked": "切换长度参数组",
        "clear_token_groups_clicked": "清空参数组列表",
        "model_filter_changed": "调整模型过滤条件",
        "select_npu_4k_clicked": "选择全部 NPU 4K",
        "select_npu_16k_clicked": "选择全部 NPU 16K",
        "select_all_npu_clicked": "选择全部可测试 NPU",
        "clear_selection_clicked": "清空模型选择",
        "model_selected": "选择模型",
        "start_run_clicked": "点击启动单模型测试",
        "start_download_clicked": "点击下载单模型",
        "start_batch_clicked": "点击启动批量测试",
        "start_batch_download_clicked": "点击批量下载模型",
        "cancel_run_clicked": "点击停止任务",
        "delete_run_clicked": "点击删除单条 Run Status",
        "clear_finished_runs_clicked": "点击清理已完成 Run Status",
        "clear_all_runs_clicked": "点击清空全部 Run Status 显示",
        "upload_image_clicked": "点击上传图片",
        "export_results_clicked": "点击导出标准性能数据",
        "delete_results_clicked": "点击删除结果记录",
        "export_visible_clicked": "点击导出当前表格",
    }
    return labels.get(action, action)


def _multipart_filename(headers_text: str) -> str:
    for line in headers_text.splitlines():
        if not line.lower().startswith("content-disposition:"):
            continue
        for item in line.split(";"):
            item = item.strip()
            if item.startswith("filename="):
                return item.split("=", 1)[1].strip().strip('"')
    return ""


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local RyzenAI benchmark dashboard.")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--output-root", default="real_output")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    server = create_server(
        project_root=Path(args.project_root).resolve(),
        output_root=Path(args.output_root).resolve(),
        host=args.host,
        port=args.port,
    )
    url = f"http://{args.host}:{args.port}"
    print(f"RyzenAI dashboard running at {url}")
    print(f"API version: {DASHBOARD_API_VERSION}")
    print("请保持本窗口打开：下载、环境检查、runner 输出和测试结果都会实时显示在这里。")
    print("支持多组输入长度一次测试（例如 1K/2K/4K）；修改代码后需重启本窗口才会生效。")
    print("同内容也会备份写入 outputs/logs/dashboard-flow.log，便于事后查看。")
    print("若页面提示只启动了部分参数组，先关掉所有旧 dashboard 窗口再只开一个。")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping dashboard...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
