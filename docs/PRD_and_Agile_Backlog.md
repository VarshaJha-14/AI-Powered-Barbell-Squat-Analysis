# DOCUMENT 02: Product Requirements Document and Agile Backlog

**Project:** Novulis, AI-Powered Barbell Squat Analysis   
---

## 1\. Product Overview

**Novulis Squat Analyzer** is a consumer-facing application. A user uploads a side-view video of barbell squats. The system tracks body landmarks and the barbell, detects repetitions and bottom positions, overlays the movement on the video, and returns per-repetition findings assessed against a **document-derived skill** built from the supplied low-bar back squat reference.

### 1.1 The complete user journey 

**Video Upload → Video Processing → Landmark Tracking → Rep Detection → Annotation → Assessment → Feedback**

| \# | Stage | What the user sees | What the system produces | Failure handling |
| :---- | :---- | :---- | :---- | :---- |
| 1 | **Video Upload** | Requirements panel (formats, duration, camera setup); file picker; upload progress | Stored file; server-side validation result | Specific rejection message (format, size, duration, unreadable) |
| 2 | **Video Processing** | Status with named stage and elapsed time | Normalized video (orientation, timestamps, browser-playable); job record | Stage-specific error; retry or new upload |
| 3 | **Landmark Tracking** | Status "Tracking body"; later, skeleton overlay | Per-frame 2D landmarks (hip, knee, ankle, heel, toe, shoulder, and head/neck points) with confidence and observed/estimated flag | Low-confidence frames flagged, never silently filled |
| 3b | **Bar tracking** (within stage 3\) | Status "Tracking bar"; later, bar path | Per-frame bar point and track confidence | Track gaps flagged; bar-based criteria become cannot\_assess |
| 4 | **Rep Detection** | Rep count; rep markers on timeline | Rep list: start, bottom, end frames/timestamps; per-rep measurements and uncertainty | Zero reps or ambiguous reps reported explicitly |
| 5 | **Annotation** | Playable video with synchronized overlay; legend; rep timeline | Overlay data synchronized to video time; optional rendered video (P2) | Overlay hides or dashes low-confidence elements |
| 6 | **Assessment** | Status "Assessing against the standard" | Structured findings per rep × criterion, validated against the skill | Validator rejects bad agent output; fallback text; cannot\_assess |
| 7 | **Feedback** | Overall summary; per-rep findings; evidence links; what could not be assessed; next steps | Rendered results; downloadable data (P2) | Partial results shown with warnings |

Each stage has an explicit, user-visible status,so a non-technical user always knows where they are.

---

## 2\. Product Objectives

| ID | Objective | Measure |
| :---- | :---- | :---- |
| OBJ-1 | Deliver the working end-to-end flow on a **newly uploaded** video | Flow completes on ≥ 2 videos not seen during development |
| OBJ-2 | Make every conclusion **evidence-backed** | 100% of findings carry criterion ID, source page(s), result, timestamp/frame, explanation, uncertainty |
| OBJ-3 | Make the **document drive** the assessment | 100% of criteria in output exist in the skill; 0 thresholds in output absent from the skill; editing one skill rule changes output without code change |
| OBJ-4 | Prefer **honest "cannot assess"** to invented precision | On a deliberately poor video, 0 confident verdicts on criteria whose inputs were low confidence |
| OBJ-5 | Make **annotations match the movement** | Landmark, bar path and bottom-frame overlays pass manual spot checks on the common sample (see AC-1002) |
| OBJ-6 | Stay inside the **time box** | P0 backlog ≤ 6.0 agent-assisted hours (see §17.3) |
| OBJ-7 | Be **explainable in review** | Team can walk the critical path, debug a wrong result and demonstrate a skill edit within the 10-minute demo slot |

---

## 3\. Functional Requirements

### 3.1 Document-derived skill (FR-SK)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-SK-01 | Provide a skill file, separate from application code, containing the criteria extracted from the reference. | P0 |
| FR-SK-02 | Each criterion records: ID, name, source reference page(s) and section/figure, statement summary (paraphrase), side-view assessability class, required measurements, evaluation mode, tolerance (nullable) and its source. | P0 |
| FR-SK-03 | Each criterion is classified assessable, proxy\_only or not\_assessable\_side\_view, with a reason. | P0 |
| FR-SK-04 | The application loads the skill at runtime; changing a criterion in the file changes behavior on the next analysis with no code edit. | P0 |
| FR-SK-05 | The skill is validated on load (schema, unique IDs, page numbers within 1-35, no tolerance without a tolerance\_source). Invalid skills are rejected with a clear error. | P0 |
| FR-SK-06 | The skill carries a version string; each result records the skill version used. | P1 |
| FR-SK-07 | An "inspect skill" view in the UI lists criteria, citations and assessability. | P1 |

### 3.2 Upload (FR-UP)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-UP-01 | Accept a video file upload from the browser. | P0 |
| FR-UP-02 | Display supported formats, maximum duration, maximum file size and recording requirements before upload. | P0 |
| FR-UP-03 | Show upload progress (percentage). | P0 |
| FR-UP-04 | Validate on the client (extension/MIME, size) before upload and on the server (container, codec, duration, decodability) after upload. | P0 |
| FR-UP-05 | Reject invalid files with a specific, plain-language reason and what to do next. | P0 |
| FR-UP-06 | Support multiple repetitions in one video. | P0 |
| FR-UP-07 | Run a pre-check for obvious unsuitability (no person detected, person mostly out of frame, strongly non-side orientation) and warn or reject early. | P1 |
| FR-UP-08 | Provide a "use the sample video" shortcut that runs the *real* pipeline on the common sample (not a prepared result). | P1 |

### 3.3 Processing and status (FR-PR)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-PR-01 | Create a job per upload with a unique ID. | P0 |
| FR-PR-02 | Expose status with named stages (§8.4) and elapsed time. | P0 |
| FR-PR-03 | Normalize video: apply orientation metadata, extract true per-frame timestamps, handle variable frame rate, make a browser-playable copy. | P0 |
| FR-PR-04 | Run the pipeline asynchronously so the UI stays responsive. | P0 |
| FR-PR-05 | On any stage failure, mark the job failed with a stage name and user-readable message; keep logs for debugging. | P0 |
| FR-PR-06 | Allow partial success: if bar tracking fails but body tracking succeeds, continue and mark bar-dependent criteria cannot\_assess. | P0 |
| FR-PR-07 | Delete uploaded and derived files after a configured retention period. | P2 |

