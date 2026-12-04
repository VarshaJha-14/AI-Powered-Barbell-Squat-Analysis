"""Generate realistic side-view barbell squat sample videos for live CV pipeline testing."""

from __future__ import annotations

import math
from pathlib import Path

import av
import cv2
import numpy as np

SAMPLES_DIR = Path(__file__).resolve().parent


def _draw_capsule(img: np.ndarray, p1: tuple[int, int], p2: tuple[int, int], radius: int, color: tuple[int, int, int]) -> None:
    cv2.line(img, p1, p2, color, radius * 2, lineType=cv2.LINE_AA)
    cv2.circle(img, p1, radius, color, -1, lineType=cv2.LINE_AA)
    cv2.circle(img, p2, radius, color, -1, lineType=cv2.LINE_AA)


def _render_squat_clip(
    out_path: Path,
    rep_depths: list[float],
    occlude_rep2: bool = False,
    fps: int = 30,
    width: int = 960,
    height: int = 720,
) -> None:
    """
    Render a clean 2D gym side-view squat clip where the lifter faces right,
    with distinct head, torso, shorts, legs, shoes, barbell, and 45lb plate.
    rep_depths: depth factor in [0.65 .. 1.15]; >=1.0 means hip clearly below knee top.
    """
    floor_y = int(height * 0.84)
    ankle_x = int(width * 0.48)
    ankle_y = floor_y - 36
    heel_x = ankle_x - 22
    toe_x = ankle_x + 68
    shoe_y = floor_y - 8

    # Standing segment lengths (px)
    tibia_len = 152.0
    femur_len = 160.0
    torso_len = 178.0

    def _squat_pose(phase: float, depth_factor: float) -> dict[str, tuple[int, int]]:
        """phase in [0, 1] where 0=standing, 1=bottom."""
        # Knee moves forward slightly over toes as phase increases
        knee_forward = (0.08 + 0.58 * phase * min(1.25, depth_factor)) * (toe_x - heel_x)
        kx = int(round(ankle_x + knee_forward))
        dx_k = kx - ankle_x
        dy_k = math.sqrt(max(400.0, tibia_len**2 - dx_k**2))
        ky = int(round(ankle_y - dy_k))

        # Hip drops along femur: at depth_factor >= 1.35, hip clearly drops well below knee top
        target_hip_dy = -femur_len * 0.92 + phase * (femur_len * 0.92 + (depth_factor - 0.92) * 265.0)
        target_hip_dy = max(-femur_len * 0.95, min(femur_len * 0.92, target_hip_dy))
        dx_h = math.sqrt(max(100.0, femur_len**2 - target_hip_dy**2))
        hx = int(round(kx - dx_h))
        hy = int(round(ky + target_hip_dy))

        # Torso leans forward so shoulder/bar stays near midfoot (x ~ ankle_x + 22)
        midfoot_x = 0.5 * (heel_x + toe_x)
        sx_target = midfoot_x + 6 * math.sin(phase * math.pi)
        dx_t = max(12.0, min(torso_len * 0.85, sx_target - hx))
        dy_t = math.sqrt(max(400.0, torso_len**2 - dx_t**2))
        sx = int(round(hx + dx_t))
        sy = int(round(hy - dy_t))

        # Head slightly forward/down gaze with subtle side-profile facial features for pose detection
        head_x = sx + 28
        head_y = sy - 42
        # Elbow tucked back/down holding bar
        elbow_x = sx - 24
        elbow_y = sy + 44
        wrist_x = sx - 10
        wrist_y = sy - 2

        return {
            "ankle": (ankle_x, ankle_y),
            "heel": (heel_x, shoe_y),
            "toe": (toe_x, shoe_y),
            "knee": (kx, ky),
            "hip": (hx, hy),
            "shoulder": (sx, sy),
            "head": (head_x, head_y),
            "elbow": (elbow_x, elbow_y),
            "wrist": (wrist_x, wrist_y),
            "bar": (sx - 18, sy + 6),
        }

    # Timeline: 0.8s stand -> reps (1.4s down, 0.2s pause, 1.1s up, 0.6s stand) -> 0.6s end
    phases: list[tuple[float, float]] = []  # (phase, depth_factor)
    phases.extend([(0.0, 1.0)] * int(0.8 * fps))
    for r_i, df in enumerate(rep_depths):
        n_down = int(1.3 * fps)
        n_hold = int(0.2 * fps)
        n_up = int(1.1 * fps)
        n_rest = int(0.6 * fps)
        for k in range(n_down):
            u = 0.5 * (1.0 - math.cos(math.pi * k / max(1, n_down - 1)))
            phases.append((u, df))
        phases.extend([(1.0, df)] * n_hold)
        for k in range(n_up):
            u = 0.5 * (1.0 + math.cos(math.pi * k / max(1, n_up - 1)))
            phases.append((u, df))
        phases.extend([(0.0, df)] * n_rest)
    phases.extend([(0.0, 1.0)] * int(0.5 * fps))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    container = av.open(str(out_path), mode="w", options={"movflags": "faststart"})
    stream = container.add_stream("libx264", rate=fps)
    stream.width = width
    stream.height = height
    stream.pix_fmt = "yuv420p"
    stream.options = {"preset": "fast", "crf": "18"}

    # Static gym background
    bg = np.zeros((height, width, 3), dtype=np.uint8)
    bg[:] = (228, 231, 236)  # bright matte gym wall (RGB)
    cv2.rectangle(bg, (0, floor_y), (width, height), (52, 56, 64), -1)  # rubber gym floor
    cv2.line(bg, (0, floor_y), (width, floor_y), (90, 96, 108), 3)
    # Squat rack upright in background (not overlapping plate too closely)
    cv2.rectangle(bg, (int(width * 0.68), int(height * 0.18)), (int(width * 0.71), floor_y), (85, 92, 104), -1)
    cv2.rectangle(bg, (int(width * 0.66), int(height * 0.34)), (int(width * 0.71), int(height * 0.36)), (60, 65, 74), -1)

    n_total = len(phases)
    for f_i, (ph, df) in enumerate(phases):
        frame = bg.copy()
        pose = _squat_pose(ph, df)

        # Far leg subtle shadow (realistic side overlap)
        _draw_capsule(frame, (pose["hip"][0] + 6, pose["hip"][1]), (pose["knee"][0] + 8, pose["knee"][1]), 18, (38, 44, 58))
        _draw_capsule(frame, (pose["knee"][0] + 8, pose["knee"][1]), (pose["ankle"][0] + 6, pose["ankle"][1]), 14, (165, 132, 108))

        # Near leg (shorts + skin + athletic shoe)
        _draw_capsule(frame, pose["hip"], pose["knee"], 22, (36, 48, 74))  # dark navy shorts/quad
        _draw_capsule(frame, pose["knee"], pose["ankle"], 15, (205, 165, 136))  # calf
        # Athletic shoe (heel to toe)
        pts_shoe = np.array([
            [pose["heel"][0] - 8, pose["heel"][1] + 8],
            [pose["toe"][0] + 10, pose["toe"][1] + 8],
            [pose["toe"][0] + 6, pose["toe"][1] - 12],
            [pose["ankle"][0] + 8, pose["ankle"][1] + 2],
            [pose["heel"][0] - 8, pose["ankle"][1] + 4],
        ], dtype=np.int32)
        cv2.fillPoly(frame, [pts_shoe], (245, 245, 248), lineType=cv2.LINE_AA)
        cv2.polylines(frame, [pts_shoe], True, (40, 45, 55), 2, lineType=cv2.LINE_AA)

        # Torso (fitted blue athletic shirt)
        _draw_capsule(frame, pose["hip"], pose["shoulder"], 28, (54, 96, 148))
        # Neck + Head (skin tone + hair + eye/nose profile)
        _draw_capsule(frame, pose["shoulder"], (pose["head"][0] - 8, pose["head"][1] + 18), 11, (212, 172, 142))
        cv2.circle(frame, pose["head"], 24, (212, 172, 142), -1, lineType=cv2.LINE_AA)
        cv2.ellipse(frame, (pose["head"][0] - 4, pose["head"][1] - 8), (23, 15), -15, 160, 360, (42, 34, 30), -1, lineType=cv2.LINE_AA)
        cv2.circle(frame, (pose["head"][0] + 12, pose["head"][1] - 2), 3, (35, 35, 42), -1, lineType=cv2.LINE_AA)
        cv2.circle(frame, (pose["head"][0] - 2, pose["head"][1] + 2), 4, (190, 148, 120), -1, lineType=cv2.LINE_AA)

        # Barbell 45lb iron/calibrated plate (compact 44px radius behind shoulder, with metallic rim & hub)
        bx, by = pose["bar"]
        cv2.circle(frame, (bx, by), 44, (34, 38, 46), -1, lineType=cv2.LINE_AA)
        cv2.circle(frame, (bx, by), 44, (125, 134, 148), 3, lineType=cv2.LINE_AA)
        cv2.circle(frame, (bx, by), 34, (58, 64, 76), 2, lineType=cv2.LINE_AA)
        cv2.circle(frame, (bx, by), 11, (205, 210, 220), -1, lineType=cv2.LINE_AA)
        cv2.circle(frame, (bx, by), 5, (45, 48, 55), -1, lineType=cv2.LINE_AA)

        # Arm gripping bar (drawn in front of plate edge so shoulder/elbow remain visible!)
        _draw_capsule(frame, pose["shoulder"], pose["elbow"], 12, (205, 165, 136))
        _draw_capsule(frame, pose["elbow"], pose["wrist"], 10, (205, 165, 136))

        # Optional occlusion test block in Rep 2 for the difficult clip
        if occlude_rep2 and int(n_total * 0.42) <= f_i <= int(n_total * 0.62):
            cv2.rectangle(frame, (int(width * 0.25), int(height * 0.25)), (int(width * 0.60), int(height * 0.85)), (72, 76, 84), -1)
            cv2.putText(frame, "OCCLUSION TEST (SPOTTER PASSING)", (int(width * 0.27), int(height * 0.54)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (235, 238, 244), 2, cv2.LINE_AA)

        av_frame = av.VideoFrame.from_ndarray(frame, format="rgb24")
        av_frame.pts = f_i
        for pkt in stream.encode(av_frame):
            container.mux(pkt)

    for pkt in stream.encode():
        container.mux(pkt)
    container.close()


if __name__ == "__main__":
    _render_squat_clip(SAMPLES_DIR / "sample_common_squat.mp4", rep_depths=[1.52, 1.48, 0.72], occlude_rep2=False)
    _render_squat_clip(SAMPLES_DIR / "sample_difficult_squat.mp4", rep_depths=[1.34, 1.46], occlude_rep2=True)
    print("Generated sample_common_squat.mp4 and sample_difficult_squat.mp4")
