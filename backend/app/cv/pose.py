"""MediaPipe Pose Landmarker wrapper (Tasks API, VIDEO mode)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import numpy as np

from app import config
from app.jobs.errors import PipelineError

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
)

# MediaPipe Pose 33-landmark indices
MP_INDICES = {
    "nose": 0,
    "left_ear": 7,
    "right_ear": 8,
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_elbow": 13,
    "right_elbow": 14,
    "left_wrist": 15,
    "right_wrist": 16,
    "left_hip": 23,
    "right_hip": 24,
    "left_knee": 25,
    "right_knee": 26,
    "left_ankle": 27,
    "right_ankle": 28,
    "left_heel": 29,
    "right_heel": 30,
    "left_toe": 31,   # foot_index
    "right_toe": 32,  # foot_index
}


def ensure_pose_model() -> Path:
    model_path = config.MODELS_DIR / "pose_landmarker_lite.task"
    if model_path.exists() and model_path.stat().st_size > 100_000:
        return model_path
    model_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        resp = httpx.get(MODEL_URL, follow_redirects=True, timeout=60.0)
        resp.raise_for_status()
        model_path.write_bytes(resp.content)
        return model_path
    except Exception as exc:
        raise PipelineError(
            stage="TRACKING_BODY",
            error_code="ERR-10",
            user_message="Pose estimation model is unavailable on this server.",
            cause=str(exc),
        ) from exc


def run_pose_on_frames(
    frames_iter: Any,
    fps: float,
) -> list[dict[str, Any]]:
    """
    Run MediaPipe PoseLandmarker on RGB frames.
    Returns per-frame dict with left & right landmark coordinates [x, y, visibility].
    """
    model_path = ensure_pose_model()
    base_options = mp_python.BaseOptions(model_asset_path=str(model_path))
    options = mp_vision.PoseLandmarkerOptions(
        base_options=base_options,
        running_mode=mp_vision.RunningMode.IMAGE,
        num_poses=2,
        min_pose_detection_confidence=0.35,
        min_pose_presence_confidence=0.35,
    )

    raw_frames: list[dict[str, Any]] = []
    try:
        with mp_vision.PoseLandmarker.create_from_options(options) as landmarker:
            for idx, t_s, rgb in frames_iter:
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                result = landmarker.detect(mp_image)

                person_count = len(result.pose_landmarks) if result.pose_landmarks else 0
                if person_count == 0:
                    raw_frames.append({"i": idx, "t": t_s, "detected": False, "person_count": 0, "landmarks": {}})
                    continue

                # Select main lifter: largest bounding box span (closest/central lifter)
                best_pose = result.pose_landmarks[0]
                if person_count > 1:
                    best_area = -1.0
                    for pose in result.pose_landmarks:
                        xs = [lm.x for lm in pose]
                        ys = [lm.y for lm in pose]
                        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
                        if area > best_area:
                            best_area = area
                            best_pose = pose

                lm_dict: dict[str, list[float]] = {}
                for name, mp_idx in MP_INDICES.items():
                    lm = best_pose[mp_idx]
                    vis = float(getattr(lm, "visibility", 1.0) or 0.0)
                    pres = float(getattr(lm, "presence", 1.0) or 0.0)
                    conf = round(min(vis, pres) if pres > 0 else vis, 4)
                    lm_dict[name] = [round(float(lm.x), 5), round(float(lm.y), 5), conf]

                raw_frames.append(
                    {
                        "i": idx,
                        "t": t_s,
                        "detected": True,
                        "person_count": person_count,
                        "landmarks": lm_dict,
                    }
                )
    except PipelineError:
        raise
    except Exception as exc:
        raise PipelineError(
            stage="TRACKING_BODY",
            error_code="ERR-10",
            user_message="Pose estimation failed unexpectedly while processing video frames.",
            cause=str(exc),
        ) from exc

    return raw_frames
