# DOCUMENT 03: AI Features and Responsible AI
**Project:** Novulis, AI-Powered Barbell Squat Analysis
**Phase:** 1, Product Discovery, Documentation and Technical Planning
**Depends on:** Document 01 (Discovery), Document 02 (PRD and Backlog)
**Status:** Draft v1 (documentation only; no implementation)

---

## 0. Conventions and Ground Rules

### 0.1 Citations and labels
- `[A p.N]` = assignment instructions (combined PDF pages 1-3). `[Ref p.N]` = squat reference, reference pages 1-35 (combined PDF pages 4-38; `Ref p.N` = combined page `N+3`).
- **[REF]** statement taken from the reference. **[PROPOSED]** our engineering or product decision. **[ASSUMPTION]** held until disproved. **[OPEN]** unresolved; must be decided or measured, not guessed.

### 0.2 The three non-negotiable rules of this document
1. **Computer vision (CV) generates measurable visual evidence.** Nothing else in the system is allowed to claim what the video shows.
2. **The LLM interprets that evidence against the document-derived standards.** It does not see the video (MVP), does not produce measurements, landmark positions or observations, and does not decide verdicts that a document rule decides deterministically.
3. **No generic fitness knowledge becomes a document-backed rule.** If the reference does not say it, the system may not present it as the standard. Engineering parameters and product notices are labelled as such and are never cited as reference pages.

### 0.3 Corrections to earlier documents
This document extends the criterion list in Document 02 §7.1 (adds `SQ-SPINE-POSITION`, `SQ-CHEST-ELBOWS`, `SQ-UNRACK-WALKOUT`, `SQ-PROTOCOL`). The criterion-level table in §8.2 is now the canonical list; the skill file must be generated from it.

---

## 1. AI System Overview

### 1.1 What "AI" means in this product
The product contains **two different kinds of AI plus two deterministic layers**. They are kept separate on purpose, because they fail in different ways.

| Layer | Type | Responsibility | May produce | Must never produce |
|---|---|---|---|---|
| **L1 Perception (CV)** | Pretrained pose model + classical CV tracking | Turn pixels into measurable evidence: landmarks, bar track, reps, bottom frames, angles, offsets, quality flags | Coordinates, confidences, observed/estimated labels, measurements with uncertainty | Verdicts, advice, references to the standard |
| **L2 Rule evaluation** | Deterministic code | Apply skill rules to evidence; decide `meets` / `does_not_meet` / `cannot_assess` where the document supports a rule | Verdicts, reason codes | New rules, new thresholds |
| **L3 Interpretation (LLM)** | Language model | Explain each finding in plain language, tie feedback to the skill's cited statements, state uncertainty, write the overall summary | Text grounded in evidence IDs and skill entries | Measurements, landmark positions, observations of the video, verdict changes, new criteria, page numbers not in the skill |
| **L4 Guard** | Deterministic validator | Check that L3 output is schema-valid, cites only skill content, quotes only numbers present in evidence, and does not contradict L2 | Accept / reject / fallback | n/a |

### 1.2 Why the separation matters
- The assignment requires that "the document must drive the assessment; generic squat advice from a model is not enough" and that "an unassessable result is preferable to invented precision." [A p.1, p.2]
- A language model that is shown a video or a picture will readily "see" things (knees caving, rounded back) that no measurement supports. Keeping it blind to pixels and fed only with evidence objects removes that failure mode at the source.
- Deterministic verdicts make results reproducible and let a reviewer change a rule and see the effect (live-review scenario [A p.3]).

### 1.3 Architecture at a glance

```mermaid
flowchart LR
    V[Uploaded video] --> N[Normalize<br/>FFmpeg]
    N --> P[Pose estimation<br/>landmarks + confidence]
    N --> B[Bar detection and tracking]
    P --> R[Rep and bottom detection]
    B --> R
    P --> M[Measurements<br/>angles, depth offset, bar offset]
    B --> M
    R --> M
    M --> E[(Evidence object<br/>per rep, with uncertainty)]
    S[(Skill file<br/>criteria, pages, modes)] --> D[Deterministic rule evaluator]
    E --> D
    D --> F[Verdicts + reason codes]
    F --> L[LLM interpretation<br/>text only]
    E --> L
    S --> L
    L --> G[Validator / guard]
    G -->|pass| O[Findings + summary]
    G -->|fail twice| T[Template fallback text]
    T --> O
    P --> A[Overlay data]
    B --> A
    R --> A
    A --> U[Annotated playback]
    O --> U
```

### 1.4 Evidence contract (the only interface between CV and LLM)
The LLM receives **only**: (a) the skill, (b) per-rep evidence objects with evidence IDs, (c) quality flags, (d) deterministic verdicts and reason codes. It receives **no video frames and no raw pixels** in the MVP. Optional keyframe images are P2 and, if ever added, may only be used for user-facing display, not as an input from which the LLM generates observations (§10.5).

---

## 2. Computer Vision Pipeline

### 2.1 Stages
| # | Stage | Input | Output | Deterministic? | Notes |
|---|---|---|---|---|---|
| 1 | Validate and normalize | Upload | Constant-frame-rate, orientation-corrected, browser-playable video; metadata | Yes | Resolves portrait rotation and variable frame rate so timestamps are exact |
| 2 | Pose estimation | Frames | Per-frame landmarks, per-landmark confidence | Yes for a fixed model/version | Pretrained model; no training |
| 3 | Landmark post-processing | Landmarks | Working-side selection, smoothed trajectories, observed/estimated flags, occlusion intervals, scale | Yes | Zero-phase smoothing so bottom timing is not shifted |
| 4 | Bar detection and tracking | Frames + landmarks | Per-frame bar point, confidence, gap flags | Yes for fixed parameters | Classical detection + tracker, validated against body geometry |
| 5 | Rep segmentation and bottom detection | Hip trajectory (+ bar y) | Rep list: start / bottom / end | Yes | Cross-checked with knee angle and bar height |
| 6 | Measurement | Trajectories + reps | Measurements with uncertainty per rep | Yes | Geometry in §7 |
| 7 | Quality assessment | All of the above | Quality flags per video, rep and measurement | Yes | §13 |
| 8 | Evidence assembly | 6 + 7 | Evidence object (JSON) | Yes | Assigns evidence IDs |

