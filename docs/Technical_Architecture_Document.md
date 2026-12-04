# DOCUMENT 06: Technical Architecture Document
**Project:** Novulis, AI-Powered Barbell Squat Analysis
**Phase:** 1, Product Discovery, Documentation and Technical Planning
**Depends on:** Documents 01-05
**Status:** Draft v1 (documentation only; no implementation)

---

## 0. Conventions

- `[A p.N]` assignment pages 1-3; `[Ref p.N]` reference pages 1-35 (combined PDF pages 4-38). Labels: **[PROPOSED]**, **[ASSUMPTION]**, **[OPEN]**.
- Technology names are **candidates**; versions, API parameters, prices and quotas must be **verified at build time** (they change, and this document does not assert current values).
- Requirement IDs (FR-, NFR-, US-, T-) refer to Document 02. AI responsibilities (L1-L4) refer to Document 03.
- The architecture target is the **simplest reliable system that can be built and demonstrated in 4-6 hours** [A p.1]. No microservices, database, queue or orchestration is introduced unless §20 shows clear value.

---

## 1. System Overview

### 1.1 What the system does
A single deployable web application. The browser uploads a side-view squat video. A Python backend normalizes the video, runs pose estimation and bar tracking, detects reps and bottoms, computes measurements, evaluates them against a document-derived skill, asks an LLM to explain the findings, and returns overlay data and findings. The browser plays the video with a synchronized canvas overlay and shows the results.

### 1.2 Context and containers
```mermaid
flowchart TB
    User([User in browser])
    subgraph App[Single deployable container]
        FE[Frontend SPA<br/>static files]
        API[FastAPI backend]
        W[Pipeline worker<br/>process pool]
        FS[(Local disk<br/>jobs/ job_id/ ...)]
        SK[(Skill files<br/>YAML + schemas)]
    end
    LLM[[LLM API<br/>text in / JSON out]]
    User -->|HTTPS| FE
    FE -->|REST + polling| API
    API --> W
    W --> FS
    API --> FS
    W --> SK
    API --> SK
    W -->|numeric evidence only| LLM
```

### 1.3 Key properties
| Property | Decision |
|---|---|
| Deployment units | **1** (backend serves the built frontend) |
| Persistence | **Filesystem** (JSON + video files per job); no database |
| Async work | In-process **process pool** (no queue) |
| Perception | Local CV (no third-party vision API) |
| LLM data | Numeric evidence + skill text only; no video, no images |
| State of truth | Evidence JSON + skill + findings, all inspectable files |

---

## 2. Architecture Principles

| # | Principle | Consequence |
|---|---|---|
| P1 | **Evidence before interpretation** (Doc 03 §0.2) | CV emits evidence; evaluator decides verdicts; LLM explains; validator guards |
| P2 | **Document as data** | Skill files are loaded at runtime; changing a rule needs no code change (FR-SK-04) |
| P3 | **Honest failure** | Partial results, reason codes, `cannot_assess`; no silent defaults |
| P4 | **Inspectable pipeline** | Every stage writes a JSON artifact; a reviewer can open them to investigate a wrong result [A p.3] |
| P5 | **Determinism where possible** | Pinned versions; same input ⇒ same evidence and verdicts (NFR-14) |
| P6 | **Smallest thing that proves the flow** | One container, one language for backend and CV, no DB/queue |
| P7 | **Replaceable parts** | Pose model, bar tracker and LLM are behind small interfaces |
| P8 | **Privacy by minimization** | Perception local; LLM sees numbers only; retention cleanup |
| P9 | **Timestamps over frame counts** | Normalized constant frame rate and overlay lookup by media time avoid desync |

---

## 3. Proposed Technology Stack

### 3.1 Summary of recommendation
| Layer | Recommended | Main alternatives considered | Why this one |
|---|---|---|---|
| Frontend | **React + TypeScript + Vite** (SPA) | Next.js; plain JS; Streamlit/Gradio | No SSR need; static build served by the backend; full control of video+canvas sync |
| Backend | **Python 3 + FastAPI** | Node/Express; Flask; Django | Same language as CV; async I/O; Pydantic schemas double as data contracts; auto-generated API docs |
| Video I/O | **FFmpeg / ffprobe** + **OpenCV** | OpenCV alone; PyAV; moviepy | Robust probing and normalization (rotation, VFR, codecs); OpenCV for frame access and classical CV |
| Pose | **MediaPipe Pose Landmarker (Tasks API)** | MoveNet; YOLO-pose; RTMPose / ViTPose; OpenPose | Provides heel and foot-index points; CPU-friendly; simple install |
| Bar tracking | **Classical: circle detection + OpenCV tracker with geometric validation** | Custom YOLO; open-vocabulary detector; VLM-assisted init; manual click | No training data needed; inspectable; fast; fallback is honest `bar_untracked` |
| LLM | **Provider-agnostic adapter; a small/fast text model with JSON-schema output** (Gemini Flash-tier default candidate) | Claude, OpenAI, local model | Vision not needed; cost/latency small; swap by env var |
| Storage | **Local filesystem** | SQLite; Postgres; S3 | No multi-user state; artifacts are files anyway |
| Jobs | **ProcessPoolExecutor + status file** | Celery/Redis; RQ; cloud queues | One job at a time is enough for the demo; zero extra infra |
| Hosting | **One CPU container** (Docker) on a simple PaaS, or local launch | Serverless; Kubernetes; static+serverless split | Needs long-running CPU work and one process; local launch is acceptable if hosting is impractical [A p.3] |
| Tests | **pytest** (+ a few Playwright/manual checks) | none | Unit tests on geometry, rep detection, validator |

