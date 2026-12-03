# DOCUMENT 01: Product Discovery and Strategy

**Project:** Novulis, AI-Powered Barbell Squat Analysis   
**Phase:** 1, Product Discovery, Documentation and Technical Planning   
---

## **1\. Executive Summary**

The AI-Powered Barbell Squat Analysis application is a consumer-facing video analysis platform designed to evaluate an individual's barbell squat technique using computer vision and document-grounded artificial intelligence.

The application allows users to upload a side-view recording of themselves performing multiple barbell squats. It processes the video to identify relevant body landmarks, track the barbell, detect individual repetitions, identify bottom positions and estimate biomechanical measurements.

These observations are subsequently evaluated against the squat standards extracted from the reference document.

The system produces an annotated video and structured assessment containing:

* Overall squat assessment.  
* Individual repetition analysis.  
* Landmark and movement visualizations.  
* Barbell trajectory.  
* Relevant joint and body-segment measurements.  
* Criterion-level findings.  
* Timestamped evidence.  
* Actionable feedback.  
* Explicit uncertainty and unassessable criteria.

The central principle is that assessments must be supported by observable evidence rather than generic AI-generated fitness advice.

The application will use a modular architecture separating video processing, computer vision, assessment logic and document-derived knowledge.

The initial release will focus on delivering a functional end-to-end prototype within the assignment's approximately 4–6 hour implementation time box.

---

## **2\. Problem Statement**

Self-coached lifters and remote trainees lack immediate, objective, and biomechanically grounded feedback when performing the barbell back squat. While smartphones make recording sets effortless, raw side-view videos do not translate into actionable technique corrections because:

1. **Visual Blind Spots:** The posterior chain (hamstrings, glutes, adductors) and spinal/bar alignment cannot be self-observed during a lift, and gym mirrors encourage improper upward head/eye gaze that degrades hip drive.  
2. **Generic AI Hallucination:** Standard AI chatbots provide generic, uncalibrated fitness advice that contradicts specific coaching methodologies or invents arbitrary numeric thresholds not supported by the chosen training standard.  
3. **Lack of Verifiable Evidence:** Existing form-check tools often give opaque pass/fail scores without linking findings to exact video timestamps, tracked joint/bar trajectories, or explicit limitations of 2D side-view camera angles.

**Problem to solve**: Make squat technique assessment **accessible** (any side-view phone video), **understandable** (a non-technical user can see what happened and what to do next) and **evidence-based** (each conclusion points to a frame, a measurement and a page of the source standard), with honest "cannot assess" outcomes when the video or the document does not support a conclusion. 

**Core Problem:** 

There is a need for an application that can transform an ordinary side-view squat recording into structured, measurable and reference-grounded feedback.

The challenge is not simply detecting a human skeleton or generating recommendations.

It is establishing a reliable relationship between:

1. What is visually observable in the recording.  
2. What can be measured or estimated from that observation.  
3. What the supplied squat reference actually requires.  
4. What conclusions can reasonably be drawn from the available evidence.

**Problem Statement:** 

Users lack an accessible way to obtain structured, evidence-backed feedback on their barbell squat technique from ordinary video recordings.

The proposed application addresses this by combining computer vision, movement analysis and document-grounded AI to identify observable technique characteristics, evaluate them against supplied standards and communicate the results with supporting evidence.

---

## **3\. Target Users and User Personas**

## **Primary Persona – Individual Weightlifter**

**Profile:** An individual who regularly performs barbell squats and wants to understand their technique.

**Goals:**

* Identify errors in squat execution.  
* Review individual repetitions.  
* Understand whether sufficient depth is achieved.  
* Observe barbell movement.  
* Receive understandable improvement suggestions.

**Pain Points:**

* Difficulty observing their own technique.  
* Limited access to a qualified coach.  
* Difficulty interpreting movement from an ordinary recording.  
* Lack of structured feedback.

**Expected Value:** Accessible, repeatable video-based technique assessment.

## **Secondary Persona – Fitness Coach or Trainer**

**Profile:** A trainer who supervises individuals performing barbell exercises.

**Goals:**

* Review recorded squat movements.  
* Identify recurring technique issues.  
* Compare movement across repetitions.  
* Use visual evidence to communicate corrections.

**Pain Points:**

* Time required to review recordings.  
* Difficulty documenting movement observations.  
* Need for consistent assessment criteria.

