from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class ResultRecord:
    run_id: str
    attempt_id: str
    status: str
    sdk_version: str
    model_name: str
    runner: str
    prompt_tokens: int
    output_tokens: int
    metrics: dict[str, float] = field(default_factory=dict)
    hardware: dict[str, Any] = field(default_factory=dict)
    artifacts: dict[str, str] = field(default_factory=dict)
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ArtifactLayout:
    raw_jsonl: Path
    sqlite_db: Path
    stdout_log: Path
    stderr_log: Path
    preflight_json: Path


def build_artifact_layout(root: Path, run_id: str, attempt_id: str) -> ArtifactLayout:
    return ArtifactLayout(
        raw_jsonl=root / "results" / "raw" / f"{run_id}.jsonl",
        sqlite_db=root / "results" / "db" / "rai_bench.sqlite",
        stdout_log=root / "artifacts" / "logs" / run_id / f"{attempt_id}.stdout.txt",
        stderr_log=root / "artifacts" / "logs" / run_id / f"{attempt_id}.stderr.txt",
        preflight_json=root / "artifacts" / "logs" / run_id / "preflight.json",
    )


def append_jsonl(path: Path, record: ResultRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record.to_dict(), sort_keys=True) + "\n")


def initialize_sqlite(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            """
            create table if not exists run_attempts (
                attempt_id text primary key,
                run_id text not null,
                status text not null,
                sdk_version text not null,
                model_name text not null,
                runner text not null,
                prompt_tokens integer not null,
                output_tokens integer not null,
                ttft_ms real,
                prefill_tps real,
                decode_tps real,
                tokens_per_sec real,
                avg_token_latency_ms real,
                total_ms real,
                metrics_json text not null,
                hardware_json text not null,
                artifacts_json text not null,
                created_at text not null default ''
            )
            """
        )
        columns = {str(row[1]) for row in connection.execute("pragma table_info(run_attempts)")}
        if "created_at" not in columns:
            connection.execute(
                "alter table run_attempts add column created_at text not null default ''"
            )
        connection.commit()
    finally:
        connection.close()


def insert_result(path: Path, record: ResultRecord) -> None:
    initialize_sqlite(path)
    metrics = record.metrics
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            """
            insert or replace into run_attempts (
                attempt_id,
                run_id,
                status,
                sdk_version,
                model_name,
                runner,
                prompt_tokens,
                output_tokens,
                ttft_ms,
                prefill_tps,
                decode_tps,
                tokens_per_sec,
                avg_token_latency_ms,
                total_ms,
                metrics_json,
                hardware_json,
                artifacts_json,
                created_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.attempt_id,
                record.run_id,
                record.status,
                record.sdk_version,
                record.model_name,
                record.runner,
                record.prompt_tokens,
                record.output_tokens,
                metrics.get("ttft_ms"),
                metrics.get("prefill_tps"),
                metrics.get("decode_tps"),
                metrics.get("tokens_per_sec"),
                metrics.get("avg_token_latency_ms"),
                metrics.get("total_ms"),
                json.dumps(metrics, sort_keys=True),
                json.dumps(record.hardware, sort_keys=True),
                json.dumps(record.artifacts, sort_keys=True),
                record.created_at or "",
            ),
        )
        connection.commit()
    finally:
        connection.close()


def load_results(path: Path) -> tuple[ResultRecord, ...]:
    if not path.exists():
        return ()
    initialize_sqlite(path)
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(
            """
            select
                run_id,
                attempt_id,
                status,
                sdk_version,
                model_name,
                runner,
                prompt_tokens,
                output_tokens,
                metrics_json,
                hardware_json,
                artifacts_json,
                created_at
            from run_attempts
            order by rowid desc
            """
        ).fetchall()
    finally:
        connection.close()
    return tuple(
        ResultRecord(
            run_id=str(row[0]),
            attempt_id=str(row[1]),
            status=str(row[2]),
            sdk_version=str(row[3]),
            model_name=str(row[4]),
            runner=str(row[5]),
            prompt_tokens=int(row[6]),
            output_tokens=int(row[7]),
            metrics=json.loads(row[8]),
            hardware=json.loads(row[9]),
            artifacts=json.loads(row[10]),
            created_at=str(row[11] or ""),
        )
        for row in rows
    )


def delete_results(path: Path, attempt_ids: Iterable[str]) -> int:
    ids = [str(item).strip() for item in attempt_ids if str(item).strip()]
    if not ids:
        return 0
    if not path.exists():
        return 0
    initialize_sqlite(path)
    connection = sqlite3.connect(path)
    try:
        placeholders = ", ".join("?" for _ in ids)
        cursor = connection.execute(
            f"delete from run_attempts where attempt_id in ({placeholders})",
            ids,
        )
        connection.commit()
        return int(cursor.rowcount or 0)
    finally:
        connection.close()