### 3.2 Why not a heavier stack
Everything in Document 02's P0 backlog is delivered by the above in the time box. Adding a database, queue or separate services would add setup, failure modes and explanation burden without improving any acceptance criterion (§20).

---

## 4. Frontend Architecture

### 4.1 Framework comparison
| Option | Pros | Cons | Verdict |
|---|---|---|---|
| **React + Vite (SPA)** | Fast dev loop; static build; component model fits the results UI; huge ecosystem | Separate build step | **Recommended** |
| Next.js | Routing, SSR, API routes | SSR and API routes unneeded; extra conventions; hosting assumptions; backend is Python anyway | Not chosen (no clear value) |
| Plain JS/HTML | No build step | Harder to structure a stateful results UI | Acceptable fallback if React slows the build |
| Streamlit/Gradio | Very fast demo | Hard to build frame-synchronized overlay, custom evidence UX and a "consumer" feel | Not chosen |

### 4.2 Structure
```text
frontend/
  src/
    pages/        UploadPage, ProcessingPage, ResultsPage
    components/   RequirementsPanel, UploadProgress, StatusStepper, VideoOverlayPlayer,
                  RepTimeline, SummaryCard, FindingCard, CapabilityMap, DisclosurePanel, Legend
    api/          client.ts (typed fetch + XHR upload with progress)
    types/        generated from backend schemas (or hand-copied)
    lib/          overlay.ts (draw), time.ts (frame/time mapping)
```

### 4.3 Key behaviors
| Concern | Design |
|---|---|
| **Upload progress** | `XMLHttpRequest` (or fetch with upload progress support where available) to report percentage; `fetch` cannot reliably report upload progress in all browsers |
| **Status** | Poll `GET /api/jobs/{id}` every 1 s; stepper shows `UPLOADING → VALIDATING → NORMALIZING → TRACKING_BODY → TRACKING_BAR → DETECTING_REPS → MEASURING → ASSESSING → COMPLETE` |
| **Overlay** | `<video>` + absolutely positioned `<canvas>`; draw on `requestVideoFrameCallback` (uses `mediaTime`, not wall clock) with a `requestAnimationFrame` fallback; overlay data keyed by frame index = `round(mediaTime × fps)` |
| **Coordinates** | Normalized [0,1] stored; scaled to the displayed video rect at draw time; recomputed on resize/fullscreen |
| **Observed vs. estimated** | Solid vs hollow/dashed markers; legend always visible |
| **Evidence links** | Click a finding ⇒ `video.currentTime = t`, pause, highlight the criterion's reference graphics (depth line, midfoot line) |
| **Capability map** | Table from skill + findings: every criterion, class, result counts, reason |
| **Accessibility** | Result badges have text; focusable controls; colour is never the only cue |
| **State** | Local component state + a small store; no global state library needed |

### 4.4 Screens
1. **Upload:** requirements panel (formats, duration, size, recording tips) populated from `GET /api/config`; file picker; progress.
2. **Processing:** stage stepper with elapsed time; failure panel with stage-named message and retry.
3. **Results:** player + timeline; summary; findings by rep (accordion); capability map; "What to do next"; "How this was analyzed" (disclosures, approximations, parameters, skill version).

---

## 5. Backend Architecture

### 5.1 Framework comparison
| Option | Pros | Cons | Verdict |
|---|---|---|---|
| **FastAPI** | Async; Pydantic models; OpenAPI docs; easy static file serving | Requires care with CPU-bound work (use a process pool) | **Recommended** |
| Flask | Simple | Less built-in validation; more boilerplate | Acceptable alternative |
| Node/Express | Same language as frontend | CV libraries are Python-first; would need a Python subprocess anyway | Not chosen |
| Django | Batteries included | Heavy for this need | Not chosen |

### 5.2 Modules
```text
backend/
  app/
    main.py            FastAPI app, routers, static mount
    config.py          limits, parameters, env var names
    api/               routes_jobs.py, routes_meta.py (config, skill)
    jobs/              store.py (job dir + status.json), runner.py (process pool), errors.py
    video/             probe.py, normalize.py, frames.py
    cv/                pose.py, landmarks.py (select side, smooth, flags), bar.py,
                       reps.py, geometry.py, measurements.py, quality.py, evidence.py
    assess/            skill_loader.py, evaluator.py, llm_adapter.py, prompts.py,
                       validator.py, fallback.py, summary.py
    schemas/           pydantic models (Job, Evidence, Finding, ...)
  skill/               squat_skill.yaml, agent_instructions.md, glossary.yaml, source_index.yaml, schema/
  tests/
```

### 5.3 Job execution model
1. `POST /api/jobs` receives the upload, saves it under `data/jobs/<job_id>/input.<ext>`, creates `status.json`, validates quickly (size, extension), and schedules the pipeline in the process pool.
2. The worker updates `status.json` at each stage start/end (atomic write: temp file + rename).
3. `GET /api/jobs/{id}` reads `status.json`.
4. Pipeline artifacts are written as files; the API serves them.
5. Concurrency: pool size 1-2 (configurable). Extra jobs wait with status `QUEUED` (derived from the pool, no separate queue).
6. A background cleanup task deletes jobs older than the retention period.

### 5.4 Why a process pool and not threads or a queue
CV is CPU-bound; threads under the GIL would stall the API. A process pool isolates heavy work and crashes. A distributed queue adds infrastructure with no benefit for a demo with a handful of concurrent users (§20).

---

## 6. Computer Vision Architecture

(Behaviors and rules are in Document 03; this section covers technology and structure.)

