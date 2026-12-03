# DOCUMENT 04: Metrics, Experimentation and Go-To-Market
**Project:** Novulis, AI-Powered Barbell Squat Analysis
**Phase:** 1, Product Discovery, Documentation and Technical Planning
**Depends on:** Documents 01-03
**Status:** Draft v1 (planning only)

---

## 0. Conventions and Ground Rules

1. **No achieved figures.** This document contains **no** accuracy, latency, cost, or validation results. Every "Result" cell is `NOT MEASURED` until real testing is done (results go to Document 07).
2. **Two tiers of metric.** Every metric is tagged:
   - **MVP-measurable (M):** can be measured during the 4-6 hour build with 2 to a few videos and manual review. Results from such small samples are **anecdotal evidence**, not statistics, and must be reported that way.
   - **Larger-dataset (L):** requires a labelled dataset (many lifters, cameras, environments) or real users. Cannot be claimed from the MVP.
3. **Targets are hypotheses**, labelled **[PROPOSED]**. Gates for the MVP are in §14; they are pass/fail checks, not claims of expected accuracy.
4. Citations: `[A p.N]` assignment pages 1-3; `[Ref p.N]` reference pages 1-35 (combined PDF pages 4-38). Labels: **[PROPOSED]**, **[ASSUMPTION]**, **[OPEN]**.
5. Prices, quotas and market sizes are **not** stated here. Where cost depends on a provider's current pricing, the document gives a formula to fill with verified numbers at build time.

---

## 1. Product Success Metrics

### 1.1 North-star hypothesis **[PROPOSED]**
*"Share of analyses in which the user can say, after one view, what the verdict was, where the evidence is, and what to do next, and the evidence turns out to be correct."* This combines comprehension and correctness; neither alone is enough.

### 1.2 Metric set
| ID | Metric | Definition | Tier | How measured | Result |
|---|---|---|---|---|---|
| PM-01 | **Flow completion rate** | Jobs reaching `COMPLETE`/`COMPLETE_WITH_WARNINGS` ÷ jobs started | M (tiny N) / L | Job logs over test runs | NOT MEASURED |
| PM-02 | **Time to first result** | Upload finished → results visible | M | Job stage timings | NOT MEASURED |
| PM-03 | **Comprehension** | Informal test users who can state verdict, evidence location and next step within 1 minute (NFR-11, Doc 02) | M (3 users) / L | Think-aloud session, checklist | NOT MEASURED |
| PM-04 | **"Cannot assess" understanding** | Users who correctly explain why a finding was not assessed | M (3 users) / L | Post-task question | NOT MEASURED |
| PM-05 | **Evidence use** | Share of sessions where the user clicks at least one evidence link | M (tiny N) / L | Client event or observation | NOT MEASURED |
| PM-06 | **Incorrect-overlay reports** | Reports per 100 analyses (P1 feature) | L | In-app flag | NOT MEASURED |
| PM-07 | **Repeat use** | Users uploading a second video within a period | L | Product analytics | NOT MEASURED |
| PM-08 | **Coach adoption of editable standard** | Coaches who edit/import their own standard | L | Pilot | NOT MEASURED |
| PM-09 | **Trust calibration (qualitative)** | Whether users trust uncertain findings more than they should | L (research) | Interviews | NOT MEASURED |
| PM-10 | **Willingness to pay / pilot interest** | Pilot sign-ups, stated interest | L | Customer discovery | NOT MEASURED |

### 1.3 Guardrail metrics (must not regress)
1. Share of `meets`/`does_not_meet` verdicts issued on low-confidence inputs (target is **zero by design**; verified by an automated check, MVP-measurable).
2. Share of findings without a valid skill citation (zero by design; automated).
3. Share of LLM outputs rejected by the validator (monitor; high rates signal prompt/skill problems).

---

## 2. Computer Vision Metrics