### 2.2 Principles
1. **Every output carries its provenance:** which frames and landmarks it derives from, and whether each input was `observed` or `estimated`.
2. **No silent defaults:** if an input is missing, the measurement is `null` with a reason code; the pipeline never substitutes a plausible number.
3. **Same input, same output:** model version, parameters and skill version are recorded with each job (NFR-14 in Document 02).
4. **Fail partial, not total:** a failed bar track must not fail the job; it makes bar-dependent criteria `cannot_assess` (FR-PR-06).

---

## 3. Pose Estimation and Landmark Tracking

### 3.1 Model approach
- **Candidate:** a pretrained, on-device, single-person 2D pose model that outputs heel and foot-index points in addition to hip, knee, ankle and shoulder (MediaPipe Pose Landmarker is the leading candidate; its landmark set includes ears, shoulders, elbows, wrists, hips, knees, ankles, heels and foot index points, each with visibility/presence scores). Final selection and alternatives are compared in Document 06.
- **Why heel and toe points matter:** the reference defines the midfoot as "exactly halfway between either end of the sole" [Ref p.8], and the balance concept is built on the bar being over the midfoot [Ref p.8, p.11]. Models with only 17 keypoints (no heel/toe) cannot estimate midfoot.
- **No fine-tuning** in the time box [A p.1]. The pose model is a black box with known limits (§16).

### 3.2 Landmarks used (working side)
| Purpose | Landmarks | Criteria |
|---|---|---|
| Depth | hip, knee | SQ-DEPTH |
| Torso / back angle | shoulder, hip | SQ-BACK-ANGLE |
| Hip and knee angles | shoulder, hip, knee, ankle | SQ-HIP-KNEE-ANGLE |
| Midfoot, foot length | heel, toe (foot index) | SQ-BAR-MIDFOOT, normalization |
| Knee fore-aft | knee, toe/ankle | SQ-KNEE-FORE-AFT |
| Rep detection | hip, knee, ankle | Segmentation |
| Head orientation proxy (P2) | ear, nose | SQ-GAZE (proxy only) |

### 3.3 Working-side selection **[PROPOSED]**
Choose the limb chain (left or right) with the higher median landmark visibility across the lifting segment; record the choice and the margin. If the margin is small, flag "side ambiguous" and widen uncertainty. Facing direction is derived from toe relative to heel and stored so offsets can be signed consistently.

### 3.4 Observed vs. estimated (FR-CV-05)
| Status | Definition | Display |
|---|---|---|
| `observed` | Model confidence ≥ `landmark_conf_cutoff` | Solid marker |
| `estimated` | Interpolated over a gap ≤ `max_interp_gap_frames`, derived from other landmarks (midfoot, torso midpoint), or retained below cutoff | Hollow/dashed marker |
| `missing` | Below cutoff beyond the interpolation limit | Not drawn; dependent measurements `null` |

A measurement inherits the **weakest** status of its inputs.

### 3.5 Smoothing **[PROPOSED]**
Offline processing allows **zero-phase** filtering (forward-backward), so smoothing does not delay the bottom frame. The filter and window are engineering parameters, calibrated on the common sample so the bottom-frame shift versus the unsmoothed trajectory is ≤ 1 frame (FR-CV-07). Raw and smoothed trajectories are both stored for inspection.

### 3.6 Known pose-model behaviors to design around
Far-side limb confusion; hip/knee points drifting when plates or clothing occlude them; foot points jittering on shoes; differences between the model hip joint and the anatomical landmarks the reference names (§7.2). These are handled by confidence gating, uncertainty, and "cannot assess" rather than by correcting the data.

---

## 4. Barbell Detection and Tracking

### 4.1 Why this is a separate problem
Standard pose models do not track a barbell, and general object detectors trained on common categories do not reliably detect barbell plates. The assignment requires barbell tracking and a bar-path display. [A p.2] Bar tracking is the **highest-risk CV component** (Document 01 R2).

### 4.2 Options (full comparison in Document 06)
| Option | Idea | Pros | Cons |
|---|---|---|---|
| A. Circle detection + tracker | In a side view the near plate appears as a circle/ellipse; detect it on a few frames, then track | No training; fast; inspectable | Sensitive to lighting, plate colour, partial occlusion; oblique camera makes ellipses |
| B. Open-vocabulary detector | Prompt "barbell plate" | Flexible | Heavy dependencies; latency; not guaranteed reliable |
| C. VLM-assisted initialisation | Ask a vision-language model for the plate location on one frame, then track | Handles varied scenes | Adds a model that may hallucinate a location; needs validation; contradicts the "LLM never sees pixels" simplicity if used for evidence |
| D. Manual first-frame click | User marks the bar | Robust | Manual step; must be disclosed [A p.2] |
| E. Custom trained detector | Train on labelled plates | Potentially best | No data/time in the budget |

### 4.3 Recommended MVP approach **[PROPOSED]**
**Option A, with a geometric consistency check; Option D as an optional, disclosed fallback (P2).**

1. **Candidate generation:** detect circular plate candidates on a small set of frames near the start of the lifting segment.
2. **Candidate selection:** choose the candidate whose position is consistent with the lifter (near the shoulder/upper-back landmark, plausible size relative to body scale). Reject if none passes.
3. **Tracking:** track the selected plate frame to frame with a classical tracker.
4. **Validation every frame:** the tracked point must remain within a plausible range of the shoulder/hip landmarks (in body-scale units) and keep a stable apparent size. A frame that fails is marked `gap`.
5. **Re-acquisition:** only via the same candidate-selection rule; never silently lock onto another object.

**Bar point definition:** the plate centre (hub) as the stable proxy for bar position in the image plane.

### 4.4 Outputs
Per frame: `bar_x`, `bar_y` (normalized), `bar_conf`, `status` (`observed` | `estimated` | `gap`). Per rep: path polyline, horizontal range, offset from midfoot at bottom and maximum absolute offset (§7.5).

### 4.5 Confidence for the bar track **[PROPOSED]**
Combine tracker score, geometric consistency, size stability. Below `bar_conf_cutoff` for more than `max_bar_gap_frames` ⇒ `bar_untracked` for that interval. A single reported confidence per rep is the minimum over the rep's frames of interest (bottom window and the rep overall).

### 4.6 Limitations to disclose
- The plate centre is offset laterally (in depth) from the lifter's body; a non-perpendicular camera introduces parallax into any comparison with the midfoot.
- Perspective and camera tilt are not corrected.
- Plate occlusion by the rack, spotters, or the lifter's limbs breaks the track.
- If the bar is not visible at all, bar criteria are `cannot_assess`.

---

## 5. Squat Repetition Detection

