"""Video-level and tracking quality assessment (ERR-05, ERR-06, ERR-07, ERR-09)."""

from __future__ import annotations

from typing import Any

import numpy as np

from app import config
from app.jobs.errors import PipelineError
from app.schemas.models import JobWarning


def assess_video_quality(
    raw_frames: list[dict[str, Any]],
    landmarks_data: dict[str, Any],
    bar_data: dict[str, Any],
) -> tuple[list[JobWarning], dict[str, Any]]:
    n = len(raw_frames)
    detected_frames = sum(1 for f in raw_frames if f.get("detected"))
    detect_ratio = detected_frames / max(1, n)

    if detect_ratio < 0.30:
        raise PipelineError(
            stage="TRACKING_BODY",
            error_code="ERR-05",
            user_message="We couldn't find a person in most of the video. Make sure your full body is clearly in frame.",
            next_action="Record in bright lighting with your full body visible from head to shoes.",
        )

    warnings: list[JobWarning] = []

    # Check partial framing / low visibility (ERR-06)
    lm_frames = landmarks_data["frames"]
    missing_counts = {pt: 0 for pt in ("hip", "knee", "ankle", "heel", "toe", "shoulder")}
    for fr in lm_frames:
        for pt in missing_counts:
            v = fr.get(pt)
            if not v or v[3] == "missing":
                missing_counts[pt] += 1
    bad_pts = [pt for pt, cnt in missing_counts.items() if cnt / max(1, n) > 0.25]
    if bad_pts:
        warnings.append(
            JobWarning(
                code="ERR-06",
                message=f"Low visibility or framing cutoff detected for: {', '.join(bad_pts)}. Dependent criteria may be marked cannot assess.",
                affected_criteria=["SQ-DEPTH", "SQ-BACK-ANGLE", "SQ-BAR-MIDFOOT", "SQ-HIP-KNEE-ANGLE"],
            )
        )

    # Check non-side view (ERR-07): compare left vs right shoulder/hip horizontal separation to torso height
    sep_ratios: list[float] = []
    for fr in raw_frames:
        if not fr.get("detected"):
            continue
        lms = fr["landmarks"]
        ls, rs = lms.get("left_shoulder"), lms.get("right_shoulder")
        lh, rh = lms.get("left_hip"), lms.get("right_hip")
        if ls and rs and lh and rh and min(ls[2], rs[2], lh[2], rh[2]) >= 0.5:
            sh_sep = abs(ls[0] - rs[0])
            torso_h = max(0.05, abs(0.5 * (lh[1] + rh[1]) - 0.5 * (ls[1] + rs[1])))
            sep_ratios.append(sh_sep / torso_h)

    median_sep_ratio = float(np.median(sep_ratios)) if sep_ratios else 0.0
    non_side_suspected = median_sep_ratio > 0.45
    if non_side_suspected:
        warnings.append(
            JobWarning(
                code="ERR-07",
                message="This clip may not be a true perpendicular side view (shoulders appear wide). 2D angles and depth measurements carry higher uncertainty.",
                affected_criteria=["SQ-DEPTH", "SQ-BACK-ANGLE", "SQ-HIP-KNEE-ANGLE", "SQ-BAR-MIDFOOT"],
            )
        )

    # Multiple people check
    multi_frames = sum(1 for f in raw_frames if f.get("person_count", 0) > 1)
    if multi_frames / max(1, n) > 0.20:
        warnings.append(
            JobWarning(
                code="MULTI_PERSON",
                message="Another person (such as a spotter) appeared in frame. The pipeline tracked the largest central lifter.",
                affected_criteria=[],
            )
        )

    # Side ambiguity
    if landmarks_data["side_margin"] < 0.04:
        warnings.append(
            JobWarning(
                code="SIDE_AMBIGUOUS",
                message=f"Left and right landmark visibilities were very close (margin {landmarks_data['side_margin']:.2f}); selected {landmarks_data['working_side']} side.",
                affected_criteria=[],
            )
        )

    # Bar tracking (ERR-09)
    bar_ratio = float(bar_data.get("bar_tracked_ratio", 0.0))
    if bar_ratio < 0.40:
        warnings.append(
            JobWarning(
                code="ERR-09",
                message="We couldn't reliably track the barbell across the clip. Barbell-dependent criteria are marked cannot assess.",
                affected_criteria=["SQ-BAR-PATH", "SQ-BAR-MIDFOOT"],
            )
        )

    quality_summary = {
        "person_detected_ratio": round(detect_ratio, 3),
        "non_side_view_suspected": non_side_suspected,
        "shoulder_width_to_torso_ratio": round(median_sep_ratio, 3),
        "bar_tracked_ratio": bar_ratio,
        "bar_overall_confidence": bar_data.get("overall_confidence", 0.0),
        "occlusions_count": len(landmarks_data.get("occlusions", [])),
        "bar_gaps_count": len(bar_data.get("gaps", [])),
    }
    return warnings, quality_summary
