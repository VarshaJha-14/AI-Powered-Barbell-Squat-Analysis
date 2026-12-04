"""Job lifecycle, upload, streaming video (Range), overlay, evidence, results, and re-assessment routes."""

from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path
from typing import Iterator

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse

from app import config
from app.assess.skill_loader import load_and_validate_skill
from app.jobs.errors import PipelineError
from app.jobs.runner import execute_pipeline_job, get_executor, reassess_existing_job
from app.jobs.store import (
    create_job,
    delete_job,
    generate_job_id,
    get_job_dir,
    load_status,
    read_json,
)

router = APIRouter(prefix="/api", tags=["jobs"])


def _validate_job_id(job_id: str) -> str:
    try:
        return str(uuid.UUID(job_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc


@router.post("/jobs")
async def upload_video(file: UploadFile = File(...)) -> JSONResponse:
    # Validate skill before accepting jobs (ERR-12)
    skill = load_and_validate_skill()

    filename = file.filename or "upload.mp4"
    ext = Path(filename).suffix.lower()
    if ext not in config.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "ERR-01",
                "user_message": "This file type isn't supported. Use MP4, MOV, or WebM.",
                "next_action": "Export or select an MP4, MOV, or WebM squat recording.",
            },
        )

    job_id = generate_job_id()
    job_dir = get_job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)
    input_path = job_dir / f"input{ext}"

    max_bytes = int(config.MAX_UPLOAD_MB * 1024 * 1024)
    written = 0
    try:
        with open(input_path, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                written += len(chunk)
                if written > max_bytes:
                    out_f.close()
                    shutil.rmtree(job_dir, ignore_errors=True)
                    raise HTTPException(
                        status_code=413,
                        detail={
                            "error_code": "ERR-02",
                            "user_message": f"File exceeds the {config.MAX_UPLOAD_MB:.0f} MB upload limit.",
                            "next_action": "Trim or compress your clip and try again.",
                        },
                    )
                out_f.write(chunk)
    except HTTPException:
        raise
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "ERR-04",
                "user_message": "Upload was interrupted. Please try again.",
                "next_action": "Check your connection and re-upload.",
            },
        ) from exc

    status = create_job(job_id=job_id, source_filename=filename, skill_version=skill.full_version)
    get_executor().submit(execute_pipeline_job, job_id, str(input_path))
    return JSONResponse(status_code=202, content=status.model_dump())


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str) -> dict:
    jid = _validate_job_id(job_id)
    try:
        status = load_status(jid)
        return status.model_dump()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc


@router.get("/jobs/{job_id}/video")
def stream_normalized_video(job_id: str, request: Request) -> Response:
    jid = _validate_job_id(job_id)
    job_dir = get_job_dir(jid)
    video_path = job_dir / "normalized.mp4"
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Normalized video not ready yet")

    file_size = video_path.stat().st_size
    range_header = request.headers.get("range")
    if range_header:
        try:
            unit, rng = range_header.strip().split("=", 1)
            if unit != "bytes":
                raise ValueError
            start_str, end_str = rng.split("-", 1)
            start = int(start_str) if start_str else 0
            end = int(end_str) if end_str else file_size - 1
            end = min(end, file_size - 1)
            if start > end or start >= file_size:
                return Response(status_code=416, headers={"Content-Range": f"bytes */{file_size}"})
        except ValueError:
            raise HTTPException(status_code=416, detail="Invalid Range header")

        length = end - start + 1

        def _iter_range() -> Iterator[bytes]:
            with open(video_path, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    yield chunk

        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(length),
            "Content-Type": "video/mp4",
        }
        return StreamingResponse(_iter_range(), status_code=206, headers=headers)

    def _iter_all() -> Iterator[bytes]:
        with open(video_path, "rb") as f:
            while chunk := f.read(65536):
                yield chunk

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(file_size),
        "Content-Type": "video/mp4",
    }
    return StreamingResponse(_iter_all(), status_code=200, headers=headers)


def _read_job_artifact(job_id: str, filename: str) -> dict:
    jid = _validate_job_id(job_id)
    path = get_job_dir(jid) / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"{filename} not ready or job not found")
    return read_json(path)


@router.get("/jobs/{job_id}/overlay")
def get_overlay(job_id: str) -> dict:
    return _read_job_artifact(job_id, "overlay.json")


@router.get("/jobs/{job_id}/evidence")
def get_evidence(job_id: str) -> dict:
    return _read_job_artifact(job_id, "evidence.json")


@router.get("/jobs/{job_id}/results")
def get_results(job_id: str) -> dict:
    return _read_job_artifact(job_id, "findings.json")


@router.post("/jobs/{job_id}/reassess")
def reassess_job(job_id: str) -> dict:
    jid = _validate_job_id(job_id)
    try:
        return reassess_existing_job(jid)
    except PipelineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict()) from exc


@router.delete("/jobs/{job_id}")
def remove_job(job_id: str) -> dict:
    jid = _validate_job_id(job_id)
    deleted = delete_job(jid)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"deleted": True, "job_id": jid}