### 3.4 Computer vision (FR-CV)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-CV-01 | Track per frame, for the working side of the body: hip, knee, ankle, heel, toe (foot index), shoulder. | P0 |
| FR-CV-02 | Track points needed to estimate torso/back angle (shoulder and hip at minimum). | P0 |
| FR-CV-03 | Track head/neck-related points (ear/nose) as inputs to optional head-orientation proxies. | P2 |
| FR-CV-04 | Store a confidence value per landmark per frame. | P0 |
| FR-CV-05 | Label each landmark per frame as observed (model confidence ≥ configured cutoff) or estimated (interpolated/derived, or below cutoff but retained). Never label an estimate as observed. | P0 |
| FR-CV-06 | Select the working side (left or right limb nearest the camera) automatically and record the choice; allow it to be shown in the UI. | P0 |
| FR-CV-07 | Smooth landmark trajectories with a documented filter that does not shift timing of the bottom frame by more than one frame (verified on the sample). | P0 |
| FR-CV-08 | Derive an estimated **midfoot** point from heel and toe landmarks, labelled estimated. Midfoot is "exactly halfway between either end of the sole" \[Ref p.8\]. | P0 |
| FR-CV-09 | Estimate scale (body or foot length in pixels) to express offsets in normalized units. | P0 |
| FR-CV-10 | Detect and report occlusion (landmark below cutoff for more than a configured number of consecutive frames). | P0 |
| FR-CV-11 | Track the barbell (via the visible plate or bar end, or bar-on-back point) producing a per-frame bar point. | P0 |
| FR-CV-12 | Store bar track confidence per frame. | P0 |
| FR-CV-13 | Produce a bar path polyline per rep and for the whole video. | P0 |
| FR-CV-14 | Flag bar-track gaps and drift; do not bridge gaps longer than a configured limit with interpolation shown as observed. | P0 |
| FR-CV-15 | Provide a user-visible bar-tracking confidence summary. | P1 |
| FR-CV-16 | Allow a manual bar-point correction for the first frame (a "click the bar" fallback), disclosed as a manual step. | P2 |

### 3.5 Repetition detection (FR-RP)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-RP-01 | Segment the video into repetitions. | P0 |
| FR-RP-02 | For each rep, identify start, bottom and end frame/timestamp. | P0 |
| FR-RP-03 | Detect **shallow reps** as reps (so they can be judged does not meet standard) rather than discarding them. | P0 |
| FR-RP-04 | Exclude non-rep movement (unrack, walk-out, re-rack, adjustments) from rep list where identifiable; otherwise flag the rep as low confidence. | P1 |
| FR-RP-05 | Report rep-detection confidence and the evidence used. | P0 |
| FR-RP-06 | If zero reps are detected, show a specific message; do not produce findings. | P0 |
| FR-RP-07 | Compute per-rep measurements at defined frames (§10.4) with an uncertainty estimate. | P0 |
| FR-RP-08 | Cap supported rep count per video at a configured maximum and state it in the UI. | P1 |

### 3.6 Annotation and playback (FR-AN)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-AN-01 | Provide playable video with a synchronized overlay (canvas/SVG) or a rendered annotated video. MVP: synchronized overlay. | P0 |
| FR-AN-02 | Draw tracked landmarks and skeleton segments (hip-knee, knee-ankle, shoulder-hip, foot) that follow the actual movement frame by frame. | P0 |
| FR-AN-03 | Draw the bar path as a trail and the current bar point. | P0 |
| FR-AN-04 | Mark rep boundaries and bottom positions on a timeline and on the video. | P0 |
| FR-AN-05 | Visually distinguish observed points from estimated points (for example solid vs. hollow/dashed) and show a legend. | P0 |
| FR-AN-06 | Hide or visibly degrade overlay elements below the confidence cutoff instead of drawing them confidently. | P0 |
| FR-AN-07 | Draw depth reference at the bottom frame: the hip point, the knee/patella-top point and the horizontal reference line, labelled as approximations. | P0 |
| FR-AN-08 | Draw the vertical line through the estimated midfoot and the bar offset at the bottom frame. | P1 |
| FR-AN-09 | Clicking a finding seeks the video to its evidence frame and shows the relevant overlay. | P0 |
| FR-AN-10 | Render an annotated MP4 for download. | P2 |

### 3.7 AI assessment (FR-AS)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-AS-01 | An embedded agent assesses each rep against each skill criterion using the skill and the evidence data. | P0 |
| FR-AS-02 | Every finding has result ∈ {meets\_standard, does\_not\_meet\_standard, cannot\_assess}. | P0 |
| FR-AS-03 | Every finding includes: rep, criterion ID and name, source page(s)/section, result, evidence timestamp or frame, measurement where relevant, explanation, actionable feedback, uncertainty. | P0 |
| FR-AS-04 | Criteria classed not\_assessable\_side\_view always yield cannot\_assess with the stated reason. | P0 |
| FR-AS-05 | For criteria with a document-sourced rule, the verdict is computed deterministically from measurement, uncertainty and the skill; the agent may not override it. | P0 |
| FR-AS-06 | For criteria without a tolerance, the finding reports the measurement and returns cannot\_assess with the reason "no tolerance in the supplied document". | P0 |
| FR-AS-07 | The agent may only cite pages and criteria present in the skill; a validator enforces this. | P0 |
| FR-AS-08 | The validator rejects any number in feedback that is not present in the evidence or the skill. | P1 |
| FR-AS-09 | If validation fails twice, fall back to template text built from the skill and evidence, flagged "AI explanation unavailable". | P0 |
| FR-AS-10 | The agent must state uncertainty that affects each conclusion, drawn from the evidence's uncertainty fields. | P0 |
| FR-AS-11 | The agent never presents engineering parameters as document requirements. | P0 |
| FR-AS-12 | Generate an overall summary across reps using the findings only. | P0 |

### 3.8 Results and feedback (FR-RS)

| ID | Requirement | Pri |
| :---- | :---- | :---- |
| FR-RS-01 | Show an overall summary: reps detected, per-criterion result counts, key observations, what could not be assessed. | P0 |
| FR-RS-02 | Show structured findings grouped by rep and criterion. | P0 |
| FR-RS-03 | Each finding shows a result badge, evidence link, measurement, short explanation, actionable feedback and uncertainty. | P0 |
| FR-RS-04 | Show a **capability map**: which criteria were assessable from this video, which were not and why. | P0 |
| FR-RS-05 | Provide "what to do next" guidance, including recording tips when a criterion was cannot\_assess because of video quality. | P0 |
| FR-RS-06 | Show a "limitations and disclosures" section listing mocked components, manual steps and known limitations. | P0 |
| FR-RS-07 | Prioritize findings ("fix this first") using only failed criteria and their order in the reference's error list \[Ref p.35\]. | P1 |
| FR-RS-08 | Show a per-finding confidence indicator derived from evidence uncertainty. | P1 |
| FR-RS-09 | No numeric "form score". | P0 |
| FR-RS-10 | Export results as JSON or PDF. | P2 |

---

## 4\. Non-Functional Requirements

All numeric targets are **\[PROPOSED\]**, to be calibrated and reported in the build note.

| ID | Category | Requirement | Target / measure | Pri |
| :---- | :---- | :---- | :---- | :---- |
| NFR-01 | Accuracy / honesty | No verdict without sufficient evidence. | 0 meets/does\_not\_meet findings whose input landmark confidence is below cutoff or whose margin is inside uncertainty | P0 |
| NFR-02 | Traceability | Every finding resolves to a skill criterion and a reference page. | 100% (automated check) | P0 |
| NFR-03 | Timing precision | Overlay in sync with video. | Overlay frame error ≤ 1 frame (measured on sample) | P0 |
| NFR-04 | Performance | Processing time for a clip at the maximum duration. | ≤ 3 minutes on the chosen hardware; actual value reported | P0 |
| NFR-05 | Responsiveness | UI never blocks during processing. | Status updates at least every 2 s | P0 |
| NFR-06 | Cost | Per-video cost measured and reported. | Reported figure (compute \+ model calls) | P0 |
| NFR-07 | Maintainability | Skill separated from code. | Skill edit alters output with 0 code changes | P0 |
| NFR-08 | Reproducibility | Local launch with documented commands and env variable *names* only. | Fresh-clone launch ≤ 15 minutes by the checklist | P0 |
| NFR-09 | Security / privacy | No secret values in repo; uploaded videos not publicly listable; retention policy stated. | Secret scan clean; retention stated in UI | P0 (secrets), P2 (retention) |
| NFR-10 | Browser support | Latest Chrome, Safari, Firefox on desktop; mobile browser playback best effort. | Manual check on two browsers | P1 |
| NFR-11 | Usability | A non-technical user can state the verdict and where the evidence is. | 3 of 3 informal test users succeed in ≤ 1 minute after the results load | P1 |
| NFR-12 | Accessibility | Results readable without color alone; keyboard focus on controls. | Result badges include text; contrast check on badges | P1 |
| NFR-13 | Observability | Per-stage logging with timings and errors. | Each job log has stage start/end times | P0 |
| NFR-14 | Determinism | Same video \+ same skill gives same measurements. | Measurements identical across 2 runs; agent narration may vary but verdicts do not | P0 |
| NFR-15 | Robustness | Pipeline does not crash on unsuitable input. | Hard test clip yields a handled result (cannot\_assess or a clear rejection), never an unhandled error | P0 |

