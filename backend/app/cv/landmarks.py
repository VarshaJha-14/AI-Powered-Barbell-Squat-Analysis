"""Landmark post-processing: side selection, facing, limited interpolation, zero-phase smoothing, midfoot, occlusions, scale."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.signal import savgol_filter

from app import config
from app.schemas.models import OcclusionInterval

WORKING_POINTS = ("hip", "knee", "ankle", "heel", "toe", "shoulder")
OPTIONAL_POINTS = ("ear", "nose", "elbow", "wrist")


def _median_vis(raw_frames: list[dict[str, Any]], side: str) -> float:
    vals: list[float] = []
    for fr in raw_frames:
        if not fr.get("detected"):
            continue
        lms = fr["landmarks"]
        for pt in WORKING_POINTS:
            key = f"{side}_{pt}"
            if key in lms:
                vals.append(float(lms[key][2]))
    return float(np.median(vals)) if vals else 0.0


def _interpolate_short_gaps(
    xs: np.ndarray,
    ys: np.ndarray,
    confs: np.ndarray,
    cutoff: float,
    max_gap: int,
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    n = len(xs)
    out_x = xs.copy()
    out_y = ys.copy()
    statuses: list[str] = ["observed" if (not np.isnan(xs[i]) and confs[i] >= cutoff) else "missing" for i in range(n)]

    i = 0
    while i < n:
        if statuses[i] == "missing":
            j = i
            while j < n and statuses[j] == "missing":
                j += 1
            gap_len = j - i
            left_idx = i - 1
            right_idx = j
            if left_idx >= 0 and right_idx < n and gap_len <= max_gap:
                for k in range(i, j):
                    alpha = (k - left_idx) / float(right_idx - left_idx)
                    out_x[k] = out_x[left_idx] * (1.0 - alpha) + out_x[right_idx] * alpha
                    out_y[k] = out_y[left_idx] * (1.0 - alpha) + out_y[right_idx] * alpha
                    statuses[k] = "estimated"
            i = j
        else:
            i += 1
    return out_x, out_y, statuses


def _zero_phase_smooth(arr: np.ndarray, statuses: list[str], window: int) -> np.ndarray:
    """Apply zero-phase Savitzky-Golay filter on contiguous non-missing segments (no bottom-frame phase shift)."""
    out = arr.copy()
    n = len(arr)
    win = window if window % 2 == 1 else window + 1
    i = 0
    while i < n:
        if statuses[i] == "missing" or np.isnan(arr[i]):
            i += 1
            continue
        j = i
        while j < n and statuses[j] != "missing" and not np.isnan(arr[j]):
            j += 1
        seg_len = j - i
        if seg_len >= 5:
            eff_win = min(win, seg_len if seg_len % 2 == 1 else seg_len - 1)
            if eff_win >= 5:
                out[i:j] = savgol_filter(arr[i:j], window_length=eff_win, polyorder=2)
        i = j
    return out


def _detect_occlusions(
    point: str,
    confs: np.ndarray,
    cutoff: float,
    min_frames: int,
    fps: float,
) -> list[OcclusionInterval]:
    intervals: list[OcclusionInterval] = []
    n = len(confs)
    i = 0
    while i < n:
        if confs[i] < cutoff:
            j = i
            while j < n and confs[j] < cutoff:
                j += 1
            if (j - i) >= min_frames:
                intervals.append(
                    OcclusionInterval(
                        point=point,
                        start_frame=i,
                        end_frame=j - 1,
                        start_s=round(i / fps, 3),
                        end_s=round((j - 1) / fps, 3),
                    )
                )
            i = j
        else:
            i += 1
    return intervals


def process_landmarks(
    raw_frames: list[dict[str, Any]],
    width: int,
    height: int,
    fps: float,
) -> dict[str, Any]:
    cutoff = float(config.ENGINEERING_PARAMS["landmark_conf_cutoff"])
    max_gap = int(config.ENGINEERING_PARAMS["max_interp_gap_frames"])
    occ_min = int(config.ENGINEERING_PARAMS["occlusion_min_frames"])
    smooth_win = int(config.ENGINEERING_PARAMS["smoothing_window_frames"])

    left_med = _median_vis(raw_frames, "left")
    right_med = _median_vis(raw_frames, "right")
    working_side = "left" if left_med >= right_med else "right"
    side_margin = round(abs(left_med - right_med), 4)

    n = len(raw_frames)
    all_pts = WORKING_POINTS + OPTIONAL_POINTS

    raw_series: dict[str, dict[str, Any]] = {}
    smoothed_series: dict[str, dict[str, Any]] = {}
    occlusions: list[OcclusionInterval] = []

    for pt in all_pts:
        key = pt if pt == "nose" else f"{working_side}_{pt}"
        xs = np.full(n, np.nan, dtype=np.float64)
        ys = np.full(n, np.nan, dtype=np.float64)
        confs = np.zeros(n, dtype=np.float64)
        for idx, fr in enumerate(raw_frames):
            lm = fr.get("landmarks", {}).get(key)
            if lm is not None:
                xs[idx] = float(lm[0])
                ys[idx] = float(lm[1])
                confs[idx] = float(lm[2])

        ix, iy, statuses = _interpolate_short_gaps(xs, ys, confs, cutoff, max_gap)
        sx = _zero_phase_smooth(ix, statuses, smooth_win)
        sy = _zero_phase_smooth(iy, statuses, smooth_win)

        raw_series[pt] = {"x": xs, "y": ys, "conf": confs, "status": statuses}
        smoothed_series[pt] = {"x": sx, "y": sy, "conf": confs, "status": statuses}

        if pt in WORKING_POINTS:
            occlusions.extend(_detect_occlusions(pt, confs, cutoff, occ_min, fps))

    # Derive estimated midfoot = 0.5 * (heel + toe)
    heel_s = smoothed_series["heel"]
    toe_s = smoothed_series["toe"]
    mid_x = np.full(n, np.nan, dtype=np.float64)
    mid_y = np.full(n, np.nan, dtype=np.float64)
    mid_conf = np.zeros(n, dtype=np.float64)
    mid_status: list[str] = ["missing"] * n
    for i in range(n):
        if heel_s["status"][i] != "missing" and toe_s["status"][i] != "missing":
            mid_x[i] = 0.5 * (heel_s["x"][i] + toe_s["x"][i])
            mid_y[i] = 0.5 * (heel_s["y"][i] + toe_s["y"][i])
            mid_conf[i] = round(min(float(heel_s["conf"][i]), float(toe_s["conf"][i])), 4)
            # Midfoot is always derived -> labelled estimated (FR-CV-08)
            mid_status[i] = "estimated"
    smoothed_series["midfoot"] = {"x": mid_x, "y": mid_y, "conf": mid_conf, "status": mid_status}
    raw_series["midfoot"] = {"x": mid_x.copy(), "y": mid_y.copy(), "conf": mid_conf.copy(), "status": list(mid_status)}

    # Facing direction from toe vs heel
    toe_diffs: list[float] = []
    for i in range(n):
        if heel_s["status"][i] == "observed" and toe_s["status"][i] == "observed":
            toe_diffs.append(float(toe_s["x"][i] - heel_s["x"][i]))
    facing = "right" if (toe_diffs and float(np.median(toe_diffs)) >= 0) else "left"

    # Scale estimation: standing hip-to-ankle vertical distance & foot length
    body_spans: list[float] = []
    hip_s = smoothed_series["hip"]
    ankle_s = smoothed_series["ankle"]
    for i in range(n):
        if hip_s["status"][i] != "missing" and ankle_s["status"][i] != "missing":
            span = abs(float(ankle_s["y"][i] - hip_s["y"][i]))
            if span > 0.05:
                body_spans.append(span)
    # Standing frames correspond to top ~25% of hip-to-ankle spans
    if body_spans:
        body_norm = float(np.percentile(body_spans, 85))
    else:
        body_norm = 0.35

    foot_px_list: list[float] = []
    for i in range(n):
        if heel_s["status"][i] != "missing" and toe_s["status"][i] != "missing":
            dx = (float(toe_s["x"][i]) - float(heel_s["x"][i])) * width
            dy = (float(toe_s["y"][i]) - float(heel_s["y"][i])) * height
            dpx = float(np.hypot(dx, dy))
            if dpx > 8.0:
                foot_px_list.append(dpx)
    foot_px = float(np.median(foot_px_list)) if foot_px_list else max(24.0, body_norm * height * 0.28)
    body_px = body_norm * height

    # Build compact per-frame JSON representation
    frames_out: list[dict[str, Any]] = []
    raw_frames_out: list[dict[str, Any]] = []
    export_pts = WORKING_POINTS + ("midfoot", "ear", "nose", "elbow", "wrist")
    for i in range(n):
        t = round(i / fps, 4)
        f_obj: dict[str, Any] = {"i": i, "t": t}
        r_obj: dict[str, Any] = {"i": i, "t": t}
        for pt in export_pts:
            s = smoothed_series[pt]
            r = raw_series[pt]
            if s["status"][i] != "missing" and not np.isnan(s["x"][i]):
                f_obj[pt] = [round(float(s["x"][i]), 4), round(float(s["y"][i]), 4), round(float(s["conf"][i]), 3), s["status"][i]]
            else:
                f_obj[pt] = [None, None, round(float(s["conf"][i]), 3), "missing"]

            if r["status"][i] != "missing" and not np.isnan(r["x"][i]):
                r_obj[pt] = [round(float(r["x"][i]), 4), round(float(r["y"][i]), 4), round(float(r["conf"][i]), 3), r["status"][i]]
            else:
                r_obj[pt] = [None, None, round(float(r["conf"][i]), 3), "missing"]
        frames_out.append(f_obj)
        raw_frames_out.append(r_obj)

    return {
        "working_side": working_side,
        "side_margin": side_margin,
        "facing": facing,
        "points": list(export_pts),
        "frames": frames_out,
        "raw_frames": raw_frames_out,
        "occlusions": [o.model_dump() for o in occlusions],
        "scale": {
            "body_norm": round(body_norm, 5),
            "body_px": round(body_px, 2),
            "foot_px": round(foot_px, 2),
        },
    }