### 5.1 Signal
The smoothed **vertical hip trajectory**, normalized by a standing body-scale (e.g., standing hip-to-ankle vertical distance), cross-checked with the knee angle trajectory and, when available, bar height.

### 5.2 Algorithm **[PROPOSED]**
1. Establish the standing baseline from stable frames at the start (and re-estimate if the lifter re-stands).
2. Find local maxima of hip depth (hip lowest in the image) using peak detection with a minimum prominence of `min_rep_hip_travel_frac` × scale, and a minimum spacing between bottoms (prevents bounce from splitting a rep).
3. For each bottom, search backward to the last stable standing frame (rep **start**) and forward to the next stable standing frame (rep **end**).
4. Reject candidate reps whose travel is below the minimum (jitter, unrack adjustments); flag ambiguous ones as `low_confidence`.
5. Cross-check with knee-angle minimum and bar-y maximum; disagreement beyond a frame tolerance lowers rep confidence.

### 5.3 Shallow reps
A shallow squat is still a repetition; it must be detected so it can be judged by the depth criterion. The reference explicitly describes partial squats as a distinct, common failure [Ref p.15, p.17]. A detector that only counts deep reps would hide exactly the cases the product exists to catch (FR-RP-03).

### 5.4 Reference note on "bounce"
The reference describes a slight "bounce" at the bottom from the stretch reflex [Ref p.3, p.16]. The detector must treat this as part of the same rep.

### 5.5 Outputs and flags
`rep_id`, `start_frame`, `bottom_frame`, `end_frame`, timestamps, `rep_confidence`, flags: `incomplete_start`, `incomplete_end`, `ambiguous`, `unrack_or_walkout_suspected`.

### 5.6 Limits
Rep boundaries are engineering definitions, not definitions from the reference. They only determine *which frames are examined*; they do not create standards.

---

## 6. Bottom-Position Detection

### 6.1 Definition **[PROPOSED]**
The **bottom frame** is the frame of maximum smoothed hip depth within the rep. If the hip depth is within a small tolerance of its maximum for multiple consecutive frames (a flat bottom), report the **interval** and use its midpoint as the representative bottom frame.

### 6.2 Why it is critical
Depth, the document's most emphasized criterion ("proper depth is essential in the squat" [Ref p.21]), is evaluated at the bottom frame. A wrong bottom frame silently invalidates the depth finding.

### 6.3 Robustness measures
1. Evaluate depth over a **bottom window** (±k frames around the bottom) and use the extreme and the jitter within the window to build the uncertainty.
2. Compare the bottom frame from the hip trajectory with the one from the knee angle and the bar's lowest point; if they differ by more than a tolerance, set `bottom_ambiguous` and reduce confidence.
3. Record the **raw** hip/knee positions in the bottom window, not only smoothed values, for audit.

### 6.4 Visual evidence
At the bottom frame the overlay draws the hip point, the knee point (as patella-top approximation) and a horizontal reference line, labelled "approximate" (FR-AN-07). The user can scrub ±frames to see the neighbouring frames.

---

## 7. Joint Angle and Body Geometry Estimation

All geometry is in **2D image space** from a single side view. It is not a 3D reconstruction.

### 7.1 Definitions mapped to the reference
| Quantity | Reference definition | Computation from landmarks |
|---|---|---|
| **Back angle** | "formed by the plane of the torso and the floor, which is assumed to be horizontal" [Ref p.9 (Fig 2-5), p.11] | Angle between the line shoulder→hip and the image horizontal (camera assumed level). Reported as degrees from horizontal, with the sign convention fixed by facing direction |
| **Hip angle** | "formed by the femur and the plane of the torso" [Ref p.11] | Angle at the hip between hip→knee and hip→shoulder |
| **Knee angle** | "formed by the femur and the tibia" [Ref p.11] | Angle at the knee between knee→hip and knee→ankle |
| **Depth relation** | Hips below "level with the top of the patellas"; plane formed by the top of the patella (A) and the hip joint/crease apex (B) [Ref p.2, p.15] | `d = (hip_y − knee_y) / scale` at the bottom frame, positive when the hip is lower in the image |
| **Midfoot** | Halfway between the ends of the sole [Ref p.8] | Midpoint of heel and toe landmarks (estimated) |
| **Bar offset** | Bar "directly over the midfoot" [Ref p.11] | `(bar_x − midfoot_x) / foot_length`, signed by facing direction |
| **Knee fore-aft** | Knees "just a little in front of your toes" at the bottom [Ref p.22] | `(knee_x − toe_x) / foot_length`, signed by facing direction |

The reference's own definition treats the torso as a single rigid plane even though the spine is curved [Ref p.11]; two landmarks (shoulder, hip) are consistent with that simplification.

### 7.2 Approximations that must be disclosed in the product **[REF + OPEN]**
| Reference landmark | What the pipeline measures | Gap |
|---|---|---|
| Hip joint "as identified by the apex in the crease of the shorts" [Ref p.2] | Pose-model hip joint point | Not the same visible landmark; bias unquantified (Q4) |
| "Top of the patella" [Ref p.2] | Pose-model knee point | The model has no patella-top point; the knee point approximates the joint centre (Q10) |
| Plane of the torso | Shoulder→hip line | Spine curvature, scapular position not captured |
| Floor horizontal | Image horizontal | Camera tilt biases angles |
| Midfoot | Heel-toe midpoint | Shoe geometry; landmark jitter |

### 7.3 Normalization
Offsets are expressed relative to **body scale** (depth) or **foot length** (bar and knee offsets) so results do not depend on resolution or distance. Foot length is the heel-to-toe distance; if it is unreliable, the dependent measures are `null`.

### 7.4 Uncertainty propagation **[PROPOSED]**
For each measurement: `u = sqrt(Σ(sd_i²)) ⊕ uncertainty_floor`, where `sd_i` is the standard deviation of each input landmark over the measurement window and the floor is `uncertainty_floor_norm`. Any `estimated` input multiplies the contribution by an inflation factor (engineering parameter). These are **not calibrated** until validated (Document 04 §7).

### 7.5 Per-rep measurement set
As in Document 02 §10.4: depth relation at bottom; back angle at start, bottom, mid-ascent; hip and knee angles at bottom; bar offset at bottom and max absolute during the rep; bar horizontal range; knee fore-aft at bottom; rep durations. Each stored with value, unit, frame(s), uncertainty, input statuses and an evidence ID.

---

## 8. Document-Based Assessment Engine

