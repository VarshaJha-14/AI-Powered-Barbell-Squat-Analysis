"""2D joint angle, depth offset, bar offset, and uncertainty propagation (Document 03 §7)."""

from __future__ import annotations

from typing import Any

import numpy as np

from app import config
from app.schemas.models import MeasurementValue, RepEvidence, RepInfo


def _weakest_status(statuses: list[str]) -> str:
    if any(s in ("missing", "gap") for s in statuses):
        return "missing"
    if any(s == "estimated" for s in statuses):
        return "estimated"
    return "observed"


def _angle_3pt(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], w: int, h: int) -> float:
    """Angle at vertex b between ba and bc in pixel-aspect-corrected 2D space."""
    v1 = np.array([(a[0] - b[0]) * w, (a[1] - b[1]) * h], dtype=np.float64)
    v2 = np.array([(c[0] - b[0]) * w, (c[1] - b[1]) * h], dtype=np.float64)
    n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cos_a = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_a)))


def _back_angle_deg(shoulder: tuple[float, float], hip: tuple[float, float], w: int, h: int) -> float:
    """Torso inclination angle relative to image horizontal (degrees, 0=horizontal, 90=vertical)."""
    dx = abs((shoulder[0] - hip[0]) * w)
    dy = (hip[1] - shoulder[1]) * h  # positive upward
    return float(np.degrees(np.arctan2(dy, dx)))


def _get_pt(lm_frames: list[dict[str, Any]], idx: int, name: str) -> tuple[tuple[float, float] | None, str]:
    if idx < 0 or idx >= len(lm_frames):
        return None, "missing"
    v = lm_frames[idx].get(name)
    if not v or v[3] == "missing" or v[0] is None or v[1] is None:
        return None, "missing"
    return (float(v[0]), float(v[1])), str(v[3])


def _get_bar(bar_frames: list[dict[str, Any]], idx: int) -> tuple[tuple[float, float] | None, str]:
    if idx < 0 or idx >= len(bar_frames):
        return None, "gap"
    b = bar_frames[idx]
    if b["status"] == "gap" or b["x"] is None or b["y"] is None:
        return None, "gap"
    return (float(b["x"]), float(b["y"])), str(b["status"])


def _window_std(vals: list[float]) -> float:
    if len(vals) <= 1:
        return 0.0
    return float(np.std(vals))


