<<<<<<< HEAD
# Novulis — AI-Powered Barbell Squat Analysis

An evidence-grounded, side-view barbell squat biomechanics analyzer built with **FastAPI**, **PyAV**, **MediaPipe Pose Landmarker**, **OpenCV** barbell tracking, and a **React + TypeScript + Tailwind** synchronized video workbench.

## Key Architectural Principles

1. **Evidence Before Interpretation:** Local computer vision (MediaPipe 2D pose + Hough/Lucas-Kanade barbell tracking + Savitzky-Golay zero-phase smoothing + SciPy peak rep detection) emits structured measurements with propagated uncertainty (`evidence.json`).
2. **Document-Driven Skill (`backend/skill/squat_skill.yaml`):** All 18 criteria, reference pages (`1–35`), evaluation modes (`threshold`, `report_only`, `proxy`, `not_assessable`), and tolerances live in YAML data separate from application code.
3. **Honest `cannot_assess` Verdicts & No Form Score:** Deterministic L2 evaluation enforces exact precedence (`not_side_view_observable`, `incomplete_rep`, `occlusion` / `bar_untracked`, `no_tolerance_in_document`, `borderline`). No arbitrary numeric form score is ever shown.
4. **LLM Isolation & Guarding:** If an LLM key is configured, the LLM receives **only** numeric evidence JSON and the skill excerpt—never video pixels—and is checked by deterministic Validator `V1–V8` with automatic fallback to grounded templates.

## Project Structure

- `backend/app/` — FastAPI server, PyAV probing & CFR normalization, MediaPipe pose, barbell tracker, rep/bottom detector, geometry + uncertainty propagation, L2/L3/L4 assessment engine.
- `backend/skill/` — Document-derived skill (`squat_skill.yaml`), JSON schemas, glossary, source index, and prompt instructions.
- `backend/samples/` — Bundled `sample_common_squat.mp4` and `sample_difficult_squat.mp4` for instant live-pipeline verification.
- `backend/tests/` — Automated `pytest` suite covering skill validation, deterministic precedence, borderline handling, V1–V8 validator, rep detection, and API contracts.
- `frontend/` — React + TypeScript + Vite SPA with frame-locked `<video>` + `<canvas>` overlay (`requestVideoFrameCallback`), rep timeline, synchronized SVG biomechanics telemetry waveforms, capability map, and skill inspector.

## Environment Variables (Names Only)

Copy `.env.example` to `.env` if you want to enable optional LLM narration (otherwise grounded template narration is used automatically):

- `LLM_PROVIDER`: `none` (default), `gemini`, `openai`, or `groq`
- `LLM_MODEL`: e.g. `gemini-2.0-flash`
- `LLM_API_KEY`: your provider API key
- `LLM_TIMEOUT_S`: request timeout in seconds (default `20.0`)
- `DATA_DIR`: job storage directory (default `backend/data`)
- `MAX_UPLOAD_MB`, `MAX_DURATION_S`, `RETENTION_HOURS`

## Local Setup & Run

### Option 1: One-command launch (serves built SPA from FastAPI on port 8000)
```powershell
.\start.ps1
```
Then open `http://127.0.0.1:8000`.

### Option 2: Separate dev servers
1. **Backend:**
   ```powershell
   cd backend
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend:**
   ```powershell
   cd frontend
   npm run dev
   ```
   Open `http://localhost:5173`.

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -v
```
=======
# AI-Powered-Barbell-Squat-Analysis
Novulis Assignment 
>>>>>>> a54316913a249f4c463f798d2c5e157c4d94279a
