"""Video normalization to constant-frame-rate, orientation-corrected, browser-playable H.264 MP4 using PyAV."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import av
import cv2
import numpy as np

from app import config
from app.jobs.errors import PipelineError
from app.schemas.models import VideoMeta


def _rotate_rgb(img: np.ndarray, deg: int) -> np.ndarray:
    if deg == 90:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    if deg == 180:
        return cv2.rotate(img, cv2.ROTATE_180)
    if deg == 270:
        return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return img


def normalize_video(
    input_path: Path,
    output_path: Path,
    probe_meta: VideoMeta,
) -> VideoMeta:
    """
    Convert input video to CFR (TARGET_FPS = 30), orientation-corrected, even-dimension H.264 yuv420p MP4
    with faststart so HTML5 video + requestVideoFrameCallback stays frame-locked.
    """
    target_fps = int(round(config.TARGET_FPS))
    max_side = config.INFERENCE_MAX_SIDE

    in_container = av.open(str(input_path))
    try:
        in_stream = in_container.streams.video[0]
        time_base = in_stream.time_base or Fraction(1, 1000)

        decoded_frames: list[tuple[float, np.ndarray]] = []
        for frame in in_container.decode(video=0):
            pts_s = float(frame.pts * time_base) if frame.pts is not None else (len(decoded_frames) / max(probe_meta.fps, 1.0))
            rgb = frame.to_ndarray(format="rgb24")
            if probe_meta.rotation_applied_deg:
                rgb = _rotate_rgb(rgb, probe_meta.rotation_applied_deg)
            decoded_frames.append((pts_s, rgb))
    except Exception as exc:
        in_container.close()
        raise PipelineError(
            stage="NORMALIZING",
            error_code="ERR-03",
            user_message="Failed while decoding frames during video normalization.",
            cause=str(exc),
        ) from exc
    finally:
        in_container.close()

    if not decoded_frames:
        raise PipelineError(
            stage="NORMALIZING",
            error_code="ERR-03",
            user_message="Video contained no decodable frames.",
        )

    # Shift timestamps so t0 = 0
    t0 = decoded_frames[0][0]
    ts_arr = np.array([max(0.0, t - t0) for t, _ in decoded_frames], dtype=np.float64)
    total_dur = float(ts_arr[-1])
    if total_dur <= 0:
        total_dur = len(decoded_frames) / max(probe_meta.fps, 1.0)
        ts_arr = np.arange(len(decoded_frames), dtype=np.float64) / max(probe_meta.fps, 1.0)

    h0, w0 = decoded_frames[0][1].shape[:2]
    scale = min(1.0, max_side / float(max(w0, h0)))
    out_w = max(2, int(round(w0 * scale)) // 2 * 2)
    out_h = max(2, int(round(h0 * scale)) // 2 * 2)

    # Resample to exact CFR grid (0, 1/fps, 2/fps, ...)
    cfr_count = max(2, int(round(total_dur * target_fps)) + 1)
    target_times = np.arange(cfr_count, dtype=np.float64) / float(target_fps)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_container = av.open(str(output_path), mode="w", options={"movflags": "faststart"})
    try:
        out_stream = out_container.add_stream("libx264", rate=target_fps)
        out_stream.width = out_w
        out_stream.height = out_h
        out_stream.pix_fmt = "yuv420p"
        out_stream.options = {"preset": "fast", "crf": "20"}

        src_idx = 0
        n_src = len(decoded_frames)
        for frame_i, t_target in enumerate(target_times):
            while src_idx + 1 < n_src and abs(ts_arr[src_idx + 1] - t_target) <= abs(ts_arr[src_idx] - t_target):
                src_idx += 1
            rgb = decoded_frames[src_idx][1]
            if rgb.shape[1] != out_w or rgb.shape[0] != out_h:
                rgb = cv2.resize(rgb, (out_w, out_h), interpolation=cv2.INTER_AREA)
            av_frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
            av_frame.pts = frame_i
            for packet in out_stream.encode(av_frame):
                out_container.mux(packet)

        for packet in out_stream.encode():
            out_container.mux(packet)
    finally:
        out_container.close()

    return VideoMeta(
        duration_s=round(cfr_count / float(target_fps), 3),
        fps=float(target_fps),
        frame_count=cfr_count,
        width=out_w,
        height=out_h,
        rotation_applied_deg=probe_meta.rotation_applied_deg,
        source_codec=probe_meta.source_codec,
        normalized=True,
    )
