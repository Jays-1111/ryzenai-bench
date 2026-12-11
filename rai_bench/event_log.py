from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


def append_event(path: Path, event_type: str, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "event_type": event_type,
        **payload,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")


def append_flow_line(path: Path, event_type: str, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    request_id = payload.get("request_id")
    job_id = payload.get("job_id")
    scope = ""
    if request_id:
        scope += f" request={request_id}"
    if job_id:
        scope += f" job={job_id}"
    message = payload.get("zh_message") or payload.get("message") or payload.get("path") or payload.get("action") or ""
    details = {
        key: value
        for key, value in payload.items()
        if key not in {"request_id", "job_id", "message", "zh_message", "path"} and value not in (None, "", [], {})
    }
    detail_text = f" {json.dumps(details, sort_keys=True, ensure_ascii=False)}" if details else ""
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"{timestamp} [{event_type}]{scope} {message}{detail_text}\n")
