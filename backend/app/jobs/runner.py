"""Pipeline orchestration and ProcessPoolExecutor runner."""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from app import config
from app.assess.skill_loader import load_and_validate_skill
from app.assess.summary import run_assessment
from app.cv.bar import track_barbell
from app.cv.evidence import build_evidence_and_overlay
from app.cv.landmarks import process_landmarks
from app.cv.pose import run_pose_on_frames
from app.cv.quality import assess_video_quality
from app.cv.reps import detect_repetitions
from app.jobs.errors import PipelineError
from app.jobs.store import (
    append_log,
    atomic_write_json,
    get_job_dir,
    load_status,
    read_json,
    update_status,
)
from app.schemas.models import EvidenceDocument, JobErrorInfo, RepInfo
from app.video.frames import iter_video_frames
from app.video.normalize import normalize_video
from app.video.probe import probe_video

_EXECUTOR: ProcessPoolExecutor | None = None


def get_executor() -> ProcessPoolExecutor:
    global _EXECUTOR
    if _EXECUTOR is None:
        _EXECUTOR = ProcessPoolExecutor(max_workers=config.WORKERS)
    return _EXECUTOR


def shutdown_executor() -> None:
    global _EXECUTOR
    if _EXECUTOR is not None:
        _EXECUTOR.shutdown(wait=False)
        _EXECUTOR = None