### 6.1 Pose estimation: comparison
| Candidate | Keypoints | Heel / foot points | Speed on CPU (relative) | Integration | Notes |
|---|---|---|---|---|---|
| **MediaPipe Pose Landmarker** | 33 | **Yes** (heel, foot index) | Fast | Easy Python package + model file | Visibility/presence scores; known far-limb confusion; version/Python compatibility must be checked at install |
| MoveNet | 17 | No | Very fast | Easy via TF Hub/TFLite | No heel/toe ⇒ cannot estimate midfoot |
| YOLO-pose family | 17 | No (COCO) | Fast with GPU, moderate CPU | Easy; check licence terms of the chosen implementation | No heel/toe |
| RTMPose / ViTPose (e.g., via MMPose) | 17-133 (model dependent) | Whole-body variants yes | Heavier; GPU preferred | Setup effort is high | Potentially more accurate; too costly for the time box |
| OpenPose | 25 | Yes | Slow on CPU | Heavy build; licence restrictions | Not chosen |

**Recommendation:** MediaPipe Pose Landmarker, because the reference's midfoot concept needs heel and toe points [Ref p.8] and setup cost is minimal. Choose the model variant (lite/full/heavy) by experiment EX-01 (Doc 04). Offline processing allows the more accurate variant if latency permits.

### 6.2 Bar tracking: comparison
| Approach | Idea | Setup | Reliability risk | Verdict |
|---|---|---|---|---|
| **Hough circle candidates + OpenCV tracker + geometric validation** | Side-view plate looks like a circle; track it; validate against shoulder/hip geometry | Low | Lighting, plate colour, oblique angle, occlusion | **Recommended (time-boxed)** |
| Template matching / optical flow on the plate region | Initialize from candidate; track features | Low | Drift, occlusion | Possible tracker inside the same design |
| Custom-trained detector (YOLO etc.) | Train on labelled plates | High (data, time) | Needs data | Not in time box |
| Open-vocabulary detector | Prompt for "barbell plate" | Medium-high (weights, latency) | Uncertain reliability | Not in time box |
| VLM-assisted initialization | A vision model proposes the plate location | Medium | Hallucinated location; breaks "LLM never sees pixels" | Not chosen (see Doc 03 §4.2) |
| Manual first-frame click | User marks the bar | Low | Manual step (must be disclosed) | **Optional fallback (P2)** |

**Library note:** OpenCV's tracker implementations (for example CSRT/KCF) live in contrib or legacy modules in some versions; confirm which package and API the pinned version provides before committing to a tracker.

### 6.3 Pipeline structure
```mermaid
flowchart LR
    A[input video] --> B[probe + normalize<br/>FFmpeg]
    B --> C[frame reader<br/>OpenCV]
    C --> D[pose per frame<br/>MediaPipe]
    D --> E[landmark post-process<br/>side, smooth, flags]
    C --> F[bar detect + track]
    E --> F
    E --> G[rep + bottom detection]
    F --> G
    E --> H[measurements]
    F --> H
    G --> H
    E --> Q[quality assessment]
    F --> Q
    H --> I[(evidence.json)]
    Q --> I
    E --> J[(overlay.json)]
    F --> J
    G --> J
```

### 6.4 Parameters
Stored in `config.py` / `params.yaml` and written into `evidence.json` (`landmark_conf_cutoff`, `max_interp_gap_frames`, `occlusion_min_frames`, smoothing, `min_rep_hip_travel_frac`, `bar_conf_cutoff`, `max_bar_gap_frames`, `uncertainty_floor_norm`; values per Doc 02 §9.5, to be calibrated). They are engineering parameters and never cited as document rules.

### 6.5 Inference resolution
Downscale frames for pose and bar processing to a configured maximum side while keeping the original timeline. Higher resolution may improve landmarks but costs time; choose via EX-01.

---

## 7. Assessment Engine Architecture

### 7.1 Components
```mermaid
flowchart LR
    EV[(evidence.json)] --> EVAL[Rule evaluator<br/>deterministic]
    SK[(skill/)] --> LOAD[Skill loader + validator]
    LOAD --> EVAL
    EVAL --> V1[(verdicts.json)]
    V1 --> PROMPT[Prompt builder]
    EV --> PROMPT
    LOAD --> PROMPT
    PROMPT --> LLM[[LLM adapter]]
    LLM --> VAL[Validator V1-V8]
    VAL -->|ok| ASM[Findings assembler]
    VAL -->|fail x2| FB[Template fallback]
    FB --> ASM
    V1 --> ASM
    EV --> ASM
    ASM --> OUT[(findings.json + summary)]
```

### 7.2 Responsibilities
| Component | Input | Output | Rules |
|---|---|---|---|
| Skill loader | `skill/*.yaml` | Validated criteria objects | Schema check; page range 1-35; unique IDs; tolerance requires `tolerance_source` |
| Rule evaluator | Evidence + criteria | Verdict + reason code per rep × criterion | Precedence in Doc 03 §8.3; depth rule with uncertainty §8.4 |
| Prompt builder | Skill excerpt + evidence + verdicts | LLM request | Only supplied data; evidence IDs |
| LLM adapter | Request | Parsed JSON | Timeout; retry once with validator error; temperature near 0 |
| Validator | LLM JSON + skill + evidence + verdicts | Accept/reject | V1-V8 (Doc 02 §12.4) |
| Fallback | Verdicts + skill reason texts + evidence | Template text | Flagged "AI explanation unavailable" |
| Assembler | Verdicts (from evaluator), evidence refs, skill pages, LLM text | Final findings | **Verdict, measurement, frame and pages are copied from evaluator/evidence/skill, never from LLM output** |
| Summary builder | Findings | Overall summary | Counts and reasons computed deterministically; LLM text may narrate |