**Expected Value:** A supporting analysis tool that helps organize observations and communicate feedback.

The application is not intended to replace professional coaching.

## **Secondary Persona – Strength Training Enthusiast**

**Profile:** An individual interested in understanding exercise mechanics and improving movement consistency.

**Goals:**Understand how their movement changes across repetitions.

* Review movement annotations.  
* Identify observable deviations from the supplied standards.

**Expected Value:** A visual and understandable explanation of squat mechanics.

---

## **4\. User Pain Points**

| ID | Pain Point | Impact |
| ----- | ----- | ----- |
| P1 | Users cannot easily observe their own movement while squatting. | Difficulty identifying technique errors. |
| P2 | Squat mechanics involve multiple interacting body segments. | Assessment requires **technical** understanding like Uncertainty Over Squat Depth, Invisible Leverage & Balance Errors. |
| P3 | Ordinary recordings do not provide structured measurements. | Difficult to interpret movement. |
| P4 | Reviewing every repetition manually is time-consuming. | Inconsistent or incomplete feedback. |
| P5 | Generic fitness advice may not follow a specific technical reference. | Recommendations may be irrelevant or unsupported. |
| P6 | Poor camera positioning or body occlusion can hide important details. | Incomplete assessment evidence. |
| P7 | Users may not understand why a technique issue was identified. | Reduced trust in the assessment. |

---

## **5\. User Needs and Expectations**

### 5.1 Functional needs

| ID | User Need | Product Response |
| ----- | ----- | ----- |
| N1 | Upload a squat recording easily. | Simple video upload interface. |
| N2 | Understand whether processing is successful. | Upload and processing status indicators. |
| N3 | See how their body moves. | Landmark tracking and skeleton overlays. |
| N4 | Understand individual repetitions. | Automatic repetition detection and segmentation. |
| N5 | Observe barbell movement. | Barbell trajectory visualization. |
| N6 | Understand movement measurements. | Relevant joint and segment angle estimates. |
| N7 | Receive understandable feedback. | Structured assessment with explanations. |
| N8 | Trust the assessment. | Evidence, timestamps and reference citations. |
| N9 | Understand uncertainty. | Explicit cannot-assess results and limitations. |
| N10 | Know what to improve. | Actionable, reference-grounded feedback. |

---

## **6\. Proposed Product Solution**

### **6.1  Product Overview**

### The proposed application converts a side-view barbell squat recording into an annotated visual analysis and structured technique assessment.

### It combines three major capabilities:

1. ### Computer vision-based movement analysis.

2. ### Document-grounded AI assessment.

3. ### A consumer-facing interface for reviewing results.

## **6.2 Core User Journey**

### The intended user journey is:

### **Upload → Process → Track → Analyze → Assess → Review**

### **Step 1: Video Upload**

### The user uploads a side-view recording containing one or more barbell squat repetitions.

### The application validates the recording and communicates supported formats, duration limits and recording requirements.

### **Step 2: Video Processing**

### The application processes the recording and extracts relevant frames for analysis.

### It displays processing progress and handles unsuccessful processing attempts.

### **Step 3: Landmark and Movement Tracking**

### The computer vision pipeline identifies relevant body landmarks and tracks their movement across frames.

### The application also attempts to identify and track the barbell.

### **Step 4: Repetition Detection**

### The system identifies individual squat repetitions and estimates their bottom positions.

### **Step 5: Video Annotation**

### The application generates synchronized visual annotations containing:

* ### Relevant body landmarks.

* ### Skeleton connections.

* ### Barbell tracking.

* ### Barbell trajectory.

* ### Repetition boundaries.

* ### Bottom-position markers.

### **Step 6: Evidence Extraction**

### The system derives relevant measurements and movement observations.

### Measurements are associated with their corresponding timestamps and repetitions.

### **Step 7: AI Assessment**

### The assessment engine compares available evidence with the reusable squat skill derived from the supplied reference document.

### Each criterion receives one of three outcomes:

* ### Meets standard.

* ### Does not meet standard.

* ### Cannot assess.

### **Step 8: Results and Feedback**

### The user receives an overall summary, per-repetition findings, supporting evidence, explanations and actionable feedback.

## **6.3 Proposed Assessment Output**

### Each finding should contain:

