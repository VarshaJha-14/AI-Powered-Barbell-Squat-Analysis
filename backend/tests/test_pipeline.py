"""Comprehensive pytest suite for Skill Loader, Rule Evaluator, Validator V1-V8, Rep Detector, and API."""

from __future__ import annotations

import copy
import io
import json
import sys
from pathlib import Path

from fastapi import HTTPException, UploadFile
import numpy as np
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.assess.evaluator import evaluate_criterion_for_rep, evaluate_evidence
from app.assess.skill_loader import load_and_validate_skill
from app.assess.summary import run_assessment
from app.assess.validator import validate_llm_output
from app.cv.reps import detect_repetitions
from app.jobs.errors import PipelineError
from app.main import app
from app.schemas.models import EvidenceDocument, MeasurementValue, RepEvidence, RepInfo


def _make_rep_evidence(
    rep: int = 1,
    depth_val: float | None = 0.08,
    depth_unc: float | None = 0.02,
    depth_inputs: dict[str, str] | None = None,
    flags: list[str] | None = None,
    back_angle: float | None = 46.5,
    bar_range: float | None = 0.14,
) -> RepEvidence:
    di = depth_inputs or {"hip": "observed", "knee": "observed"}
    st_d = "missing" if any(v == "missing" for v in di.values()) else ("estimated" if any(v == "estimated" for v in di.values()) else "observed")
    return RepEvidence(
        rep=rep,
        start_frame=10,
        bottom_frame=45,
        end_frame=80,
        timestamps_s={"start": 0.33, "bottom": 1.5, "end": 2.67},
        flags=flags or [],
        measurements={
            "hip_vs_patella_top_vertical": MeasurementValue(
                id=f"E-R{rep}-DEPTH-01",
                name="hip_vs_patella_top_vertical",
                value=depth_val,
                unit="norm_body_scale",
                uncertainty=depth_unc,
                frame=45,
                timestamp_s=1.5,
                inputs=di,  # type: ignore[arg-type]
                status=st_d,  # type: ignore[arg-type]
                null_reason="hip_or_knee_occlusion" if depth_val is None else None,
            ),
            "back_angle_bottom": MeasurementValue(
                id=f"E-R{rep}-BACK-01",
                name="back_angle_bottom",
                value=back_angle,
                unit="deg_from_horizontal",
                uncertainty=2.0,
                frame=45,
                timestamp_s=1.5,
                inputs={"shoulder": "observed", "hip": "observed"},
                status="observed",
            ),
            "bar_horizontal_range": MeasurementValue(
                id=f"E-R{rep}-BARPATH-01",
                name="bar_horizontal_range",
                value=bar_range,
                unit="foot_lengths",
                uncertainty=0.06,
                frame=45,
                timestamp_s=1.5,
                inputs={"bar": "observed" if bar_range is not None else "gap"},
                status="observed" if bar_range is not None else "gap",
                null_reason=None if bar_range is not None else "bar_untracked",
            ),
            "bar_offset_bottom": MeasurementValue(
                id=f"E-R{rep}-BAROFF-01",
                name="bar_offset_bottom",
                value=0.05 if bar_range is not None else None,
                unit="foot_lengths",
                uncertainty=0.12 if bar_range is not None else None,
                frame=45,
                timestamp_s=1.5,
                inputs={"bar": "observed" if bar_range is not None else "gap", "midfoot": "estimated"},
                status="estimated" if bar_range is not None else "gap",
                null_reason=None if bar_range is not None else "bar_untracked",
            ),
        },
    )


def test_skill_loads_all_18_canonical_criteria() -> None:
    skill = load_and_validate_skill()
    assert len(skill.criteria_by_id) == 18
    assert "SQ-DEPTH" in skill.criteria_by_id
    assert "SQ-PROTOCOL" in skill.criteria_by_id
    assert skill.criteria_by_id["SQ-DEPTH"]["evaluation_mode"] == "threshold"
    assert skill.criteria_by_id["SQ-BACK-ANGLE"]["evaluation_mode"] == "report_only"
    assert skill.criteria_by_id["SQ-STANCE"]["assessability"] == "not_assessable_side_view"


