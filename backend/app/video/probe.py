"""Video probing & validation using PyAV (no external ffprobe binary required)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import av

from app import config
from app.jobs.errors import PipelineError
from app.schemas.models import VideoMeta


def _extract_rotation_deg(stream: av.video.stream.VideoStream) -> int:
    # Check stream metadata 'rotate'
    rot_meta = stream.metadata.get("rotate")
    if rot_meta is not None:
        try:
            deg = int(float(rot_meta)) % 360
            if deg in (90, 180, 270):
                return deg
        except ValueError:
            pass
    # Check display matrix side data if exposed
    for sd in getattr(stream, "side_data", []) or []:
        sd_type = str(getattr(sd, "type", "")).upper()
        if "DISPLAYMATRIX" in sd_type and hasattr(sd, "rotation"):
            try:
                deg = int(round(-float(sd.rotation))) % 360
                if deg in (90, 180, 270):
                    return deg
            except Exception:
                pass
    return 0


def probe_video(video_path: Path) -> VideoMeta:
    if not video_path.exists() or video_path.stat().st_size == 0:
        raise PipelineError(
            stage="VALIDATING",
            error_code="ERR-03",
            user_message="Uploaded file is empty or missing.",
            next_action="Please select a valid MP4, MOV, or WebM squat video.",
        )

    size_mb = video_path.stat().st_size / (1024 * 1024)
    if size_mb > config.MAX_UPLOAD_MB:
        raise PipelineError(
            stage="VALIDATING",
            error_code="ERR-02",
            user_message=f"File is {size_mb:.1f} MB, which exceeds the {config.MAX_UPLOAD_MB:.0f} MB limit.",
            next_action="Trim or compress the clip before uploading.",
        )

    try:
        container = av.open(str(video_path))
    except Exception as exc:
        raise PipelineError(
            stage="VALIDATING",
            error_code="ERR-03",
            user_message="We couldn't read this video file. Try re-exporting it as an H.264 MP4.",
            cause=str(exc),
        ) from exc

    try:
        if not container.streams.video:
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-03",
                user_message="No video stream was found in this file.",
                next_action="Upload a valid video file (MP4, MOV, or WebM).",
            )
        stream = container.streams.video[0]
        codec_name = stream.codec_context.name if stream.codec_context else "unknown"
        width = int(stream.codec_context.width or 0)
        height = int(stream.codec_context.height or 0)
        rotation = _extract_rotation_deg(stream)

        avg_rate = stream.average_rate or stream.guessed_rate
        fps = float(avg_rate) if avg_rate else 30.0
        if fps <= 0 or fps > 240:
            fps = 30.0

        duration_s = 0.0
        if container.duration is not None:
            duration_s = float(container.duration) / float(av.time_base)
        elif stream.duration is not None and stream.time_base is not None:
            duration_s = float(stream.duration * stream.time_base)

        frame_count = int(stream.frames or 0)
        if frame_count <= 0 or duration_s <= 0:
            # Count frames explicitly as fallback for WebM/VFR files missing header duration
            counted = 0
            last_pts_s = 0.0
            for frame in container.decode(video=0):
                counted += 1
                if frame.pts is not None and stream.time_base is not None:
                    last_pts_s = float(frame.pts * stream.time_base)
            frame_count = counted
            if duration_s <= 0:
                duration_s = last_pts_s if last_pts_s > 0 else (counted / fps if counted > 0 else 0.0)

        if frame_count <= 0 or width <= 0 or height <= 0:
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-03",
                user_message="We couldn't decode frames from this video.",
                next_action="Try re-exporting the video as a standard MP4.",
            )

        effective_w, effective_h = (height, width) if rotation in (90, 270) else (width, height)
        short_side = min(effective_w, effective_h)
        if short_side < config.MIN_RESOLUTION_SHORT_SIDE:
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-02",
                user_message=(
                    f"Video resolution ({effective_w}×{effective_h}) is below the minimum "
                    f"{config.MIN_RESOLUTION_SHORT_SIDE}px short side needed for landmark tracking."
                ),
                next_action="Upload a 480p or higher resolution recording.",
            )

        if duration_s > config.MAX_DURATION_S:
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-02",
                user_message=f"Video is {duration_s:.1f}s long, which exceeds the {config.MAX_DURATION_S:.0f}s limit.",
                next_action="Trim your video to the active lifting set and try again.",
            )

        return VideoMeta(
            duration_s=round(duration_s, 3),
            fps=round(fps, 3),
            frame_count=frame_count,
            width=effective_w,
            height=effective_h,
            rotation_applied_deg=rotation,
            source_codec=codec_name,
            normalized=False,
        )
    finally:
        container.close()
