"""Repetition segmentation and bottom-position detection (Document 03 §5 & §6)."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.signal import find_peaks

from app import config
from app.schemas.models import RepInfo


def _knee_angle_series(lm_frames: list[dict[str, Any]], width: int, height: int) -> np.ndarray:
    n = len(lm_frames)
    angles = np.full(n, np.nan, dtype=np.float64)
    for i, fr in enumerate(lm_frames):
        h_pt, k_pt, a_pt = fr.get("hip"), fr.get("knee"), fr.get("ankle")
        if not (h_pt and k_pt and a_pt):
            continue
        if any(p[3] == "missing" or p[0] is None for p in (h_pt, k_pt, a_pt)):
            continue
        v1 = np.array([(h_pt[0] - k_pt[0]) * width, (h_pt[1] - k_pt[1]) * height], dtype=np.float64)
        v2 = np.array([(a_pt[0] - k_pt[0]) * width, (a_pt[1] - k_pt[1]) * height], dtype=np.float64)
        n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
        if n1 > 1e-5 and n2 > 1e-5:
            cos_a = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
            angles[i] = float(np.degrees(np.arccos(cos_a)))
    return angles


def detect_repetitions(
    landmarks_data: dict[str, Any],
    bar_data: dict[str, Any],
    width: int,
    height: int,
    fps: float,
) -> list[RepInfo]:
    """
    Detect squat reps from the smoothed hip vertical trajectory (cross-checked with knee flexion & bar y).
    - Shallow reps are detected as reps (FR-RP-03).
    - Stretch-reflex bounce at bottom does not split a rep (min_inter_bottom_s).
    - Flat bottoms report an interval and midpoint.
    """
    lm_frames = landmarks_data["frames"]
    n = len(lm_frames)
    if n < 10:
        return []

    body_norm = max(0.05, float(landmarks_data["scale"]["body_norm"]))
    min_travel = float(config.ENGINEERING_PARAMS["min_rep_hip_travel_frac"])
    min_dist_frames = max(10, int(round(float(config.ENGINEERING_PARAMS["min_inter_bottom_s"]) * fps)))
    max_reps = config.MAX_REPS_PER_VIDEO

    hip_y = np.full(n, np.nan, dtype=np.float64)
    hip_conf = np.zeros(n, dtype=np.float64)
    for i, fr in enumerate(lm_frames):
        hp = fr.get("hip")
        if hp and hp[3] != "missing" and hp[1] is not None:
            hip_y[i] = float(hp[1])
            hip_conf[i] = float(hp[2])

    valid_mask = ~np.isnan(hip_y)
    if np.sum(valid_mask) < 10:
        return []

    # Fill isolated gaps temporarily just for peak finding
    idx_all = np.arange(n)
    hip_filled = np.interp(idx_all, idx_all[valid_mask], hip_y[valid_mask])
    # Standing baseline = 15th percentile (lowest y = highest standing hip)
    standing_y = float(np.percentile(hip_filled, 15))
    hip_depth_norm = (hip_filled - standing_y) / body_norm

    peaks, props = find_peaks(
        hip_depth_norm,
        prominence=min_travel,
        distance=min_dist_frames,
    )
    if len(peaks) == 0:
        return []

    knee_angles = _knee_angle_series(lm_frames, width, height)
    bar_frames = bar_data.get("frames", [])

    reps: list[RepInfo] = []
    for rep_idx, peak_i in enumerate(peaks[:max_reps], start=1):
        peak_val = float(hip_depth_norm[peak_i])
        # Flat-bottom interval (within 2% of peak travel)
        flat_tol = max(0.015, peak_val * 0.025)
        b_left = int(peak_i)
        while b_left > 0 and hip_depth_norm[b_left - 1] >= peak_val - flat_tol:
            b_left -= 1
        b_right = int(peak_i)
        while b_right < n - 1 and hip_depth_norm[b_right + 1] >= peak_val - flat_tol:
            b_right += 1
        bottom_frame = int(round(0.5 * (b_left + b_right)))

        # Search backward for last standing frame before descent (within 15% of peak travel above baseline)
        stand_thresh = max(0.04, peak_val * 0.14)
        prev_bound = int(peaks[rep_idx - 2]) if rep_idx >= 2 else 0
        start_frame = prev_bound
        for k in range(bottom_frame, prev_bound - 1, -1):
            if hip_depth_norm[k] <= stand_thresh:
                start_frame = k
                break
        else:
            # Take highest standing point between prev peak and bottom
            seg = hip_depth_norm[prev_bound:bottom_frame + 1]
            start_frame = prev_bound + int(np.argmin(seg))

        # Search forward for first standing frame after ascent
        next_bound = int(peaks[rep_idx]) if rep_idx < len(peaks) else (n - 1)
        end_frame = next_bound
        for k in range(bottom_frame, next_bound + 1):
            if hip_depth_norm[k] <= stand_thresh:
                end_frame = k
                break
        else:
            seg = hip_depth_norm[bottom_frame:next_bound + 1]
            end_frame = bottom_frame + int(np.argmin(seg))

        flags: list[str] = []
        if start_frame == 0 and hip_depth_norm[0] > stand_thresh * 1.8:
            flags.append("incomplete_start")
        if end_frame == n - 1 and hip_depth_norm[-1] > stand_thresh * 1.8:
            flags.append("incomplete_end")

        # Cross-check with knee flexion minimum
        conf = 0.88
        win_start = max(start_frame, bottom_frame - int(fps * 0.8))
        win_end = min(end_frame, bottom_frame + int(fps * 0.8))
        ka_seg = knee_angles[win_start:win_end + 1]
        if np.any(~np.isnan(ka_seg)):
            ka_min_rel = int(np.nanargmin(ka_seg))
            ka_bottom = win_start + ka_min_rel
            if abs(ka_bottom - bottom_frame) > max(4, int(round(0.18 * fps))):
                flags.append("bottom_ambiguous")
                conf -= 0.18

        # Cross-check with bar lowest y if tracked
        bar_ys = [
            bar_frames[k]["y"]
            for k in range(win_start, win_end + 1)
            if k < len(bar_frames) and bar_frames[k]["status"] != "gap" and bar_frames[k]["y"] is not None
        ]
        if len(bar_ys) >= 5:
            bar_win_vals = np.array([
                bar_frames[k]["y"] if (k < len(bar_frames) and bar_frames[k]["y"] is not None) else np.nan
                for k in range(win_start, win_end + 1)
            ], dtype=np.float64)
            bar_bottom = win_start + int(np.nanargmax(bar_win_vals))
            if abs(bar_bottom - bottom_frame) > max(5, int(round(0.22 * fps))):
                conf -= 0.10

        # Factor in hip visibility
        rep_confs = hip_conf[start_frame:end_frame + 1]
        mean_hip_conf = float(np.mean(rep_confs)) if len(rep_confs) else 0.5
        conf = round(max(0.2, min(0.99, conf * min(1.0, mean_hip_conf + 0.15))), 3)
        if conf < 0.6:
            flags.append("ambiguous")

        reps.append(
            RepInfo(
                rep=rep_idx,
                start_frame=start_frame,
                bottom_frame=bottom_frame,
                bottom_interval=[b_left, b_right],
                end_frame=end_frame,
                timestamps_s={
                    "start": round(start_frame / fps, 3),
                    "bottom": round(bottom_frame / fps, 3),
                    "end": round(end_frame / fps, 3),
                },
                confidence=conf,
                flags=flags,
                evidence_used=f"Hip vertical travel {peak_val:.2f}× body scale; knee-angle cross-check",
            )
        )

    return reps