| Field | Description |
| ----- | ----- |
| Repetition | Relevant repetition number. |
| Criterion | Technique characteristics being evaluated. |
| Result | Meets standard / Does not meet standard / Cannot assess. |
| Source | Reference section and page. |
| Timestamp | Supporting video timestamp or frame. |
| Measurement | Observed or estimated measurement, where applicable. |
| Explanation | Reasoning behind the finding. |
| Feedback | Actionable suggestion grounded in the reference. |
| Uncertainty | Limitations affecting the conclusion. |

---

## **7\. Product Vision**

**Vision:** Anyone who squats with a barbell can get a coach-grade, evidence-backed second opinion on their technique from a single phone video, and the product always tells them how sure it is.

**Principles**

1. **Evidence before opinion.** Every verdict points to a frame and a measurement.  
2. **Cannot assess is a feature.** An honest unassessable result beats a guess.  
3. **The standard is data, not code.** Changing a rule should not require rewriting the app (and the reviewers may change a rule live).  
4. **Plain language outside, rigor inside.**

Future expansion into additional exercises is a potential opportunity, not part of the initial MVP commitment. 

---

## **8\. Value Proposition**

| For | Value |
| :---- | :---- |
| **Self-coached lifter** | See your own squat from the side, per rep, with depth and bar path judged against a stated standard, and find out what to fix first. |
| **Coach** | A consistent, cited first-pass review that follows *your* methodology and can be updated when the standard is. |
| **Gym / program owner** | A feature that is trustworthy because it declines to over-claim, with a standard you control. |

**One-line pitch :** *"Upload a side-view squat; get every rep tracked, annotated and judged against a written technique standard, with proof for each call and an honest 'can't tell' when the video doesn't allow it."*

---

## **9\. Core Product Capabilities**

Capabilities are tagged by origin.

| ID | Capability | Origin |
| :---- | :---- | :---- |
| C1 | Video upload with progress, status, failure messaging | **\[MANDATORY\]**  |
| C2 | Stated supported formats, duration limits and recording requirements in UI | **\[MANDATORY\]** |
| C3 | Multi-rep support | **\[MANDATORY\]**  |
| C4 | Landmark tracking: hips, knees, ankles and points for torso/back angle | **\[MANDATORY\]** |
| C5 | Barbell tracking and bar path display | **\[MANDATORY\]**  |
| C6 | Repetition identification and bottom-position identification | **\[MANDATORY\]**  |
| C7 | Playable annotated video or synchronized overlays that follow actual movement | **\[MANDATORY\]**  |
| C8 | Observed vs. estimated distinction; explicit handling of occlusion, poor framing, uncertain tracking | **\[MANDATORY\]**  |
| C9 | Document-derived reusable skill: criteria with page/section citations, separate from app code, with assessable vs. not-assessable-from-side-view classification | **\[MANDATORY\]**  |
| C10 | Per-rep findings with result, evidence (timestamp/frame, measurement), explanation, feedback, uncertainty | **\[MANDATORY\]** |
| C11 | Overall summary | **\[MANDATORY\]**  |
| C12 | Defined behavior when document or video lacks information | **\[MANDATORY\]**  |
| C13 | Disclosure of mocked components and manual steps | **\[MANDATORY\]**  |
| C14 | Skill change reflected in assessment without app rewrite (needed for the live review change \[A p.3\]) | **\[MANDATORY\]**  |
| C15 | Video quality pre-check (is it side view? is the lifter fully in frame?) with early, specific rejection or warnings | **\[PROPOSED\]** |
| C16 | Confidence indicator per measurement and per finding | **\[PROPOSED\]** (supports C8) |
| C17 | "Fix this first" prioritization of findings | **\[PROPOSED\]** |
| C18 | Interactive Timestamp & Frame-scrubbing evidence viewer linked from each finding | **\[PROPOSED\]** |
| C19 | In-App Skill Inspector Drawer read-only (or live-reloadable) UI panel displaying the active agent skill rules and page citations to demonstrate rule-grounding and support live rule-change testing during review.  | **\[PROPOSED\]**  |

---

## **10\. Key Differentiators**