### 7.3 Re-runnability
`evidence.json` and `skill/` are separate inputs, so assessment can be re-run without re-processing the video (useful for the live rule change [A p.3] and for skill tests). Endpoint `POST /api/jobs/{id}/reassess` (P1) re-runs the assessment stage with the current skill.

---

## 8. Agent Skill Structure

Same structure as Document 03 §9; architecture-specific notes:

```text
skill/
  squat_skill.yaml        criteria + global rules + product_notices
  agent_instructions.md   LLM system prompt (rules from Doc 03 §10.4)
  glossary.yaml           plain-language terms
  source_index.yaml       reference page -> section/figure labels (citation validation)
  schema/
    skill.schema.json
    findings.schema.json
  README.md  CHANGELOG.md
```

| Concern | Design |
|---|---|
| **Loading** | At startup and per job (so edits apply to the next analysis); version = file content hash + `version` field; stored in `status.json` and `findings.json` |
| **Validation failure** | App refuses to start analysis (ERR-12) and shows a developer-facing message naming the criterion |
| **UI use** | `GET /api/skill` returns criteria summaries for the capability map and "inspect skill" |
| **Tolerance edits** | `tolerance` + `tolerance_source` + `source_pages`; `product_default` shown with a label in every finding |
| **Not in skill** | Engineering parameters (live in `params.yaml`), product notices (separate block, never cited as reference pages) |
| **Provenance** | The skill is generated from the PDF (AI-assisted extraction) and **reviewed by a human** against the PDF before use (Doc 03 §17) |

---

## 9. API Design

Base path `/api`. JSON unless noted. IDs are random, unguessable (UUID4).

| Method | Path | Purpose | Notes |
|---|---|---|---|
| GET | `/config` | Limits and requirements for the UI | formats, max duration, max size, recording tips, retention, skill version |
| POST | `/jobs` | Upload video (multipart) → `{job_id}` | Quick checks (size, extension) → 4xx with `error_code`; heavy checks in the pipeline |
| GET | `/jobs/{id}` | Status | `{state, stage, stage_label, elapsed_s, warnings[], error?}` |
| GET | `/jobs/{id}/video` | Normalized playable video | Supports HTTP range requests |
| GET | `/jobs/{id}/overlay` | Overlay data | Per-frame landmarks (normalized), bar track, rep list; compact arrays |
| GET | `/jobs/{id}/evidence` | Evidence JSON | For the evidence viewer and debugging |
| GET | `/jobs/{id}/results` | Findings + summary + capability map + disclosures | |
| POST | `/jobs/{id}/reassess` | Re-run assessment with current skill (P1) | Returns new results; skill version recorded |
| DELETE | `/jobs/{id}` | Delete job data (P1) | |
| GET | `/skill` | Criteria summaries (id, name, pages, class, mode) | UI capability map, inspect view |
| POST | `/samples/common` | Start a job on the bundled common sample (P1) | Runs the real pipeline; disclosed as convenience |
| GET | `/health` | Liveness | |

### 9.1 Status example
```json
{ "job_id": "<uuid>", "state": "RUNNING", "stage": "TRACKING_BAR",
  "stage_label": "Tracking the bar", "elapsed_s": 0, "warnings": [], "error": null }
```
### 9.2 Error example
```json
{ "state": "FAILED", "stage": "TRACKING_BODY", "error_code": "ERR-10",
  "user_message": "Analysis is temporarily unavailable. Please try again.", "retry_allowed": true }
```
### 9.3 Conventions
Versioned via path later (`/api/v1`) if needed; Pydantic validation; consistent `error_code` taxonomy (Doc 02 §14); CORS disabled when frontend and API share an origin.

---

## 10. Data Flow

### 10.1 Sequence
```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend
    participant API as FastAPI
    participant WK as Worker
    participant FS as Disk
    participant LLM as LLM API
    U->>FE: Select video
    FE->>API: GET /config
    API-->>FE: limits, requirements
    FE->>API: POST /jobs (multipart, progress)
    API->>FS: save input, status.json
    API->>WK: schedule pipeline
    API-->>FE: job_id
    loop every 1 s
        FE->>API: GET /jobs/id
        API->>FS: read status.json
        API-->>FE: stage, elapsed
    end
    WK->>FS: normalized.mp4, landmarks.json, bar.json, reps.json, evidence.json, overlay.json
    WK->>WK: rule evaluator -> verdicts.json
    WK->>LLM: skill excerpt + numeric evidence + verdicts
    LLM-->>WK: JSON text fields
    WK->>WK: validate (or fallback) -> findings.json
    WK->>FS: status COMPLETE
    FE->>API: GET /results, /overlay, /video
    API-->>FE: findings, overlay, video
    FE-->>U: annotated playback + feedback
```

### 10.2 Job directory layout
```text
data/jobs/<job_id>/
  input.<ext>             original upload
  normalized.mp4          constant-frame-rate, orientation-corrected, H.264
  meta.json               probe results, fps, frame count, rotation applied
  landmarks.json          raw + smoothed + flags
  bar.json                bar track + gaps
  reps.json               rep list
  quality.json            quality flags and warnings
  evidence.json           per-rep measurements + uncertainty + IDs + parameters + versions
  verdicts.json           deterministic verdicts + reason codes
  findings.json           final findings + summary
  status.json             state machine + timings
  log.jsonl               structured stage events
```