### 8.1 Purpose
Convert evidence + skill into findings in which **every verdict is traceable to a document rule or to an explicit "cannot assess" reason**.

### 8.2 Criterion-level table (canonical)
"Observable?" values: **Yes** = measurable from a side view with the stated approximations; **Partial** = observable only under conditions; **Proxy** = only an indirect stand-in is measurable (never labelled as the document's rule); **No** = not reliably observable from a side view.
Evaluation modes (see §8.3): `threshold`, `report_only`, `proxy`, `not_assessable`.

| Criterion | Reference Section / Page | Video Observable? | Measurement Method | Limitations |
|---|---|---|---|---|
| **SQ-DEPTH** Hips below the top of the patellas (default mode: `threshold`) | Fig 2-1 depth landmarks [Ref p.2]; "Squat Depth – Safety and Importance" [Ref p.15]; Fig 2-10 depth variations [Ref p.17]; "Depth" error [Ref p.35] | **Yes (approximate)** | `d = (hip_y − knee_y)/scale` at the bottom frame with uncertainty `u`; verdict from `d` vs `u` | Hip joint ≠ "crease of the shorts" apex (Q4); knee point ≠ patella top (Q10); loose clothing; oblique camera; borderline cases withheld (`|d| ≤ u`) |
| **SQ-BAR-PATH** Bar moves in a vertical line | Gravity and vertical bar path [Ref p.6]; Fig 2-3 [Ref p.7]; balance discussion [Ref p.11] | **Yes (if bar tracked)** | Horizontal range of the bar point over each rep, in foot lengths; polyline overlay | Document gives the principle but **no tolerance** [Ref p.6, p.11]; plate-centre proxy; parallax; tracking gaps. Default verdict `cannot_assess` (no tolerance) with measurement shown |
| **SQ-BAR-MIDFOOT** Bar directly over midfoot through the range of motion | Midfoot balance [Ref p.8 (Fig 2-4/2-5), p.10 (Fig 2-6), p.11]; Fig 2-7 [Ref p.12]; Fig 2-22 [Ref p.32] | **Yes (approximate)** | Signed offset of bar point from heel-toe midpoint, in foot lengths, at bottom and max absolute over the rep | Midfoot is estimated; the reference says at light weights the bar "may be forward of the midfoot in a position of stability" and that tolerance shrinks as load rises [Ref p.8, p.11]; load is unknown from video; no tolerance. Default verdict `cannot_assess` (no tolerance) |
| **SQ-BACK-ANGLE** Back angle inclined, not vertical, not horizontal | Diagnostic angles [Ref p.9 (Fig 2-5), p.11]; "about 45 degrees" at the unloaded bottom [Ref p.22 (Fig 2-13)]; "will not be vertical at all" [Ref p.33]; "too vertical / too horizontal" [Ref p.35] | **Yes (approximate)** | Angle of shoulder→hip line vs image horizontal at start, bottom, mid-ascent | Two-landmark torso plane; spine curvature not captured; camera tilt; "about 45" is descriptive for the unloaded bottom position, not a loaded pass/fail band; no numeric tolerance. Default verdict `cannot_assess` (no tolerance) |
| **SQ-HIP-KNEE-ANGLE** Hip and knee angles ("more open / more closed") | Fig 2-5 [Ref p.9]; definitions [Ref p.11]; low-bar vs front squat angle relationships [Ref p.12-p.14] | **Yes (approximate), report only** | Three-point angles at the bottom frame | Reference gives relationships, not target values; used as displayed measurements, not verdicts |
| **SQ-KNEE-FORE-AFT** Knees "just a little in front of your toes"; knees back vs. partial squat | Bottom position [Ref p.22 (Fig 2-13)]; knees-back low-bar contrast [Ref p.17, p.20] | **Partial** | `(knee_x − toe_x)/foot_length` at bottom | Qualitative ("just a little"); foot-index jitter; shoe geometry; no tolerance |
| **SQ-HIP-DRIVE** Drive hips straight up out of the bottom, not forward; do not lift the chest instead | Hip drive [Ref p.1]; "Up, not forward" [Ref p.22]; hip-drive explanation [Ref p.23]; error list [Ref p.35] | **Proxy** | Ratio of hip rise to shoulder rise and change in back angle during the first part of the ascent | Hip drive is a muscular intent, not directly visible; the proxy is **not** in the document and must be labelled as such; default `cannot_assess`; P2 |
| **SQ-SPINE-POSITION** Back "as flat as you can get it"; thoracic extension; no flopping forward | "as flat as you can get it" [Ref p.22]; extension/straight thoracic spine [Ref p.29]; Fig 2-22 [Ref p.32] | **No (not reliably)** | None in MVP (the pose model has too few torso points to describe spine curvature) | Needs a spine model or human review; always `cannot_assess` |
| **SQ-CHEST-ELBOWS** Chest and elbows lifted to trap the bar | Fig 2-20 [Ref p.31]; text [Ref p.29-p.30] | **Proxy / low reliability** | Elbow/shoulder landmark relations at the setup | Arms are partly occluded by the torso/bar; setup may precede the video; not assessed in MVP |
| **SQ-GAZE** Eyes down at a floor point about 4-5 ft ahead; do not look at the ceiling | Gaze direction [Ref p.23-p.24]; Fig 2-15 [Ref p.25]; correction [Ref p.26]; set-up cue [Ref p.32]; error list [Ref p.35] | **No (not reliably)**; head-pitch proxy possible | Optional ear-nose head-pitch (P2) | Pose models do not give eye direction; head pitch ≠ gaze; floor point is not in the image; default `cannot_assess` |
| **SQ-BAR-PLACEMENT** Bar just below the spine of the scapula (low bar) | Lowest secure position [Ref p.13]; placement [Ref p.29]; Fig 2-19 [Ref p.30]; error list [Ref p.35] | **No (not reliably)** | None in MVP. Bar height relative to shoulder landmark can be displayed as context only | Scapular spine is not detectable from 2D pose; high-bar vs low-bar distinction would be a guess; `cannot_assess` |
| **SQ-STANCE** Heels about shoulder width; toes out about 30° | [Ref p.14]; [Ref p.19]; Fig 2-12 [Ref p.20]; [Ref p.32] | **No** | None | Stance width and toe angle are top/front-view properties; side view foreshortens them |
| **SQ-KNEE-TRACK** Knees out, in line with the feet | [Ref p.14]; [Ref p.22]; [Ref p.33] | **No** | None | Frontal-plane property; a side view cannot show knee valgus/varus or knee-to-foot alignment |
| **SQ-GRIP-WRIST** Thumbs on top, straight wrists, narrower grip as flexibility allows | [Ref p.27-p.29]; Fig 2-17/2-18 [Ref p.28-p.29] | **No** | None | Hand and wrist detail is not resolvable; occluded by the lifter and bar |
| **SQ-RACK-HEIGHT** Bar in the rack at about mid-sternum | [Ref p.26-p.27]; error list [Ref p.35] | **No** | None | Equipment setup, usually before recording starts |
| **SQ-UNRACK-WALKOUT** Unrack with both feet under the bar; one step back; do not take "a hike" | [Ref p.31 (Fig 2-21)]; [Ref p.31-p.32] | **Partial / Proxy** | Foot positions and displacement at the start of the set, only if unrack is in view | Far foot often occluded; step count not defined numerically; P2 |
| **SQ-RACKING** Walk forward to the uprights to rack; never rack by stepping backward | [Ref p.30]; [Ref p.33] | **Partial** | Direction of horizontal motion of feet/bar at the end of the set relative to facing direction, only if re-rack is in view | Many clips stop before re-racking; P2 |
| **SQ-PROTOCOL** Empty bar first; sets of five; weight increments | [Ref p.30]; [Ref p.33] | **No** | None | Training protocol across sets, not a property of a squat video; load unknown |

**Not criteria:** the stretch-reflex "bounce" [Ref p.3, p.16] and the physiology/injury explanations [Ref p.1-p.21] are *explanatory* statements. They are not used to produce verdicts.

### 8.3 Evaluation modes and precedence
| Mode | When | Verdict behavior |
|---|---|---|
| `threshold` | The reference gives a categorical or numeric rule | Deterministic verdict from measurement, tolerance, uncertainty |
| `report_only` | Qualitative target, no tolerance | Measurement shown; verdict `cannot_assess` with reason `no_tolerance_in_document` until a tolerance with `tolerance_source` is added to the skill |
| `proxy` | Only an indirect measure exists | Proxy shown and labelled; verdict `cannot_assess` unless a tolerance is added |
| `not_assessable` | Not observable from a side view | `cannot_assess` with reason `not_side_view_observable` |

**Precedence (first match wins), applied per rep × criterion:**
1. Criterion class `not_assessable_side_view` ⇒ `cannot_assess` (`not_side_view_observable`).
2. Rep flagged `incomplete` ⇒ `cannot_assess` (`incomplete_rep`).
3. A required input is `missing`, or tracking confidence is below cutoff ⇒ `cannot_assess` (`occlusion` | `video_quality` | `bar_untracked`).
4. Mode `report_only` or `proxy` with no tolerance ⇒ `cannot_assess` (`no_tolerance_in_document`), measurement displayed.
5. Mode `threshold`: compare margin to uncertainty; margin inside uncertainty ⇒ `cannot_assess` (`borderline`).
6. Otherwise ⇒ `meets_standard` or `does_not_meet_standard`.

### 8.4 Depth rule (the one default document-backed verdict)
`d > +u` ⇒ `meets_standard`; `d < −u` ⇒ `does_not_meet_standard`; otherwise `cannot_assess` (`borderline`). The **rule** ("hips below level with the top of the patellas") is from the document [Ref p.2, p.15]. The **uncertainty handling** and landmark approximations are engineering decisions and are labelled so in every depth finding.

### 8.5 Adding a tolerance
A tolerance in the skill must include `value`, `unit`, `tolerance_source` and `source_pages`. If `tolerance_source` is `document`, the page must contain the number. If a reviewer or product owner supplies a tolerance that is **not** in the document, it must be recorded as `tolerance_source: product_default` and every finding using it displays "product default, not in the supplied document". This keeps the live-review rule change (A p.3) honest (Document 02 Q12).

### 8.6 Pseudocode
```text
for rep in reps:
  for crit in skill.criteria:
    ev = evidence[rep].measurements[crit.measurements]
    verdict, reason = evaluate(crit, rep, ev, quality)      # precedence in 8.3
    findings.append({rep, crit.id, verdict, reason, ev_ids, skill_version})
```

---

## 9. Reusable Agent Skill Architecture

### 9.1 What the skill is
A **versioned, human-readable file set** that holds everything the assessment needs from the document: criteria, citations, assessability, evaluation modes, tolerances (nullable), reason texts and feedback hints, plus the agent's instructions. It is data, not code (FR-SK-01, FR-SK-04).

### 9.2 Proposed structure
```text
skill/
  squat_skill.yaml          # criteria and global rules (machine-readable)
  agent_instructions.md     # system prompt fragments for the LLM (what it may/may not do)
  glossary.yaml             # plain-language terms (back angle, depth, midfoot)
  source_index.yaml         # reference page -> section/figure labels (validates citations)
  schema/
    skill.schema.json       # JSON Schema for squat_skill.yaml
    findings.schema.json    # schema for LLM output
  README.md                 # how to edit; how to add a tolerance; change log
  CHANGELOG.md
```

### 9.3 Criterion entry (structure)
```yaml
- id: SQ-BACK-ANGLE
  name: Back angle
  plain_name: "How far your torso leans compared with the floor"
  source:
    reference_pages: [9, 11, 22, 33, 35]
    sections: ["Figure 2-5", "Figure 2-13", "The Important Things You're Going to Do Wrong"]
  statement: >                      # paraphrase, not a quotation
    The reference defines the back angle against the floor and says it is inclined
    in the low-bar squat, neither vertical nor horizontal.
  reference_value_context:           # shown beside the measurement; NOT a tolerance
    - value: "about 45 degrees"
      context: "unloaded bottom position"
      pages: [22]
  assessability: assessable
  assessability_reason: "Shoulder and hip landmarks are visible in a side view."
  measurements: [back_angle_deg_start, back_angle_deg_bottom, back_angle_deg_mid_ascent]
  evaluation_mode: report_only
  tolerance: null                    # none in the document
  feedback_hints:
    does_not_meet:
      - text: "The reference links a too-vertical back angle to a faulty mental picture of the hips or bar placed too high."
        pages: [35]
    cannot_assess:
      no_tolerance: "The supplied document describes the back angle but gives no numeric limit."
```

### 9.4 Rules that govern the skill
1. Every criterion has ≥ 1 reference page in 1-35 and a section/figure label.
2. A tolerance requires `tolerance_source`; `document` requires a page that contains it.
3. Quoted text is limited to short phrases; the rest is paraphrase. (Keeps the skill inspectable without reproducing the document.)
4. Feedback hints must trace to the reference's own statements; the skill may not contain advice the reference does not give.
5. Product notices (e.g., "this is not medical advice") live in a separate `product_notices` block and are never cited as reference pages.

### 9.5 How the application uses it
- **Loader:** validates schema and page ranges; refuses to run if invalid.
- **Evaluator (L2):** reads `evaluation_mode`, `tolerance`, `assessability`.
- **LLM (L3):** receives criterion statements, feedback hints, glossary and instructions.
- **Validator (L4):** uses `source_index` and criterion pages to check citations.
- **UI:** renders the capability map and criterion names from the same file.

### 9.6 Updating the standard
Editing `squat_skill.yaml` (for example, adding a back-angle tolerance with its source) changes the next analysis with no code change. The skill version is stored with each job. Re-running a stored evidence file against a new skill is possible because evidence and skill are separate (Document 06).

---

## 10. LLM Integration

### 10.1 Role
Interpret the evidence and deterministic verdicts for the user, grounded in the skill. The LLM writes: per-finding explanation, actionable feedback, uncertainty statement, and the overall summary.

### 10.2 Provider
Any text LLM with reliable structured (JSON) output works, because **no vision capability is required** (MVP). Selection and cost comparison: Document 06. The integration is behind a thin adapter so the provider can change.

### 10.3 Inputs and outputs
| Input to LLM | Content |
|---|---|
| Instructions | From `agent_instructions.md` (rules in §10.4) |
| Skill excerpt | Only the criteria being narrated: statement, pages, hints, reason texts, glossary |
| Evidence | Per-rep measurement values with units, uncertainties, statuses, evidence IDs, quality flags |
| Deterministic verdicts | Verdict, reason code per rep × criterion |
| Output schema | `findings.schema.json` (strict) |

| Output | Content |
|---|---|
| Per finding | `explanation`, `feedback`, `uncertainty_text`, `evidence_ids_cited` |
| Overall | Summary text referencing only findings |
The LLM **does not output** verdicts, measurements, frames or page numbers as free fields; those are copied by the application from L1/L2/skill into the final finding object. The LLM's text may *mention* numbers only if they are verbatim values from the evidence supplied (checked by the validator).

### 10.4 Instruction skeleton (to be finalized in `agent_instructions.md`)
```text
You explain squat-analysis findings to a non-technical lifter.
You are given: (1) criteria from a supplied technique document, (2) measurements from
computer vision with uncertainty, (3) verdicts already decided by rules.
Rules:
1. Use only the supplied criteria, measurements and verdicts. Do not use outside squat knowledge.
2. Never invent, estimate or adjust a measurement, a landmark position, a frame or a timestamp.
3. Never state what the video "shows" beyond the supplied measurements.
4. Do not change a verdict. If verdict is cannot_assess, explain why using the supplied reason.
5. Cite only evidence IDs and criterion IDs you were given.
6. Where the document gives no limit, say so plainly; do not supply one.
7. Always state the uncertainty that affects the conclusion, using the supplied uncertainty fields.
8. Give feedback only from the criterion's supplied feedback hints; if none apply, say what to do to
   get an assessable recording instead.
9. Plain language; at most three sentences per field.
Return JSON matching the schema. No text outside JSON.
```

### 10.5 What the LLM must not be given (MVP)
- Video frames or images. **Reason:** a vision-capable model asked to "describe the squat" will generate observations that are not backed by measurements, which breaks rule 2 of §0.2.
- The full reference PDF text. **Reason:** it encourages free-form restatement of rules that are not skill entries. The skill is the only source.
- Permission to browse or use tools.

### 10.6 Determinism and failure handling
Temperature at or near zero; schema-constrained output; timeout; one retry with the validator's error message; on second failure, use **template text** built from the skill's reason texts and the evidence, flagged "AI explanation unavailable". Verdicts never depend on the LLM, so the product remains correct when the LLM is down.

### 10.7 Cost and latency
One call for all findings (batched by rep) plus one for the summary, or a single combined call. Token sizes depend on the skill excerpt and number of reps and must be measured (Document 04 §9).

---

## 11. Evidence-Based Reasoning

### 11.1 Evidence chain
Every finding is a chain that can be audited end to end:

`video frames` → `landmarks / bar points (observed|estimated)` → `measurement (value, unit, frame, uncertainty, evidence ID)` → `skill criterion (id, pages, mode, tolerance)` → `deterministic verdict + reason code` → `LLM explanation citing evidence IDs` → `validated finding shown with evidence link`.

### 11.2 Evidence IDs
`E-R<rep>-<measurement>-<n>` (for example `E-R2-DEPTH-01`). Each ID resolves to: frame(s), timestamp, raw and smoothed values, input statuses. The UI's evidence link seeks to those frames.

### 11.3 Reasoning rules for L3 text
1. Every factual sentence about the video must cite an evidence ID.
2. Every statement about the standard must be traceable to a skill criterion statement or hint.
3. Statements that fit neither are rejected by the validator or removed.

### 11.4 Illustrative finding (structure only; values are placeholders, not results)
```json
{
  "rep": "<n>",
  "criterion_id": "SQ-DEPTH",
  "source": { "reference_pages": [2, 15] },
  "result": "<from deterministic evaluator>",
  "evidence": { "id": "E-R<n>-DEPTH-01", "frame": "<f>", "timestamp_s": "<t>",
                "measurement": { "name": "hip_vs_patella_top", "value": "<d_norm>", "uncertainty": "<u_norm>", "status": "<observed|estimated>" } },
  "explanation": "<text citing E-R<n>-DEPTH-01>",
  "feedback": "<text derived from skill hint, pages [35]>",
  "uncertainty": "<text derived from u and input statuses>"
}
```

### 11.5 Reasoning about absent evidence
"Cannot assess" is a first-class conclusion with a reason code and a **source of limitation** (video vs. document), so the user knows whether to re-record or whether the standard simply does not specify.

---

## 12. Confidence and Uncertainty Handling

### 12.1 Layers
| Layer | What it expresses | Produced by | Shown as |
|---|---|---|---|
| Landmark confidence | Model's visibility/presence | Pose model | Observed/estimated styling |
| Track confidence | Reliability of the bar track | Tracker + consistency checks | Bar path style; "bar not tracked" |
| Rep confidence | Reliability of rep boundaries and bottom | Rep detector | Flags on the rep |
| Measurement uncertainty `u` | Spread of the measurement | Error propagation (§7.4) | "± u" beside values |
| Finding confidence tier | How firmly the verdict stands | Rule-based from margin and input statuses | High / Medium / Low badge (P1) |

### 12.2 Finding confidence tiers **[PROPOSED]**
For verdicts of `meets` / `does_not_meet`: margin ratio `m = |d| / u`.
- **High:** all inputs `observed`, `m ≥ m_high`.
- **Medium:** all inputs `observed`, `m_low ≤ m < m_high`.
- **Low:** any input `estimated` and `m ≥ m_low` (still outside uncertainty).
`m_high`, `m_low` are engineering parameters with starting values to be chosen when the sample is examined. **They are uncalibrated.** The UI must not describe tiers as probabilities.

### 12.3 What the LLM may say about confidence
It may restate the tier and the uncertainty fields. It may **not** assign its own confidence number or "I am X% sure".

### 12.4 Calibration
No claim of calibration is made in the MVP. Whether "High" findings are right more often than "Medium" ones requires labelled data (Document 04 §7).

### 12.5 Principle
When the margin is inside uncertainty, the system withholds a verdict rather than rounding to the nearer side.

---

## 13. Occlusion and Poor-Quality Video Handling

### 13.1 Detection signals
| Problem | Signal | Level |
|---|---|---|
| No person | Pose returns nothing for most frames | Video-level |
| Body cropped or partly out of frame | Required landmarks near/outside frame edges; low visibility | Video / frame |
| Not a side view | Left/right landmark separation relative to torso length is large; shoulders and hips both clearly visible side by side | Video-level warning |
| Occlusion (plates, rack, other person, clothing) | Landmark confidence below cutoff for ≥ `occlusion_min_frames` | Interval |
| Far-limb confusion | Left/right landmark swaps or large frame-to-frame jumps | Interval |
| Camera motion | Large global shift of background features between frames | Video-level warning |
| Motion blur / low light | Low image sharpness; low contrast; rising jitter | Frame / video |
| Multiple people | More than one person detected | Video-level warning |
| Bar not visible | Bar track gaps or no candidate | Interval |
| Camera tilt | Floor/rack lines not horizontal (if detectable) | Warning only |

### 13.2 Response policy
| Severity | Response |
|---|---|
| **Reject** (nothing assessable: no person, unreadable video) | Stop with a specific message and recording tips |
| **Warn and continue** (partial framing, possible non-side view, motion) | Warning shown; affected criteria flagged; user may proceed |
| **Flag criterion** (occluded interval, bar gap) | Affected measurements `null` or marked estimated; verdicts `cannot_assess` with reason |

### 13.3 Principles
1. Never repair data silently. Interpolation is limited and always labelled `estimated`.
2. Quality problems are tied to the **specific criterion** they affect, not to a blanket "low quality".
3. Each failure includes an actionable recording tip (for example, "keep your whole body and the plate in view").
4. The capability map (FR-RS-04) shows which criteria were affected and why.

---

## 14. Responsible AI Considerations

| Area | Risk | Position / mitigation |
|---|---|---|
| **Truthfulness** | LLM or pipeline invents measurements or observations | Architecture separates perception from interpretation; LLM blind to pixels; validator checks numbers and citations; template fallback |
| **Overclaiming** | Confident verdicts from noisy 2D landmarks | Uncertainty-aware verdicts; borderline ⇒ `cannot_assess`; no numeric "form score" (FR-RS-09) |
| **Source fidelity** | App presents its own thresholds as "the standard" | Skill rules; `tolerance_source`; "product default" labelling; engineering parameters disclosed |
| **Single-source standard** | The reference is one methodology (low-bar back squat) and states strong opinions about other styles [Ref p.12-p.14, p.16] | UI states results are "against the supplied standard", not a universal definition of correct squatting; high-bar/front-squat lifters are not told they are "wrong" beyond the supplied criteria |
| **Safety** | Feedback could encourage unsafe behavior (for example pushing depth despite pain or limited mobility) | No load, programming or medical advice; reference injury claims [Ref p.18-p.20] not restated as app claims; separate product notice (not a reference citation) advising users to stop if there is pain and to consult a qualified professional |
| **Fairness / robustness** | Pose models can perform differently across body types, clothing, lighting, skin tones, mobility aids or adaptive equipment; this has **not** been evaluated | Disclose as an unvalidated limitation; avoid claims of equal performance; quality flags; encourage human review; evaluate on diverse clips when data permits (Document 04) |
| **Transparency** | Users unsure what is AI, what is measured | Capability map; observed/estimated legend; "How this was analyzed" section; label LLM-written text as AI-generated |
| **Human agency** | Over-reliance on automated verdicts | Evidence shown with every finding; user can scrub to frames; "report incorrect overlay" action (P1); coach/human review recommended for important decisions |
| **Accountability** | Unclear who owns outputs | Model, parameters and skill versions recorded per job; logs retained for debugging |
| **Minors** | Uploaded videos may include minors (the reference itself mentions young athletes [Ref p.19]) | MVP has no age verification (limitation); privacy notice; do not store beyond retention; revisit before any public launch |
| **Third-party content** | Public videos (such as the common sample) belong to others | Use only for the assignment run; link, do not redistribute; delete derived files after evaluation unless permitted |
| **Prohibited uses** | Medical diagnosis, injury prediction, employment/competition judging, surveillance | Stated in terms of use and UI |
| **Reproducibility** | Results change silently when models change | Pin model and library versions; record them in job metadata |

---

## 15. Privacy and Video Handling

### 15.1 Data inventory
| Data | Sensitivity | Where it goes |
|---|---|---|
| Uploaded video | Personal data (body imagery; may include faces and background) | Server local storage only |
| Normalized copy and overlay data | Derived personal data | Server local storage |
| Evidence JSON (numbers only) | Lower sensitivity (derived measurements) | Sent to the LLM provider |
| Findings and summary | Derived | Browser |
| Logs | May contain job IDs and timings | Server |

### 15.2 Principles **[PROPOSED]**
1. **Minimize:** the LLM provider receives numeric evidence and skill text, **not video or images**.
2. **Local perception:** pose and bar tracking run on the application server; no third-party vision API.
3. **Retention:** raw uploads and derived files are deleted after a configured period (starting default to be set in configuration; shown in the UI). Explicit delete action for the user (P1).
4. **No training use:** uploaded videos are not used to train or tune models.
5. **Unguessable identifiers** for jobs; no public listing of uploads; filenames replaced by IDs.
6. **No face processing beyond what the pose model needs**; no face recognition; no storage of faces as templates.
7. **Notice and consent:** the upload screen states what is processed, where, for how long, and that evidence data (not video) goes to the LLM provider.
8. **Logs:** no frames or video content in logs; structured events only.
9. **Secrets:** API keys in environment variables, never in the repository or sent to the browser.
10. **Jurisdiction:** the product may be subject to data-protection law (for example GDPR or India's DPDP Act). This document is not legal advice; a compliance review is required before any public or commercial release.

---

## 16. AI Failure Modes

| ID | Failure mode | Cause | Effect | Detection | Mitigation | Residual risk |
|---|---|---|---|---|---|---|
| FM-01 | Wrong or drifting landmarks | Occlusion, clothing, motion blur, model error | Wrong angles/depth | Confidence, jitter, manual spot checks | Observed/estimated, uncertainty, `cannot_assess` | Confident-looking errors that pass cutoffs |
| FM-02 | Left/right limb swap | Far-limb confusion | Measurements jump | Frame-to-frame jump detector, side-consistency check | Mark interval; fall back to `cannot_assess` | Undetected swaps |
| FM-03 | Depth landmark mismatch | Hip joint ≠ crease apex; knee ≠ patella top | Systematic depth bias | Visual verification on sample; sensitivity analysis | Disclosure, uncertainty floor, borderline handling | Bias remains unquantified (Q4, Q10) |
| FM-04 | Wrong bottom frame | Smoothing lag, flat bottom, bounce | Depth measured at the wrong frame | Cross-check hip vs knee vs bar; raw vs smoothed compare | Zero-phase smoothing; window; `bottom_ambiguous` | Edge cases |
| FM-05 | Bar tracker locks on the wrong object | Similar circles (rack holes, other plates) | Bar path wrong | Geometric consistency check; visual check | Reject frames; show gap; `bar_untracked` | Plausible but wrong tracks |
| FM-06 | Bar track drift | Tracker loses template | Offset errors | Size/position consistency | Gap flags; limited re-acquisition | Slow drift within limits |
| FM-07 | Missed or extra reps | Thresholds; bounce; unrack/walkout; shallow reps | Wrong rep list; wrong findings | Compare with manual count | Parameters; `ambiguous` flag; zero-rep message | Atypical lifting patterns |
| FM-08 | Non-side camera angle | User error | Foreshortened angles | Pre-check, warning | Warning; widened uncertainty | Moderate obliqueness undetected |
| FM-09 | Camera tilt or motion | Handheld, tilt | Biased back angle, depth | Background-motion check | Warning; flag measurements | Small tilt undetected |
| FM-10 | LLM hallucinates numbers or sources | Generative error | Misleading text | Validator V1-V8 | Schema, evidence IDs, fallback | Subtle paraphrase errors (mitigated by short text) |
| FM-11 | LLM contradicts verdict | Generative error | Confusing feedback | V3 | Reject; fallback | Rare tonal mismatch |
| FM-12 | LLM adds generic advice | Model prior knowledge | Un-sourced "rules" | Instructions; validator pattern checks; hints-only feedback | Reject; fallback | Hard to detect fully; human review of samples |
| FM-13 | LLM unavailable or slow | Network, quota | No narration | Timeout | Template fallback; verdicts unaffected | Reduced readability |
| FM-14 | Skill extraction error | Misreading the PDF | Wrong criterion or page | Human review of the skill; page checks | Review checklist; spot verification against the PDF | Human oversight needed |
| FM-15 | Over-trust by users | UI authority | Users act on uncertain verdicts | Usability testing | Uncertainty and capability map; disclaimers; no score | Behavioral risk |
| FM-16 | Bias across bodies/clothing/lighting | Pretrained model limits | Uneven reliability | Not measured | Disclosure; diverse test set later | Unknown |
| FM-17 | Wrong results on loaded vs unloaded context | Reference values (for example "about 45°") describe the unloaded bottom [Ref p.22] | Misapplied value | Skill context fields | Show as context, not tolerance | Misreading by users |
| FM-18 | Prompt/skill drift | Edits | Behavior changes unnoticed | Version recorded | Skill version in output; changelog | Process discipline |
| FM-19 | Pipeline crash | Corrupt video, resource limits | No result | Exceptions | Stage-level errors; partial results | Rare formats |
| FM-20 | Privacy leakage | Logs, storage | Exposure of video | Review | Minimization; retention; no frames in logs | Hosting-provider risk |

---

## 17. Human Oversight and Limitations

### 17.1 Where humans stay in the loop
| Point | Human role |
|---|---|
| **Skill creation** | A person reviews the extracted skill against the PDF (page numbers, wording, assessability classes) before it is used. The extraction may be AI-assisted; its correctness is a human responsibility |
| **Standard changes** | A coach or product owner edits the skill; changes are versioned and can be rerun |
| **Verification** | The builder verifies landmark placement, bar path, bottoms and source grounding on the common sample and a difficult clip, with screenshots (Document 07) |
| **Users** | See evidence and can scrub the video; are advised that important decisions should involve a qualified coach |
| **Reported errors** | A user-visible way to flag a wrong overlay (P1) feeds manual review |

### 17.2 What this system cannot do (state in the product)
1. It does not judge stance width, toe angle, knee tracking relative to the feet, grip, rack height, eye gaze, or bar placement on the back from a side view. (§8.2)
2. It does not provide a score, injury risk, medical advice, or load recommendations.
3. It measures in 2D from a single camera; angles and offsets are approximate and affected by camera position and tilt.
4. It uses the reference's low-bar back-squat standard only; it is not a general squat or fitness assessment.
5. It has **not** been validated across populations, equipment, clothing or environments.
6. Pose and bar tracking can be wrong; the system reduces but cannot eliminate confident errors.

### 17.3 Limits of this documentation
No accuracy figure, validation result or performance number appears in this document. Everything measurable is deferred to verification (Document 07) and metrics planning (Document 04).

### 17.4 Open questions owned by this document
| ID | Question |
|---|---|
| Q4 | Mapping from the pose hip joint to the "crease of the shorts" apex |
| Q10 | Deriving a patella-top point from the knee landmark |
| Q12 | Whether to allow `product_default` tolerances, clearly labelled |
| Q13 (new) | Whether a head-pitch proxy for gaze is worth showing at all, given that it is not what the document describes |
| Q14 (new) | How to estimate the camera's tilt to correct back angle (or whether to simply warn) |

---

*End of Document 03.*
