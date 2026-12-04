<img width="3588" height="2236" alt="User_Flow_Diagram" src="https://github.com/user-attachments/assets/2b159a1f-c47a-4ddd-944c-1debef4211d2" /># Novulis | AI-Powered Barbell Squat Analysis

**Turn a squat video into measurable movement evidence, rep-by-rep assessment, and explainable feedback.**

Novulis is an AI-powered barbell squat analysis prototype that combines computer vision, deterministic rule evaluation, and document-grounded AI to assess squat technique from a side-view video.

Instead of generating generic fitness advice, Novulis attempts to connect every assessment to observable movement evidence and a supplied squat technique standard. When the video or available measurements cannot support a conclusion, the system can report **Cannot Assess** rather than manufacture certainty.

**Demo Video*:* https://drive.google.com/file/d/1Z6CPsHjBHlJk9rC-6EQsdiGdrUD8mp0W/view
**Live Prototype:** [Try Novulis](https://novulis-site.onrender.com)  


---

## Table of Contents

- [The Problem](#the-problem)
- [The Product](#the-product)
- [How It Works](#how-it-works)
- [What Makes Novulis Different](#what-makes-novulis-different)
- [AI Architecture and Responsible AI](#ai-architecture-and-responsible-ai)
- [Product Scope](#product-scope)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Getting Started](#getting-started)
- [API Overview](#api-overview)
- [Product Documentation](#product-documentation)
- [Metrics and Validation](#metrics-and-validation)
- [Limitations and Future Opportunities](#limitations-and-future-opportunities)
- [Demo](#demo)
- [Disclaimer](#disclaimer)

---

## The Problem

Recording a squat is easy. Understanding what actually happened during the movement is considerably harder.

Self-coached lifters and remote trainees often face three problems:

1. **Visual blind spots:** It is difficult to observe body positioning, squat depth, and barbell movement while performing a lift.
2. **Generic AI feedback:** General-purpose AI tools can produce advice that is not grounded in a specific coaching methodology.
3. **Lack of verifiable evidence:** A pass/fail score is not particularly useful if users cannot see which repetition, measurement, or movement observation supports it.

The underlying product problem is not simply detecting a human skeleton or generating recommendations.

It is establishing a reliable relationship between:

- What is observable in the video.
- What can be measured or estimated.
- What the supplied technique standard actually requires.
- What conclusions can reasonably be drawn from the available evidence.

## The Product

Novulis converts an ordinary side-view barbell squat recording into an annotated movement analysis and structured technique assessment.

### Core capabilities

| Capability | Description |
|---|---|
| Video upload and validation | Accepts squat videos and validates recording requirements. |
| Pose estimation | Tracks relevant body landmarks across video frames. |
| Barbell tracking | Attempts to identify and track the visible barbell or plate. |
| Rep detection | Identifies individual repetitions and bottom positions. |
| Movement measurements | Estimates relevant joint angles and positional relationships. |
| Video annotation | Displays synchronized skeleton, landmark, and bar-path overlays. |
| Document-derived assessment | Evaluates evidence against a reusable squat technique skill. |
| Explainable feedback | Provides criterion-level findings, supporting evidence, and uncertainty. |

### Intended users

- **Self-coached lifters:** Understand their movement and identify potential technique issues.
- **Independent strength coaches:** Review client recordings using a consistent, documented standard.
- **Strength training enthusiasts:** Explore movement mechanics through visual evidence.

Novulis is intended as a supporting analysis tool, not a replacement for a qualified coach.

---

## How It Works

The primary user journey:

**Video Upload → Video Processing → Landmark Tracking → Rep Detection → Annotation → Assessment → Feedback**

1. **Upload:** The user submits a side-view squat recording.
2. **Validate and process:** The backend checks the video and normalizes it for analysis.
3. **Track movement:** Computer vision estimates body landmarks and attempts barbell tracking.
4. **Detect repetitions:** The system identifies repetition boundaries and bottom positions.
5. **Extract evidence:** Measurements, confidence information, timestamps, and quality flags are generated.
6. **Assess:** A deterministic evaluator applies the rules in the document-derived squat skill.
7. **Interpret:** The LLM explains the available findings in plain language.
8. **Review:** The user explores annotated playback, individual repetitions, evidence, and feedback.

### User flow diagram

<!-- Add the diagram at docs/assets/user-flow-diagram.webp -->
<img width="3588" height="2236" alt="User_Flow_Diagram" src="https://github.com/user-attachments/assets/4d5db2ff-9c0a-4712-a1f5-f98af05a2097" />


The flow includes validation, poor-framing handling, landmark occlusion, processing failures, insufficient evidence, and unassessable criteria.

---

## What Makes Novulis Different?

### 1. Evidence before interpretation

Every assessment should be traceable to the evidence supporting it.

A finding is designed to include:

- Repetition number.
- Technique criterion.
- Assessment result.
- Source reference and page.
- Supporting timestamp or frame.
- Measurement, where applicable.
- Explanation and actionable feedback.
- Uncertainty and limitations.

### 2. Cannot Assess is a feature

Not every movement characteristic can be reliably evaluated from a side-view video.

Novulis uses three assessment outcomes:

| Result | Meaning |
|---|---|
| `meets_standard` | Available evidence satisfies the applicable rule. |
| `does_not_meet_standard` | Available evidence does not satisfy the applicable rule. |
| `cannot_assess` | Evidence is insufficient, unreliable, or outside the scope of the criterion. |

Low-confidence measurements should not silently become confident verdicts.

### 3. The standard is data, not code

The squat technique standard is represented as a separate, reusable skill containing criteria, source references, assessment rules, and assessability classifications.

This makes the assessment methodology easier to inspect and update without embedding every rule directly into application code.

### 4. Explainability is part of the experience

Users should be able to understand not only what the system concluded, but also:

- Why it reached that conclusion.
- Which video evidence supports it.
- Which measurements were estimated.
- What the system could not evaluate.

---

## AI Architecture and Responsible AI

Novulis separates perception, decision-making, interpretation, and validation into four layers.

| Layer | Component | Responsibility |
|---|---|---|
| L1 | Computer Vision | Extract landmarks, bar tracking, repetitions, measurements, and quality flags. |
| L2 | Deterministic Rule Evaluation | Apply the document-derived rules and determine assessment outcomes. |
| L3 | LLM Interpretation | Explain findings using the supplied evidence and technique standard. |
| L4 | Deterministic Validator | Validate output structure, citations, numerical fidelity, and consistency with rule-based verdicts. |

### Why this separation matters

The LLM does not inspect video frames in the MVP.

It receives structured evidence, the relevant skill content, and deterministic findings. It is not responsible for inventing measurements, detecting movement, or changing rule-based verdicts.

If generated interpretation fails validation, the system can use template-based fallback text.

**The governing principle: Computer vision observes. Rules decide. AI explains. Validation guards.**

### Responsible AI principles

- No unsupported technique thresholds presented as source requirements.
- No confident verdicts from insufficient evidence.
- Explicit observed versus estimated landmark distinction.
- Uncertainty-aware assessment.
- Source-grounded explanations.
- Human review encouraged for important decisions.
- No medical diagnosis or injury prediction.

---

## Product Scope

### MVP scope

- Side-view squat video upload.
- Video validation and processing.
- Body landmark estimation.
- Barbell tracking.
- Repetition and bottom-position detection.
- Synchronized video annotations.
- Evidence extraction.
- Document-derived assessment skill.
- Per-repetition findings and feedback.
- Explicit uncertainty and cannot-assess handling.

### Out of scope for the initial MVP

- Real-time camera-based coaching.
- Live voice coaching.
- Medical diagnosis or injury prediction.
- Three-dimensional biomechanical reconstruction.
- Muscle activation measurement.
- Personalized training programs.
- User accounts and social features.
- Subscription and payment systems.
- Production-scale multi-user infrastructure.
- Multiple exercise types.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Computer Vision | MediaPipe, OpenCV |
| Video Processing | FFmpeg, ffprobe |
| Numerical Processing | NumPy, SciPy |
| AI Interpretation | Provider-agnostic LLM integration |
| Data Validation | Pydantic and deterministic validation |
| Storage | Filesystem-based job artifacts |
| Asynchronous Processing | ProcessPoolExecutor |
| Hosting | Render |

### Design choices

- React and Vite provide a responsive SPA with control over synchronized video and canvas overlays.
- FastAPI provides typed API contracts and asynchronous request handling.
- Python keeps video processing and computer vision in the same ecosystem.
- Filesystem-based job storage avoids unnecessary database infrastructure for the prototype.
- A process pool isolates CPU-intensive processing from API request handling.

---

## System Architecture

The application separates the frontend, API, processing pipeline, skill files, and generated evidence.

```mermaid
flowchart TD
    U[User uploads squat video] --> FE[React + TypeScript Frontend]
    FE --> API[FastAPI Backend]
    API --> V[Video Validation and Normalization]
    V --> CV[Computer Vision Pipeline]
    CV --> P[Pose and Landmark Tracking]
    CV --> B[Barbell Tracking]
    P --> R[Rep and Bottom Detection]
    B --> R
    R --> E[Measurements and Evidence JSON]
    E --> RULE[Deterministic Rule Evaluator]
    SK[Document-Derived Squat Skill] --> RULE
    RULE --> LLM[LLM Interpretation]
    E --> LLM
    SK --> LLM
    LLM --> VAL[Output Validator]
    VAL --> OUT[Findings and Summary]
    E --> UI[Annotated Video and Evidence]
    OUT --> FE
    UI --> FE
```

### Processing and storage

Each upload creates a unique job. Processing stages update job status, while intermediate artifacts are stored for inspection and debugging.

The architecture uses:

- Job-specific directories.
- JSON status and evidence artifacts.
- Local video and derived-file storage.
- Configurable retention and processing limits.
- No database or distributed job queue in the prototype architecture.

### Current deployment

The current prototype uses two Render services:

- Frontend: `https://novulis-site.onrender.com`
- Backend: `https://novulis.onrender.com`

The frontend communicates with the backend through the configured API base URL.

---

## Getting Started

### Prerequisites

- Python 3.
- Node.js and npm.
- FFmpeg and ffprobe.
- Git.
- An LLM API key if using an external LLM provider.

### 1. Clone the repository

```bash
git clone https://github.com/VarshaJha-14/AI-Powered-Barbell-Squat-Analysis.git

cd AI-Powered-Barbell-Squat-Analysis
```

### 2. Set up the backend

Run these commands from the backend directory containing the `app/` package and Python requirements file.

```bash
python -m venv .venv
```

Activate the virtual environment.

**Windows:**

```bash
.venv\Scripts\activate
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend environment variables:

```env
LLM_PROVIDER=none
LLM_MODEL=gemini-2.0-flash
LLM_API_KEY=
LLM_TIMEOUT_S=20.0

MAX_UPLOAD_MB=100
MAX_DURATION_S=60
MIN_RESOLUTION_SHORT_SIDE=480
RETENTION_HOURS=24
WORKERS=1
```

For external LLM interpretation, configure the provider and API key through environment variables. Never commit API keys or other secrets to GitHub.

Start the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend API:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

### 3. Set up the frontend

Open a second terminal:

```bash
cd frontend
npm install
```

For local development, the Vite development server uses the configured local API proxy.

Start the frontend:

```bash
npm run dev
```

Open the local URL printed by Vite, usually:

`http://localhost:5173`

For a separately hosted frontend, configure:

```env
VITE_API_BASE_URL=https://novulis.onrender.com
```

The deployed backend must allow the frontend origin through its CORS configuration.

> Environment variable names and setup instructions should be checked against the current implementation before running the project. Frontend variables prefixed with `VITE_` are exposed to the browser, so never place secrets in them.

---

## API Overview

The FastAPI backend exposes endpoints for health checks, configuration, skill metadata, video uploads, job processing, and result retrieval.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| GET | `/api/config` | Application configuration |
| GET | `/api/skill` | Retrieve assessment skill information |
| POST | `/api/jobs` | Upload a video and create an analysis job |
| GET | `/api/jobs/{job_id}` | Retrieve processing status |
| GET | `/api/jobs/{job_id}/results` | Retrieve assessment results |
| GET | `/api/jobs/{job_id}/overlay` | Retrieve overlay data |
| GET | `/api/jobs/{job_id}/evidence` | Retrieve supporting evidence |
| GET | `/api/jobs/{job_id}/video` | Retrieve processed video |
| POST | `/api/jobs/{job_id}/reassess` | Reassess an existing job |
| DELETE | `/api/jobs/{job_id}` | Delete a job |

Interactive API documentation is available at:

[Novulis Swagger UI](https://novulis.onrender.com/docs)

---

## Product Documentation

Novulis is supported by a product documentation suite covering discovery, requirements, AI architecture, engineering, and experimentation.

| Document | What it covers |
|---|---|
| **Product Discovery and Strategy** | Problem statement, target users, user needs, value proposition, product vision, scope, and strategic decisions. |
| **PRD and Agile Backlog** | Product requirements, user stories, acceptance criteria, priorities, epics, and implementation tasks. |
| **AI Features and Responsible AI** | AI architecture, assessment logic, evidence contract, uncertainty, guardrails, and responsible AI considerations. |
| **Metrics, Experimentation and GTM** | North-star hypothesis, product and CV metrics, validation protocols, guardrails, customer segments, and GTM hypotheses. |
| **Technical Architecture Document** | System design, technology decisions, APIs, video pipeline, storage, deployment, security, and performance considerations. |

### Design and demonstration assets

The repository also includes:

- User flow diagram.
- Prototype UI.
- Screen-recorded product walkthrough.

These assets demonstrate the intended user experience and the product's end-to-end flow.

---

## Metrics and Validation

Novulis uses a measurement framework that separates small-sample MVP validation from larger-dataset evaluation.

### Product metrics

| Metric | What it measures |
|---|---|
| Flow completion rate | Share of jobs reaching a completed state. |
| Time to first result | Time from completed upload to visible results. |
| User comprehension | Whether users understand the verdict, evidence, and next step. |
| Cannot-assess understanding | Whether users understand why a criterion could not be evaluated. |
| Evidence use | Whether users interact with supporting evidence. |
| Trust calibration | Whether users understand the system's uncertainty. |

### Computer vision metrics

- Landmark placement and normalized landmark error.
- Observed landmark coverage.
- Temporal jitter.
- Rep count agreement.
- Bottom-frame error.
- Rep precision and recall.
- Bar tracking coverage and centre error.
- Quality-gate detection.
- Cross-run determinism.

**Validation status:** Accuracy, latency, cost, and user-validation results should only be reported after actual testing. The product documentation currently treats these as not measured rather than presenting proposed targets as achieved results.

---

## Limitations and Future Opportunities

### Current limitations

- Assessment is based on a 2D side-view recording.
- Pose estimation can be affected by occlusion, clothing, lighting, and camera positioning.
- Hip and knee landmark estimates may differ from the exact anatomical reference points required by a coaching standard.
- Barbell tracking can fail when the plate is obscured or visually ambiguous.
- Some criteria cannot be assessed from a side-view recording.
- Generalization across diverse lifters and environments requires broader validation.
- The prototype is not a substitute for professional coaching or medical assessment.

### Future opportunities

Potential directions include:

- Coach dashboards and configurable coaching standards.
- Cross-session movement comparison.
- Longitudinal technique tracking.
- Additional exercise assessments.
- Multi-camera and 3D movement analysis.
- Integration with online coaching platforms.

These are exploratory opportunities, not commitments for the initial MVP.

---

## Demo

**Live prototype:** [Open Novulis](https://novulis-site.onrender.com)

**Product walkthrough:** Add the screen recording here.

<!-- Recommended: upload your recording to GitHub or attach it to a GitHub Release, then replace this placeholder with its URL. -->

**User flow:** See the user flow diagram above.

---

## Disclaimer

Novulis is an experimental movement-analysis prototype intended for educational and informational purposes.

Its output is based on computer vision estimates and a supplied low-bar back squat reference. It does not establish a universal definition of correct squat technique, diagnose medical conditions, predict injuries, or replace qualified coaching.

Users should interpret findings with their own context and seek qualified professional guidance when appropriate.

---

## Project Philosophy

**Evidence before opinion.  
Cannot assess is better than a guess.  
The standard is data, not code.  
Plain language outside, rigor inside.**

Novulis explores how AI products can become more trustworthy by separating what a system observes, what it decides, and what it explains.