1. **Epistemic Honesty by Design:** Unlike consumer fitness apps that output confident scores regardless of camera angle, this system enforces a strict `cannot assess` gate for frontal/transverse plane mechanics (e.g., 30° toe angle, shoulder-width heel stance, knee-toe parallel tracking) and occluded joints.  
2. **Zero-Code Rule Governance:** Separating the coaching standard into a structured skill artifact allows live modification of assessment rules (e.g., changing depth tolerance or bar-placement criteria) without touching frontend or CV code.  
3. **Strict Adherence to Reference Terminology:** Uses exact biomechanical definitions from the source text (e.g., *hip crease below top of patella*, *midfoot balance point*, *hip drive*, *scapular spine shelf*) rather than generic fitness jargon.  
   

---

## **11\. Assumptions and Constraints**

## **11.1 Product Assumptions**

| ID | Assumption | Status |
| ----- | ----- | ----- |
| A1 | Users will provide a side-view squat recording. | Required. |
| A2 | A single recording may contain multiple repetitions. | Required. |
| A3 | The application will evaluate movements against the supplied reference. | Required. |
| A4 | Pretrained computer vision models are preferable to training a new model within the time box. | Proposed technical assumption. |
| A5 | The initial interface will be web-based. | Proposed product decision; subject to architecture review. |
| A6 | The first version will prioritize a single-person recording. | Proposed MVP assumption. |
| A7 | Measurements derived from image coordinates will be treated as estimates where appropriate. | Proposed reliability principle. |
| A8 | Processing may take time depending on video duration and available compute resources. | Technical assumption. |

## **11.2 Technical Constraints**

* ### Video analysis depends on recording quality and camera positioning.

* ### Body landmarks may be occluded by the barbell, clothing or equipment.

* ### Some anatomical landmarks are estimated rather than directly visible.

* ### A two-dimensional side-view recording cannot establish every three-dimensional movement characteristic.

* ### Barbell tracking may be affected by plates, background objects and visual obstruction.

* ### The application must distinguish observed measurements from inferred values.

* ### LLM-generated conclusions must remain grounded in the extracted evidence.

* ### The application must not fabricate missing observations.

## **11.3 Time Constraints**

### The assignment specifies an approximate 4–6 hour implementation window.

### Therefore, the MVP must prioritize:

* ### A working upload-to-results experience.

* ### Reliable core landmark tracking.

* ### Repetition detection.

* ### Basic barbell trajectory tracking.

* ### A reusable reference-derived assessment skill.

* ### Evidence-linked assessment.

* ### A functional annotated-video experience.

### Advanced features must not compromise delivery of the required end-to-end flow.

## **11.4 Out of scope** 

* ### A commercial pricing model.

* ### Specify user authentication requirements.

* ### No persistent user accounts.

* ### A production-scale backend.

* ### Any required cloud provider or technology stack.

### These should remain implementation decisions rather than assumed requirements.

###    

### 11.5 Source-grounded facts the product relies on, and their limits

These are documented here so later documents do not drift.