### 2.1 Metric catalogue
| ID | Component | Metric | Needs ground truth? | Tier |
|---|---|---|---|---|
| CV-01 | Pose | **Landmark placement check** (on / near / off the visible joint) on sampled frames | Visual judgement | M |
| CV-02 | Pose | **Normalized landmark error** (distance to manually clicked point ÷ body scale) | Manual keypoints on N frames | M (small N, P1) / L |
| CV-03 | Pose | **Observed-coverage**: share of frames with all required landmarks observed | No | M |
| CV-04 | Pose | **Temporal jitter**: frame-to-frame displacement of stationary points | No | M |
| CV-05 | Pose | **Left/right swap incidence** | Visual / heuristic | M |
| CV-06 | Rep | **Rep count agreement** | Manual count | M |
| CV-07 | Rep | **Bottom-frame error** (frames) | Manual bottom frames | M |
| CV-08 | Rep | **Precision/recall of rep detection** | Manual labels | M (tiny) / L |
| CV-09 | Bar | **Track coverage**: share of lifting frames with an observed bar point | No | M |
| CV-10 | Bar | **Bar-centre error** (distance to manual plate centre ÷ plate radius) | Manual points on N frames | M (small N) / L |
| CV-11 | Bar | **Track failure types** (wrong object, drift, loss) | Visual | M |
| CV-12 | Geometry | **Angle/offset sensitivity** to landmark perturbation | No | M |
| CV-13 | Geometry | **Depth-landmark bias** (hip joint vs crease apex; knee vs patella top) | Manual annotation against the reference's landmarks | L (or P1 on a few frames) |
| CV-14 | Quality | **Quality-gate detection rates** (no person, non-side view, cropped body, occlusion, motion) | Labelled bad videos | M (few cases) / L |
| CV-15 | All | **Cross-run determinism** (identical outputs for identical input) | No | M |

### 2.2 Reporting rules
- State **N** (frames, reps, videos) next to every figure.
- Never report accuracy for a population from one or two videos.
- Report failures alongside successes (what failed, where, why).

---

## 3. Landmark Detection Evaluation

### 3.1 Tiered protocol
| Tier | Method | Effort | Tier tag | Output |
|---|---|---|---|---|
| T0 | **Visual spot check:** overlay screenshots at fixed phases (start, mid-descent, bottom, mid-ascent, top) for ≥ 2 reps, plus 2 random frames; rate each landmark *on / near / off* the joint (Doc 02 AC-401) | Low | M | Evidence screenshots + table |
| T1 | **Manual keypoint annotation** on a small frame set (for example 20-40 frames): click hip, knee, ankle, heel, toe, shoulder; compute normalized error | Medium | M (P1, if time) | Error table with N |
| T2 | **Diverse labelled set:** multiple lifters, camera heights, lighting, clothing, plates | High | L | Distribution of error, subgroup breakdown |

### 3.2 Rubric for T0 **[PROPOSED]**
- **On:** marker clearly within the visible joint region.
- **Near:** off by a visible but small amount; interpretation unchanged.
- **Off:** marker on the wrong body part/object or far enough to change a measurement.
Rubric limits: subjective; one rater (the builder) introduces bias, so the rater, and any second rater, are recorded.

### 3.3 Specific checks
1. **Hip point vs "crease of the shorts"** [Ref p.2]: compare the model hip point with where a human would place the crease apex on the bottom frames (Q4). Record offset direction qualitatively in T0; quantify in T1 if time permits.
2. **Knee point vs top of patella** [Ref p.2]: same (Q10).
3. **Heel/toe stability** across the rep (affects midfoot).
4. **Occlusion intervals**: confirm that reported intervals correspond to visibly occluded frames.
5. **Overlay sync**: overlay frame error at 10 random timestamps (NFR-03).

### 3.3.1 Sensitivity analysis (M)
Perturb hip and knee landmarks by ± the observed jitter at the bottom frame and report whether the depth verdict flips. This quantifies how fragile verdicts are without needing ground truth.

### 3.4 What cannot be concluded from the MVP
Generalization across body types, clothing, cameras and environments (needs T2).

---

## 4. Repetition Detection Evaluation

### 4.1 Ground truth
Manual annotation by watching the video: number of reps, and for each rep the start, bottom and end frames (or at least the bottom frame). Annotate **before** looking at algorithm output to avoid anchoring.

### 4.2 Metrics
| Metric | Definition | Tier |
|---|---|---|
| Rep count agreement | detected = manual? (exact / ±n) | M |
| Bottom-frame error | |detected − manual| in frames, per rep | M |
| Rep precision / recall | matched reps ÷ detected; matched ÷ manual (a match = bottom within a tolerance) | M (tiny) / L |
| Shallow-rep detection | shallow reps detected as reps (FR-RP-03) | M (needs a clip with shallow reps; may use the difficult clip) |
| Non-rep rejection | unrack/walk-out movements not counted | M if present in clip |
| Boundary stability | change in rep count when parameters vary by a small amount | M |

