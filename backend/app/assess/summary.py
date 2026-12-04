"""Findings assembler, deterministic summary, capability map, and disclosures."""

from __future__ import annotations

from typing import Any

from app import config
from app.assess.evaluator import evaluate_evidence
from app.assess.fallback import build_template_finding_text, build_template_narrative
from app.assess.llm_adapter import generate_structured_json
from app.assess.prompts import build_narration_prompts
from app.assess.skill_loader import LoadedSkill
from app.assess.validator import validate_llm_output
from app.schemas.models import (
    CapabilityMapEntry,
    EvidenceDocument,
    Finding,
    FindingEvidenceRef,
    JobWarning,
    RepInfo,
    ResultsEnvelope,
)


def run_assessment(
    job_id: str,
    evidence: EvidenceDocument,
    reps: list[RepInfo],
    skill: LoadedSkill,
    warnings: list[JobWarning],
) -> tuple[list[dict[str, Any]], ResultsEnvelope, dict[str, Any]]:
    """
    Execute Layer-2 deterministic evaluator, Layer-3 LLM narration (with 1 retry),
    Layer-4 validator, and template fallback if needed.
    """
    verdicts = evaluate_evidence(evidence, skill)

    llm_narrations: dict[tuple[int, str], dict[str, Any]] = {}
    overall_narrative: str | None = None
    narrative_origin: str = "template"
    llm_meta: dict[str, Any] = {
        "provider": config.LLM_PROVIDER,
        "model": config.LLM_MODEL if config.LLM_API_KEY and config.LLM_PROVIDER != "none" else "template_only",
        "attempts": 0,
        "validator_passed": False,
        "validator_errors": [],
        "fallback_used": True,
        "tokens_in": 0,
        "tokens_out": 0,
        "latency_s": 0.0,
    }

    if config.LLM_API_KEY and config.LLM_PROVIDER not in ("", "none"):
        sys_prompt, usr_prompt = build_narration_prompts(evidence, verdicts, skill)
        retry_prompt = usr_prompt
        for attempt in range(1, 3):
            llm_meta["attempts"] = attempt
            call_res = generate_structured_json(sys_prompt, retry_prompt)
            llm_meta["tokens_in"] += call_res.tokens_in
            llm_meta["tokens_out"] += call_res.tokens_out
            llm_meta["latency_s"] = round(llm_meta["latency_s"] + call_res.latency_s, 3)

            if call_res.data is None:
                llm_meta["validator_errors"].append(f"Attempt {attempt}: {call_res.error}")
                continue

            ok, errs = validate_llm_output(call_res.data, skill, evidence, verdicts)
            if ok:
                llm_meta["validator_passed"] = True
                llm_meta["fallback_used"] = False
                narrative_origin = "llm"
                overall_narrative = call_res.data.get("overall_narrative")
                for item in call_res.data.get("findings", []):
                    llm_narrations[(item["rep"], item["criterion_id"])] = item
                break

            llm_meta["validator_errors"].extend(errs)
            retry_prompt = (
                usr_prompt
                + "\n\nPrevious JSON failed validation with errors:\n"
                + "\n".join(errs)
                + "\nFix every error and return valid JSON."
            )

    if overall_narrative is None:
        overall_narrative = build_template_narrative(evidence, verdicts, skill)
        narrative_origin = "template"

    # Assemble final Finding objects: NEVER copy verdicts/frames/measurements/pages from LLM!
    findings: list[Finding] = []
    for v in verdicts:
        crit = skill.criteria_by_id[v["criterion_id"]]
        key = (v["rep"], v["criterion_id"])
        llm_item = llm_narrations.get(key)

        if llm_item is not None:
            explanation = llm_item["explanation"]
            feedback = llm_item["feedback"]
            uncertainty_txt = llm_item["uncertainty_text"]
            text_origin = "llm"
        else:
            explanation, feedback, uncertainty_txt = build_template_finding_text(v, crit)
            text_origin = "template"

        ev = v["evidence"]
        findings.append(
            Finding(
                rep=v["rep"],
                criterion_id=v["criterion_id"],
                criterion_name=v["criterion_name"],
                plain_name=v["plain_name"],
                source=v["source"],
                assessability=v["assessability"],
                evaluation_mode=v["evaluation_mode"],
                result=v["result"],
                cannot_assess_reason=v.get("cannot_assess_reason"),
                limitation_source=v.get("limitation_source"),
                tolerance_label=v.get("tolerance_label"),
                evidence=FindingEvidenceRef(
                    id=ev.get("id"),
                    frame=ev.get("frame"),
                    timestamp_s=ev.get("timestamp_s"),
                    measurement=ev.get("measurement"),
                ),
                confidence_tier=v.get("confidence_tier"),
                error_priority=v["error_priority"],
                explanation=explanation,
                feedback=feedback,
                uncertainty=uncertainty_txt,
                text_origin=text_origin,  # type: ignore[arg-type]
            )
        )

    # Counts by criterion
    counts_by_criterion: dict[str, dict[str, int]] = {}
    for crit in skill.raw["criteria"]:
        cid = crit["id"]
        c_findings = [f for f in findings if f.criterion_id == cid]
        counts_by_criterion[cid] = {
            "meets_standard": sum(1 for f in c_findings if f.result == "meets_standard"),
            "does_not_meet_standard": sum(1 for f in c_findings if f.result == "does_not_meet_standard"),
            "cannot_assess": sum(1 for f in c_findings if f.result == "cannot_assess"),
        }

    # Capability map
    capability_map: list[CapabilityMapEntry] = []
    not_assessed: list[dict[str, Any]] = []
    for crit in skill.raw["criteria"]:
        cid = crit["id"]
        cnt = counts_by_criterion[cid]
        c_findings = [f for f in findings if f.criterion_id == cid]
        reasons = sorted({f.cannot_assess_reason for f in c_findings if f.cannot_assess_reason})
        tol_label = None
        if crit.get("tolerance"):
            tol_label = (
                "product default, not in the supplied document"
                if crit["tolerance"].get("tolerance_source") == "product_default"
                else "document rule"
            )

        if cnt["meets_standard"] > 0 or cnt["does_not_meet_standard"] > 0:
            status_summary = "Assessed with threshold"
        elif any(f.evidence.measurement and f.evidence.measurement.get("value") is not None for f in c_findings):
            status_summary = "Measured (report only)"
        else:
            status_summary = "Not assessable"

        reason_desc = crit["assessability_reason"]
        if reasons:
            reason_desc = f"{reason_desc} (Reasons: {', '.join(reasons)})"

        capability_map.append(
            CapabilityMapEntry(
                criterion_id=cid,
                criterion_name=crit["name"],
                plain_name=crit["plain_name"],
                reference_pages=crit["source"]["reference_pages"],
                sections=crit["source"]["sections"],
                assessability=crit["assessability"],
                evaluation_mode=crit["evaluation_mode"],
                tolerance_label=tol_label,
                counts=cnt,
                status_summary=status_summary,
                reason=reason_desc,
            )
        )

        if cnt["meets_standard"] == 0 and cnt["does_not_meet_standard"] == 0:
            not_assessed.append(
                {
                    "criterion_id": cid,
                    "criterion_name": crit["name"],
                    "reasons": reasons,
                    "limitation_sources": sorted({f.limitation_source for f in c_findings if f.limitation_source}),
                }
            )

    # Fix this first (FR-RS-07: failed criteria ordered by Ref p.35 error list)
    failed_findings = sorted(
        [f for f in findings if f.result == "does_not_meet_standard"],
        key=lambda x: (x.error_priority, x.rep),
    )
    fix_first = [
        {
            "rep": f.rep,
            "criterion_id": f.criterion_id,
            "criterion_name": f.criterion_name,
            "error_priority": f.error_priority,
            "reference_pages": f.source.get("reference_pages", []),
            "timestamp_s": f.evidence.timestamp_s,
            "frame": f.evidence.frame,
            "feedback": f.feedback,
        }
        for f in failed_findings
    ]

    key_observations: list[str] = []
    if failed_findings:
        reps_failed = sorted({f.rep for f in failed_findings})
        key_observations.append(
            f"Squat depth did not meet the document standard on repetition(s) {', '.join(map(str, reps_failed))}."
        )
    depth_meets = [f for f in findings if f.criterion_id == "SQ-DEPTH" and f.result == "meets_standard"]
    if depth_meets:
        key_observations.append(
            f"Squat depth met the document standard on {len(depth_meets)} of {len(reps)} detected repetition(s)."
        )
    borderline = [f for f in findings if f.cannot_assess_reason == "borderline"]
    if borderline:
        key_observations.append(
            f"{len(borderline)} depth check(s) fell inside the uncertainty margin (borderline) and were withheld."
        )
    if evidence.video_quality.get("bar_tracked_ratio", 0.0) < 0.5:
        key_observations.append("Barbell tracking coverage was limited; bar-dependent criteria were marked cannot assess.")

    next_steps: list[str] = []
    if failed_findings:
        next_steps.append("Inspect the bottom-position frames highlighted in 'Fix this first' and review the depth reference line.")
    if any(f.cannot_assess_reason in ("occlusion", "video_quality", "bar_untracked") for f in findings):
        next_steps.append(
            "For occluded or untracked segments, re-film from a well-lit perpendicular side view with your whole body and plates unobstructed."
        )
    if any(f.cannot_assess_reason == "not_side_view_observable" for f in findings):
        next_steps.append(
            "Have a coach or front-view clip check stance width, toe angle, knee tracking, and bar placement, which are not observable from a side view."
        )
    if not next_steps:
        next_steps.append("Use the synchronized video overlay to review bar path and torso angle across repetitions.")

    disclosures = {
        "skill_version": skill.full_version,
        "llm_narration": llm_meta,
        "mocked": [] if config.LLM_API_KEY and config.LLM_PROVIDER != "none" else ["LLM narration disabled (no LLM_API_KEY set); deterministic grounded templates used instead."],
        "manual_steps": [],
        "approximations": [
            "Hip joint center from 2D pose approximates the 'crease of the shorts' apex [Ref p.2].",
            "Knee joint center from 2D pose approximates the 'top of the patella' [Ref p.2].",
            "Torso plane is approximated by the shoulder-to-hip line; spinal curvature is not captured [Ref p.11].",
            "Midfoot is derived as the midpoint between heel and foot-index landmarks [Ref p.8].",
            "Floor horizontal is assumed to align with image horizontal; camera tilt biases back angle [Ref p.11].",
            "Barbell plate center is a 2D proxy for bar center and is subject to perspective parallax.",
        ],
        "parameters": dict(evidence.params),
        "privacy": f"Pose and bar tracking run locally on this server. Video files are never sent to any LLM; retention is {config.RETENTION_HOURS} hours.",
    }

    envelope = ResultsEnvelope(
        job_id=job_id,
        skill_version=skill.full_version,
        standard_name=skill.raw["standard_name"],
        reps_detected=len(reps),
        reps=reps,
        counts_by_criterion=counts_by_criterion,
        not_assessed=not_assessed,
        key_observations=key_observations,
        fix_first=fix_first,
        next_steps=next_steps,
        overall_narrative=overall_narrative,
        narrative_origin=narrative_origin,  # type: ignore[arg-type]
        capability_map=capability_map,
        product_notices=skill.raw.get("product_notices", []),
        disclosures=disclosures,
        warnings=warnings,
        findings=findings,
    )
    return verdicts, envelope, llm_meta
