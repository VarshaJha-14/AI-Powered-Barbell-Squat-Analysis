"""Deterministic template fallback for Layer-3 narration (FR-AS-09, ERR-11)."""

from __future__ import annotations

from typing import Any

from app.assess.skill_loader import LoadedSkill
from app.schemas.models import EvidenceDocument


def _format_measurement(m: dict[str, Any] | None) -> str:
    if not m or m.get("value") is None:
        return "no valid measurement"
    val = m["value"]
    unc = m.get("uncertainty")
    unit = m.get("unit", "")
    if unc is not None:
        return f"{val:.3f} ± {unc:.3f} {unit}".strip()
    return f"{val:.3f} {unit}".strip()


def build_template_finding_text(
    verdict: dict[str, Any],
    crit: dict[str, Any],
) -> tuple[str, str, str]:
    """Generate grounded, plain-language explanation, feedback, and uncertainty text without an LLM."""
    result = verdict["result"]
    reason = verdict.get("cannot_assess_reason")
    lim_src = verdict.get("limitation_source")
    ev = verdict["evidence"]
    primary_m = ev.get("measurement")
    ev_id = ev.get("id")
    frame = ev.get("frame")
    ts = ev.get("timestamp_s")
    hints = crit.get("feedback_hints") or {}

    if result == "meets_standard":
        m_str = _format_measurement(primary_m)
        explanation = (
            f"Evidence {ev_id} at frame {frame} ({ts:.2f}s) measured {m_str}, "
            f"which satisfies the document requirement ({crit['statement']})."
        )
        feedback = "Depth meets the supplied reference criterion on this repetition; aim to maintain this consistency across sets."
        tier = verdict.get("confidence_tier") or "medium"
        inputs = (primary_m or {}).get("inputs") or {}
        input_desc = ", ".join(f"{k}: {v}" for k, v in inputs.items()) or "observed"
        uncertainty = (
            f"Confidence tier is {tier} (margin exceeds propagated 2D uncertainty; landmark inputs: {input_desc}). "
            f"Note: {crit.get('approximation_notes', '2D pose joint centers approximate anatomical landmarks.')}"
        )
        return explanation, feedback, uncertainty

    if result == "does_not_meet_standard":
        m_str = _format_measurement(primary_m)
        explanation = (
            f"Evidence {ev_id} at frame {frame} ({ts:.2f}s) measured {m_str}, "
            f"which falls short of the document standard ({crit['statement']})."
        )
        dnm_hints = hints.get("does_not_meet") or []
        if dnm_hints:
            feedback = dnm_hints[0]["text"]
        else:
            feedback = "Review the bottom frame overlay and check stance, knees-out alignment, and depth commitment per the reference."
        tier = verdict.get("confidence_tier") or "medium"
        inputs = (primary_m or {}).get("inputs") or {}
        input_desc = ", ".join(f"{k}: {v}" for k, v in inputs.items()) or "observed"
        uncertainty = (
            f"Confidence tier is {tier} (margin exceeds propagated 2D uncertainty; landmark inputs: {input_desc}). "
            f"Note: {crit.get('approximation_notes', '2D pose joint centers approximate anatomical landmarks.')}"
        )
        return explanation, feedback, uncertainty

    # cannot_assess
    ca_hints = hints.get("cannot_assess") or {}
    reason_text = ca_hints.get(reason) if reason else None
    src_label = "document limitation" if lim_src == "document" else "video/tracking limitation"

    if reason == "no_tolerance_in_document" and primary_m and primary_m.get("value") is not None:
        m_str = _format_measurement(primary_m)
        explanation = (
            f"Evidence {ev_id} at frame {frame} ({ts:.2f}s) measured {m_str}. "
            f"Verdict is cannot assess ({src_label}): {reason_text or 'the supplied document defines no numeric tolerance.'}"
        )
        rep_hints = hints.get("report_only") or []
        if rep_hints:
            feedback = rep_hints[0]["text"]
        else:
            feedback = "Use the displayed measurement and video overlay as descriptive context alongside the reference."
    elif reason == "not_side_view_observable":
        explanation = (
            f"Cannot assess from this side-view recording ({src_label}): "
            f"{reason_text or crit.get('assessability_reason', 'Not observable in a 2D side view.')}"
        )
        feedback = "This criterion requires in-person coach observation or a front/45-degree camera angle rather than a side view."
    elif reason == "borderline":
        m_str = _format_measurement(primary_m)
        explanation = (
            f"Evidence {ev_id} at frame {frame} ({ts:.2f}s) measured {m_str}, which falls inside the uncertainty margin around the threshold. "
            f"Cannot assess ({src_label}): the system withholds a verdict on borderline cases."
        )
        feedback = "Inspect the bottom-position overlay frame directly, or record with a clearer hip-height side view and fitted shorts."
    else:
        explanation = (
            f"Cannot assess due to {reason or 'insufficient evidence'} ({src_label}): "
            f"{reason_text or 'required landmarks or barbell tracking were unavailable or below confidence.'}"
        )
        feedback = "Re-record from a clean, well-lit side view keeping your full body, feet, and barbell plates unobstructed."

    inputs = (primary_m or {}).get("inputs") or {}
    input_desc = ", ".join(f"{k}: {v}" for k, v in inputs.items())
    if primary_m and primary_m.get("uncertainty") is not None:
        uncertainty = f"Propagated 2D uncertainty is ±{primary_m['uncertainty']:.3f} {primary_m.get('unit', '')}; inputs: {input_desc or 'n/a'}."
    else:
        uncertainty = f"Limitation source: {lim_src or 'video'}. {crit.get('approximation_notes', 'No reliable measurement available for this criterion.')}"

    return explanation, feedback, uncertainty


def build_template_narrative(
    evidence: EvidenceDocument,
    verdicts: list[dict[str, Any]],
    skill: LoadedSkill,
) -> str:
    rep_count = len(evidence.reps)
    depth_verdicts = [v for v in verdicts if v["criterion_id"] == "SQ-DEPTH"]
    meets = sum(1 for v in depth_verdicts if v["result"] == "meets_standard")
    fails = sum(1 for v in depth_verdicts if v["result"] == "does_not_meet_standard")
    ca_depth = sum(1 for v in depth_verdicts if v["result"] == "cannot_assess")

    parts = [
        f"Detected {rep_count} squat repetition(s) from the {evidence.working_side}-side camera view (lifter facing {evidence.facing})."
    ]
    if depth_verdicts:
        parts.append(
            f"For squat depth (the primary document-threshold criterion), {meets} rep(s) met standard, "
            f"{fails} rep(s) did not meet standard, and {ca_depth} rep(s) could not be assessed."
        )
    parts.append(
        "Qualitative and non-side-view criteria from the 35-page standard are reported with measurements where observable and marked cannot assess where the document provides no numeric limit or where side-view geometry cannot observe them."
    )
    return " ".join(parts)
