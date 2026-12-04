"""Classical barbell plate detection + optical flow tracking with geometric validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app import config
from app.schemas.models import BarGap
from app.video.frames import iter_video_frames


def _detect_plate_candidates(
    gray: np.ndarray,
    shoulder_xy: tuple[float, float] | None,
    hip_xy: tuple[float, float] | None,
    body_px: float,
) -> list[tuple[float, float, float, float]]:
    """
    Detect circular plate candidates using HoughCircles within a plausible ROI near the lifter's upper torso.
    Returns list of (cx_px, cy_px, radius_px, score).
    """
    h, w = gray.shape[:2]
    min_r = max(10, int(round(body_px * 0.08)))
    max_r = max(min_r + 12, int(round(body_px * 0.36)))

    blurred = cv2.GaussianBlur(gray, (9, 9), 2.0)
    circles = cv2.HoughCircles(
        blurred,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=max(16, min_r),
        param1=90,
        param2=28,
        minRadius=min_r,
        maxRadius=max_r,
    )
    if circles is None:
        return []

    candidates: list[tuple[float, float, float, float]] = []
    for c in circles[0]:
        cx, cy, r = float(c[0]), float(c[1]), float(c[2])
        if cx < 0 or cx >= w or cy < 0 or cy >= h:
            continue
        score = 1.0
        if shoulder_xy is not None:
            sx, sy = shoulder_xy[0] * w, shoulder_xy[1] * h
            dist = float(np.hypot(cx - sx, cy - sy))
            # Plate hub should be reasonably close to shoulder / upper-back in 2D side view
            if dist > body_px * 0.85:
                continue
            score = max(0.2, 1.0 - (dist / (body_px * 0.95)))
        if hip_xy is not None:
            hy = hip_xy[1] * h
            # Plate is typically above hip level at standing/most of squat
            if cy > hy + body_px * 0.25:
                continue
        candidates.append((cx, cy, r, round(score, 3)))

    candidates.sort(key=lambda item: item[3], reverse=True)
    return candidates


def _refine_circle_local(
    gray: np.ndarray,
    pred_x: float,
    pred_y: float,
    expected_r: float,
) -> tuple[float, float, float, float] | None:
    h, w = gray.shape[:2]
    pad = int(max(24, expected_r * 1.8))
    x0 = max(0, int(pred_x) - pad)
    y0 = max(0, int(pred_y) - pad)
    x1 = min(w, int(pred_x) + pad)
    y1 = min(h, int(pred_y) + pad)
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None
    roi = cv2.GaussianBlur(gray[y0:y1, x0:x1], (7, 7), 1.5)
    min_r = max(8, int(expected_r * 0.7))
    max_r = max(min_r + 6, int(expected_r * 1.3))
    circles = cv2.HoughCircles(
        roi,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=max(12, min_r),
        param1=85,
        param2=22,
        minRadius=min_r,
        maxRadius=max_r,
    )
    if circles is None:
        return None
    best = None
    best_dist = 1e9
    for c in circles[0]:
        cx = x0 + float(c[0])
        cy = y0 + float(c[1])
        r = float(c[2])
        d = float(np.hypot(cx - pred_x, cy - pred_y))
        if d < best_dist and d <= expected_r * 0.75:
            best_dist = d
            conf = max(0.55, 1.0 - d / max(expected_r, 1.0))
            best = (cx, cy, r, round(conf, 3))
    return best


def track_barbell(
    video_path: Path,
    landmarks_data: dict[str, Any],
    width: int,
    height: int,
    fps: float,
) -> dict[str, Any]:
    """
    Detect barbell plate on initial frames and track frame-by-frame using LK optical flow + local Hough refinement,
    validating every frame against shoulder/hip geometry.
    """
    cutoff = float(config.ENGINEERING_PARAMS["bar_conf_cutoff"])
    max_bar_gap = int(config.ENGINEERING_PARAMS["max_bar_gap_frames"])
    body_px = float(landmarks_data["scale"]["body_px"])
    lm_frames = landmarks_data["frames"]
    n = len(lm_frames)

    frames_gray: list[np.ndarray] = []
    for _, _, rgb in iter_video_frames(video_path, fps):
        frames_gray.append(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))

    def _pt_xy(idx: int, name: str) -> tuple[float, float] | None:
        if idx >= len(lm_frames):
            return None
        v = lm_frames[idx].get(name)
        if v and v[3] != "missing" and v[0] is not None:
            return float(v[0]), float(v[1])
        return None

    # Find best initial plate lock within the first min(n, int(fps*3)) frames
    init_idx: int | None = None
    init_plate: tuple[float, float, float, float] | None = None
    for idx in range(min(n, max(10, int(fps * 3)))):
        sh = _pt_xy(idx, "shoulder")
        hp = _pt_xy(idx, "hip")
        cands = _detect_plate_candidates(frames_gray[idx], sh, hp, body_px)
        if cands and cands[0][3] >= cutoff:
            init_idx = idx
            init_plate = cands[0]
            break

    track_frames: list[dict[str, Any]] = [
        {"i": i, "x": None, "y": None, "conf": 0.0, "status": "gap"} for i in range(n)
    ]

    if init_idx is None or init_plate is None:
        gaps = [BarGap(start_frame=0, end_frame=max(0, n - 1), start_s=0.0, end_s=round(max(0, n - 1) / fps, 3), reason="no_candidate")]
        return {
            "method": "hough_circle+lk_flow+geometric_guard",
            "frames": track_frames,
            "gaps": [g.model_dump() for g in gaps],
            "overall_confidence": 0.0,
            "bar_tracked_ratio": 0.0,
        }

    # Track forward and backward from init_idx
    plate_r = init_plate[2]
    track_frames[init_idx] = {
        "i": init_idx,
        "x": round(init_plate[0] / width, 4),
        "y": round(init_plate[1] / height, 4),
        "conf": init_plate[3],
        "status": "observed",
    }

    def _step_track(indices: list[int], start_px: tuple[float, float]) -> None:
        nonlocal plate_r
        cur_x, cur_y = start_px
        prev_gray = frames_gray[indices[0]]
        lost_streak = 0

        for idx in indices[1:]:
            cur_gray = frames_gray[idx]
            sh = _pt_xy(idx, "shoulder")
            hp = _pt_xy(idx, "hip")

            if lost_streak == 0:
                pts_in = np.array([[[cur_x, cur_y]]], dtype=np.float32)
                pts_out, st, _ = cv2.calcOpticalFlowPyrLK(
                    prev_gray,
                    cur_gray,
                    pts_in,
                    None,
                    winSize=(25, 25),
                    maxLevel=3,
                )
                if st is not None and int(st[0][0]) == 1:
                    pred_x, pred_y = float(pts_out[0][0][0]), float(pts_out[0][0][1])
                    refined = _refine_circle_local(cur_gray, pred_x, pred_y, plate_r)
                    if refined is not None:
                        cx, cy, r, conf = refined
                        plate_r = 0.85 * plate_r + 0.15 * r
                    else:
                        cx, cy, conf = pred_x, pred_y, 0.62

                    # Geometric consistency check against shoulder/hip
                    geom_ok = True
                    if sh is not None:
                        dist = float(np.hypot(cx - sh[0] * width, cy - sh[1] * height))
                        if dist > body_px * 0.90:
                            geom_ok = False
                            conf = 0.25
                    if geom_ok and 0 <= cx < width and 0 <= cy < height and conf >= cutoff:
                        cur_x, cur_y = cx, cy
                        track_frames[idx] = {
                            "i": idx,
                            "x": round(cx / width, 4),
                            "y": round(cy / height, 4),
                            "conf": round(conf, 3),
                            "status": "observed",
                        }
                        prev_gray = cur_gray
                        continue

            # Lost or failed geometry: try strict candidate re-acquisition near shoulder
            lost_streak += 1
            cands = _detect_plate_candidates(cur_gray, sh, hp, body_px)
            if cands and cands[0][3] >= max(cutoff, 0.58):
                cx, cy, r, conf = cands[0]
                if abs(r - plate_r) <= plate_r * 0.45:
                    cur_x, cur_y = cx, cy
                    plate_r = r
                    lost_streak = 0
                    track_frames[idx] = {
                        "i": idx,
                        "x": round(cx / width, 4),
                        "y": round(cy / height, 4),
                        "conf": round(conf, 3),
                        "status": "observed",
                    }
            prev_gray = cur_gray

    if init_idx < n - 1:
        _step_track(list(range(init_idx, n)), (init_plate[0], init_plate[1]))
    if init_idx > 0:
        _step_track(list(range(init_idx, -1, -1)), (init_plate[0], init_plate[1]))

    # Bridge short gaps <= max_bar_gap as "estimated"; keep longer gaps as "gap"
    gaps: list[BarGap] = []
    i = 0
    while i < n:
        if track_frames[i]["status"] == "gap":
            j = i
            while j < n and track_frames[j]["status"] == "gap":
                j += 1
            gap_len = j - i
            left = i - 1
            right = j
            if left >= 0 and right < n and gap_len <= max_bar_gap:
                lx, ly = track_frames[left]["x"], track_frames[left]["y"]
                rx, ry = track_frames[right]["x"], track_frames[right]["y"]
                for k in range(i, j):
                    a = (k - left) / float(right - left)
                    track_frames[k]["x"] = round(lx * (1.0 - a) + rx * a, 4)
                    track_frames[k]["y"] = round(ly * (1.0 - a) + ry * a, 4)
                    track_frames[k]["conf"] = 0.45
                    track_frames[k]["status"] = "estimated"
            else:
                gaps.append(
                    BarGap(
                        start_frame=i,
                        end_frame=j - 1,
                        start_s=round(i / fps, 3),
                        end_s=round((j - 1) / fps, 3),
                        reason="lost_or_occluded",
                    )
                )
            i = j
        else:
            i += 1

    obs_confs = [f["conf"] for f in track_frames if f["status"] == "observed"]
    tracked_count = sum(1 for f in track_frames if f["status"] != "gap")
    tracked_ratio = round(tracked_count / max(1, n), 4)
    overall_conf = round(float(np.mean(obs_confs)) * tracked_ratio, 3) if obs_confs else 0.0

    return {
        "method": "hough_circle+lk_flow+geometric_guard",
        "frames": track_frames,
        "gaps": [g.model_dump() for g in gaps],
        "overall_confidence": overall_conf,
        "bar_tracked_ratio": tracked_ratio,
    }