### 10.3 Job state machine
```mermaid
stateDiagram-v2
    [*] --> UPLOADING
    UPLOADING --> VALIDATING
    VALIDATING --> FAILED: invalid file
    VALIDATING --> NORMALIZING
    NORMALIZING --> TRACKING_BODY
    TRACKING_BODY --> TRACKING_BAR
    TRACKING_BAR --> DETECTING_REPS
    DETECTING_REPS --> MEASURING
    MEASURING --> ASSESSING
    ASSESSING --> COMPLETE
    ASSESSING --> COMPLETE_WITH_WARNINGS
    TRACKING_BODY --> FAILED
    NORMALIZING --> FAILED
    DETECTING_REPS --> FAILED: zero reps
    COMPLETE --> [*]
    COMPLETE_WITH_WARNINGS --> [*]
    FAILED --> [*]
```
`TRACKING_BAR` failure does **not** go to `FAILED`; it yields warnings and `bar_untracked` (FR-PR-06).

---

## 11. Component Responsibilities

| Component | Owns | Does not do |
|---|---|---|
| Frontend | Upload UX, progress, status display, overlay drawing, results UI, disclosures | Compute measurements or verdicts |
| API layer | Validation of requests, job creation, serving artifacts | Heavy compute |
| Job runner | Process pool, stage sequencing, status, error handling | Domain logic |
| Video module | Probe, normalize, frame access | Pose/bar logic |
| Pose module | Landmarks and confidence | Interpretation |
| Landmark post-processing | Side selection, smoothing, flags, scale | Verdicts |
| Bar module | Bar candidates, tracking, gaps | Verdicts |
| Rep module | Reps, bottoms | Standards |
| Measurement module | Geometry, uncertainty, evidence IDs | Standards |
| Quality module | Warnings, gating | Verdicts |
| Skill loader | Validate/load the standard | Execution |
| Rule evaluator | Verdicts + reasons | Text generation |
| LLM adapter + prompt builder | Request/response | Measurement, verdict |
| Validator | Guard | Content generation |
| Fallback | Template text | AI |
| Assembler | Final findings | New facts |
| Cleanup task | Retention | Anything else |

---

## 12. Data Models

Illustrative schemas (Pydantic/JSON Schema). Values are placeholders; field names may be adjusted during implementation.

### 12.1 Job status
```json
{ "job_id": "uuid", "state": "RUNNING", "stage": "TRACKING_BODY",
  "created_at": "iso8601", "timings_s": { "normalize": null, "pose": null },
  "versions": { "skill": "<hash/version>", "pose_model": "<name+version>", "app": "<git sha>" },
  "params": { "landmark_conf_cutoff": 0.5 },
  "warnings": [ { "code": "NON_SIDE_VIEW_SUSPECTED", "message": "..." } ],
  "error": null }
```

### 12.2 Video meta
```json
{ "duration_s": 0, "fps": 30, "frame_count": 0, "width": 0, "height": 0,
  "rotation_applied_deg": 0, "source_codec": "", "normalized": true }
```

### 12.3 Landmarks (per frame, compact)
```json
{ "working_side": "left|right", "side_margin": 0.0, "facing": "left|right",
  "points": ["hip","knee","ankle","heel","toe","shoulder"],
  "frames": [ { "i": 0, "t": 0.0,
      "hip": [0.0, 0.0, 0.0, "observed"],   // x, y (normalized), confidence, status
      "knee": [0.0, 0.0, 0.0, "observed"] } ],
  "occlusions": [ { "point": "hip", "start": 0, "end": 0 } ],
  "scale": { "body_px": 0, "foot_px": 0 } }
```
Store both raw and smoothed arrays (or a flag to switch) for audit.

### 12.4 Bar track
```json
{ "method": "circle+tracker", "frames": [ { "i": 0, "x": 0.0, "y": 0.0, "conf": 0.0, "status": "observed|estimated|gap" } ],
  "gaps": [ { "start": 0, "end": 0, "reason": "occlusion|lost|no_candidate" } ], "overall_confidence": 0.0 }
```

### 12.5 Rep
```json
{ "rep": 1, "start_frame": 0, "bottom_frame": 0, "bottom_interval": [0, 0], "end_frame": 0,
  "timestamps_s": { "start": 0.0, "bottom": 0.0, "end": 0.0 },
  "confidence": 0.0, "flags": ["incomplete_start|incomplete_end|ambiguous|bottom_ambiguous|unrack_suspected"] }
```

### 12.6 Evidence (per rep)
```json
{ "rep": 1,
  "measurements": {
    "hip_vs_patella_top": { "id": "E-R1-DEPTH-01", "value": null, "unit": "norm_body_scale",
        "uncertainty": null, "frame": 0, "inputs": { "hip": "observed", "knee": "observed" }, "null_reason": null },
    "back_angle_bottom": { "id": "E-R1-BACK-01", "value": null, "unit": "deg_from_horizontal", "uncertainty": null, "frame": 0, "inputs": {} },
    "bar_offset_bottom": { "id": "E-R1-BAROFF-01", "value": null, "unit": "foot_lengths", "uncertainty": null, "frame": 0, "inputs": {} } },
  "quality": { "landmark_conf_min": null, "occlusions": [], "bar_gaps": [] } }
```

### 12.7 Skill criterion
See Document 03 §9.3 (`id`, `name`, `source.reference_pages`, `assessability`, `evaluation_mode`, `tolerance` with `tolerance_source`, `feedback_hints`, `reference_value_context`).