| Topic | What the reference actually says | Limit / gap |
| :---- | :---- | :---- |
| **Depth** | Hips must drop below level with the top of the patellas (Fig 2-1). Landmarks: top of the patella (A) and the hip joint, "as identified by the apex in the crease of the shorts" (B). The B side of the plane formed by the two points "must drop below parallel with the ground." \[Ref p.2, p.15\] | No numeric tolerance. The "crease of the shorts" landmark is not directly given by standard pose models; mapping the model hip point to it is a **\[PROPOSED\] approximation** that must be disclosed with uncertainty. |
| **Parallel vs. confusion** | Fig 2-10 shows quarter, half, a position "often confused with parallel" (thigh undersurface parallel to the ground), true parallel per Fig 2-1, and "ass-to-grass." \[Ref p.17\] | Fig 2-10 is a visual catalogue; there are no measurements. |
| **Bar path** | Most efficient bar path is a straight vertical line; the bar should be kept directly over the midfoot through the complete ROM. \[Ref p.6, p.11\] | No numeric tolerance. The text says that at heavy loads "essentially zero" deviation is tolerable, and at light loads the bar "may be forward of the midfoot in a position of stability." \[Ref p.8, p.11\] Because load is unknown from video, **any pass/fail threshold on bar deviation is an \[OPEN QUESTION\]**. |
| **Back angle** | Defined as the angle between the plane of the torso and the floor, assumed horizontal. Back angle is "more vertical or more horizontal." \[Ref p.9, p.11\] At the unloaded bottom position the text says "about 45 degrees," "not at all vertical." \[Ref p.22\] Warns of "too vertical" and "too horizontal." \[Ref p.35\] | "About 45 degrees" is a descriptive value for the unloaded bottom position, not stated as a loaded pass/fail band. No tolerance is given. |
| **Hip and knee angle** | Hip angle \= femur vs. plane of torso; knee angle \= femur vs. tibia. "More open / more closed." \[Ref p.9, p.11\] | No numeric targets. Can be *measured* and *reported*, but not graded against a number. |
| **Knee position** | "Knees just a little in front of your toes" at the bottom. \[Ref p.22\] Knees "shoved out" parallel to the feet. \[Ref p.14, p.22\] | Fore-aft knee-to-toe is partly visible from the side; **knees tracking parallel to feet (lateral)** is a frontal-plane property and is not reliably visible from a side view. |
| **Eye gaze** | Look down at a floor point about 4-5 feet ahead; chin slightly down; do not look at the ceiling. \[Ref p.23, p.24, p.26\] | Eye direction is hard to recover from side-view pose models. Head/neck orientation may be a **coarse proxy only**. |
| **Hip drive** | Come out of the bottom "by driving your butt straight up in the air. Up, not forward." \[Ref p.22\] Lifting the chest instead of driving the hips "will kill your power" by making the back angle too vertical. \[Ref p.35\] | Qualitative. A proxy could compare hip vs. shoulder rise and back-angle change during ascent; the proxy is **\[PROPOSED\]** and must not be shown as a document threshold. |
| **Bar placement on back** | Low-bar: just below the spine of the scapula. \[Ref p.13, p.29\] Too high is the common error. \[Ref p.35\] | Side view may show bar height relative to the shoulder, but identifying the scapular spine is not feasible from 2D pose; likely **cannot assess** or low-confidence only. |
| **Stance** | Heels about shoulder-width, toes out about 30 degrees. \[Ref p.14, p.19, p.32\] | Toe-out angle and stance width are **top/front-view properties**; not assessable from a side view. |
| **Rack / unrack / grip / chalk / empty bar first** | Rack height at about mid-sternum; step back out of the rack, never rack by stepping backward; grip, thumbs on top, chalk, "Always an empty bar at first." \[Ref p.26-p.32\] | Mostly setup or equipment properties; some **rack-in-by-stepping-backward** behavior may be visible only if the full set start/end is in the video. |

---

## **12\. Product Scope**

## **12.1 In Scope – MVP**

| Feature | Description | Priority |
| ----- | ----- | ----- |
| Video Upload | Accept a side-view squat recording. | P0 |
| Video Validation | Validate supported format and recording constraints. | P0 |
| Processing Status | Communicate processing progress and failures. | P0 |
| Pose Estimation | Identify and track relevant body landmarks. | P0 |
| Barbell Tracking | Track the visible barbell and estimate its path. | P0 |
| Rep Detection | Identify multiple squat repetitions. | P0 |
| Bottom Detection | Identify the bottom position of each repetition. | P0 |
| Movement Measurements | Estimate relevant angles and positions. | P0 |
| Video Annotation | Generate synchronized visual overlays. | P0 |
| Assessment Skill | Extract and structure supplied squat standards. | P0 |
| AI Assessment | Evaluate available evidence against the skill. | P0 |
| Structured Feedback | Generate per-repetition findings and explanations. | P0 |
| Uncertainty Handling | Identify unassessable criteria. | P0 |
| Common Sample | Demonstrate the supplied common sample. | P0 |
| Difficult Video Test | Demonstrate handling of an unsuitable or difficult recording. | P0 |

## **12.2 Out of Scope – Initial MVP**

The following are not required by the assignment and are excluded from the initial implementation unless time permits.

* Training a custom pose-estimation model from scratch.  
* Creating a large-scale exercise dataset.  
* Real-time camera-based squat coaching.  
* Live voice coaching.  
* Automatic weight or load identification.  
* Medical diagnosis or injury prediction.  
* Three-dimensional biomechanical reconstruction.  
* Muscle activation measurement.  
* Estimation of actual muscle recruitment.  
* Personalized training programs.  
* User accounts and social features.  
* Subscription and payment systems.  
* Production-scale multi-user infrastructure.  
* Support for multiple exercise types.  
* Full professional coaching replacement.

## **12.3 Future Opportunities**

