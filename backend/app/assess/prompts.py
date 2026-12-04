"""Prompt builder for Layer-3 LLM narration (numeric evidence + skill only; never pixels)."""

from __future__ import annotations

import json
from typing import Any

from app.assess.skill_loader import LoadedSkill
from app.schemas.models import EvidenceDocument


def build_narration_prompts(
    evidence: EvidenceDocument,
    verdicts: list[dict[str, Any]],
    skill: LoadedSkill,
) -> tuple[str, str]:
    system_prompt = skill.agent_instructions

    criteria_excerpt = []
    for crit in skill.raw["criteria"]:
        criteria_excerpt.append(
            {
                "id": crit["id"],
                "name": crit["name"],
                "statement": crit["statement"],
                "reference_pages": crit["source"]["reference_pages"],
                "assessability": crit["assessability"],
                "evaluation_mode": crit["evaluation_mode"],
                "tolerance": crit.get("tolerance"),
                "reference_value_context": crit.get("reference_value_context"),
                "approximation_notes": crit.get("approximation_notes"),
                "feedback_hints": crit.get("feedback_hints"),
            }
        )

    compact_verdicts = [
        {
            "rep": v["rep"],
            "criterion_id": v["criterion_id"],
            "result": v["result"],
            "cannot_assess_reason": v.get("cannot_assess_reason"),
            "limitation_source": v.get("limitation_source"),
            "confidence_tier": v.get("confidence_tier"),
            "evidence_id": v["evidence"].get("id"),
            "frame": v["evidence"].get("frame"),
            "timestamp_s": v["evidence"].get("timestamp_s"),
        }
        for v in verdicts
    ]

    user_payload = {
        "skill_version": skill.full_version,
        "glossary": skill.glossary,
        "criteria": criteria_excerpt,
        "evidence": evidence.model_dump(),
        "deterministic_verdicts": compact_verdicts,
        "instructions": "Write explanation, feedback, uncertainty_text, and evidence_ids_cited for each (rep, criterion_id) pair in deterministic_verdicts, plus overall_narrative.",
    }
    return system_prompt, json.dumps(user_payload, ensure_ascii=False)