### 12.8 Finding
```json
{ "rep": 1, "criterion_id": "SQ-DEPTH", "criterion_name": "",
  "source": { "reference_pages": [2, 15], "section": "" },
  "result": "meets_standard|does_not_meet_standard|cannot_assess",
  "cannot_assess_reason": null, "limitation_source": null,
  "evidence": { "id": "E-R1-DEPTH-01", "frame": 0, "timestamp_s": 0.0, "measurement": { "name": "", "value": null, "unit": "", "uncertainty": null, "status": "" } },
  "confidence_tier": null,
  "explanation": "", "feedback": "", "uncertainty": "",
  "text_origin": "llm|template" }
```

### 12.9 Summary and results envelope
```json
{ "skill_version": "", "reps_detected": 0, "counts_by_criterion": {}, "not_assessed": [],
  "key_observations": [], "next_steps": [], "disclosures": { "mocked": [], "manual_steps": [], "approximations": [], "parameters": {} },
  "findings": [] }
```

### 12.10 Entity relationships
```mermaid
erDiagram
    JOB ||--|| VIDEO_META : has
    JOB ||--o{ REP : contains
    JOB ||--|| LANDMARKS : has
    JOB ||--|| BAR_TRACK : has
    REP ||--o{ MEASUREMENT : has
    SKILL ||--o{ CRITERION : defines
    REP ||--o{ FINDING : "assessed in"
    CRITERION ||--o{ FINDING : "applied as"
    MEASUREMENT ||--o{ FINDING : "evidence for"
```
(Entities are files, not database tables.)

---

## 13. Video Processing Pipeline

| # | Step | Tool | Detail |
|---|---|---|---|
| 1 | **Probe** | ffprobe | Container, codec, duration, resolution, fps, rotation metadata, stream count |
| 2 | **Validate** | Python | Against limits (Doc 02 §8.1); reject with specific code |
| 3 | **Normalize** | FFmpeg | Apply rotation; convert to **constant frame rate** (for example 30 fps) so frame index ↔ time is exact; H.264 + yuv420p + fast-start for browser playback; optional downscale cap. Check the exact FFmpeg flags for the installed version (option names for frame-rate handling have changed across releases) |
| 4 | **Frame read** | OpenCV | Sequential decode of the normalized file; keep the frame index and timestamp = index / fps |
| 5 | **Pose** | MediaPipe | Per-frame landmarks (video mode or per-frame with temporal tracking); save raw |
| 6 | **Post-process** | NumPy/SciPy | Side selection; interpolation (limited); zero-phase smoothing; observed/estimated flags; occlusion intervals; scale |
| 7 | **Bar** | OpenCV | Candidates → selection → tracking → validation → gaps |
| 8 | **Reps and bottoms** | SciPy (peak finding) | Doc 03 §5-6 |
| 9 | **Measurements** | NumPy | Doc 03 §7 |
| 10 | **Quality** | OpenCV/NumPy | Doc 03 §13 |
| 11 | **Evidence + overlay export** | Python | JSON files |
| 12 | **Assessment** | Python + LLM | §7 |

**Why normalize to CFR:** overlays are matched to the video by media time; variable frame rate would otherwise create drift between landmark frame indexes and the playing video (FR-PR-03, NFR-03).

**Progressive display (optional, P1):** write `overlay.json` after landmarks and bar are done so the player can show the overlay while assessment runs.

---

## 14. LLM Integration

### 14.1 Provider comparison
The task needs **text in, schema-constrained JSON out**; no vision, tools, or long context.

| Option | Strengths | Concerns | Fit |
|---|---|---|---|
| Gemini Flash-tier model | Low latency/cost; JSON-schema output; generous free-tier options may exist (verify) | Rate limits; model names change | **Default candidate** |
| Claude small/mid-tier model | Strong instruction following; structured output | Cost vs. Flash-tier (verify) | Good alternative |
| OpenAI small model | Mature structured outputs | Cost/limits (verify) | Good alternative |
| Local open model | No data leaves the machine | Setup, quality, hardware | Not in time box |

**Selection criteria (decide at build time):** supports strict JSON-schema output; latency in seconds; availability of an API key already on hand; cost per video measured in Doc 04 §9; terms for data use (no training on API data, if relevant). Choose the one that passes the validator most reliably in EX-06.

### 14.2 Adapter interface
```python
class LLMClient(Protocol):
    def generate_json(self, system: str, user: str, schema: dict, timeout_s: float) -> dict: ...
```
Env vars (names only): `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_TIMEOUT_S`.

### 14.3 Prompt assembly
`system` = `agent_instructions.md`. `user` = JSON containing: criteria excerpt (id, statement, pages, feedback hints, reason texts, glossary entries), per-rep evidence (values, units, uncertainty, statuses, evidence IDs), verdicts and reason codes, output schema. **No frames, no raw PDF text.**

### 14.4 Calls
One batched call for per-finding text (grouped by rep) and one for the summary; or a single call if the payload is small. Measure tokens to decide.

### 14.5 Guarding
Validator V1-V8 (Doc 02 §12.4). On failure, one retry including the error; then template fallback. Verdicts are independent of the LLM.

### 14.6 Privacy
Only numeric evidence and skill text leave the server.

### 14.7 Observability
Log: model name, latency, token usage (from API metadata), validator outcome, retry count. Do not log prompts containing user data beyond job ID and numbers in dev mode only.

---

## 15. Error Handling

### 15.1 Strategy
- **Typed errors:** `PipelineError(stage, code, user_message, retryable, cause)`.
- **Stage wrappers** catch exceptions, write `status.json` with `FAILED` and the code, and log full detail to `log.jsonl`.
- **Partial success:** bar failure ⇒ warning; LLM failure ⇒ fallback text; quality warnings ⇒ flagged criteria.
- **No stack traces to users.**