---

## 5\. User Stories

Format: **As a** *\[persona\]* **I want** *\[capability\]* **so that** *\[benefit\]*.   
The user stories below represent the primary interactions required for the MVP.

## **Epic 1 – Video Upload and Validation**

**US-01: Upload a squat video**

As a user, I want to upload a side-view squat video so that I can receive an assessment of my technique.

**Acceptance Criteria:**

1. The user can select a video from their device.  
2. The interface identifies the selected filename.  
3. The system validates the file against supported formats.  
4. The system checks configured file-size and duration limits.  
5. A valid video can be submitted for processing.  
6. An invalid video receives an understandable error message.  
7. The interface displays upload progress.

**Priority:** P0

**US-02: Understand recording requirements**

As a user, I want to know how to record my squat so that the system can analyze it correctly.

**Acceptance Criteria:**

1. The upload interface displays side-view recording guidance.  
2. It explains that the relevant body landmarks and barbell should remain visible.  
3. It states supported video formats.  
4. It states the configured maximum file size and duration.  
5. It explains that poor framing and occlusion may limit the assessment.

**Priority:** P0

**US-03: Understand processing status**

As a user, I want to know whether my video is being processed so that I am not left waiting without feedback.

**Acceptance Criteria:**

1. The system displays an upload state.  
2. The system displays a processing state after successful upload.  
3. Processing stages are communicated to the user.  
4. A successful analysis transitions to the results view.  
5. A failed analysis displays an error and an appropriate next step.

**Priority:** P0

---

## **Epic 2 – Computer Vision and Movement Analysis**

**US-04: View body landmark tracking**

As a user, I want to see the relevant body landmarks so that I can understand how my movement was analyzed.

**Acceptance Criteria:**

1. The system identifies the relevant visible hip, knee and ankle landmarks.  
2. It identifies the shoulder or other required torso reference points.  
3. Detected landmarks are associated with video timestamps or frames.  
4. Landmarks are displayed at their corresponding positions.  
5. Missing or low-confidence landmarks are identified rather than silently interpolated as observations.  
6. Landmark overlays follow the actual movement in the analyzed frames.

**Priority:** P0

**US-05: View barbell trajectory**

As a user, I want to see the barbell path so that I can understand how the bar moves during each repetition.

**Acceptance Criteria:**

1. The system attempts to identify the visible barbell or an appropriate tracking reference point.  
2. Its position is tracked across analyzed frames.  
3. The system generates a timestamped trajectory.  
4. The trajectory is synchronized with the source video.  
5. Tracking failures or visual obstructions are represented explicitly.  
6. The system does not fabricate missing trajectory points.

**Priority:** P0

**US-06: Understand movement measurements**

As a user, I want to view relevant movement measurements so that I can understand the basis of the assessment.

**Acceptance Criteria:**

1. The system estimates the hip angle using the torso and femur reference segments.  
2. The system estimates the knee angle using the femur and tibia reference segments.  
3. The system estimates the back angle using the torso segment and horizontal reference.  
4. Each measurement is associated with a relevant timestamp.  
5. Measurements are identified as estimates derived from image landmarks.  
6. Measurements are not displayed as reliable when the underlying landmarks are unavailable.

**Priority:** P0

---

## **Epic 3 – Squat Repetition Detection**

**US-07: Detect multiple repetitions**

As a user, I want the system to identify individual squat repetitions so that I can review my performance rep by rep.

**Acceptance Criteria:**

1. The system identifies the start and end boundaries of detected repetitions.  
2. Multiple repetitions in one recording are processed independently.  
3. Each detected repetition receives a unique identifier.  
4. Each repetition includes its start and end timestamps.  
5. A repetition is not counted solely because of arbitrary frame movement.  
6. Uncertain segmentation is flagged for review.

**Priority:** P0

**US-08: Identify the bottom position**

As a user, I want the system to identify the bottom position of each repetition so that I can inspect squat depth.

**Acceptance Criteria:**

1. The system identifies a candidate bottom position for each detected repetition.  
2. The selected frame is associated with a timestamp.  
3. The system uses the movement trajectory and available hip-position evidence.  
4. The selected frame can be viewed by the user.  
5. If a bottom position cannot be determined reliably, the system marks it as uncertain.

**Priority:** P0

---

## **Epic 4 – Video Annotation**

**US-09: View annotated video**

As a user, I want to view my squat recording with visual annotations so that I can understand the detected movement.

**Acceptance Criteria:**

1. The analyzed video is playable or the source video supports synchronized overlays.  
2. Body landmark overlays correspond to their actual frame positions.  
3. The barbell trajectory is visible.  
4. The detected repetition boundaries are represented.  
5. Bottom positions can be identified.  
6. Annotations remain synchronized with video playback.  
7. Unreliable tracking is not displayed as confirmed tracking.

**Priority:** P0

**US-10: Navigate repetitions**

As a user, I want to select individual repetitions so that I can inspect specific movement segments.

**Acceptance Criteria:**

1. The results interface displays detected repetitions.  
2. Each repetition has a timestamp or identifiable segment.  
3. Selecting a repetition navigates to its corresponding video segment.  
4. The corresponding assessment is displayed.

**Priority:** P1

---

## **Epic 5 – AI Assessment and Document-Grounded Reasoning**

**US-11: Receive a reference-based assessment**

As a user, I want my squat to be evaluated against the supplied reference so that the feedback follows defined standards.

**Acceptance Criteria:**

1. The assessment engine uses the reusable squat skill.  
2. Each assessment criterion maps to a documented source section or page.  
3. The engine receives extracted evidence from the computer vision pipeline.  
4. The engine evaluates each repetition independently where the evidence permits.  
5. It does not introduce arbitrary biomechanical thresholds as reference requirements.  
6. It distinguishes assessable and unassessable criteria.

**Priority:** P0

**US-12: Understand why a finding was generated**

As a user, I want to see the evidence behind each assessment so that I can understand and trust the result.

**Acceptance Criteria:**

1. Every finding identifies the repetition.  
2. Every finding identifies the assessed criterion.  
3. Every finding includes its reference source.  
4. Every finding includes a supporting timestamp or frame.  
5. Relevant measurements are displayed when available.  
6. The explanation is consistent with the supplied evidence.

**Priority:** P0

**US-13: Receive uncertainty-aware feedback**

As a user, I want the system to communicate uncertainty so that I am not misled by an unreliable assessment.

**Acceptance Criteria:**

1. The system supports the three required result states:  
   * Meets standard  
   * Does not meet standard  
   * Cannot assess  