def compute_rep_measurements(
    rep: RepInfo,
    landmarks_data: dict[str, Any],
    bar_data: dict[str, Any],
    width: int,
    height: int,
    fps: float,
) -> RepEvidence:
    lm_frames = landmarks_data["frames"]
    raw_frames = landmarks_data.get("raw_frames", lm_frames)
    bar_frames = bar_data.get("frames", [])
    facing = landmarks_data["facing"]
    sign = 1.0 if facing == "right" else -1.0

    body_norm = max(0.05, float(landmarks_data["scale"]["body_norm"]))
    foot_px = max(10.0, float(landmarks_data["scale"]["foot_px"]))

    u_floor = float(config.ENGINEERING_PARAMS["uncertainty_floor_norm"])
    est_inflate = float(config.ENGINEERING_PARAMS["estimated_inflation_factor"])
    win_r = int(config.ENGINEERING_PARAMS["bottom_window_radius_frames"])

    bf = rep.bottom_frame
    b_ts = round(bf / fps, 3)
    sf = rep.start_frame
    ef = rep.end_frame
    mid_ascent = int(round(0.5 * (bf + ef)))
    early_ascent = min(ef, bf + max(2, int(round(0.25 * (ef - bf)))))

    measurements: dict[str, MeasurementValue] = {}
    r_num = rep.rep

    # 1. Depth: hip_vs_patella_top_vertical at bottom
    hip_pt, hip_st = _get_pt(lm_frames, bf, "hip")
    knee_pt, knee_st = _get_pt(lm_frames, bf, "knee")
    if hip_pt and knee_pt:
        d_val = round((hip_pt[1] - knee_pt[1]) / body_norm, 4)
        # Window jitter from raw frames around bottom
        win_ds: list[float] = []
        for k in range(max(sf, bf - win_r), min(ef, bf + win_r) + 1):
            rh, rhs = _get_pt(raw_frames, k, "hip")
            rk, rks = _get_pt(raw_frames, k, "knee")
            if rh and rk and rhs != "missing" and rks != "missing":
                win_ds.append((rh[1] - rk[1]) / body_norm)
        sd_d = _window_std(win_ds)
        u_d = float(np.hypot(sd_d, u_floor))
        st_d = _weakest_status([hip_st, knee_st])
        if st_d == "estimated":
            u_d *= est_inflate
        measurements["hip_vs_patella_top_vertical"] = MeasurementValue(
            id=f"E-R{r_num}-DEPTH-01",
            name="hip_vs_patella_top_vertical",
            value=d_val,
            unit="norm_body_scale",
            uncertainty=round(u_d, 4),
            frame=bf,
            timestamp_s=b_ts,
            inputs={"hip": hip_st, "knee": knee_st},  # type: ignore[arg-type]
            status=st_d,  # type: ignore[arg-type]
        )
    else:
        measurements["hip_vs_patella_top_vertical"] = MeasurementValue(
            id=f"E-R{r_num}-DEPTH-01",
            name="hip_vs_patella_top_vertical",
            value=None,
            unit="norm_body_scale",
            uncertainty=None,
            frame=bf,
            timestamp_s=b_ts,
            inputs={"hip": hip_st, "knee": knee_st},  # type: ignore[arg-type]
            status="missing",
            null_reason="hip_or_knee_occlusion",
        )

    # 2. Back angles: bottom, start, mid-ascent
    for suffix, f_idx, m_id in [
        ("bottom", bf, f"E-R{r_num}-BACK-01"),
        ("start", sf, f"E-R{r_num}-BACK-02"),
        ("mid_ascent", mid_ascent, f"E-R{r_num}-BACK-03"),
    ]:
        sh_pt, sh_st = _get_pt(lm_frames, f_idx, "shoulder")
        hp_pt, hp_st = _get_pt(lm_frames, f_idx, "hip")
        ts_f = round(f_idx / fps, 3)
        if sh_pt and hp_pt:
            ang = round(_back_angle_deg(sh_pt, hp_pt, width, height), 1)
            win_angs: list[float] = []
            for k in range(max(0, f_idx - win_r), min(len(raw_frames) - 1, f_idx + win_r) + 1):
                rs, _ = _get_pt(raw_frames, k, "shoulder")
                rh, _ = _get_pt(raw_frames, k, "hip")
                if rs and rh:
                    win_angs.append(_back_angle_deg(rs, rh, width, height))
            u_ang = max(2.0, _window_std(win_angs) + 1.5)
            st_b = _weakest_status([sh_st, hp_st])
            if st_b == "estimated":
                u_ang *= est_inflate
            measurements[f"back_angle_{suffix}"] = MeasurementValue(
                id=m_id,
                name=f"back_angle_{suffix}",
                value=ang,
                unit="deg_from_horizontal",
                uncertainty=round(u_ang, 1),
                frame=f_idx,
                timestamp_s=ts_f,
                inputs={"shoulder": sh_st, "hip": hp_st},  # type: ignore[arg-type]
                status=st_b,  # type: ignore[arg-type]
            )
        else:
            measurements[f"back_angle_{suffix}"] = MeasurementValue(
                id=m_id,
                name=f"back_angle_{suffix}",
                value=None,
                unit="deg_from_horizontal",
                uncertainty=None,
                frame=f_idx,
                timestamp_s=ts_f,
                inputs={"shoulder": sh_st, "hip": hp_st},  # type: ignore[arg-type]
                status="missing",
                null_reason="shoulder_or_hip_occlusion",
            )

    # 3. Hip angle & knee angle at bottom
    sh_b, sh_bst = _get_pt(lm_frames, bf, "shoulder")
    hp_b, hp_bst = _get_pt(lm_frames, bf, "hip")
    kn_b, kn_bst = _get_pt(lm_frames, bf, "knee")
    an_b, an_bst = _get_pt(lm_frames, bf, "ankle")

    if sh_b and hp_b and kn_b:
        hang = round(_angle_3pt(sh_b, hp_b, kn_b, width, height), 1)
        st_h = _weakest_status([sh_bst, hp_bst, kn_bst])
        u_h = 3.5 * (est_inflate if st_h == "estimated" else 1.0)
        measurements["hip_angle_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-HIPANG-01",
            name="hip_angle_bottom",
            value=hang,
            unit="deg",
            uncertainty=round(u_h, 1),
            frame=bf,
            timestamp_s=b_ts,
            inputs={"shoulder": sh_bst, "hip": hp_bst, "knee": kn_bst},  # type: ignore[arg-type]
            status=st_h,  # type: ignore[arg-type]
        )
    else:
        measurements["hip_angle_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-HIPANG-01",
            name="hip_angle_bottom",
            value=None,
            unit="deg",
            uncertainty=None,
            frame=bf,
            timestamp_s=b_ts,
            inputs={"shoulder": sh_bst, "hip": hp_bst, "knee": kn_bst},  # type: ignore[arg-type]
            status="missing",
            null_reason="joint_occlusion",
        )

    if hp_b and kn_b and an_b:
        kang = round(_angle_3pt(hp_b, kn_b, an_b, width, height), 1)
        st_k = _weakest_status([hp_bst, kn_bst, an_bst])
        u_k = 3.5 * (est_inflate if st_k == "estimated" else 1.0)
        measurements["knee_angle_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-KNEEANG-01",
            name="knee_angle_bottom",
            value=kang,
            unit="deg",
            uncertainty=round(u_k, 1),
            frame=bf,
            timestamp_s=b_ts,
            inputs={"hip": hp_bst, "knee": kn_bst, "ankle": an_bst},  # type: ignore[arg-type]
            status=st_k,  # type: ignore[arg-type]
        )
    else:
        measurements["knee_angle_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-KNEEANG-01",
            name="knee_angle_bottom",
            value=None,
            unit="deg",
            uncertainty=None,
            frame=bf,
            timestamp_s=b_ts,
            inputs={"hip": hp_bst, "knee": kn_bst, "ankle": an_bst},  # type: ignore[arg-type]
            status="missing",
            null_reason="joint_occlusion",
        )

    # 4. Knee fore-aft relative to toe at bottom
    toe_b, toe_bst = _get_pt(lm_frames, bf, "toe")
    if kn_b and toe_b:
        kfa = round(((kn_b[0] - toe_b[0]) * width * sign) / foot_px, 3)
        st_kfa = _weakest_status([kn_bst, toe_bst])
        u_kfa = 0.08 * (est_inflate if st_kfa == "estimated" else 1.0)
        measurements["knee_fore_aft_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-KFA-01",
            name="knee_fore_aft_bottom",
            value=kfa,
            unit="foot_lengths",
            uncertainty=round(u_kfa, 3),
            frame=bf,
            timestamp_s=b_ts,
            inputs={"knee": kn_bst, "toe": toe_bst},  # type: ignore[arg-type]
            status=st_kfa,  # type: ignore[arg-type]
        )
    else:
        measurements["knee_fore_aft_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-KFA-01",
            name="knee_fore_aft_bottom",
            value=None,
            unit="foot_lengths",
            uncertainty=None,
            frame=bf,
            timestamp_s=b_ts,
            inputs={"knee": kn_bst, "toe": toe_bst},  # type: ignore[arg-type]
            status="missing",
            null_reason="knee_or_toe_occlusion",
        )

    # 5. Bar path horizontal range & bar-over-midfoot offset
    bar_xs: list[float] = []
    bar_offsets: list[tuple[int, float, str]] = []
    for k in range(sf, ef + 1):
        b_pt, b_st = _get_bar(bar_frames, k)
        mf_pt, mf_st = _get_pt(lm_frames, k, "midfoot")
        if b_pt is not None:
            bar_xs.append(b_pt[0])
            if mf_pt is not None:
                off = ((b_pt[0] - mf_pt[0]) * width * sign) / foot_px
                bar_offsets.append((k, off, _weakest_status([b_st, mf_st])))

    rep_len = max(1, ef - sf + 1)
    bar_cov = len(bar_xs) / float(rep_len)

    if len(bar_xs) >= max(3, int(0.4 * rep_len)):
        bar_range = round(((max(bar_xs) - min(bar_xs)) * width) / foot_px, 3)
        bar_st_rep = "observed" if bar_cov >= 0.85 else "estimated"
        measurements["bar_horizontal_range"] = MeasurementValue(
            id=f"E-R{r_num}-BARPATH-01",
            name="bar_horizontal_range",
            value=bar_range,
            unit="foot_lengths",
            uncertainty=round(0.06 * (est_inflate if bar_st_rep == "estimated" else 1.0), 3),
            frame=bf,
            timestamp_s=b_ts,
            inputs={"bar": bar_st_rep},  # type: ignore[arg-type]
            status=bar_st_rep,  # type: ignore[arg-type]
        )
    else:
        measurements["bar_horizontal_range"] = MeasurementValue(
            id=f"E-R{r_num}-BARPATH-01",
            name="bar_horizontal_range",
            value=None,
            unit="foot_lengths",
            uncertainty=None,
            frame=bf,
            timestamp_s=b_ts,
            inputs={"bar": "gap"},
            status="gap",
            null_reason="bar_untracked",
        )

    # Bar offset at bottom & max abs
    b_bot, b_bot_st = _get_bar(bar_frames, bf)
    mf_bot, mf_bot_st = _get_pt(lm_frames, bf, "midfoot")
    if b_bot and mf_bot and bar_cov >= 0.4:
        off_bot = round(((b_bot[0] - mf_bot[0]) * width * sign) / foot_px, 3)
        st_bm = _weakest_status([b_bot_st, mf_bot_st])  # Always at least estimated because midfoot is derived
        measurements["bar_offset_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-BAROFF-01",
            name="bar_offset_bottom",
            value=off_bot,
            unit="foot_lengths",
            uncertainty=round(0.08 * est_inflate, 3),
            frame=bf,
            timestamp_s=b_ts,
            inputs={"bar": b_bot_st, "midfoot": mf_bot_st},  # type: ignore[arg-type]
            status=st_bm,  # type: ignore[arg-type]
        )
    else:
        measurements["bar_offset_bottom"] = MeasurementValue(
            id=f"E-R{r_num}-BAROFF-01",
            name="bar_offset_bottom",
            value=None,
            unit="foot_lengths",
            uncertainty=None,
            frame=bf,
            timestamp_s=b_ts,
            inputs={"bar": b_bot_st, "midfoot": mf_bot_st},  # type: ignore[arg-type]
            status="gap" if b_bot is None else "missing",
            null_reason="bar_untracked" if b_bot is None else "midfoot_occlusion",
        )

    if bar_offsets:
        max_k, max_off, max_st = max(bar_offsets, key=lambda x: abs(x[1]))
        measurements["bar_offset_max_abs"] = MeasurementValue(
            id=f"E-R{r_num}-BAROFF-02",
            name="bar_offset_max_abs",
            value=round(abs(max_off), 3),
            unit="foot_lengths",
            uncertainty=round(0.08 * est_inflate, 3),
            frame=max_k,
            timestamp_s=round(max_k / fps, 3),
            inputs={"bar": max_st, "midfoot": "estimated"},
            status="estimated",
        )

    # 6. Hip drive proxy: early ascent hip vertical rise / shoulder vertical rise
    hp_ea, hp_east = _get_pt(lm_frames, early_ascent, "hip")
    sh_ea, sh_east = _get_pt(lm_frames, early_ascent, "shoulder")
    if hp_b and sh_b and hp_ea and sh_ea:
        hip_rise = (hp_b[1] - hp_ea[1]) * height
        sh_rise = (sh_b[1] - sh_ea[1]) * height
        if abs(sh_rise) > 2.0:
            ratio = round(hip_rise / sh_rise, 3)
            st_hd = _weakest_status([hp_bst, sh_bst, hp_east, sh_east])
            measurements["hip_drive_ratio_proxy"] = MeasurementValue(
                id=f"E-R{r_num}-HIPDRIVE-01",
                name="hip_drive_ratio_proxy",
                value=ratio,
                unit="rise_ratio",
                uncertainty=0.15,
                frame=early_ascent,
                timestamp_s=round(early_ascent / fps, 3),
                inputs={"hip": hp_bst, "shoulder": sh_bst},  # type: ignore[arg-type]
                status="estimated",
            )

    # 7. Tempo context
    rep_dur = round((ef - sf) / fps, 2)
    desc_dur = round((bf - sf) / fps, 2)
    asc_dur = round((ef - bf) / fps, 2)
    measurements["rep_duration_s"] = MeasurementValue(
        id=f"E-R{r_num}-TIME-01",
        name="rep_duration_s",
        value=rep_dur,
        unit="s",
        uncertainty=round(2.0 / fps, 2),
        frame=bf,
        timestamp_s=b_ts,
        inputs={},
        status="observed",
        extra={"descent_s": desc_dur, "ascent_s": asc_dur},
    )

    # Per-rep quality summary
    rep_confs = [
        float(lm_frames[k][pt][2])
        for k in range(sf, ef + 1)
        for pt in ("hip", "knee", "ankle", "shoulder")
        if k < len(lm_frames) and lm_frames[k].get(pt)
    ]
    min_conf = round(min(rep_confs), 3) if rep_confs else 0.0
    rep_occs = [
        o for o in landmarks_data.get("occlusions", [])
        if o["end_frame"] >= sf and o["start_frame"] <= ef
    ]
    rep_bar_gaps = [
        g for g in bar_data.get("gaps", [])
        if g["end_frame"] >= sf and g["start_frame"] <= ef
    ]

    return RepEvidence(
        rep=r_num,
        start_frame=sf,
        bottom_frame=bf,
        end_frame=ef,
        timestamps_s=rep.timestamps_s,
        flags=rep.flags,
        measurements=measurements,
        quality={
            "landmark_confidence_min": min_conf,
            "bar_coverage": round(bar_cov, 3),
            "occlusion_intervals": rep_occs,
            "bar_gaps": rep_bar_gaps,
        },
    )
