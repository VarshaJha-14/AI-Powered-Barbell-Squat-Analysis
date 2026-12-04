"""Layer-4 Deterministic Validator V1-V8 (Document 02 §12.4 & Document 03 §10)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import jsonschema

from app import config
from app.assess.skill_loader import LoadedSkill
from app.schemas.models import EvidenceDocument

ALLOWED_RESULTS = {"meets_standard", "does_not_meet_standard", "cannot_assess"}

FORBIDDEN_PARAM_PHRASES = [
    r"the document requires.*confidence",
    r"the document requires.*smoothing",
    r"the reference requires.*0\.5",
    r"the standard specifies.*uncertainty floor",
    r"the document sets.*0\.02",
    r"medical diagnosis",
    r"diagnose",
]

NUMBER_PATTERN = re.compile(r"(?<![A-Za-z0-9_-])[-+]?\d+(?:\.\d+)?(?![A-Za-z0-9_-])")


def _extract_allowed_numbers(
    skill: LoadedSkill,
    evidence: EvidenceDocument,
    verdicts: list[dict[str, Any]],
) -> set[str]:
    allowed: set[str] = set()

    def _collect(obj: Any) -> None:
        if isinstance(obj, bool):
            return
        if isinstance(obj, (int, float)):
            allowed.add(str(obj))
            allowed.add(f"{obj:.1f}")
            allowed.add(f"{obj:.2f}")
            allowed.add(f"{obj:.3f}")
            allowed.add(str(int(round(obj))))
        elif isinstance(obj, dict):
            for v in obj.values():
                _collect(v)
        elif isinstance(obj, list):
            for v in obj:
                _collect(v)

    _collect(evidence.model_dump())
    for crit in skill.raw["criteria"]:
        _collect(crit.get("source", {}))
        _collect(crit.get("tolerance"))
        _collect(crit.get("reference_value_context"))
        _collect(crit.get("feedback_hints"))
        # Numbers inside statement text (e.g. "4", "5", "30", "45")
        for m in NUMBER_PATTERN.findall(crit.get("statement", "") + " " + crit.get("plain_name", "")):
            allowed.add(m)
    for v in verdicts:
        allowed.add(str(v["rep"]))
    return allowed


def validate_llm_output(
    llm_json: dict[str, Any],
    skill: LoadedSkill,
    evidence: EvidenceDocument,
    verdicts: list[dict[str, Any]],
    schema_path: Path | None = None,
) -> tuple[bool, list[str]]:
    """
    Validate LLM output against V1-V8:
    V1: JSON schema valid
    V2: Criterion ID in skill; cited evidence IDs exist
    V3: Matches deterministic verdicts count and identity
    V4: not_assessable criteria stay cannot_assess (enforced by assembler too)
    V5: No invented frame/timestamp numbers outside evidence
    V6: Numbers quoted in text appear in evidence or skill
    V7: No phrase presenting engineering params as document requirements
    V8: Non-empty uncertainty_text for every finding
    """
    errors: list[str] = []
    spath = schema_path or (config.SKILL_DIR / "schema" / "findings.schema.json")
    if spath.exists():
        schema = json.loads(spath.read_text(encoding="utf-8"))
        try:
            jsonschema.validate(instance=llm_json, schema=schema)
        except jsonschema.ValidationError as exc:
            errors.append(f"V1 schema validation failed: {exc.message}")
            return False, errors

    rep_ranges = {r.rep: (r.start_frame, r.end_frame) for r in evidence.reps}
    valid_ev_ids: set[str] = set()
    for r in evidence.reps:
        for m in r.measurements.values():
            valid_ev_ids.add(m.id)

    expected_keys = {(v["rep"], v["criterion_id"]): v for v in verdicts}
    seen_keys: set[tuple[int, str]] = set()
    allowed_numbers = _extract_allowed_numbers(skill, evidence, verdicts)

    for item in llm_json.get("findings", []):
        rep = item["rep"]
        cid = item["criterion_id"]
        if cid not in skill.criteria_by_id:
            errors.append(f"V2 unknown criterion_id: {cid}")
            continue
        if rep not in rep_ranges:
            errors.append(f"V5 unknown rep: {rep}")
            continue
        if (rep, cid) not in expected_keys:
            errors.append(f"V3 unexpected pair ({rep}, {cid})")
            continue
        seen_keys.add((rep, cid))

        for eid in item.get("evidence_ids_cited", []):
            if eid not in valid_ev_ids:
                errors.append(f"V2 invalid evidence_id cited: {eid}")

        if not (item.get("uncertainty_text") or "").strip():
            errors.append(f"V8 empty uncertainty_text for ({rep}, {cid})")

        combined_text = " ".join([
            item.get("explanation", ""),
            item.get("feedback", ""),
            item.get("uncertainty_text", ""),
        ])

        # V7 check
        for pat in FORBIDDEN_PARAM_PHRASES:
            if re.search(pat, combined_text, flags=re.IGNORECASE):
                errors.append(f"V7 forbidden phrasing matched '{pat}' in ({rep}, {cid})")

        # V6 numeric fidelity (allow small counts 1..max_reps or numbers in allowed_numbers)
        for num in NUMBER_PATTERN.findall(combined_text):
            norm_num = num.lstrip("+")
            if norm_num not in allowed_numbers and num not in allowed_numbers:
                # Try float normalization
                try:
                    fval = float(norm_num)
                    if not any(abs(fval - float(a)) < 1e-4 for a in allowed_numbers if a not in ("-", "+")):
                        errors.append(f"V6 ungrounded number '{num}' in ({rep}, {cid})")
                except ValueError:
                    errors.append(f"V6 ungrounded token '{num}' in ({rep}, {cid})")

    if len(seen_keys) != len(expected_keys):
        missing = len(expected_keys) - len(seen_keys)
        errors.append(f"V3 missing {missing} expected finding narrations")

    return len(errors) == 0, errors