2. Insufficient evidence results in cannot assess.  
3. Occluded or missing landmarks are not treated as valid observations.  
4. The system identifies the reason for uncertainty where possible.  
5. The LLM cannot invent observations or measurements.

**Priority:** P0

---

## **Epic 6 – Results and Feedback**

**US-14: View an overall assessment**

As a user, I want an overall summary so that I can quickly understand the outcome of my squat analysis.

**Acceptance Criteria:**

1. The results page displays an overall summary.  
2. Findings are grouped by criterion or repetition.  
3. Each finding has one of the three required assessment states.  
4. The summary reflects the underlying criterion-level findings.  
5. Unassessable criteria are not silently counted as successful or unsuccessful.

**Priority:** P0

**US-15: Receive actionable feedback**

As a user, I want understandable suggestions so that I know what technique aspects to review.

**Acceptance Criteria:**

1. Feedback is derived from the relevant reference criterion.  
2. Each suggestion explains the observed issue or limitation.  
3. Feedback does not extend beyond the available evidence.  
4. Recommendations are expressed in understandable language.  
5. The application does not provide medical or injury-related diagnoses.

**Priority:** P0

---

## **Epic 7 – Validation and Reliability**

**US-16: Analyze the common sample**

As an evaluator, I want to run the supplied common sample so that the submission can be compared against other candidates.

**Acceptance Criteria:**

1. The common sample is processed through the actual analysis pipeline.  
2. Landmark placement is reviewed.  
3. Barbell trajectory is reviewed.  
4. Repetition detection is reviewed.  
5. Assessment findings are checked against the supplied reference.  
6. Any inaccessible sample or substitute is documented.

**Priority:** P0

**US-17: Handle a difficult or unsuitable video**

As an evaluator, I want to see how the application handles difficult recordings so that its limitations can be evaluated.

**Acceptance Criteria:**

1. At least one additional difficult or unsuitable recording is tested.  
2. The recording is processed or rejected with a documented reason.  
3. Landmark placement is inspected.  
4. Bar tracking is inspected.  
5. Unassessable findings are recorded where appropriate.  
6. Failures and limitations are documented.

**Priority:** P0

---

## 6\. Acceptance Criteria

The following conditions define whether the MVP can be considered functionally complete.

| ID | Acceptance Condition | Verification Method |
| ----- | ----- | ----- |
| AC-01 | A new video can be uploaded | Manual upload test |
| AC-02 | Invalid files are rejected with an explanation | Invalid-format test |
| AC-03 | Upload and processing status are visible | UI verification |
| AC-04 | Relevant landmarks are detected and tracked | Frame-by-frame inspection |
| AC-05 | Barbell trajectory is generated | Overlay inspection |
| AC-06 | Multiple repetitions are segmented | Compare with manual rep count |
| AC-07 | Bottom positions are identified | Compare with manually selected frames |
| AC-08 | Video annotations are synchronized | Playback inspection |
| AC-09 | Assessments use the document-derived skill | Source traceability review |
| AC-10 | Each finding has an evidence reference | Results inspection |
| AC-11 | The three assessment states are supported | Test each state |
| AC-12 | Insufficient evidence is handled explicitly | Occlusion/poor-framing test |
| AC-13 | Feedback is grounded in the reference | Manual assessment review |
| AC-14 | Common sample has been tested | Validation report |
| AC-15 | Difficult or unsuitable video has been tested | Validation report |
| AC-16 | Mocked components and manual steps are disclosed | Build-note review |

**MVP completion rule:** All P0 requirements must either be implemented and verified or explicitly reported as incomplete. A mocked feature cannot be represented as an implemented feature.

---

## 7\. Detailed Feature Specifications

### 7.1 F1, Document-derived skill

**Purpose:** Convert the reference into data the agent must use, with citations. \[A p.2\]

**Format (proposed):** one YAML/JSON file plus a short README. Illustrative entry (values are examples of structure; the actual content comes from the extraction task):

```
- id: SQ-DEPTH
  name: Squat depth
  source:
    reference_pages: [2, 15]        # reference numbering (1-35)
    section: "Figure 2-1; 'Squat Depth - Safety and Importance'"
  statement: "Hips drop below level with the top of the patellas."   # paraphrase
  assessability: assessable
  assessability_reason: "Hip and knee points are visible in a side view."
  measurements: [hip_vs_patella_top_vertical]
  evaluation_mode: threshold
  tolerance: { value: 0, unit: "below", tolerance_source: document, source_pages: [2, 15] }
  approximation_notes: "Pose hip joint approximates the crease apex; knee point approximates patella top."
  feedback_hint: "Reference attributes shallow depth to knees not shoved out, not looking down, stance, or not committing to depth [Ref p.35]."
```

**Evaluation modes**

| Mode | Meaning | Default verdict behavior |
| :---- | :---- | :---- |
| threshold | The reference gives a categorical or numeric rule | Deterministic verdict from measurement \+ uncertainty |
| report\_only | The reference describes a qualitative target without a tolerance | Report the measurement; verdict cannot\_assess (reason: no tolerance) until a tolerance with tolerance\_source is added |
| proxy | Criterion can only be approximated indirectly | Report proxy; verdict cannot\_assess unless a tolerance is added; always labelled proxy |
| not\_assessable | Not observable from a side view | cannot\_assess with reason |

**Initial criterion set for the skill** (extraction task decides final wording)

| ID | Criterion | Ref pages | Class | Mode |
| :---- | :---- | :---- | :---- | :---- |
| SQ-DEPTH | Hips below top of patellas | 2, 15, 17 | assessable (approx.) | threshold |
| SQ-BAR-PATH | Bar travels in a vertical line | 6, 7, 11 | assessable | report\_only |
| SQ-BAR-MIDFOOT | Bar over midfoot through the range of motion | 8, 10, 11, 12 | assessable (midfoot estimated) | report\_only |
| SQ-BACK-ANGLE | Torso-to-floor angle; inclined, not vertical, not horizontal; "about 45°" at the unloaded bottom | 9, 11, 22, 33, 35 | assessable | report\_only |
| SQ-HIP-KNEE-ANGLE | Hip and knee angles as diagnostic angles | 9, 11 | assessable | report\_only (measurement display) |
| SQ-KNEE-FORE-AFT | Knees "just a little" forward of the toes at the bottom; knees back vs. partial squat | 17, 22 | assessable (approx.) | report\_only |
| SQ-HIP-DRIVE | Drive hips up, not forward; do not lift chest instead of driving hips | 22, 23, 35 | proxy\_only | proxy |
| SQ-GAZE | Eyes down at floor point 4-5 ft ahead; not looking up | 23, 24, 26, 32 | not\_assessable\_side\_view (head-tilt proxy P2) | not\_assessable |
| SQ-BAR-PLACEMENT | Bar just below spine of scapula | 13, 29, 35 | not\_assessable\_side\_view | not\_assessable |
| SQ-STANCE | Heels about shoulder width; toes out about 30° | 14, 19, 20, 32 | not\_assessable\_side\_view | not\_assessable |
| SQ-KNEE-TRACK | Knees parallel to feet / shoved out | 14, 22, 33 | not\_assessable\_side\_view (frontal-plane) | not\_assessable |
| SQ-GRIP-WRIST | Thumbs on top, straight wrists | 27, 28, 29 | not\_assessable\_side\_view | not\_assessable |
| SQ-RACK-SETUP | Rack height at mid-sternum; unrack with both feet under the bar | 26, 27, 31 | not\_assessable\_side\_view | not\_assessable |
| SQ-RACKING | Step forward to rack; never rack by stepping backward | 30 | proxy\_only (only if set end is in frame) | proxy (P2) |