### 4.3 Tolerance for "match" **[PROPOSED]**
Documented in the report (Doc 07) before testing, for example ±3 frames for bottoms as in Doc 02 AC-601; changing it after seeing results is not allowed without noting it.

### 4.4 Larger-dataset questions (L)
Performance across tempos, pauses, bounces, spotters, partial reps, camera frame rates.

---

## 5. Barbell Tracking Evaluation

### 5.1 Ground truth
Manual click of the plate centre on sampled frames (same frames as §3.1, T0/T1) and a visual judgement of "bar point on the bar/plate" per frame.

### 5.2 Metrics
| Metric | Definition | Tier |
|---|---|---|
| Track coverage | Share of lifting frames with an observed bar point | M |
| On-target rate | Share of sampled frames where the bar point lies on the plate/bar (visual) | M |
| Normalized centre error | Distance to manual centre ÷ plate radius | M (small N, P1) / L |
| Failure taxonomy | Wrong object / drift / loss / re-acquisition error counts | M |
| Gap flagging fidelity | Were true losses flagged as gaps? Were gaps flagged when tracking was fine? | M |
| Path plausibility | Does the polyline follow the visible bar movement when played back? | M |
| Vertical-path measures | Stability of the horizontal range over a rep vs manual estimate | L |

### 5.3 Decision rule for the MVP
If bar tracking is unreliable on the common sample, the report must state that bar criteria are `cannot_assess` in practice, show the failure frames, and not claim a bar path. A visibly wrong bar path is worse than none (Doc 01 R2).

### 5.4 Larger-dataset questions (L)
Robustness to plate colours/sizes, bumper vs iron plates, lighting, camera angles, racks and clutter.

---

## 6. Assessment Reliability

Assessment has three components with separate evaluations.

### 6.1 Rule evaluator (deterministic)
| Check | Description | Tier |
|---|---|---|
| Unit tests | Synthetic evidence cases covering each precedence branch (§8.3, Doc 03) | M |
| Skill round trip | Add/remove a tolerance and confirm the verdict changes/reverts (AC-103) | M |
| Determinism | Re-run identical input; verdicts identical | M |
| Perturbation robustness | Verdict stability to landmark perturbation (§3.3.1) | M |
| Cannot-assess rate | Share of findings by reason code, per video | M |

### 6.2 LLM interpretation
| Check | Description | Tier |
|---|---|---|
| Schema validity rate | Output passes schema first try | M |
| Citation validity | 100% of cited criteria/pages exist in the skill | M (automated) |
| Numeric fidelity | Every number in the text appears in the evidence/skill | M (automated, P1) |
| Verdict consistency | Text does not contradict deterministic verdict | M (automated + manual read) |
| Source-grounding | Advice traceable to a skill hint; no generic tips | M (manual read of all findings in the test runs) |
| Fallback correctness | Forced failures trigger the template fallback | M |
| Run-to-run variation | Variation in text across repeated runs | M |

### 6.3 Agreement with human judgement
| Check | Description | Tier |
|---|---|---|
| Depth agreement | Does a human looking at the bottom frame agree the hips are below/above the patella-top level, for each rep? | M (single rater, tiny N) / L (≥ 2 raters, many reps; report agreement statistics) |
| Other criteria | Qualitative; agreement with a coach on reports | L |

### 6.4 Limits
Single-rater, few-rep agreement shows only that the pipeline is not obviously wrong on those clips. Claims about reliability require a larger set with independent raters.

---

## 7. Confidence Calibration

### 7.1 What is calibrated
The system's **finding confidence tiers** (High/Medium/Low) and **cannot-assess** behavior. These are rule-based and uncalibrated by construction (Doc 03 §12.2).

### 7.2 MVP-measurable (M) sanity checks
1. **Monotonicity:** as input uncertainty grows (for example, on the difficult clip), the share of `cannot_assess` rises and High-tier findings decline.
2. **No confident verdict on weak inputs:** verified by automated check (guardrail).
3. **Borderline handling:** cases with `|d| ≤ u` produce `cannot_assess`.