### 15.2 Mapping
| Code | Stage | Behavior |
|---|---|---|
| ERR-01/02 | Upload/validate | Reject (4xx) with specific message |
| ERR-03 | Validate | Fail: unreadable video |
| ERR-04 | Upload | Client retry |
| ERR-05/06 | Pose | No person ⇒ fail/warn; partial framing ⇒ flag |
| ERR-07 | Quality | Warn non-side view |
| ERR-08 | Reps | Zero reps ⇒ explicit message, no findings |
| ERR-09 | Bar | Bar criteria `cannot_assess` |
| ERR-10 | Pose | Model unavailable ⇒ fail |
| ERR-11 | LLM | Fallback text |
| ERR-12 | Skill | Refuse to analyze |
| ERR-13 | Any | Timeout ⇒ fail with advice |
| ERR-14 | Playback | Serve normalized copy |

### 15.3 Resilience details
Atomic status writes; idempotent stage artifacts (skip if present, for development speed); pool worker crash handled by the runner (mark `FAILED` with `ERR-INTERNAL`); per-job timeout; disk-full check before accepting uploads.

---

## 16. Deployment Architecture

### 16.1 Options
| Option | Description | Pros | Cons | Verdict |
|---|---|---|---|---|
| **Single container on a CPU PaaS** | Backend serves the built SPA; mounted ephemeral disk | One URL; no CORS; simple | Cold starts; ephemeral disk; CPU cost | **Recommended hosting** |
| Local launch (Docker compose or two commands) | Run on reviewer's machine | Zero hosting cost; acceptable per assignment if hosting is impractical [A p.3] | Reviewer effort; environment variance | **Required fallback; document it** |
| Frontend on a static/edge host + backend elsewhere | Split | Fast static delivery | CORS, two deployments, more to explain | Not chosen |
| Serverless functions | Per-request functions | Scales to zero | Execution time and memory limits make long CV jobs unsuitable | Not chosen |
| GPU host | Faster inference | Faster | Cost, setup | Not needed for the MVP |

### 16.2 Build and run
- **Dockerfile:** multi-stage (build frontend → copy static into the Python image); install FFmpeg and the CV dependencies; download the pose model file at build time or bundle it; non-root user.
- **Local:** `make dev` (backend + frontend dev server) and `make run` (single process serving the build).
- **Configuration:** environment variables (names only in repo): `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_TIMEOUT_S`, `DATA_DIR`, `MAX_UPLOAD_MB`, `MAX_DURATION_S`, `RETENTION_HOURS`, `WORKERS`, `DEMO_ACCESS_CODE` (optional), `LOG_LEVEL`.
- **Health:** `/api/health`.

### 16.3 Deployment diagram
```mermaid
flowchart LR
    B[Browser] -->|HTTPS| LB[Host TLS / router]
    LB --> C
    subgraph C[Container: python + ffmpeg + cv libs]
        S[uvicorn FastAPI]
        P[process pool]
        D[(ephemeral disk /data)]
        FEs[static SPA]
    end
    S --> P --> D
    S --> FEs
    P -->|HTTPS| L[[LLM provider]]
```

---

## 17. Security and Privacy

| Area | Measure |
|---|---|
| **Upload safety** | Extension and MIME checks are advisory; trust only ffprobe/decoder results; max size/duration enforced; reject files with no video stream; never execute or interpret uploaded content other than decode; spawn FFmpeg with fixed arguments (no shell string interpolation of user input) |
| **Filenames and paths** | Server-generated IDs; no user-supplied paths; resolve and confine under `DATA_DIR` |
| **Access** | Unguessable job IDs; no listing endpoint; optional `DEMO_ACCESS_CODE` header/cookie to prevent anonymous abuse of a public demo |
| **Abuse limits** | Max concurrent jobs; per-IP basic rate limit (simple in-memory); upload size cap |
| **Secrets** | In environment variables; never in repo or browser; secret scan before submission [A p.3] |
| **Transport** | HTTPS from the host; HSTS if the host supports it |
| **Browser** | Content-Security-Policy suited to the SPA; no inline eval; sanitise any rendered text (LLM output is rendered as text, never HTML) |
| **Privacy** | Local perception; LLM receives numeric evidence only; retention cleanup (default period set in config and displayed in UI); delete endpoint (P1); no analytics on video content |
| **Logging** | Structured events; no video content; job IDs and timings only |
| **Prompt-injection** | The LLM input contains no user-supplied free text (the user supplies only a video), so there is no injection channel in the MVP; if user notes are ever added, they must be excluded from instructions and validated |
| **Dependency risk** | Pin versions; prefer well-maintained packages; verify package names and sources when installing |
| **Compliance** | Not legal advice; privacy and data-protection review needed before a public launch (Doc 03 §15) |

---

## 18. Performance Considerations

| Area | Consideration | Lever |
|---|---|---|
| Pose inference | Dominant cost (per-frame model inference on CPU) | Model variant (EX-01), inference resolution, processing at ≤ 30 fps, duration cap |
| Bar tracking | Moderate; candidate detection on few frames, tracker per frame | Limit candidate search; ROI around the lifter |
| Decoding | FFmpeg transcode is usually small relative to pose | Preset speed; resolution cap |
| LLM latency | Seconds; independent of video length | One batched call; compact evidence |
| API | Overlay payload size grows with frames | Compact arrays; round to fixed decimals; gzip |
| Frontend | Canvas drawing per video frame | Draw only visible items; avoid layout thrash; `requestVideoFrameCallback` |
| Concurrency | CPU-bound jobs contend | Pool size matched to cores; queue visible as `QUEUED` |
| Cold start | Model load on first job | Warm the model at startup |
| Memory | Frame buffers | Stream frames; do not hold the entire video in memory |