**Notes:** report\_only is the honest default for qualitative rules. "About 45 degrees" \[Ref p.22\] is stored as reference\_value\_context (descriptive, unloaded bottom position) and shown next to the measurement, but is not a tolerance.

### 7.2 F2, Evidence data (contract between vision and assessment)

Per-rep evidence object (names illustrative; finalized in the technical documents):

```json
{
  "rep": 1,
  "start_frame": 0, "bottom_frame": 0, "end_frame": 0,
  "timestamps_s": { "start": 0.0, "bottom": 0.0, "end": 0.0 },
  "measurements": {
    "hip_vs_patella_top_vertical": { "value_px": 0, "value_norm": 0, "uncertainty_norm": 0, "frame": 0, "inputs": {"hip": "observed", "knee": "observed"} },
    "back_angle_deg_at_bottom": { "value": 0, "uncertainty": 0, "frame": 0, "inputs": {"shoulder": "observed", "hip": "estimated"} },
    "bar_offset_from_midfoot_foot_lengths": { "bottom": 0, "max_abs_during_rep": 0, "uncertainty": 0, "bar_track_confidence": 0 }
  },
  "quality": { "landmark_confidence_min": 0, "occlusion_intervals": [], "bar_gaps": [] }
}
```

Null values carry a reason. The agent receives **only** this evidence and the skill (MVP); keyframe images are P2.

### 7.3 F3, Assessment logic

1. **Deterministic stage** evaluates each criterion with threshold mode: verdict from measurement, tolerance, and uncertainty (§12.3).  
2. **Agent stage** writes explanation, actionable feedback and uncertainty text for every finding, and the overall summary, constrained to the skill and the deterministic verdicts.  
3. **Validator stage** checks schema, citations, numbers and verdict consistency (§12.4); falls back to templates on repeated failure.

### 7.4 F4, Results page layout (functional, not visual design)

1. Annotated video with legend and timeline of reps.  
2. Overall summary.  
3. Findings by rep (accordion), with evidence links.  
4. Capability map.  
5. "What to do next" and recording tips.  
6. "How this was analyzed" (disclosures, approximations, parameters, limitations).

---

## 8\. Upload and Processing Requirements

### 8.1 Supported input **\[PROPOSED\]** (resolves D01 Q8; configurable)

| Item | Starting value | Rationale |
| :---- | :---- | :---- |
| Formats | MP4, MOV, WebM (H.264/H.265/VP8/VP9 as decodable by the processing library) | Common phone/browser outputs |
| Max duration | 60 s | A multi-rep set fits; limits cost and time |
| Max file size | 100 MB | Hosting and upload practicality |
| Min resolution | 480 px on the short side | Landmark visibility |
| Frame rate | Accept 24-60 fps; analyze at native rate up to 30 fps | Cost control; timestamps preserved |
| Audio | Ignored | Not needed |

### 8.2 Recording requirements shown in the UI **\[PROPOSED\]**

Camera at the lifter's side, perpendicular to the direction the lifter faces; camera static (tripod or fixed); entire body, feet and bar visible throughout; roughly hip-to-mid-height camera placement; one lifter in frame; adequate lighting and contrast against background; no tight cropping; include several full reps. (Camera height and distance are not specified by the assignment or reference; wording avoids numbers.)

### 8.3 Server-side validation

Container and codec readable; duration within limit; resolution above minimum; ≥ 1 decodable video stream; frame count \> 0; file size within limit; orientation metadata read.

### 8.4 Job states and stages

UPLOADING → VALIDATING → NORMALIZING → TRACKING\_BODY → TRACKING\_BAR → DETECTING\_REPS → MEASURING → ASSESSING → COMPLETE with terminal states COMPLETE\_WITH\_WARNINGS and FAILED(stage, reason). Each state has a user-facing label and an elapsed timer.

### 8.5 Processing contract

- Job produces: normalized video, landmark file, bar track file, rep list, evidence file, findings file, log.  
- Intermediate files are inspectable (for the review demo, supports "investigate an incorrect result" \[A p.3\]).

---

## 9\. Computer Vision Requirements

### 9.1 Landmarks

| Need | Required points (working side) | Used for |
| :---- | :---- | :---- |
| Depth | hip, knee | Hip vs. patella top (Fig 2-1) \[Ref p.2\] |
| Back angle | shoulder, hip | Torso plane vs. floor \[Ref p.9, p.11\] |
| Hip angle | shoulder, hip, knee | Femur vs. torso plane |
| Knee angle | hip, knee, ankle | Femur vs. tibia |
| Midfoot | heel, toe | Midfoot estimate \[Ref p.8\] |
| Knee fore-aft | knee, toe/ankle | Knee relative to toes \[Ref p.22\] |
| Rep detection | hip (vertical position), knee, ankle for scale | Rep segmentation |
| Optional | ear/nose | Head-tilt proxy (P2) |

### 9.2 Approximations that must be disclosed

| Reference landmark | What we can measure | Disclosure |
| :---- | :---- | :---- |
| Hip joint "apex in the crease of the shorts" \[Ref p.2\] | Pose-model hip joint point | May differ from the crease apex; bias unquantified  |
| "Top of the patella" \[Ref p.2\] | Pose-model knee point (approximately joint center), possibly with a fixed offset | the pose model has no patella-top point; whether and how to offset the knee point is undecided and must be validated visually on the sample |
| Plane of the torso \[Ref p.11\] | Line from hip to shoulder (or hip to a mid-torso point) | Spine curvature is not captured; the reference itself treats the torso as a rigid plane \[Ref p.11\] |
| Midfoot \[Ref p.8\] | Midpoint of heel and toe landmarks | Shoe sole length differs from heel-toe landmark span |
| Floor horizontal \[Ref p.11\] | Image horizontal (camera assumed level) | Camera tilt biases back angle; tilt is a quality flag |

### 9.3 Observed vs. estimated (FR-CV-05)

- observed: model confidence ≥ cutoff.  
- estimated: interpolated across a short gap, derived from other landmarks, or retained below cutoff for continuity.  
- Measurements inherit the weakest status of their inputs; any estimated input widens the uncertainty and is stated in the finding.

### 9.4 Bar tracking requirements

- Track a bar-related point that is visible from the side: the plate or bar end, or the bar-on-back point near the shoulder. The method is selected in the architecture document; requirement here is the output (point per frame, confidence, gaps).  
- Plate center is a stable proxy for **vertical bar path**; bar over midfoot is measured on the same point projected on the horizontal axis.  
- Track must be reacquired or flagged after occlusion; no silent re-lock to another object.

### 9.5 Engineering parameters **\[PROPOSED\]** (configuration; starting values to be calibrated on the sample; not document thresholds)

| Parameter | Starting value | Purpose |
| :---- | :---- | :---- |
| landmark\_conf\_cutoff | 0.5 | observed vs. estimated |
| max\_interp\_gap\_frames | 5 | Longest gap that may be interpolated (shown as estimated) |
| occlusion\_min\_frames | 5 | Consecutive low-confidence frames that count as occlusion |
| smoothing | low-pass filter with window chosen so bottom-frame shift ≤ 1 frame | Jitter reduction |
| min\_rep\_hip\_travel\_frac | 0.15 of standing hip-to-ankle vertical distance | Reject jitter as a rep |
| bar\_conf\_cutoff | 0.5 | Bar track reliability |
| max\_bar\_gap\_frames | 5 | Longest bar gap bridged (as estimated) |
| uncertainty\_floor\_norm | 0.02 of body scale | Minimum uncertainty on vertical comparisons |