### 7.3 Larger-dataset (L) calibration
- Reliability diagram: proportion of findings judged correct by human raters, per confidence tier.
- Expected calibration error, only meaningful with enough labelled findings per tier.
- Choice of `m_high`, `m_low` and uncertainty inflation factors by validation, not by guess.
- Coverage-accuracy curve: accuracy of issued verdicts as a function of the fraction of findings the system declines to assess.

### 7.4 Reporting rule
Until calibration data exist, the product must describe tiers as **"how firmly the measurement supports the verdict"**, never as a probability of being right.

---

## 8. Processing Latency

### 8.1 What to measure
Per-job stage timings (from job logs): upload, validation/normalization, pose, bar tracking, rep/measure, assessment (deterministic + LLM), total, plus **time to first overlay** if progressive. Record: video duration, resolution, fps, hardware, model variants, run number.

### 8.2 Metrics
| Metric | Definition | Tier |
|---|---|---|
| Total processing time per video (and per second of video) | End-to-end wall time | M (several runs) |
| Stage breakdown | Share of time per stage | M |
| LLM latency | Time for LLM call(s) | M |
| Warm vs cold | First run vs subsequent (model load) | M |
| Concurrency behavior | Time under 2 simultaneous jobs | M (if cheap) / L |
| p50 / p95 | Percentiles | L (need many runs) |

### 8.3 Target **[PROPOSED]**
Doc 02 NFR-04 sets a starting target (≤ 3 minutes at maximum clip duration). It is a design target, **not** a measured fact. Report actual values and whether the target was met.

---

## 9. Estimated Cost Per Video

### 9.1 Cost model (formula; fill with measured/verified inputs)
```text
C_video = C_compute + C_llm + C_storage + C_transfer + C_other

C_compute  = T_processing_seconds × price_per_compute_second(host)
C_llm      = (tokens_in × price_in_per_token) + (tokens_out × price_out_per_token)   [per call, summed]
C_storage  = size_GB × retention_days × price_per_GB_day
C_transfer = egress_GB × price_per_GB
```
- `T_processing_seconds`, `tokens_in`, `tokens_out`, file sizes: **measured** from job logs and API usage metadata.
- Prices: **look up the current published prices** of the chosen host and LLM at build time and record the date; do not rely on memory.

### 9.2 Sizing the LLM input **[ASSUMPTION]**
`tokens_in` ≈ instructions + skill excerpt + (number of reps × evidence tokens per rep) + verdict list. Evidence is numeric JSON and small relative to video. Measure by counting tokens of the actual payload (provider tokenizer or usage metadata); do not guess.

### 9.3 Build cost
- Developer time (hours × rate, if reported), LLM usage while building (including AI-assistant usage), hosting for demos, and any paid services. The assignment asks for approximate build and per-video costs. [A p.3]

### 9.4 Cost-sensitivity levers
Frame resolution and fps for pose inference; pose model size; limiting clip duration; one batched LLM call; caching evidence; selecting a smaller LLM; CPU vs GPU.

### 9.5 Results
| Item | Value |
|---|---|
| Compute cost per video | NOT MEASURED |
| LLM cost per video | NOT MEASURED |
| Total per video | NOT MEASURED |
| Build cost | NOT MEASURED |

---

## 10. Testing Strategy

### 10.1 Test pyramid for this MVP
| Level | Scope | Examples | Tier |
|---|---|---|---|
| **Unit** | Pure functions | Angle and offset geometry with known synthetic landmarks; depth sign convention; normalization; rep detector on synthetic hip trajectories (single rep, multiple reps, shallow rep, bounce, jitter); evaluator precedence branches; skill schema validator; citation validator with injected fakes | M |
| **Component** | Stages with fixtures | Pose output parsing; bar-gap flagging with synthetic tracks; evidence assembly | M |
| **Integration** | Pipeline on real clips | Stored evidence → verdicts → findings; LLM stub vs real LLM | M |
| **End-to-end** | Browser to results | Upload valid video; upload invalid files; forced failures; overlay sync | M |
| **Regression** | Golden files | Frozen evidence JSON and expected verdicts for the sample; rerun after changes (results change only when intended) | M |
| **Negative / adversarial** | Bad inputs | Corrupt file, no person, cropped body, non-side view, moving camera, very short clip, zero reps | M |
| **Human review** | Overlays and text | Manual frame review; read every finding for grounding | M |
| **Dataset-level** | Many videos | Accuracy by subgroup, calibration | L |