def test_skill_rejects_out_of_range_pages(tmp_path: Path) -> None:
    # Copy skill files to tmp_path and inject invalid page 99
    skill_dir = tmp_path / "skill"
    skill_dir.mkdir()
    orig_dir = BACKEND_DIR / "skill"
    for name in ("squat_skill.yaml", "glossary.yaml", "source_index.yaml", "agent_instructions.md"):
        (skill_dir / name).write_text((orig_dir / name).read_text(encoding="utf-8"), encoding="utf-8")
    bad_text = (skill_dir / "squat_skill.yaml").read_text(encoding="utf-8").replace("[2, 15, 17, 35]", "[2, 99]")
    (skill_dir / "squat_skill.yaml").write_text(bad_text, encoding="utf-8")
    with pytest.raises(PipelineError) as exc:
        load_and_validate_skill(skill_dir)
    assert exc.value.error_code == "ERR-12"


def test_depth_evaluator_verdicts_and_borderline() -> None:
    skill = load_and_validate_skill()
    depth_crit = skill.criteria_by_id["SQ-DEPTH"]

    # Meets standard: d > +u
    v_ok = evaluate_criterion_for_rep(depth_crit, _make_rep_evidence(depth_val=0.10, depth_unc=0.02))
    assert v_ok["result"] == "meets_standard"
    assert v_ok["confidence_tier"] == "high"

    # Does not meet: d < -u
    v_fail = evaluate_criterion_for_rep(depth_crit, _make_rep_evidence(depth_val=-0.10, depth_unc=0.02))
    assert v_fail["result"] == "does_not_meet_standard"

    # Borderline: |d| <= u -> cannot_assess (borderline)
    v_border = evaluate_criterion_for_rep(depth_crit, _make_rep_evidence(depth_val=0.015, depth_unc=0.025))
    assert v_border["result"] == "cannot_assess"
    assert v_border["cannot_assess_reason"] == "borderline"
    assert v_border["limitation_source"] == "video"

    # Estimated input at bottom -> cannot_assess (occlusion) per Doc 03 §8.4
    v_est = evaluate_criterion_for_rep(
        depth_crit,
        _make_rep_evidence(depth_val=0.15, depth_unc=0.02, depth_inputs={"hip": "estimated", "knee": "observed"}),
    )
    assert v_est["result"] == "cannot_assess"
    assert v_est["cannot_assess_reason"] == "occlusion"

    # Incomplete rep -> cannot_assess (incomplete_rep)
    v_inc = evaluate_criterion_for_rep(depth_crit, _make_rep_evidence(depth_val=0.15, flags=["incomplete_end"]))
    assert v_inc["result"] == "cannot_assess"
    assert v_inc["cannot_assess_reason"] == "incomplete_rep"


def test_report_only_and_not_assessable_precedence() -> None:
    skill = load_and_validate_skill()
    rep_ev = _make_rep_evidence(bar_range=None)

    # Bar untracked overrides report_only
    v_bar = evaluate_criterion_for_rep(skill.criteria_by_id["SQ-BAR-PATH"], rep_ev)
    assert v_bar["result"] == "cannot_assess"
    assert v_bar["cannot_assess_reason"] == "bar_untracked"
    assert v_bar["limitation_source"] == "video"

    # Back angle has measurement but no document tolerance -> no_tolerance_in_document
    v_back = evaluate_criterion_for_rep(skill.criteria_by_id["SQ-BACK-ANGLE"], rep_ev)
    assert v_back["result"] == "cannot_assess"
    assert v_back["cannot_assess_reason"] == "no_tolerance_in_document"
    assert v_back["limitation_source"] == "document"
    assert v_back["evidence"]["measurement"]["value"] == 46.5

    # Stance is not observable from side view
    v_stance = evaluate_criterion_for_rep(skill.criteria_by_id["SQ-STANCE"], rep_ev)
    assert v_stance["result"] == "cannot_assess"
    assert v_stance["cannot_assess_reason"] == "not_side_view_observable"


def test_live_skill_tolerance_edit_changes_verdict() -> None:
    skill = load_and_validate_skill()
    modified = copy.deepcopy(skill)
    modified.criteria_by_id["SQ-BACK-ANGLE"]["evaluation_mode"] = "threshold"
    modified.criteria_by_id["SQ-BACK-ANGLE"]["tolerance"] = {
        "value": 40.0,
        "direction": "above_or_equal",
        "unit": "deg_from_horizontal",
        "tolerance_source": "product_default",
    }
    v = evaluate_criterion_for_rep(modified.criteria_by_id["SQ-BACK-ANGLE"], _make_rep_evidence(back_angle=46.5))
    assert v["result"] == "meets_standard"
    assert v["tolerance_label"] == "product default, not in the supplied document"