---

## 10\. Repetition Detection Requirements

### 10.1 Signal

Use the vertical trajectory of the hip (and cross-check with knee flexion) after smoothing. Normalize by body scale.

### 10.2 Definitions **\[PROPOSED\]**

- **Rep:** a descent followed by an ascent in which hip vertical travel ≥ min\_rep\_hip\_travel\_frac.  
- **Start:** last stable standing frame before descent.  
- **Bottom:** frame of maximum hip depth (lowest hip point) within the rep; if a flat bottom, the midpoint of the flat interval, plus the interval reported.  
- **End:** first stable standing frame after ascent.  
- The reference notes a slight "bounce" at the bottom from the stretch reflex \[Ref p.3, p.16\]; bounce must not split a rep into two (min descent/ascent travel and a minimum inter-bottom spacing apply).

### 10.3 Handling

| Situation | Behavior |
| :---- | :---- |
| Shallow rep | Counted; judged by the depth criterion |
| Unrack / walk-out movement | Excluded if movement pattern matches (no descent beyond a minimum); else flagged |
| Partial rep at video start/end (cut off) | Counted as "incomplete", not assessed for depth; reason stated |
| Pauses at the top | Do not create reps |
| 0 reps | FR-RP-06 message |
| Very many reps (\> max) | Truncate to max with a notice (FR-RP-08) |

### 10.4 Per-rep measurements (frame indicated)

| Measurement | Frame(s) | Used by |
| :---- | :---- | :---- |
| Hip point vs. patella-top (knee) point, vertical, normalized | Bottom | SQ-DEPTH |
| Back angle (torso vs. horizontal) | Start (standing, with bar), bottom, and mid-ascent | SQ-BACK-ANGLE, SQ-HIP-DRIVE proxy |
| Hip angle, knee angle | Bottom | SQ-HIP-KNEE-ANGLE |
| Bar horizontal offset from midfoot, in foot lengths | Bottom; max absolute offset over rep | SQ-BAR-MIDFOOT |
| Bar horizontal deviation range over rep | Whole rep | SQ-BAR-PATH |
| Knee-minus-toe horizontal position | Bottom | SQ-KNEE-FORE-AFT |
| Hip vs. shoulder vertical rise over first part of ascent (proxy) | Ascent | SQ-HIP-DRIVE (P2) |
| Rep duration, descent/ascent durations | Whole rep | Context (no standard) |

---

## 11\. Video Annotation Requirements

| Element | Style | Behavior |
| :---- | :---- | :---- |
| Landmarks | Dots; solid \= observed, hollow/dashed \= estimated | Hidden or greyed below cutoff |
| Skeleton segments | Lines between working-side points | Drawn only when both ends are present |
| Bar point and trail | Dot \+ trail since rep start | Dashed/absent over gaps; "bar not tracked" badge |
| Rep markers | Timeline ticks and in-video label ("Rep 2") | Clickable |
| Bottom marker | Distinct marker on timeline and at the bottom frame | Auto-pause optional |
| Depth reference (bottom frame) | Horizontal line through the knee/patella-top point, hip marker, labelled "approximate" | Shown at the bottom frame and when viewing the depth finding |
| Midfoot line | Vertical line through the midfoot estimate with the bar offset | P1 |
| Legend | Observed/estimated/bar/depth reference | Always visible |

**Technical requirements**

- Overlay data are stored per frame with **video timestamps**, not frame counts alone, so variable frame rate does not desync (FR-PR-03).  
- Overlay uses the display video size; coordinates normalized to \[0,1\] and scaled at draw time so resizing and fullscreen stay aligned.  
- Playback controls: play/pause, seek, speed, frame step (P1).

---

## 12\. AI Assessment Requirements

### 12.1 Inputs and constraints

- Agent input: skill (criteria, citations, classes), per-rep evidence, quality flags, deterministic verdicts.  
- Agent output: JSON that conforms to the findings schema (§13.1) plus the overall summary.  
- The agent has no web access and no other knowledge source requirement; instructions forbid generic squat advice not tied to a criterion. \[A p.1\]

### 12.2 Result semantics

| Result | Use when |
| :---- | :---- |
| meets\_standard | Criterion is assessable, a tolerance exists in the skill, inputs are sufficiently reliable, and margin exceeds uncertainty in the favorable direction |
| does\_not\_meet\_standard | Same, with the margin exceeding uncertainty in the unfavorable direction |
| cannot\_assess | Criterion not assessable from side view; no tolerance in the document; inputs low confidence or occluded; borderline within uncertainty; rep incomplete; bar not tracked (for bar criteria) |

Every cannot\_assess finding states **which** of these reasons applies, and whether the limitation is the **video** or the **document**. \[A p.2\]

### 12.3 Depth verdict (deterministic; source rule from reference)

Let d \= normalized vertical offset of the hip point below the knee/patella-top point at the bottom frame (positive when the hip is lower), u \= uncertainty.

- d \> \+u → meets\_standard.  
- d \< −u → does\_not\_meet\_standard.  
- otherwise → cannot\_assess (borderline).  
- Any input estimated or below cutoff at the bottom window → cannot\_assess.

The *rule* ("hips below level with the top of the patellas") is from the document \[Ref p.2, p.15\]. The *uncertainty handling* and the landmark approximations are engineering decisions and are labelled as such in the finding.

### 12.4 Validator rules

| ID | Rule |
| :---- | :---- |
| V1 | JSON schema valid; all required fields present |
| V2 | Criterion ID ∈ skill; reference pages ⊆ that criterion's source.reference\_pages |
| V3 | Result ∈ allowed enum; equals the deterministic verdict where one exists |
| V4 | not\_assessable criteria ⇒ cannot\_assess |
| V5 | Evidence frame/timestamp exists in the rep's frame range |
| V6 | Numbers quoted in text appear in evidence/skill (P1) |
| V7 | No phrase that presents an engineering parameter as "the document requires" (pattern check) |
| V8 | Uncertainty text non-empty for every finding |

### 12.5 Feedback grounding

Actionable feedback must derive from the criterion's feedback\_hint or the reference's own causal statements, for example shallow depth being associated with knees not shoved out, not looking down, stance, or not committing to depth \[Ref p.35\]; rack/bar placement leading to vertical back angle \[Ref p.18, p.35\]. Feedback that cannot be traced to the skill is not allowed.

### 12.6 Safety of language

No medical diagnosis, injury prediction or load prescriptions. The reference's injury-related claims \[Ref p.18-p.20\] are not restated as app claims (D01 R13).

---

## 13\. Results and Feedback Requirements

### 13.1 Finding schema

```json
{
  "rep": 2,
  "criterion_id": "SQ-DEPTH",
  "criterion_name": "Squat depth",
  "source": { "reference_pages": [2, 15], "section": "Figure 2-1; Squat Depth" },
  "result": "does_not_meet_standard",
  "evidence": { "timestamp_s": 0.0, "frame": 0, "measurement": { "name": "hip_vs_patella_top", "value": 0, "unit": "normalized", "status": "observed" } },
  "explanation": "...",
  "feedback": "...",
  "uncertainty": "...",
  "cannot_assess_reason": null,
  "limitation_source": null
}
```