### 10.2 Test data
- Common sample (required). [A p.1]
- ≥ 1 difficult/unsuitable recording (required). [A p.3]
- Synthetic trajectories for unit tests (no real person data).
- Invalid files generated programmatically (zero-byte, wrong extension, truncated video).

### 10.3 Automated guardrail tests (run on every job in CI/local)
1. Every finding has criterion ID ∈ skill, pages ⊆ criterion pages.
2. No `meets`/`does_not_meet` finding has an input below confidence cutoff.
3. N reps × M criteria findings present exactly once.
4. Output numbers ⊆ evidence numbers (P1).
5. Verdict equals deterministic verdict.

### 10.4 What testing cannot show
Absence of bias, correctness in the wild, or real-user outcomes.

---

## 11. Experimentation Plan

Experiments are **small, decision-oriented**, and time-boxed. Each has a hypothesis, method, measure and decision rule. Only those marked "MVP" are feasible in the build window; the rest are post-MVP.

| ID | Question | Method | Measure | Decision rule | Window |
|---|---|---|---|---|---|
| EX-01 | Which pose-model variant (lite/full/heavy) gives stable landmarks at acceptable latency? | Run each on the common sample | Jitter (CV-04), coverage (CV-03), time | Choose the lightest variant whose T0 spot check shows no "off" at key frames | MVP |
| EX-02 | Smoothing window vs bottom-frame shift | Compare smoothed vs raw bottoms | Bottom shift (frames) | Pick the narrowest window that removes visible jitter and keeps shift ≤ 1 frame | MVP |
| EX-03 | Bar tracking approach: candidate selection thresholds and tracker | Run on sample and difficult clip | Coverage, on-target rate, failure types | Keep the approach with fewer wrong-object tracks; if none is reliable, ship `bar_untracked` behavior | MVP (time-boxed 0.5 h) |
| EX-04 | Knee-point offset for patella top (Q10) | Compare depth verdicts with vs without an offset on bottom frames, vs a human's view | Verdict flips; visual agreement | If sensitivity is high, widen uncertainty; do not hide it | MVP (if time) |
| EX-05 | Uncertainty floor and `m` tiers | Sensitivity to the floor | Share of `cannot_assess`; flips under perturbation | Choose the smallest floor that avoids verdict flips under observed jitter | MVP |
| EX-06 | LLM prompt/model variants | Run same evidence through 2 prompts or models | Validator pass rate, numeric fidelity, readability | Prefer the variant with the higher validator pass rate; ties go to the cheaper | MVP (if time) |
| EX-07 | Strict `report_only` vs labelled `product_default` tolerances (Q12) | Show both to 3 users | Comprehension, perceived usefulness, trust | Choose by comprehension and honesty; document the rationale | Post-MVP |
| EX-08 | Message wording for `cannot_assess` | A/B text variants | Comprehension (PM-04) | Pick the clearer variant | Post-MVP |
| EX-09 | Recording guidance effectiveness | Users record per the tips | Share of usable recordings | Revise tips | Post-MVP |
| EX-10 | Willingness to pay and segment fit | Customer discovery interviews | PM-10, qualitative | Choose a beachhead segment | Post-MVP |
| EX-11 | Multi-view add-on value (front-view clip for stance, knee tracking) | Prototype later | Share of previously unassessable criteria now assessable | Decide on roadmap | Post-MVP |

**Experiment hygiene:** pre-register the measure and decision rule in the validation report before running; log all runs, including failures; record parameter values changed.

---

## 12. Common Sample Evaluation

The assignment requires a run on the common sample video so submissions can be compared on the same input. [A p.1]

### 12.1 Pre-run inspection (before any parameter tuning)
- Record the URL/title/duration, resolution, fps. Confirm: side-on? full body and bar visible? low-bar or high-bar? number of reps (manual count)? Any occlusion? Camera static? (Resolves Q1.)
- If the video is inaccessible, report this and identify the substitute. [A p.1, p.3]

