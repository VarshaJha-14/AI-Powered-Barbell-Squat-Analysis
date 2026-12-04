"""Skill loader & validator (FR-SK-01..FR-SK-07, ERR-12)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from app import config
from app.jobs.errors import PipelineError


@dataclass
class LoadedSkill:
    raw: dict[str, Any]
    version: str
    content_hash: str
    full_version: str
    criteria_by_id: dict[str, dict[str, Any]]
    glossary: list[dict[str, str]]
    source_index: dict[int, str]
    agent_instructions: str


def load_and_validate_skill(skill_dir: Path | None = None) -> LoadedSkill:
    sdir = skill_dir or config.SKILL_DIR
    skill_path = sdir / "squat_skill.yaml"
    schema_path = sdir / "schema" / "skill.schema.json"
    glossary_path = sdir / "glossary.yaml"
    source_index_path = sdir / "source_index.yaml"
    instructions_path = sdir / "agent_instructions.md"

    if not skill_path.exists():
        raise PipelineError(
            stage="VALIDATING",
            error_code="ERR-12",
            user_message="Assessment skill file is missing.",
            retryable=False,
            cause=f"Missing {skill_path}",
            status_code=500,
        )

    raw_bytes = skill_path.read_bytes()
    content_hash = hashlib.sha256(raw_bytes).hexdigest()[:8]
    try:
        raw = yaml.safe_load(raw_bytes.decode("utf-8"))
    except Exception as exc:
        raise PipelineError(
            stage="VALIDATING",
            error_code="ERR-12",
            user_message=f"Skill YAML parse error: {exc}",
            retryable=False,
            cause=str(exc),
            status_code=500,
        ) from exc

    if schema_path.exists():
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        try:
            jsonschema.validate(instance=raw, schema=schema)
        except jsonschema.ValidationError as exc:
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-12",
                user_message=f"Skill schema validation failed: {exc.message}",
                retryable=False,
                cause=str(exc),
                status_code=500,
            ) from exc

    page_min, page_max = raw["global_rules"]["source_page_range"]
    seen_ids: set[str] = set()
    criteria_by_id: dict[str, dict[str, Any]] = {}

    for crit in raw.get("criteria", []):
        cid = crit["id"]
        if cid in seen_ids:
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-12",
                user_message=f"Duplicate criterion ID in skill: {cid}",
                retryable=False,
                status_code=500,
            )
        seen_ids.add(cid)

        pages = crit["source"]["reference_pages"]
        if not pages or any(p < page_min or p > page_max for p in pages):
            raise PipelineError(
                stage="VALIDATING",
                error_code="ERR-12",
                user_message=f"Criterion {cid} has out-of-range reference pages {pages} (allowed {page_min}-{page_max}).",
                retryable=False,
                status_code=500,
            )

        tol = crit.get("tolerance")
        if tol is not None:
            tsrc = tol.get("tolerance_source")
            if tsrc not in ("document", "product_default"):
                raise PipelineError(
                    stage="VALIDATING",
                    error_code="ERR-12",
                    user_message=f"Criterion {cid} defines a tolerance without a valid tolerance_source.",
                    retryable=False,
                    status_code=500,
                )
            if tsrc == "document":
                spages = tol.get("source_pages") or []
                if not spages or any(p < page_min or p > page_max for p in spages):
                    raise PipelineError(
                        stage="VALIDATING",
                        error_code="ERR-12",
                        user_message=f"Criterion {cid} has document tolerance without valid source_pages.",
                        retryable=False,
                        status_code=500,
                    )

        criteria_by_id[cid] = crit

    glossary_data = yaml.safe_load(glossary_path.read_text(encoding="utf-8")) if glossary_path.exists() else {}
    source_idx_data = yaml.safe_load(source_index_path.read_text(encoding="utf-8")) if source_index_path.exists() else {}
    instructions = instructions_path.read_text(encoding="utf-8") if instructions_path.exists() else ""

    version = str(raw["version"])
    return LoadedSkill(
        raw=raw,
        version=version,
        content_hash=content_hash,
        full_version=f"{version}+{content_hash}",
        criteria_by_id=criteria_by_id,
        glossary=glossary_data.get("terms", []),
        source_index={int(k): str(v) for k, v in (source_idx_data.get("pages") or {}).items()},
        agent_instructions=instructions,
    )