(cannot\_assess\_reason ∈ {video\_quality, occlusion, bar\_untracked, borderline, no\_tolerance\_in\_document, not\_side\_view\_observable, incomplete\_rep}; limitation\_source ∈ {video, document}.)

### 13.2 Summary content

1. Reps detected, and any reps excluded or incomplete.  
2. For each assessed criterion: counts by result across reps.  
3. Key observations (what failed, which reps).  
4. Not assessed: by reason.  
5. Next steps and recording tips.  
6. Statement of the skill version and the approximations used.

### 13.3 Language

Plain, concrete, non-technical; no jargon without a gloss (for example "back angle: how far your torso leans compared with the floor").

---

## 14\. Error Handling

| ID | Condition | Detection | User message (intent) | System behavior | Pri |
| :---- | :---- | :---- | :---- | :---- | :---- |
| ERR-01 | Unsupported format | Client \+ server | "This file type isn't supported. Use MP4, MOV or WebM." | Reject before processing | P0 |
| ERR-02 | File too large / too long | Client \+ server | State the limit and actual value | Reject | P0 |
| ERR-03 | Corrupt/unreadable video | Decode failure | "We couldn't read this video. Try re-exporting it." | Fail job at VALIDATING | P0 |
| ERR-04 | Upload interrupted | Network error | "Upload was interrupted. Try again." | Allow retry | P0 |
| ERR-05 | No person detected | Pose returns none in ≥ X% of frames | "We couldn't find a person. Make sure you're fully in frame." | Fail or warn | P0 |
| ERR-06 | Person partially out of frame | Low visibility of required landmarks | Name missing body part | Continue with cannot\_assess where needed | P0 |
| ERR-07 | Non-side view | Pre-check on shoulder/hip lateral spread | "This doesn't look like a side view." | Warn (P1); criteria affected flagged | P1 |
| ERR-08 | No reps detected | Rep detector | "We didn't find any squats." | No findings | P0 |
| ERR-09 | Bar not found | Bar tracker | "We couldn't track the bar." | Bar criteria cannot\_assess | P0 |
| ERR-10 | Pose model unavailable | Exception | "Analysis is temporarily unavailable." | Fail at TRACKING\_BODY; log | P0 |
| ERR-11 | Agent timeout / bad output | Timeout / validator | Show findings with template text; marker "AI explanation unavailable" | Fallback (FR-AS-09) | P0 |
| ERR-12 | Skill invalid | Load validation | Dev-facing error naming criterion | App refuses to analyze | P0 |
| ERR-13 | Processing exceeds time limit | Timeout | "This took too long. Try a shorter clip." | Fail job | P1 |
| ERR-14 | Browser cannot play the video | Playback error | Offer processed copy | Serve normalized H.264 | P1 |

All errors: user-readable, stage-named, one suggested next action, no stack traces; full detail in logs.

---

## 15\. Edge Cases

| \# | Edge case | Expected handling |
| :---- | :---- | :---- |
| EC-01 | Portrait-orientation phone video with rotation metadata | Apply rotation; overlays align (test required) |
| EC-02 | Variable frame rate | Timestamp-based overlay (FR-PR-03) |
| EC-03 | Lifter facing left vs. right | Working-side auto-selection; angle sign conventions normalized |
| EC-04 | Camera not perfectly perpendicular | Warn if detected; measurements carry increased uncertainty; documented limitation |
| EC-05 | Camera moves/pans | Detect large background shift (P1) or document limitation; flag affected measurements |
| EC-06 | Another person (spotter) in frame | Select the main lifter (largest, central, bar-bearing); warn if ambiguous |
| EC-07 | Plates or clothing hide hip/knee | Occlusion handling; cannot\_assess for depth if inputs unreliable |
| EC-08 | Loose clothing hides the hip crease | Disclosed approximation; widened uncertainty |
| EC-09 | Low light, motion blur | Confidence falls; verdicts withheld |
| EC-10 | Squat style differs from the standard (high-bar, front squat) | Assess against the supplied low-bar standard; bar-placement criterion cannot\_assess; note that the reference treats other styles as less preferred \[Ref p.12-p.14, p.16\] |
| EC-11 | Bottom position near the depth borderline | cannot\_assess (borderline) rather than a coin-flip |
| EC-12 | Rep begins before video start or ends after video end | Mark incomplete |
| EC-13 | Multiple sets with rest between | Segment by standing intervals; report reps in order |
| EC-14 | Bar not visible (cropped plate) | Bar criteria cannot\_assess |
| EC-15 | Bounce at the bottom | Single rep; bottom frame defined by lowest hip |
| EC-16 | Step-back and walk-out visible | Not counted as reps (P1); otherwise flagged |
| EC-17 | Very short clip (1 rep) | Process normally; summary notes limited evidence |
| EC-18 | Skill edited mid-session | New job uses new skill version; old results retain their version |
| EC-19 | Agent returns extra criteria | Validator drops/rejects; fallback |
| EC-20 | Reviewer supplies a changed document rule at review time | Edit skill file, re-run; see AC-103 |

---

## 16\. MVP Scope and Prioritization

### 16.1 P0, must ship (MVP)

- Skill file with citations and assessability classes (E1).  
- Upload with requirements panel, progress, validation (E2).  
- Async processing with stage status and error messages (E3).  
- Landmarks with confidence and observed/estimated (E4).  
- Bar tracking with confidence and gap flags (E5).  
- Rep detection and per-rep measurements (E6).  
- Synchronized overlay playback and rep/finding navigation (E7).  
- Deterministic evaluators plus agent narration plus validator (E8).  
- Summary, findings, capability map, disclosures (E9, E10).  
- Verification evidence on the common sample and a hard clip (E10).

### 16.2 P1, if time remains

Pre-check for unsuitable video; sample shortcut; skill inspect view; midfoot line overlay; confidence badges; "fix this first"; value checks on numbers in feedback; browser polish; frame stepping.

### 16.3 P2, future or stretch

Annotated MP4 export; JSON/PDF export; manual bar-point correction; head-tilt proxy; hip-drive proxy; racking-direction check; retention automation; keyframe images to the agent; front-view companion video.

### 16.4 Trade-offs recorded

| Decision | Trade-off |
| :---- | :---- |
| Overlay instead of rendered video (MVP) | Faster and more flexible; no downloadable video until P2 |
| report\_only default for qualitative criteria | Honest, but yields few hard verdicts; maximizes defensibility and enables the live rule-edit demo |
| Deterministic verdicts plus agent narration | Verdicts are reproducible; agent adds explanation, not judgment |
| Side view only | Stance, toe-out, knee tracking, grip are reported as not assessable |

---

## 17\. Agile Backlog

The backlog is organized into epics, user stories and implementation tasks.

The implementation tasks are proposed work items. They are not claims that the work has already been completed.

## **Epic E01 – Product Interface and Video Upload**

**Objective:** Allow users to submit a valid squat recording.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T01 | Create application landing/upload screen | US-01 | P0 |
| T02 | Implement video file selection | US-01 | P0 |
| T03 | Implement format validation | US-01 | P0 |
| T04 | Implement file-size and duration checks | US-01, US-02 | P0 |
| T05 | Display recording instructions | US-02 | P0 |
| T06 | Implement upload progress | US-01, US-03 | P0 |
| T07 | Implement upload error states | US-03 | P0 |

## **Epic E02 – Video Processing Pipeline**