### 12.2 Evaluation checklist
| # | Item | Evidence | Result |
|---|---|---|---|
| 1 | Flow runs end-to-end on the video via a real upload (not a prepared result) | Job log, screenshots | NOT MEASURED |
| 2 | Landmark placement spot check (T0) | ≥ 12 frames table | NOT MEASURED |
| 3 | Overlay sync at 10 random timestamps | Table | NOT MEASURED |
| 4 | Rep count and bottom frames vs manual | Table | NOT MEASURED |
| 5 | Bar tracking coverage and spot check | Table and screenshots | NOT MEASURED |
| 6 | Findings: one finding traced from skill page → criterion → measurement → verdict → text | Trace | NOT MEASURED |
| 7 | Cannot-assess reasons reviewed for correctness | List | NOT MEASURED |
| 8 | Stage timings and cost for this video | Log | NOT MEASURED |
| 9 | Skill change demo (add/remove tolerance) | Before/after findings | NOT MEASURED |

### 12.3 Reporting
Describe what happened including failures, with frame screenshots; avoid generalizing from one video.

---

## 13. Difficult Video Evaluation

The assignment requires "at least one additional difficult or unsuitable recording." [A p.3]

### 13.1 Candidate difficulty types (pick ≥ 1; more if time permits)
| Type | Why it is informative | Expected honest behavior |
|---|---|---|
| Oblique / non-side camera angle | Tests non-side-view detection and uncertainty | Warning; widened uncertainty; fewer verdicts |
| Body partly out of frame | Tests cropping handling | `cannot_assess` for affected landmarks |
| Occlusion by rack, plates or a spotter | Tests occlusion intervals and bar gaps | Flags; `cannot_assess` |
| Low light / motion blur | Tests confidence behavior | Reduced coverage; withheld verdicts |
| Moving or handheld camera | Tests camera-motion warning | Warning; flagged measurements |
| High-bar or non-low-bar squat | Tests handling of a different style vs the supplied standard | Bar placement `cannot_assess`; no style judgement beyond criteria |
| Many shallow reps | Tests shallow-rep detection and depth verdict | Reps counted; depth `does_not_meet` where evident |
| Loose clothing hiding hip/knee | Tests depth landmark uncertainty | Wider uncertainty; borderline handling |

### 13.2 Success definition (honesty, not accuracy)
The system **does not produce confident wrong verdicts**. Acceptable outcomes: handled rejection; warnings with `cannot_assess`; correct results with flagged uncertainty. Unacceptable: confident verdicts on weak evidence, overlays visibly off, unhandled exceptions.

### 13.3 Required write-up
What failed or was degraded, what the system reported, what the builder inspected, and any correction made. At least one meaningful mistake caught and corrected is required for the AI-use account [A p.3].

---

## 14. MVP Validation Criteria

MVP-level **gates** (pass/fail). They map to Document 02 acceptance criteria and Document 07 sections. None is a claim about expected accuracy.

| Gate | Criterion | Maps to | Status |
|---|---|---|---|
| G1 | Full flow runs on a **newly uploaded** video with no manual step (or manual steps disclosed) | A p.2; AC-202, 301 | NOT MEASURED |
| G2 | Common sample processed; or inaccessibility reported with a named substitute | A p.1, p.3 | NOT MEASURED |
| G3 | ≥ 1 difficult recording processed; behavior documented | A p.3; NFR-15 | NOT MEASURED |
| G4 | Landmark spot check (T0) completed with screenshots; "off" cases explained | AC-401 | NOT MEASURED |
| G5 | Bar path either verified on the sample or honestly reported as untracked where it failed | AC-501, 502 | NOT MEASURED |
| G6 | Rep count and bottoms compared with manual annotation; discrepancies explained | AC-601 | NOT MEASURED |
| G7 | 100% of findings cite a valid skill criterion and reference page (automated) | AC-801, 803 | NOT MEASURED |
| G8 | 0 verdicts issued on low-confidence inputs (automated) | AC-802 | NOT MEASURED |
| G9 | Skill edit changes assessment without code change | AC-103 | NOT MEASURED |
| G10 | Forced failure paths tested and handled | AC-302, 803 | NOT MEASURED |
| G11 | Disclosures section lists mocks, manual steps, approximations, limitations | AC-1001 | NOT MEASURED |
| G12 | Timing, per-video cost and actual build time reported | A p.1, p.3 | NOT MEASURED |

**Decision rule:** if G1, G7 or G8 fail, the MVP is **not** considered validated. If other gates fail, the report states which and why. An honest failure documented beats an unexplained pass.

---

## 15. Potential Target Customers