Potential future directions include:

* Additional exercise assessments.  
* Comparison of performance across sessions.  
* Long-term movement tracking.  
* Personalized technique improvement history.  
* Coach dashboards.  
* Multi-camera analysis.  
* Three-dimensional pose estimation.  
* Broader movement assessment using configurable reference documents.

These are exploratory opportunities and are not commitments for the hiring assignment.

- 

---

## **13\. MVP Definition**

**MVP \= the smallest implementation that proves the complete experience** \[A p.1\] on a newly uploaded video.

### 13.1 MVP must include

1. **Upload screen** with supported formats, duration limit, recording requirements; upload progress and processing status; readable errors.  
2. **Pipeline** producing per-frame landmarks (hips, knees, ankles, plus torso points), a bar track, rep segmentation, bottom frames and per-point confidence.  
3. **Annotated playback** (video or synchronized overlay): skeleton, bar path, rep and bottom markers.  
4. **Document-derived skill** (cited, separate file/data) driving an embedded agent that returns structured findings.  
5. **Findings UI:** overall summary plus per-rep findings with result, timestamp/frame, measurement, explanation, feedback and uncertainty; a clearly visible capability map of what could not be assessed.  
6. **Honest failure modes:** at least a visible "cannot assess" and a visible low-confidence path.  
7. **Disclosure panel/notes:** mocked parts, manual steps, known limitations.

### 13.2 MVP criteria priority (proposed starting point, not a source requirement)

The assessable-from-side-view criteria we expect to attempt first. This ordering is a **\[PROPOSED\]** judgment based on how well each is measurable, and must be validated in the skill-extraction document:

| Priority | Criterion | Why |
| :---- | :---- | :---- |
| 1 | **Depth** (hip vs. top of patella) \[Ref p.2, p.15\] | The document's most emphasized criterion ("proper depth is essential" \[Ref p.21\]); directly measurable per rep at the bottom frame |
| 2 | **Bar path vertical / over midfoot** \[Ref p.6, p.11\] | Core document principle; requires bar tracking and a midfoot estimate |
| 3 | **Back angle** measured and reported (torso vs. horizontal) \[Ref p.9, p.22\] | Measurable; grading limited by absence of a numeric tolerance |
| 4 | **Knee position relative to toes, hip/knee angles** as reported measurements \[Ref p.9, p.22\] | Measurable; grading limited |
| 5 | **Hip drive proxy** (up not forward) \[Ref p.22, p.35\] | Qualitative; proxy only; low confidence |
| 6 | Eye gaze / bar placement | Likely "cannot assess" or very low confidence |
| 7 | Stance, toe angle, grip, rack and setup items | Not assessable from side view; listed as "cannot assess" with reason |

### 

### 13.4 MVP Experience 

A user should be able to:

1. Open the application.  
2. Upload a supported side-view squat video.  
3. Understand whether the video is valid.  
4. Observe processing status.  
5. Receive an annotated video.  
6. View tracked landmarks and barbell trajectory.  
7. Navigate individual squat repetitions.  
8. Inspect bottom positions and relevant measurements.  
9. View the assessment for each repetition.  
10. Understand the evidence supporting each finding.  
11. Receive actionable feedback.  
12. See when a criterion cannot be assessed.

### 13.5 Explicitly deferred from MVP

Accounts, history, sharing, native apps, multi-lift support, real-time mode, report export.

---

## **14\. Success Criteria**

Two sets: **assignment-level** success (what evaluators check) and **product-level** targets (our proposals).

### 14.1 Assignment-level success **\[MANDATORY\]**

| \# | Criterion |
| :---- | :---- |
| S1 | New uploaded video flows through upload \> analysis \> annotation \> feedback |
| S2 | Common sample processed; plus at least one difficult or unsuitable recording |
| S3 | Annotations visibly match the actual movement (landmark placement, bar path) |
| S4 | Every finding cites a source section and has result, evidence, explanation, actionable feedback and uncertainty |
| S5 | No unsupported thresholds presented as document requirements |
| S6 | Skill is separate from code and can be changed so that the assessment changes |
| S7 | Mocks and manual steps disclosed; limitations stated honestly |
| S8 | Build note, AI-use account (with one caught mistake), costs, time, trade-offs submitted |
| S9 | Team can explain the critical path, debug an incorrect result and show a skill change effect live |

