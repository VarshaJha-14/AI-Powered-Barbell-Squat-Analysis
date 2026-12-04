"""Deterministic Layer-2 Rule Evaluator (Document 03 §8.3 & §8.4)."""

from __future__ import annotations

from typing import Any

from app import config
from app.assess.skill_loader import LoadedSkill
from app.schemas.models import CannotAssessReason, EvidenceDocument, LimitationSource, RepEvidence, VerdictResult


def _tolerance_label(crit: dict[str, Any]) -> str | None:
    tol = crit.get("tolerance")
    if not tol:
        return None
    if tol.get("tolerance_source") == "product_default":
        return "product default, not in the supplied document"
    pages = tol.get("source_pages") or []
    return f"document rule (Ref p.{', p.'.join(str(p) for p in pages)})"


def _confidence_tier(margin_ratio: float, all_observed: bool) -> str:
    m_high = float(config.ENGINEERING_PARAMS["confidence_margin_high"])
    m_low = float(config.ENGINEERING_PARAMS["confidence_margin_low"])
    if all_observed and margin_ratio >= m_high:
        return "high"
    if all_observed and margin_ratio >= m_low:
        return "medium"
    return "low"


def _pick_primary_measurement(crit: dict[str, Any], rep_ev: RepEvidence) -> tuple[str | None, dict[str, Any] | None]:
    m_names = crit.get("measurements") or []
    if not m_names:
        return None, None
    primary = m_names[0]
    m_obj = rep_ev.measurements.get(primary)
    if m_obj is None:
        return primary, None
    return primary, m_obj.model_dump()


def _check_input_quality(
    crit: dict[str, Any],
    rep_ev: RepEvidence,
    primary_m: dict[str, Any] | None,
) -> tuple[CannotAssessReason, LimitationSource] | None:
    """Check if required measurements or inputs are missing/untracked/occluded."""
    cid = crit["id"]
    is_bar_crit = cid in ("SQ-BAR-PATH", "SQ-BAR-MIDFOOT")

    if primary_m is None:
        if is_bar_crit:
            return "bar_untracked", "video"
        return "video_quality", "video"

    if primary_m.get("value") is None:
        reason = primary_m.get("null_reason") or ""
        if "bar" in reason or is_bar_crit:
            return "bar_untracked", "video"
        if "occlu" in reason:
            return "occlusion", "video"
        return "video_quality", "video"

    inputs: dict[str, str] = primary_m.get("inputs") or {}
    if any(v in ("missing", "gap") for v in inputs.values()):
        if is_bar_crit and any(k.startswith("bar") and v in ("missing", "gap") for k, v in inputs.items()):
            return "bar_untracked", "video"
        return "occlusion", "video"

    return None


def evaluate_criterion_for_rep(
    crit: dict[str, Any],
    rep_ev: RepEvidence,
) -> dict[str, Any]:
    """
    Deterministic precedence (Doc 03 §8.3):
    1. Criterion class `not_assessable_side_view` -> cannot_assess (not_side_view_observable, document/video)
    2. Rep flagged `incomplete_start` / `incomplete_end` / `incomplete` -> cannot_assess (incomplete_rep, video)
    3. Required input missing/gap or below cutoff -> cannot_assess (occlusion | video_quality | bar_untracked, video)
    4. Mode `report_only` or `proxy` with no tolerance -> cannot_assess (no_tolerance_in_document, document), measurement still attached
    5. Mode `threshold` (or tolerance present): compare margin to uncertainty -> borderline or verdict
    """
    cid = crit["id"]
    assessability = crit["assessability"]
    mode = crit["evaluation_mode"]
    tol = crit.get("tolerance")
    tol_label = _tolerance_label(crit)

    primary_name, primary_m = _pick_primary_measurement(crit, rep_ev)
    # Gather extra measurements referenced by this criterion
    all_measurements: dict[str, Any] = {}
    for m_name in crit.get("measurements") or []:
        if m_name in rep_ev.measurements:
            all_measurements[m_name] = rep_ev.measurements[m_name].model_dump()

    ev_id = primary_m["id"] if primary_m else None
    ev_frame = primary_m["frame"] if primary_m else rep_ev.bottom_frame
    ev_ts = primary_m["timestamp_s"] if primary_m else rep_ev.timestamps_s.get("bottom", 0.0)

    def _pack(
        result: VerdictResult,
        reason: CannotAssessReason | None = None,
        lim_src: LimitationSource | None = None,
        conf_tier: str | None = None,
    ) -> dict[str, Any]:
        return {
            "rep": rep_ev.rep,
            "criterion_id": cid,
            "criterion_name": crit["name"],
            "plain_name": crit["plain_name"],
            "source": crit["source"],
            "assessability": assessability,
            "evaluation_mode": mode,
            "result": result,
            "cannot_assess_reason": reason,
            "limitation_source": lim_src,
            "tolerance_label": tol_label,
            "confidence_tier": conf_tier,
            "error_priority": int(crit.get("error_priority", 99)),
            "evidence": {
                "id": ev_id,
                "frame": ev_frame,
                "timestamp_s": ev_ts,
                "measurement": primary_m,
                "all_measurements": all_measurements,
            },
        }

    # 1. Not assessable from side view
    if assessability == "not_assessable_side_view" or mode == "not_assessable":
        return _pack("cannot_assess", "not_side_view_observable", "video")

    # 2. Incomplete rep
    flags = set(rep_ev.flags or [])
    if flags & {"incomplete", "incomplete_start", "incomplete_end"}:
        return _pack("cannot_assess", "incomplete_rep", "video")

    # 3. Missing / untracked / occluded input
    q_fail = _check_input_quality(crit, rep_ev, primary_m)
    if q_fail is not None:
        return _pack("cannot_assess", q_fail[0], q_fail[1])

    # 4. Report-only or proxy without tolerance
    if mode in ("report_only", "proxy") and tol is None:
        return _pack("cannot_assess", "no_tolerance_in_document", "document")

    # 5. Threshold evaluation (or tolerance added to a criterion)
    assert primary_m is not None
    val = float(primary_m["value"])
    unc = float(primary_m.get("uncertainty") or config.ENGINEERING_PARAMS["uncertainty_floor_norm"])
    inputs = primary_m.get("inputs") or {}

    # Doc 03 §12.3 & §8.4: for SQ-DEPTH, any estimated/below-cutoff input in bottom window -> cannot_assess
    if cid == "SQ-DEPTH" and any(v != "observed" for v in inputs.values()):
        return _pack("cannot_assess", "occlusion", "video")

    threshold_val = float(tol["value"]) if tol else 0.0
    direction = (tol or {}).get("direction", "above_or_equal")

    if direction == "above_or_equal":
        margin = val - threshold_val
    elif direction == "below_or_equal":
        margin = threshold_val - val
    else:  # abs_lte
        margin = threshold_val - abs(val)

    if abs(margin) <= unc:
        return _pack("cannot_assess", "borderline", "video")

    all_obs = all(v == "observed" for v in inputs.values())
    tier = _confidence_tier(abs(margin) / max(unc, 1e-6), all_obs)

    if margin > unc:
        return _pack("meets_standard", None, None, tier)
    return _pack("does_not_meet_standard", None, None, tier)


def evaluate_evidence(evidence: EvidenceDocument, skill: LoadedSkill) -> list[dict[str, Any]]:
    verdicts: list[dict[str, Any]] = []
    for rep_ev in evidence.reps:
        for crit in skill.raw["criteria"]:
            verdicts.append(evaluate_criterion_for_rep(crit, rep_ev))
    return verdicts