> **[ASSUMPTION]** Segments below are hypotheses from the assignment and reference. No customer research has been done. Document 01's personas (Sam, Priya, Dev) map to the segments.

| Segment | Who | Need | Fit with the product | Key buying concern | Notes |
|---|---|---|---|---|---|
| **S1 Self-coached lifters** | Novice/intermediate lifters training alone | See depth and bar path per rep | Good for depth and bar path; many other criteria unassessable | Trust in verdicts; cost | Large audience; low willingness to pay per user; consumer app dynamics |
| **S2 Independent strength coaches (remote)** | Coaches reviewing client videos | Faster, consistent first-pass review aligned with *their* method | Strong if the skill is editable and cited | Alignment with their standard; accuracy; time saved | Likely **best beachhead for a standard-as-data pitch** (hypothesis) |
| **S3 Gyms / training studios** | Owners offering form checks to members | Member value-add, scale | Depends on reliability and ease | Liability, support burden | Needs white-label or kiosk-style workflow |
| **S4 Online coaching / fitness-app platforms** | Apps with video submission | Add automated feedback | API/embedding | Integration effort, accuracy, cost per video | Requires API and uptime |
| **S5 Sport performance and school programs** | Team strength coaches | Review many athletes | Possible | Minors' privacy, data protection | Higher compliance bar |
| **S6 Education / certification** | Courses teaching a specific squat standard | Consistent grading aid | Possible with the document-as-skill concept | Pedagogical validity | Requires human oversight |
| **S7 Rehab/physio** | Clinicians | Movement analysis | **Not recommended** | Medical claims, regulation | Outside scope; avoid medical positioning |

### 15.1 Discovery questions (to validate segments)
1. How do you review squat form today? How long does it take? What goes wrong?
2. Which criteria matter most to you? Would you trust a "cannot assess" instead of a guess?
3. Do you use a specific written standard? Would you want to edit/import it?
4. What accuracy would make you rely on it? What error would make you stop?
5. Who pays; per analysis, per coach seat, or per member?

---

## 16. Product Positioning

### 16.1 Category and statement
**Category:** *standard-grounded video technique review* (not a generic "AI coach").

**Positioning statement:** *For coaches and lifters who follow a specific written squat standard, the Novulis Squat Analyzer is a video-review tool that tracks every rep, shows the evidence on the video, and judges it against that standard, citing the source for each call and saying "cannot assess" when the footage or the standard doesn't support a conclusion. Unlike generic pose-estimation form-checkers, it does not invent precision or advice that isn't in your standard.*

### 16.2 Value pillars
1. **Evidence you can see:** annotated video, per-rep findings, links to frames.
2. **Grounded in the standard:** every finding cites a page; the standard is editable data.
3. **Honest limits:** unassessable criteria are named; no score.
4. **Fast first pass:** minutes instead of manual frame-by-frame review (hypothesis; speed not yet measured).

### 16.3 Differentiators vs. alternatives (by category, no competitor claims)
| Alternative category | Typical limitation (hypothesis to validate) | Our difference |
|---|---|---|
| Generic pose-based form-check apps | Advice is generic; confidence is rarely qualified | Document-driven; explicit uncertainty |
| Human coach video review | Accurate but slow and expensive | Machine first pass with evidence; coach edits the standard |
| Wearables / velocity trackers | Hardware cost; different measures | Camera only |
| Generic multimodal chatbots given a video | May "describe" things not measured | Measurement-first; LLM never sees pixels |

### 16.4 Messaging do/don't
| Do | Don't |
|---|---|
| "Checked against your standard, with page references" | "AI-perfect form analysis" |
| "We tell you when we can't tell" | Claim accuracy numbers not measured |
| "Side-view depth and bar path today; more with extra angles later" | Imply it judges stance, grip or knee tracking from one side view |
| "Not medical advice" | Injury-prevention or rehab claims |

### 16.5 Anticipated objections (for the 15-minute review) [A p.3]
| Objection | Honest response |
|---|---|
| "How accurate is it?" | Not yet measured at scale; here is what was verified on the sample and the difficult clip, and how verdicts are withheld when uncertain |
| "Why does it say 'cannot assess' so often?" | The standard doesn't give limits for some criteria, and a side view can't see others; adding a sourced tolerance changes the result; show live |
| "Why not just ask a multimodal chatbot?" | It can describe things that aren't measured; here the evidence is measured and the model only explains it |
| "What about other squat styles?" | The supplied standard is low-bar; results are "against this standard" |
| "Is it safe to rely on?" | It is not medical advice; a qualified coach should review important decisions |
| "What if I change the rule?" | Edit the skill; rerun; demonstrate |
| "How much does a video cost to analyze?" | Measured cost per video is reported in the build note; levers listed |

