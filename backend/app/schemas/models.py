"""Pydantic v2 data contracts for the Novulis Squat Analyzer."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

JobState = Literal["QUEUED", "RUNNING", "COMPLETE", "COMPLETE_WITH_WARNINGS", "FAILED"]
JobStage = Literal[
    "UPLOADING",
    "VALIDATING",
    "NORMALIZING",
    "TRACKING_BODY",
    "TRACKING_BAR",
    "DETECTING_REPS",
    "MEASURING",
    "ASSESSING",
    "COMPLETE",
]
PointStatus = Literal["observed", "estimated", "missing"]
BarStatus = Literal["observed", "estimated", "gap"]
VerdictResult = Literal["meets_standard", "does_not_meet_standard", "cannot_assess"]
CannotAssessReason = Literal[
    "video_quality",
    "occlusion",
    "bar_untracked",
    "borderline",
    "no_tolerance_in_document",
    "not_side_view_observable",
    "incomplete_rep",
]
LimitationSource = Literal["video", "document"]


class JobWarning(BaseModel):
    code: str
    message: str
    affected_criteria: list[str] = Field(default_factory=list)


class JobErrorInfo(BaseModel):
    stage: str
    error_code: str
    user_message: str
    retry_allowed: bool = True
    next_action: str = ""


class JobStatus(BaseModel):
    job_id: str
    state: JobState
    stage: JobStage
    stage_label: str
    created_at: str
    updated_at: str
    elapsed_s: float = 0.0
    source_filename: str = ""
    is_sample: bool = False
    sample_id: str | None = None
    timings_s: dict[str, float | None] = Field(default_factory=dict)
    versions: dict[str, str] = Field(default_factory=dict)
    params: dict[str, Any] = Field(default_factory=dict)
    warnings: list[JobWarning] = Field(default_factory=list)
    error: JobErrorInfo | None = None


class VideoMeta(BaseModel):
    duration_s: float
    fps: float
    frame_count: int
    width: int
    height: int
    rotation_applied_deg: int = 0
    source_codec: str = ""
    normalized: bool = True


class OcclusionInterval(BaseModel):
    point: str
    start_frame: int
    end_frame: int
    start_s: float
    end_s: float


class BarGap(BaseModel):
    start_frame: int
    end_frame: int
    start_s: float
    end_s: float
    reason: str


class RepInfo(BaseModel):
    rep: int
    start_frame: int
    bottom_frame: int
    bottom_interval: list[int]
    end_frame: int
    timestamps_s: dict[str, float]
    confidence: float
    flags: list[str] = Field(default_factory=list)
    evidence_used: str = ""


class MeasurementValue(BaseModel):
    id: str
    name: str
    value: float | None = None
    unit: str
    uncertainty: float | None = None
    frame: int
    timestamp_s: float
    inputs: dict[str, PointStatus | BarStatus] = Field(default_factory=dict)
    status: PointStatus | BarStatus = "observed"
    null_reason: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class RepEvidence(BaseModel):
    rep: int
    start_frame: int
    bottom_frame: int
    end_frame: int
    timestamps_s: dict[str, float]
    flags: list[str] = Field(default_factory=list)
    measurements: dict[str, MeasurementValue]
    quality: dict[str, Any] = Field(default_factory=dict)


class EvidenceDocument(BaseModel):
    job_id: str
    working_side: Literal["left", "right"]
    side_margin: float
    facing: Literal["left", "right"]
    scale: dict[str, float]
    reps: list[RepEvidence]
    video_quality: dict[str, Any]
    params: dict[str, Any]
    versions: dict[str, str]


class FindingEvidenceRef(BaseModel):
    id: str | None = None
    frame: int | None = None
    timestamp_s: float | None = None
    measurement: dict[str, Any] | None = None


class Finding(BaseModel):
    rep: int
    criterion_id: str
    criterion_name: str
    plain_name: str
    source: dict[str, Any]
    assessability: str
    evaluation_mode: str
    result: VerdictResult
    cannot_assess_reason: CannotAssessReason | None = None
    limitation_source: LimitationSource | None = None
    tolerance_label: str | None = None
    evidence: FindingEvidenceRef
    confidence_tier: Literal["high", "medium", "low"] | None = None
    error_priority: int = 99
    explanation: str
    feedback: str
    uncertainty: str
    text_origin: Literal["llm", "template"] = "template"


class CapabilityMapEntry(BaseModel):
    criterion_id: str
    criterion_name: str
    plain_name: str
    reference_pages: list[int]
    sections: list[str]
    assessability: str
    evaluation_mode: str
    tolerance_label: str | None = None
    counts: dict[str, int]
    status_summary: str
    reason: str


class ResultsEnvelope(BaseModel):
    job_id: str
    skill_version: str
    standard_name: str
    reps_detected: int
    reps: list[RepInfo]
    counts_by_criterion: dict[str, dict[str, int]]
    not_assessed: list[dict[str, Any]]
    key_observations: list[str]
    fix_first: list[dict[str, Any]]
    next_steps: list[str]
    overall_narrative: str
    narrative_origin: Literal["llm", "template"] = "template"
    capability_map: list[CapabilityMapEntry]
    product_notices: list[dict[str, str]]
    disclosures: dict[str, Any]
    warnings: list[JobWarning] = Field(default_factory=list)
    findings: list[Finding]