### 14.2 Product-level targets **\[PROPOSED\]**

These are our internal targets for the prototype, not assignment requirements. They are intentionally verifiable by hand on a small number of videos.

| \# | Target | How verified |
| :---- | :---- | :---- |
| T1 | Landmark overlays visually align with the body in spot-checked frames (start, bottom, top of each rep) on the common sample | Manual frame-by-frame review; evidence screenshots |
| T2 | Rep count and bottom frames match a manual count on the common sample | Manual count |
| T3 | Bar path overlay follows the bar through at least the common sample; failure cases documented | Manual review |
| T4 | On a deliberately poor video (occlusion, wrong angle, bad lighting), the system returns "cannot assess" or low-confidence results instead of confident verdicts | Test with a hard clip |
| T5 | Changing one rule in the skill file changes the output on the same video, with no application code change | Live demonstration |
| T6 | A non-technical reviewer can state, after one run, what the verdict was and where the evidence is | Short usability check |
| T7 | Per-video processing time and cost are measured and reported | Logged |

---

## 15\. Risks and Opportunities

### 15.1 Risks

| ID | Risk | Likelihood / Impact | Mitigation (proposed) |
| :---- | :---- | :---- | :---- |
| R1 | **Pose estimation errors** (far-side limb confusion, hips hidden by plates/clothing, motion blur) give wrong angles or depth | High / High | Per-point confidence; observed vs. estimated labels; prefer "cannot assess" when confidence is low; visual spot-check |
| R2 | **Barbell tracking** is unreliable (thin object, plate ends, partial occlusion) | High / High | Track plate or bar end as a stable proxy; show tracking confidence; degrade to "bar path cannot assess" |
| R3 | **Depth landmark mismatch:** reference uses the "crease of the shorts" for the hip point, which pose models do not output \[Ref p.2\] | High / High | Disclose the approximation; show an uncertainty margin; do not overclaim near-threshold cases |
| R4 | **Qualitative rules without thresholds** tempt invented numbers | High / High | Skill stores `threshold: none` where the document gives none; "cannot assess" or report-only behavior; list as open questions |
| R5 | **Load unknown from video** while the document's balance tolerance depends on load \[Ref p.8, p.11\] | High / Medium | Do not hard-fail bar offset by load; present as measurement with explanation |
| R6 | **Camera angle not truly side-on, or camera moving**, distorts angles | Medium / High | Pre-check and warning; disclose in uncertainty |
| R7 | **Common sample may be high-bar or otherwise differ** from the low-bar standard | Medium / Medium | Inspect the sample early; document; bar-placement criterion may be "cannot assess" |
| R8 | **LLM hallucination:** agent invents rules or citations | Medium / High | Agent restricted to skill content; citations must resolve to skill entries; validation step on output |
| R9 | **Time box overrun** (4-6 hours) from scope creep | High / High | Keep to MVP; proposed enhancements only if time remains |
| R10 | **Polish over accuracy** misdirects effort | Medium / High | Assignment weights accuracy over polish \[A p.3\] |
| R11 | **Hosting / compute limits** for video processing | Medium / Medium | Short clips; allow reproducible local launch with explanation \[A p.3\] |
| R12 | **Live review change** (new video or rule edit) breaks a brittle pipeline \[A p.3\] | Medium / High | Keep skill as data; avoid hard-coding rules; rehearse a rule edit |
| R13 | **Safety wording:** the reference makes strong claims (for example, injury and ACL statements \[Ref p.18-p.19\]) that must not be turned into medical advice | Medium / Medium | Feedback limited to technique per the standard; no injury claims generated by the app |

### 15.2 Opportunities

- **Trust as a differentiator:** a tool that says "cannot assess" is rare and defensible.  
- **Standard-as-data** could extend to other lifts or other coaching standards later (not in scope now).  
- **Capability map** (what the video can and cannot judge) can guide users to better recordings, and could later suggest an additional front-view clip for stance and knee-tracking criteria.  
- **Coach-in-the-loop** workflow: coaches review flagged reps and edit the standard (future direction).  
- **Commercial story** for the pitch: reduce coach review time, provide consistent feedback, and a white-label embedding for gyms and apps. **\[ASSUMPTION\]** pending discovery with real customers.

---

*End of Document 01\. Next in sequence Document 02 PRD* 