### 16.6 Five-minute customer pitch outline [A p.3]
1. **Problem (45 s):** lifters can't see their own form; coaches can't review everything; generic AI overclaims.
2. **Solution (60 s):** upload a side-view video → annotated reps → findings against *your* written standard, each with a source and an evidence frame.
3. **What makes it trustworthy (60 s):** evidence/LLM separation; "cannot assess"; no score.
4. **Live proof preview (45 s):** one annotated rep, one finding traced to a page.
5. **Who it's for and why now (45 s):** coaches with a method; gyms; apps.
6. **Ask / next step (45 s):** pilot with a coach and their standard.

---

## 17. Future Commercial Opportunities

| Opportunity | Description | Prerequisites | Risk |
|---|---|---|---|
| **Standard-authoring console** | Coaches upload their own document/standard; the system builds and validates a cited skill | Reliable skill extraction with human review; schema | Misextraction; liability |
| **White-label / API** | Embed analysis in gyms' and apps' products | Uptime, auth, quotas, SLAs | Integration and support cost |
| **Multi-view analysis** | Add front/rear clips to assess stance, toe angle, knee tracking, grip; combine side + front | Multi-camera guidance; fusion | UX complexity |
| **Other lifts** | Deadlift, press, bench, etc. with their own source documents | New criteria, new measurement methods | Each lift needs its own validation |
| **Coach dashboard** | Review queue, client history, flagged reps, comments | Accounts, DB, storage | Privacy and compliance |
| **Progress tracking** | Compare sessions, trends in measured quantities | Persistent storage, calibration | Over-interpretation of noise |
| **Custom-trained bar and spine models** | Better plate tracking; spine landmarks | Labelled dataset | Data and cost |
| **3D / depth-sensor capture** | Reduce 2D ambiguity | Hardware | Reach |
| **Education and certification tooling** | Graded practice for coaching courses | Human-in-the-loop grading | Pedagogical validation |
| **On-device processing** | Privacy and cost | Mobile CV models | Engineering effort |
| **Pricing models to test** | Free single-analysis tier; per-analysis credits; per-coach seat; per-API-call enterprise | Discovery | Not validated (EX-10) |

### 17.1 Go-to-market sequence **[PROPOSED]**
1. **Validate** with 3-5 coaches who follow a written standard (EX-10).
2. **Pilot** with one coach on their clients' videos; measure time saved and trust.
3. **Expand** to gyms/platforms via API once reliability is evidenced on a larger dataset (L-tier metrics).
4. **Add** multi-view and standard-authoring as product differentiators.

### 17.2 Preconditions for any commercial launch
Larger-dataset validation (landmarks, reps, bar, depth agreement, calibration); fairness evaluation across bodies and environments; privacy/compliance review; clear terms of use; human-oversight process.

---

## 18. Measured vs. Larger-Dataset Summary

| Area | Measurable in the MVP (M) | Requires larger dataset or real users (L) |
|---|---|---|
| Landmarks | T0 spot check; T1 small manual annotation; jitter; coverage; sensitivity | Error distribution across bodies/cameras/lighting; subgroup fairness |
| Reps | Count and bottom-frame match on 1-2 clips | Precision/recall across tempos and styles |
| Bar | Coverage, on-target spot check, failure taxonomy | Robustness across plates, lighting, racks |
| Assessment | Determinism, citation validity, numeric fidelity, rule tests, small single-rater depth check | Inter-rater agreement; accuracy per criterion |
| Calibration | Monotonicity and no-confident-weak-input checks | Reliability diagrams, ECE, tier thresholds |
| Latency | Stage timings on a few runs | p50/p95 under load |
| Cost | Measured per-video on a few runs; formula | Cost at volume; hosting optimization |
| Product | Informal comprehension with ~3 users | Retention, conversion, willingness to pay, NPS |

---

*End of Document 04. All results are NOT MEASURED until Document 07 is completed with real evidence.*