**Objective:** Convert uploaded videos into analysis-ready frames.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T08 | Implement video decoding | US-03 | P0 |
| T09 | Extract video metadata | US-03 | P0 |
| T10 | Implement frame extraction | US-03 | P0 |
| T11 | Generate frame timestamps | US-04, US-05 | P0 |
| T12 | Maintain original video/frame mapping | US-09 | P0 |
| T13 | Implement processing status updates | US-03 | P0 |
| T14 | Implement processing failure handling | US-03 | P0 |

## **Epic E03 – Computer Vision**

**Objective:** Extract movement evidence from the video.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T15 | Integrate pretrained pose-estimation model | US-04 | P0 |
| T16 | Extract relevant body landmarks | US-04 | P0 |
| T17 | Track landmarks across frames | US-04 | P0 |
| T18 | Capture landmark confidence/visibility | US-04 | P0 |
| T19 | Estimate hip angle | US-06 | P0 |
| T20 | Estimate knee angle | US-06 | P0 |
| T21 | Estimate back angle | US-06 | P0 |
| T22 | Implement barbell detection/tracking | US-05 | P0 |
| T23 | Generate barbell trajectory data | US-05 | P0 |
| T24 | Handle missing and unreliable tracking | US-04, US-05 | P0 |

## **Epic E04 – Repetition and Bottom Detection**

**Objective:** Segment squat movement into individual repetitions.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T25 | Analyze temporal landmark movement | US-07 | P0 |
| T26 | Define movement-state detection logic | US-07 | P0 |
| T27 | Identify repetition start and end | US-07 | P0 |
| T28 | Identify bottom-position candidates | US-08 | P0 |
| T29 | Generate repetition metadata | US-07, US-08 | P0 |
| T30 | Handle incomplete repetitions | US-07 | P0 |
| T31 | Validate segmentation against sample videos | US-16, US-17 | P0 |

## **Epic E05 – Annotation and Visualization**

**Objective:** Present movement evidence visually.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T32 | Implement video player | US-09 | P0 |
| T33 | Render body landmarks | US-09 | P0 |
| T34 | Render skeleton connections | US-09 | P0 |
| T35 | Render barbell tracking marker | US-09 | P0 |
| T36 | Render barbell trajectory | US-09 | P0 |
| T37 | Mark repetition boundaries | US-09 | P0 |
| T38 | Highlight bottom positions | US-09 | P0 |
| T39 | Synchronize overlays with playback | US-09 | P0 |
| T40 | Add repetition navigation | US-10 | P1 |
| T41 | Add annotation toggles | US-09 | P1 |

## **Epic E06 – Assessment Skill and AI Integration**

**Objective:** Evaluate extracted evidence against the supplied squat reference.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T42 | Extract assessment criteria from reference | US-11 | P0 |
| T43 | Create reusable assessment skill | US-11 | P0 |
| T44 | Attach source references to criteria | US-11 | P0 |
| T45 | Define assessment input schema | US-11 | P0 |
| T46 | Define assessment output schema | US-11, US-12 | P0 |
| T47 | Integrate selected LLM | US-11 | P0 |
| T48 | Pass structured CV evidence to LLM | US-11 | P0 |
| T49 | Implement three assessment states | US-13 | P0 |
| T50 | Implement evidence-grounding validation | US-12, US-13 | P0 |
| T51 | Handle insufficient evidence | US-13 | P0 |
| T52 | Validate structured model output | US-11, US-13 | P0 |

## **Epic E07 – Results and Feedback**

**Objective:** Present useful findings to the user.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T53 | Create results page | US-14 | P0 |
| T54 | Display overall assessment summary | US-14 | P0 |
| T55 | Display criterion-level findings | US-12 | P0 |
| T56 | Display repetition-level results | US-14 | P0 |
| T57 | Display timestamps and source references | US-12 | P0 |
| T58 | Display actionable feedback | US-15 | P0 |
| T59 | Display uncertainty and limitations | US-13, US-14 | P0 |
| T60 | Add detailed measurement display | US-06 | P1 |

## **Epic E08 – Testing and Validation**

**Objective:** Verify that the product works and its conclusions are defensible.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T61 | Test valid video upload | US-01 | P0 |
| T62 | Test invalid file handling | US-01 | P0 |
| T63 | Test landmark placement | US-04 | P0 |
| T64 | Test barbell trajectory | US-05 | P0 |
| T65 | Compare detected reps with manual count | US-07 | P0 |
| T66 | Verify bottom-position frames | US-08 | P0 |
| T67 | Verify annotation synchronization | US-09 | P0 |
| T68 | Verify assessment source grounding | US-11 | P0 |
| T69 | Verify uncertainty handling | US-13 | P0 |
| T70 | Run common sample | US-16 | P0 |
| T71 | Run difficult/unsuitable video | US-17 | P0 |
| T72 | Document failures and limitations | US-16, US-17 | P0 |

## **Epic E09 – Submission Readiness**

**Objective:** Prepare the application for evaluation and demonstration.

| Task ID | Implementation Task | Related Story | Priority |
| ----- | ----- | ----- | ----- |
| T73 | Finalize application setup instructions | US-16 | P0 |
| T74 | Document environment variable names | US-16 | P0 |
| T75 | Document architecture and model choices | US-16 | P0 |
| T76 | Record actual implementation time | US-16 | P0 |
| T77 | Estimate build and per-video costs | US-16 | P0 |
| T78 | Record AI tool usage and human verification | US-16 | P0 |
| T79 | Prepare working application link or reproducible local launch | US-16 | P0 |
| T80 | Prepare 15-minute walkthrough | US-16 | P0 |

---

# 18\. Definition of Done

A P0 user story is considered complete only when:

1. Its underlying functionality has been implemented.  
2. Its acceptance criteria have been tested.  
3. The expected output has been inspected.  
4. Errors and limitations have been documented.  
5. It has been integrated into the end-to-end user journey.  
6. No mocked functionality is presented as completed automation.

## **End-to-End MVP Definition of Done**

The product is ready for submission when:

* A user can upload a new supported squat video.  
* The application validates the recording.  
* Processing status is visible.  
* The system extracts and tracks relevant landmarks.  
* The barbell trajectory is generated.  
* Individual repetitions and bottom positions are identified.  
* The video can be reviewed with synchronized annotations.  
* The assessment skill is actually used.  
* Each finding includes its criterion and source reference.  
* Findings contain supporting video evidence.  
* The three required assessment states are supported.  
* Feedback is understandable and evidence-grounded.  
* Common and difficult sample results have been inspected.  
* Known limitations and mocked components are disclosed.

---

# 19\. Dependencies and Open Decisions

The following decisions are intentionally deferred to technical architecture and AI design.

| ID | Open Decision | Required Resolution |
| ----- | ----- | ----- |
| OQ-01 | Pose-estimation model | Compare pretrained alternatives |
| OQ-02 | Barbell detection approach | Select detection/tracking strategy |
| OQ-03 | Frame sampling strategy | Determine processing approach |
| OQ-04 | Rep detection algorithm | Define movement-state logic |
| OQ-05 | Bottom-position algorithm | Define landmark-based approach |
| OQ-06 | Video annotation approach | Choose rendered video or synchronized overlays |
| OQ-07 | LLM provider | Compare capability, latency and cost |
| OQ-08 | Assessment skill format | Define reusable rule structure |
| OQ-09 | Video limits | Finalize supported formats, duration and size |
| OQ-10 | Confidence handling | Define uncertainty representation |
| OQ-11 | Deployment approach | Select simplest reproducible deployment |
| OQ-12 | Temporary video storage | Define retention and cleanup behaviour |

---

*End of Document 02\.*