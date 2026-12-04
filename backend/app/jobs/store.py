"""Job directory and atomic JSON artifact store."""

from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import config
from app.schemas.models import JobErrorInfo, JobStage, JobState, JobStatus, JobWarning

STAGE_LABELS: dict[JobStage, str] = {
    "UPLOADING": "Uploading video",
    "VALIDATING": "Validating video format & streams",
    "NORMALIZING": "Normalizing rotation & constant frame rate",
    "TRACKING_BODY": "Tracking body landmarks (2D pose)",
    "TRACKING_BAR": "Detecting & tracking barbell path",
    "DETECTING_REPS": "Detecting repetitions & bottom positions",
    "MEASURING": "Computing biomechanics & uncertainty",
    "ASSESSING": "Evaluating against document skill",
    "COMPLETE": "Analysis complete",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_data_dirs() -> None:
    config.JOBS_DIR.mkdir(parents=True, exist_ok=True)
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)


def generate_job_id() -> str:
    return str(uuid.uuid4())


def get_job_dir(job_id: str) -> Path:
    # Confine safely under JOBS_DIR
    safe_id = uuid.UUID(job_id)
    job_dir = (config.JOBS_DIR / str(safe_id)).resolve()
    if config.JOBS_DIR.resolve() not in job_dir.parents:
        raise ValueError("Invalid job path")
    return job_dir


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, path)


def read_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def append_log(job_id: str, event: str, stage: str, detail: dict[str, Any] | None = None) -> None:
    job_dir = get_job_dir(job_id)
    log_path = job_dir / "log.jsonl"
    record = {
        "ts": utc_now_iso(),
        "event": event,
        "stage": stage,
        "detail": detail or {},
    }
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def create_job(
    job_id: str,
    source_filename: str,
    skill_version: str,
    is_sample: bool = False,
    sample_id: str | None = None,
) -> JobStatus:
    ensure_data_dirs()
    job_dir = get_job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)
    now = utc_now_iso()
    status = JobStatus(
        job_id=job_id,
        state="QUEUED",
        stage="VALIDATING",
        stage_label=STAGE_LABELS["VALIDATING"],
        created_at=now,
        updated_at=now,
        elapsed_s=0.0,
        source_filename=source_filename,
        is_sample=is_sample,
        sample_id=sample_id,
        timings_s={},
        versions={
            "skill": skill_version,
            "pose_model": str(config.ENGINEERING_PARAMS["pose_model_variant"]),
            "app": config.APP_VERSION,
        },
        params=dict(config.ENGINEERING_PARAMS),
        warnings=[],
        error=None,
    )
    atomic_write_json(job_dir / "status.json", status.model_dump())
    append_log(job_id, "job_created", "VALIDATING", {"source_filename": source_filename, "is_sample": is_sample})
    return status


def load_status(job_id: str) -> JobStatus:
    job_dir = get_job_dir(job_id)
    status_path = job_dir / "status.json"
    if not status_path.exists():
        raise FileNotFoundError(f"Job {job_id} not found")
    return JobStatus(**read_json(status_path))


def update_status(
    job_id: str,
    *,
    state: JobState | None = None,
    stage: JobStage | None = None,
    elapsed_s: float | None = None,
    timings_s: dict[str, float | None] | None = None,
    warnings: list[JobWarning] | None = None,
    error: JobErrorInfo | None = None,
    versions: dict[str, str] | None = None,
) -> JobStatus:
    status = load_status(job_id)
    if state is not None:
        status.state = state
    if stage is not None:
        status.stage = stage
        status.stage_label = STAGE_LABELS.get(stage, stage)
    if elapsed_s is not None:
        status.elapsed_s = round(elapsed_s, 2)
    if timings_s is not None:
        status.timings_s.update(timings_s)
    if warnings is not None:
        status.warnings = warnings
    if error is not None:
        status.error = error
    if versions is not None:
        status.versions.update(versions)
    status.updated_at = utc_now_iso()
    atomic_write_json(get_job_dir(job_id) / "status.json", status.model_dump())
    return status


def delete_job(job_id: str) -> bool:
    job_dir = get_job_dir(job_id)
    if not job_dir.exists():
        return False
    shutil.rmtree(job_dir, ignore_errors=True)
    return True


def cleanup_expired_jobs(retention_hours: int | None = None) -> int:
    hours = retention_hours if retention_hours is not None else config.RETENTION_HOURS
    if hours <= 0 or not config.JOBS_DIR.exists():
        return 0
    cutoff = time.time() - hours * 3600
    removed = 0
    for entry in config.JOBS_DIR.iterdir():
        if entry.is_dir():
            try:
                mtime = entry.stat().st_mtime
                if mtime < cutoff:
                    shutil.rmtree(entry, ignore_errors=True)
                    removed += 1
            except OSError:
                continue
    return removed
