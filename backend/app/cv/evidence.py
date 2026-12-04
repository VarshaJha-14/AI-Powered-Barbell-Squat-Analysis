"""Assemble evidence.json and compact frame-synced overlay.json."""

from __future__ import annotations

from typing import Any

import numpy as np

from app import config
from app.cv.geometry import _angle_3pt, _back_angle_deg, compute_rep_measurements
from app.schemas.models import EvidenceDocument, RepEvidence, RepInfo


def build_evidence_and_overlay(
    job_id: str,
    landmarks_data: dict[str, Any],
    bar_data: dict[str, Any],
    reps: list[RepInfo],
    quality_summary: dict[str, Any],
    skill_version: str,
    width: int,
    height: int,
    fps: float,
) -> tuple[EvidenceDocument, dict[str, Any]]:
    rep_evidences: list[RepEvidence] = [
        compute_rep_measurements(rep, landmarks_data, bar_data, width, height, fps)
        for rep in reps
    ]

    evidence = EvidenceDocument(
        job_id=job_id,
        working_side=landmarks_data["working_side"],
        side_margin=landmarks_data["side_margin"],
        facing=landmarks_data["facing"],
        scale=landmarks_data["scale"],
        reps=rep_evidences,
        video_quality=quality_summary,
        params=dict(config.ENGINEERING_PARAMS),
        versions={
            "skill": skill_version,
            "pose_model": str(config.ENGINEERING_PARAMS["pose_model_variant"]),
            "app": config.APP_VERSION,
        },
    )

    lm_frames = landmarks_data["frames"]
    bar_frames = bar_data["frames"]
    body_norm = max(0.05, float(landmarks_data["scale"]["body_norm"]))
    foot_px = max(10.0, float(landmarks_data["scale"]["foot_px"]))
    sign = 1.0 if landmarks_data["facing"] == "right" else -1.0

    # Baseline hip Y for depth curve
    hip_ys = [fr["hip"][1] for fr in lm_frames if fr.get("hip") and fr["hip"][1] is not None]
    standing_hip_y = float(np.percentile(hip_ys, 15)) if hip_ys else 0.45

    overlay_frames: list[dict[str, Any]] = []
    series_t: list[float] = []
    series_hip_depth: list[float | None] = []
    series_back_angle: list[float | None] = []
    series_knee_angle: list[float | None] = []
    series_bar_offset: list[float | None] = []

    for i, fr in enumerate(lm_frames):
        b = bar_frames[i] if i < len(bar_frames) else {"x": None, "y": None, "conf": 0.0, "status": "gap"}
        frame_entry = dict(fr)
        frame_entry["bar"] = [b["x"], b["y"], b["conf"], b["status"]]
        overlay_frames.append(frame_entry)

        series_t.append(fr["t"])
        hp, kn, sh, an, mf = fr.get("hip"), fr.get("knee"), fr.get("shoulder"), fr.get("ankle"), fr.get("midfoot")

        if hp and kn and hp[3] != "missing" and kn[3] != "missing" and hp[1] is not None and kn[1] is not None:
            # hip_vs_patella_top (>0 means below knee)
            series_hip_depth.append(round((hp[1] - kn[1]) / body_norm, 3))
        else:
            series_hip_depth.append(None)

        if sh and hp and sh[3] != "missing" and hp[3] != "missing" and sh[0] is not None and hp[0] is not None:
            series_back_angle.append(round(_back_angle_deg((sh[0], sh[1]), (hp[0], hp[1]), width, height), 1))
        else:
            series_back_angle.append(None)

        if hp and kn and an and all(p and p[3] != "missing" and p[0] is not None for p in (hp, kn, an)):
            series_knee_angle.append(round(_angle_3pt((hp[0], hp[1]), (kn[0], kn[1]), (an[0], an[1]), width, height), 1))
        else:
            series_knee_angle.append(None)

        if b["status"] != "gap" and b["x"] is not None and mf and mf[3] != "missing" and mf[0] is not None:
            off = ((b["x"] - mf[0]) * width * sign) / foot_px
            series_bar_offset.append(round(off, 3))
        else:
            series_bar_offset.append(None)

    overlay = {
        "job_id": job_id,
        "fps": fps,
        "frame_count": len(overlay_frames),
        "width": width,
        "height": height,
        "working_side": landmarks_data["working_side"],
        "facing": landmarks_data["facing"],
        "standing_hip_y": round(standing_hip_y, 4),
        "reps": [r.model_dump() for r in reps],
        "frames": overlay_frames,
        "series": {
            "t": series_t,
            "hip_vs_knee_norm": series_hip_depth,
            "back_angle_deg": series_back_angle,
            "knee_angle_deg": series_knee_angle,
            "bar_offset_foot_lengths": series_bar_offset,
        },
    }
    return evidence, overlay