**Targets:** Doc 02 NFR-04/05 give starting design targets; **no measured performance is claimed here.** Measure per Doc 04 §8 and report in Doc 07.

---

## 19. Cost Considerations

| Cost item | Driver | Control |
|---|---|---|
| Compute | Seconds of CPU per video | Duration cap, resolution cap, model variant |
| LLM | Input/output tokens per video | Small evidence payload; batched calls; small model |
| Storage and transfer | Video size × retention | Retention cleanup; size cap |
| Hosting | Always-on vs scale-to-zero | Single small CPU instance; local launch as fallback |
| Development | Build hours and AI-assistant usage | Time-boxed backlog (6.0 h P0) |

Per-video cost formula and measurement plan: Document 04 §9. **No cost figures are asserted.** Prices must be looked up at build time and the date recorded.

---

## 20. Architecture Trade-offs

| Decision | Chosen | Rejected | Gains | Costs / risks | Revisit when |
|---|---|---|---|---|---|
| Frontend framework | React + Vite SPA | Next.js | Simplicity | Two toolchains (Node + Python) | Server-rendered pages or SEO needed |
| Backend | FastAPI (Python) | Node | CV in the same language | Pool/GIL care | Never for the MVP |
| Persistence | Files on disk | SQLite/Postgres | Zero setup; inspectable artifacts | No querying, no history, ephemeral disks | Accounts, history, multi-instance |
| Async | Process pool + status files | Celery/Redis | No infra | Single instance only; lost jobs on restart | More than a handful of concurrent users |
| Pose | MediaPipe | Heavier models | Heel/toe points, easy | Accuracy limits, version quirks | Validation shows landmark errors |
| Bar tracking | Classical + validation | Custom model | No data needed | Fragile to scenes | Labelled data available |
| LLM input | Numbers only | Frames + numbers | No fabricated observations; privacy; cheaper | Less rich explanations | Never for verdicts; maybe for display |
| Verdict logic | Deterministic | LLM judges | Reproducible, auditable | Less flexible | Rules that need judgement |
| Overlay | Client-side canvas | Burned-in video | Interactive, cheap | No downloadable annotated video until P2 | Sharing/export demand |
| Polling vs SSE/WebSocket | Polling | SSE | Simple, robust | Slight latency | Many users |
| Hosting | One container | Split FE/BE | One URL, no CORS | Needs a long-running host | Scale |
| Normalization | CFR transcode | Use source timestamps | Exact sync | Extra processing time | If source is already CFR |
| Skill format | YAML + schema | Hard-coded rules; DB | Editable, versioned | Needs a loader/validator | Multi-tenant standards |

---

## 21. Future Scalability

| Stage | Change | Trigger |
|---|---|---|
| 1 | Object storage for uploads and artifacts | Multiple instances or durable results |
| 2 | Managed queue + separate worker service(s) | Concurrent jobs exceed one instance |
| 3 | Database (for example Postgres) for users, jobs, history, skill versions | Accounts, coach dashboards, analytics |
| 4 | GPU inference or on-device models | Latency/cost pressure; privacy |
| 5 | Trained bar/plate detector; spine/torso model | Labelled data; reliability needs |
| 6 | Multi-view fusion (front + side) | Customer demand for stance/knee tracking criteria |
| 7 | Skill registry and authoring console (per-customer standards) | Standard-as-data commercial offering (Doc 04 §17) |
| 8 | Evaluation harness with a labelled dataset and CI gates | Moving beyond the MVP; calibration (Doc 04 §7) |
| 9 | Observability stack, rate limiting, auth, tenancy | Production launch |

---

## 22. Build Order and Mapping to the Backlog

| Order | Work | Backlog tasks | Notes |
|---|---|---|---|
| 1 | Skill extraction, loader, validator | T-101..103 | Quickest proof of document grounding; human review against the PDF |
| 2 | Repo skeleton, config, job store, upload API, status | T-201, 202, 301 | Smoke-test with a trivial stage |
| 3 | Video normalize | T-302 | Verify rotation and CFR on a phone clip |
| 4 | Pose + post-process | T-401, 402 | Inspect overlay early |
| 5 | Overlay player | T-701, 702 | Visual checks start here |
| 6 | Reps + measurements | T-601, 602 | Unit tests on synthetic trajectories |
| 7 | Bar tracking (time-boxed) | T-501, 502 | Be ready to ship `bar_untracked` |
| 8 | Evaluator + LLM + validator | T-801, 802 | Fallback first, then the LLM |
| 9 | Results UI + disclosures | T-901, T-1101 | |
| 10 | Verification and error paths | T-1001, 1002 | Fill Document 07 |

### 22.1 Open technical questions
| ID | Question | Resolved by |
|---|---|---|
| Q4, Q10 | Hip crease and patella-top mapping | EX-04 / visual checks |
| Q11 | Bar tracker reliability | EX-03 |
| Q8 | Final limits | Config after the sample is inspected |
| Q9 | Host and cost | Build-time decision; Doc 04 §9 |
| Q15 (new) | Python/MediaPipe/OpenCV version compatibility on the chosen host | Early install smoke test |
| Q16 (new) | Whether hosting memory/CPU is enough for the pose model variant chosen | EX-01 on the host |

---

*End of Document 06.*
