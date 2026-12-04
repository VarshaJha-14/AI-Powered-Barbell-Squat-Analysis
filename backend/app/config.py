"""Application configuration, limits, and engineering parameters."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
SKILL_DIR = BASE_DIR / "skill"
SAMPLES_DIR = BASE_DIR / "samples"
FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"

DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
JOBS_DIR = DATA_DIR / "jobs"
MODELS_DIR = DATA_DIR / "models"

# Upload & Video Limits (Doc 02 §8.1)
SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".webm"}
SUPPORTED_MIME_TYPES = {"video/mp4", "video/quicktime", "video/webm"}
MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "100"))
MAX_DURATION_S = float(os.getenv("MAX_DURATION_S", "60"))
MIN_RESOLUTION_SHORT_SIDE = int(os.getenv("MIN_RESOLUTION_SHORT_SIDE", "480"))
TARGET_FPS = float(os.getenv("TARGET_FPS", "30"))
INFERENCE_MAX_SIDE = int(os.getenv("INFERENCE_MAX_SIDE", "720"))
MAX_REPS_PER_VIDEO = int(os.getenv("MAX_REPS_PER_VIDEO", "25"))
RETENTION_HOURS = int(os.getenv("RETENTION_HOURS", "24"))
WORKERS = int(os.getenv("WORKERS", "1"))
JOB_TIMEOUT_S = int(os.getenv("JOB_TIMEOUT_S", "180"))

# Engineering Parameters (Doc 02 §9.5 & Doc 03 §12.2)
# Explicitly disclosed as engineering parameters, never cited as reference rules.
ENGINEERING_PARAMS: dict[str, float | int | str] = {
    "landmark_conf_cutoff": float(os.getenv("LANDMARK_CONF_CUTOFF", "0.50")),
    "max_interp_gap_frames": int(os.getenv("MAX_INTERP_GAP_FRAMES", "5")),
    "occlusion_min_frames": int(os.getenv("OCCLUSION_MIN_FRAMES", "5")),
    "smoothing_window_frames": int(os.getenv("SMOOTHING_WINDOW_FRAMES", "7")),
    "min_rep_hip_travel_frac": float(os.getenv("MIN_REP_HIP_TRAVEL_FRAC", "0.15")),
    "min_inter_bottom_s": float(os.getenv("MIN_INTER_BOTTOM_S", "0.8")),
    "bar_conf_cutoff": float(os.getenv("BAR_CONF_CUTOFF", "0.50")),
    "max_bar_gap_frames": int(os.getenv("MAX_BAR_GAP_FRAMES", "5")),
    "uncertainty_floor_norm": float(os.getenv("UNCERTAINTY_FLOOR_NORM", "0.02")),
    "estimated_inflation_factor": float(os.getenv("ESTIMATED_INFLATION_FACTOR", "1.5")),
    "confidence_margin_high": float(os.getenv("CONFIDENCE_MARGIN_HIGH", "3.0")),
    "confidence_margin_low": float(os.getenv("CONFIDENCE_MARGIN_LOW", "1.0")),
    "bottom_window_radius_frames": int(os.getenv("BOTTOM_WINDOW_RADIUS_FRAMES", "2")),
    "pose_model_variant": os.getenv("POSE_MODEL_VARIANT", "mediapipe_pose_landmarker_lite"),
}

# LLM Configuration (Doc 06 §14.2)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()  # gemini | openai | groq | none
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.0-flash")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "20.0"))
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

RECORDING_TIPS = [
    "Place the camera to your side, perpendicular to the direction you are facing.",
    "Use a static mount or tripod at roughly hip-to-mid-torso height.",
    "Keep your entire body—including head, feet, and the barbell plates—in frame throughout the set.",
    "Ensure bright, even lighting and clear contrast between the barbell plates and background.",
    "Avoid tight cropping and film 1 to several full repetitions from standing start to standing finish.",
]