def execute_pipeline_job(job_id: str, input_path_str: str) -> None:
    """Runs inside worker process; updates status.json atomically at every stage."""
    t_job0 = time.perf_counter()
    job_dir = get_job_dir(job_id)
    input_path = Path(input_path_str)
    current_stage = "VALIDATING"

    def _elapsed() -> float:
        return round(time.perf_counter() - t_job0, 2)

    try:
        # 0. Validate skill first (ERR-12)
        skill = load_and_validate_skill()

        # 1. VALIDATING
        t0 = time.perf_counter()
        update_status(job_id, state="RUNNING", stage="VALIDATING", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "VALIDATING")
        probe_meta = probe_video(input_path)
        update_status(job_id, timings_s={"validate": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "VALIDATING", probe_meta.model_dump())

        # 2. NORMALIZING
        current_stage = "NORMALIZING"
        t0 = time.perf_counter()
        update_status(job_id, stage="NORMALIZING", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "NORMALIZING")
        norm_path = job_dir / "normalized.mp4"
        meta = normalize_video(input_path, norm_path, probe_meta)
        atomic_write_json(job_dir / "meta.json", meta.model_dump())
        update_status(job_id, timings_s={"normalize": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "NORMALIZING", meta.model_dump())

        # 3. TRACKING_BODY
        current_stage = "TRACKING_BODY"
        t0 = time.perf_counter()
        update_status(job_id, stage="TRACKING_BODY", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "TRACKING_BODY")
        raw_pose = run_pose_on_frames(iter_video_frames(norm_path, meta.fps), meta.fps)
        landmarks_data = process_landmarks(raw_pose, meta.width, meta.height, meta.fps)
        atomic_write_json(job_dir / "landmarks.json", landmarks_data)
        update_status(job_id, timings_s={"pose": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "TRACKING_BODY", {"working_side": landmarks_data["working_side"]})

        # 4. TRACKING_BAR (partial success allowed: ERR-09 becomes warning, never fails job)
        current_stage = "TRACKING_BAR"
        t0 = time.perf_counter()
        update_status(job_id, stage="TRACKING_BAR", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "TRACKING_BAR")
        try:
            bar_data = track_barbell(norm_path, landmarks_data, meta.width, meta.height, meta.fps)
        except Exception as bar_exc:
            append_log(job_id, "bar_warning", "TRACKING_BAR", {"error": str(bar_exc)})
            bar_data = {
                "method": "hough_circle+lk_flow+geometric_guard",
                "frames": [{"i": i, "x": None, "y": None, "conf": 0.0, "status": "gap"} for i in range(meta.frame_count)],
                "gaps": [{"start_frame": 0, "end_frame": max(0, meta.frame_count - 1), "start_s": 0.0, "end_s": meta.duration_s, "reason": "tracker_error"}],
                "overall_confidence": 0.0,
                "bar_tracked_ratio": 0.0,
            }
        atomic_write_json(job_dir / "bar.json", bar_data)
        update_status(job_id, timings_s={"bar": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "TRACKING_BAR", {"bar_tracked_ratio": bar_data.get("bar_tracked_ratio", 0.0)})

        # Quality checks
        warnings, quality_summary = assess_video_quality(raw_pose, landmarks_data, bar_data)
        atomic_write_json(job_dir / "quality.json", quality_summary)

        # 5. DETECTING_REPS
        current_stage = "DETECTING_REPS"
        t0 = time.perf_counter()
        update_status(job_id, stage="DETECTING_REPS", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "DETECTING_REPS")
        reps = detect_repetitions(landmarks_data, bar_data, meta.width, meta.height, meta.fps)
        if not reps:
            raise PipelineError(
                stage="DETECTING_REPS",
                error_code="ERR-08",
                user_message="We didn't detect any squat repetitions in this video.",
                next_action="Ensure at least one full squat descent and ascent is visible in the recording.",
            )
        atomic_write_json(job_dir / "reps.json", [r.model_dump() for r in reps])
        update_status(job_id, timings_s={"reps": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "DETECTING_REPS", {"reps_detected": len(reps)})

        # 6. MEASURING
        current_stage = "MEASURING"
        t0 = time.perf_counter()
        update_status(job_id, stage="MEASURING", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "MEASURING")
        evidence, overlay = build_evidence_and_overlay(
            job_id=job_id,
            landmarks_data=landmarks_data,
            bar_data=bar_data,
            reps=reps,
            quality_summary=quality_summary,
            skill_version=skill.full_version,
            width=meta.width,
            height=meta.height,
            fps=meta.fps,
        )
        atomic_write_json(job_dir / "evidence.json", evidence.model_dump())
        atomic_write_json(job_dir / "overlay.json", overlay)
        update_status(job_id, timings_s={"measure": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "MEASURING")

        # 7. ASSESSING
        current_stage = "ASSESSING"
        t0 = time.perf_counter()
        update_status(job_id, stage="ASSESSING", elapsed_s=_elapsed())
        append_log(job_id, "stage_start", "ASSESSING")
        verdicts, results_env, llm_meta = run_assessment(
            job_id=job_id,
            evidence=evidence,
            reps=reps,
            skill=skill,
            warnings=warnings,
        )
        atomic_write_json(job_dir / "verdicts.json", verdicts)
        atomic_write_json(job_dir / "findings.json", results_env.model_dump())
        update_status(job_id, timings_s={"assess": round(time.perf_counter() - t0, 3)}, elapsed_s=_elapsed())
        append_log(job_id, "stage_end", "ASSESSING", llm_meta)

        final_state = "COMPLETE_WITH_WARNINGS" if warnings else "COMPLETE"
        update_status(
            job_id,
            state=final_state,
            stage="COMPLETE",
            elapsed_s=_elapsed(),
            warnings=warnings,
            versions={"skill": skill.full_version},
        )
        append_log(job_id, "job_complete", "COMPLETE", {"state": final_state, "elapsed_s": _elapsed()})

    except PipelineError as p_err:
        append_log(job_id, "pipeline_error", p_err.stage, {"code": p_err.error_code, "cause": p_err.cause})
        update_status(
            job_id,
            state="FAILED",
            stage=p_err.stage,  # type: ignore[arg-type]
            elapsed_s=_elapsed(),
            error=JobErrorInfo(**p_err.to_dict()),
        )
    except Exception as exc:
        append_log(job_id, "unexpected_error", current_stage, {"cause": repr(exc)})
        update_status(
            job_id,
            state="FAILED",
            stage=current_stage,  # type: ignore[arg-type]
            elapsed_s=_elapsed(),
            error=JobErrorInfo(
                stage=current_stage,
                error_code="ERR-INTERNAL",
                user_message="An unexpected processing error occurred. Please try again with a different clip.",
                retry_allowed=True,
                next_action="Try re-uploading or testing with the sample video.",
            ),
        )


def reassess_existing_job(job_id: str) -> dict[str, Any]:
    """Re-run Layer-2/3/4 assessment on stored evidence.json using the current squat_skill.yaml (FR-SK-04)."""
    job_dir = get_job_dir(job_id)
    ev_path = job_dir / "evidence.json"
    reps_path = job_dir / "reps.json"
    if not ev_path.exists() or not reps_path.exists():
        raise PipelineError(
            stage="ASSESSING",
            error_code="ERR-03",
            user_message="Job evidence is not available for re-assessment.",
            status_code=404,
        )
    skill = load_and_validate_skill()
    evidence = EvidenceDocument(**read_json(ev_path))
    reps = [RepInfo(**r) for r in read_json(reps_path)]
    status = load_status(job_id)
    verdicts, results_env, llm_meta = run_assessment(
        job_id=job_id,
        evidence=evidence,
        reps=reps,
        skill=skill,
        warnings=status.warnings,
    )
    atomic_write_json(job_dir / "verdicts.json", verdicts)
    atomic_write_json(job_dir / "findings.json", results_env.model_dump())
    update_status(job_id, versions={"skill": skill.full_version})
    append_log(job_id, "reassessed", "ASSESSING", {"skill_version": skill.full_version, "llm": llm_meta})
    return results_env.model_dump()