def test_validator_rejects_ungrounded_numbers_and_forbidden_phrases() -> None:
    skill = load_and_validate_skill()
    rep_ev = _make_rep_evidence()
    ev_doc = EvidenceDocument(
        job_id="00000000-0000-0000-0000-000000000001",
        working_side="right",
        side_margin=0.2,
        facing="right",
        scale={"body_norm": 0.35, "body_px": 250.0, "foot_px": 80.0},
        reps=[rep_ev],
        video_quality={},
        params={"landmark_conf_cutoff": 0.5},
        versions={"skill": skill.full_version},
    )
    verdicts = evaluate_evidence(ev_doc, skill)
    good_items = []
    for v in verdicts:
        eid = v["evidence"].get("id")
        good_items.append(
            {
                "rep": v["rep"],
                "criterion_id": v["criterion_id"],
                "explanation": f"Evaluated {v['criterion_id']}.",
                "feedback": "Follow supplied guidance.",
                "uncertainty_text": "2D side-view approximation applies.",
                "evidence_ids_cited": [eid] if eid else [],
            }
        )
    ok, errs = validate_llm_output({"findings": good_items, "overall_narrative": "Summary."}, skill, ev_doc, verdicts)
    assert ok, errs

    # Inject hallucinated number 987.6
    bad_items = copy.deepcopy(good_items)
    bad_items[0]["explanation"] = "Measured 987.6 which is ungrounded."
    ok_bad, errs_bad = validate_llm_output({"findings": bad_items, "overall_narrative": "Summary."}, skill, ev_doc, verdicts)
    assert not ok_bad
    assert any("V6" in e for e in errs_bad)

    # Inject forbidden parameter phrase
    bad_items2 = copy.deepcopy(good_items)
    bad_items2[0]["feedback"] = "The document requires confidence 0.5."
    ok_bad2, errs_bad2 = validate_llm_output({"findings": bad_items2, "overall_narrative": "Summary."}, skill, ev_doc, verdicts)
    assert not ok_bad2
    assert any("V7" in e for e in errs_bad2)


def test_synthetic_rep_detection_handles_shallow_and_bounce() -> None:
    fps = 30.0
    n = 210
    frames = []
    # Two reps: Rep 1 deep with slight bottom bounce, Rep 2 shallow
    for i in range(n):
        t = i / fps
        hip_y = 0.40
        if 20 <= i <= 90:
            ph = np.sin(np.pi * (i - 20) / 70.0)
            # Small double-bump bounce near peak
            bounce = -0.02 * np.exp(-((i - 55) ** 2) / 10.0)
            hip_y = 0.40 + 0.25 * ph + bounce
        elif 120 <= i <= 180:
            ph = np.sin(np.pi * (i - 120) / 60.0)
            hip_y = 0.40 + 0.11 * ph  # shallow rep (~0.31 body scale)
        frames.append(
            {
                "i": i,
                "t": t,
                "hip": [0.5, float(hip_y), 0.95, "observed"],
                "knee": [0.55, 0.62, 0.95, "observed"],
                "ankle": [0.5, 0.75, 0.95, "observed"],
            }
        )
    landmarks_data = {
        "working_side": "right",
        "side_margin": 0.2,
        "facing": "right",
        "frames": frames,
        "scale": {"body_norm": 0.35, "body_px": 252.0, "foot_px": 80.0},
    }
    bar_data = {"frames": [{"i": i, "x": 0.5, "y": 0.3, "conf": 0.9, "status": "observed"} for i in range(n)]}
    reps = detect_repetitions(landmarks_data, bar_data, 960, 720, fps)
    assert len(reps) == 2
    assert 50 <= reps[0].bottom_frame <= 62
    assert 145 <= reps[1].bottom_frame <= 155


def test_api_health_config_skill_and_invalid_upload() -> None:
    from app.api.routes_jobs import upload_video
    from app.api.routes_meta import get_public_config, get_skill, health_check

    h = health_check()
    assert h["skill_valid"] is True

    cfg = get_public_config()
    assert "MP4" in cfg["supported_formats"]
    assert len(cfg["samples"]) == 2

    sk = get_skill()
    assert len(sk["criteria"]) == 18

    # Test invalid upload rejection (ERR-01) via FastAPI route coroutine directly
    bad_upload = UploadFile(filename="notes.txt", file=io.BytesIO(b"hello"))
    coro = upload_video(bad_upload)
    with pytest.raises(HTTPException) as exc:
        # Drive single-step async coroutine without spawning socketpair event loop
        try:
            coro.send(None)
        except StopIteration:
            pass
    assert exc.value.status_code == 400
    assert exc.value.detail["error_code"] == "ERR-01"
