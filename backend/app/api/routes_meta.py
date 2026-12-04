"""Metadata, config, skill inspection, health, and sample video trigger routes."""

from __future__ import annotations

import shutil
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app import config
from app.assess.skill_loader import load_and_validate_skill
from app.jobs.errors import PipelineError
from app.jobs.runner import execute_pipeline_job, get_executor
from app.jobs.store import create_job, generate_job_id, get_job_dir

router = APIRouter(prefix="/api", tags=["meta"])

SAMPLES_CATALOG = {
    "common": {
        "id": "common",
        "title": "Common Sample — Multi-Rep Side-View Squat",
        "description": "3-rep side-view barbell squat demonstrating full depth on reps 1 & 2 and a shallower rep 3.",
        "filename": "sample_common_squat.mp4",
        "badge": "Standard Reference Clip",
    },
    "difficult": {
        "id": "difficult",
        "title": "Difficult Sample — Occluded Plate & Borderline Depth",
        "description": "Challenging clip with brief plate occlusion and borderline depth to test honest 'cannot assess' handling.",
        "filename": "sample_difficult_squat.mp4",
        "badge": "Edge-Case Stress Test",
    },
}


@router.get("/health")
def health_check() -> dict:
    try:
        skill = load_and_validate_skill()
        skill_ok = True
        skill_ver = skill.full_version
        skill_err = None
    except PipelineError as exc:
        skill_ok = False
        skill_ver = "invalid"
        skill_err = exc.user_message
    return {
        "status": "ok" if skill_ok else "degraded",
        "app_version": config.APP_VERSION,
        "skill_valid": skill_ok,
        "skill_version": skill_ver,
        "skill_error": skill_err,
        "llm_provider": config.LLM_PROVIDER if config.LLM_API_KEY else "none (template fallback)",
    }


@router.get("/config")
def get_public_config() -> dict:
    skill = load_and_validate_skill()
    samples_out = []
    for key, info in SAMPLES_CATALOG.items():
        path = config.SAMPLES_DIR / info["filename"]
        samples_out.append({**info, "available": path.exists()})

    return {
        "supported_formats": sorted(ext.lstrip(".").upper() for ext in config.SUPPORTED_EXTENSIONS),
        "supported_extensions": sorted(config.SUPPORTED_EXTENSIONS),
        "max_upload_mb": config.MAX_UPLOAD_MB,
        "max_duration_s": config.MAX_DURATION_S,
        "min_resolution_short_side": config.MIN_RESOLUTION_SHORT_SIDE,
        "max_reps_per_video": config.MAX_REPS_PER_VIDEO,
        "target_fps": config.TARGET_FPS,
        "retention_hours": config.RETENTION_HOURS,
        "recording_tips": config.RECORDING_TIPS,
        "skill_version": skill.full_version,
        "standard_name": skill.raw["standard_name"],
        "llm_active": bool(config.LLM_API_KEY and config.LLM_PROVIDER != "none"),
        "samples": samples_out,
    }


@router.get("/skill")
def get_skill() -> dict:
    skill = load_and_validate_skill()
    return {
        "version": skill.version,
        "content_hash": skill.content_hash,
        "full_version": skill.full_version,
        "standard_name": skill.raw["standard_name"],
        "standard_scope": skill.raw.get("standard_scope", ""),
        "global_rules": skill.raw["global_rules"],
        "product_notices": skill.raw.get("product_notices", []),
        "glossary": skill.glossary,
        "source_index": skill.source_index,
        "criteria": skill.raw["criteria"],
    }


@router.post("/samples/{sample_id}")
def run_sample_pipeline(sample_id: str) -> JSONResponse:
    info = SAMPLES_CATALOG.get(sample_id)
    if not info:
        raise HTTPException(status_code=404, detail=f"Unknown sample '{sample_id}'")
    sample_path = config.SAMPLES_DIR / info["filename"]
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail=f"Sample file '{info['filename']}' not found on server")

    skill = load_and_validate_skill()
    job_id = generate_job_id()
    job_dir = get_job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)
    input_path = job_dir / f"input{sample_path.suffix}"
    shutil.copy2(sample_path, input_path)

    status = create_job(
        job_id=job_id,
        source_filename=info["filename"],
        skill_version=skill.full_version,
        is_sample=True,
        sample_id=sample_id,
    )
    get_executor().submit(execute_pipeline_job, job_id, str(input_path))
    return JSONResponse(status_code=202, content=status.model_dump())
