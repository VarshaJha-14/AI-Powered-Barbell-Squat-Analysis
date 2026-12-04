export type JobState = 'QUEUED' | 'RUNNING' | 'COMPLETE' | 'COMPLETE_WITH_WARNINGS' | 'FAILED';

export type JobStage =
  | 'UPLOADING'
  | 'VALIDATING'
  | 'NORMALIZING'
  | 'TRACKING_BODY'
  | 'TRACKING_BAR'
  | 'DETECTING_REPS'
  | 'MEASURING'
  | 'ASSESSING'
  | 'COMPLETE';

export type PointStatus = 'observed' | 'estimated' | 'missing';
export type BarStatus = 'observed' | 'estimated' | 'gap';
export type VerdictResult = 'meets_standard' | 'does_not_meet_standard' | 'cannot_assess';

export interface JobWarning {
  code: string;
  message: string;
  affected_criteria: string[];
}

export interface JobErrorInfo {
  stage: string;
  error_code: string;
  user_message: string;
  retry_allowed: boolean;
  next_action: string;
}

export interface JobStatus {
  job_id: string;
  state: JobState;
  stage: JobStage;
  stage_label: string;
  created_at: string;
  updated_at: string;
  elapsed_s: number;
  source_filename: string;
  is_sample: boolean;
  sample_id: string | null;
  timings_s: Record<string, number | null>;
  versions: Record<string, string>;
  params: Record<string, number | string>;
  warnings: JobWarning[];
  error: JobErrorInfo | null;
}

export interface SampleInfo {
  id: string;
  title: string;
  description: string;
  filename: string;
  badge: string;
  available: boolean;
}

export interface PublicConfig {
  supported_formats: string[];
  supported_extensions: string[];
  max_upload_mb: number;
  max_duration_s: number;
  min_resolution_short_side: number;
  max_reps_per_video: number;
  target_fps: number;
  retention_hours: number;
  recording_tips: string[];
  skill_version: string;
  standard_name: string;
  llm_active: boolean;
  samples: SampleInfo[];
}

export type OverlayPointTuple = [number | null, number | null, number, PointStatus];
export type BarPointTuple = [number | null, number | null, number, BarStatus];

export interface OverlayFrame {
  i: number;
  t: number;
  hip?: OverlayPointTuple;
  knee?: OverlayPointTuple;
  ankle?: OverlayPointTuple;
  heel?: OverlayPointTuple;
  toe?: OverlayPointTuple;
  shoulder?: OverlayPointTuple;
  midfoot?: OverlayPointTuple;
  ear?: OverlayPointTuple;
  nose?: OverlayPointTuple;
  elbow?: OverlayPointTuple;
  wrist?: OverlayPointTuple;
  bar?: BarPointTuple;
  [key: string]: unknown;
}

export interface RepInfo {
  rep: number;
  start_frame: number;
  bottom_frame: number;
  bottom_interval: [number, number];
  end_frame: number;
  timestamps_s: { start: number; bottom: number; end: number };
  confidence: number;
  flags: string[];
  evidence_used: string;
}

export interface OverlayData {
  job_id: string;
  fps: number;
  frame_count: number;
  width: number;
  height: number;
  working_side: 'left' | 'right';
  facing: 'left' | 'right';
  standing_hip_y: number;
  reps: RepInfo[];
  frames: OverlayFrame[];
  series: {
    t: number[];
    hip_vs_knee_norm: (number | null)[];
    back_angle_deg: (number | null)[];
    knee_angle_deg: (number | null)[];
    bar_offset_foot_lengths: (number | null)[];
  };
}

export interface MeasurementDetail {
  id: string;
  name: string;
  value: number | null;
  unit: string;
  uncertainty: number | null;
  frame: number;
  timestamp_s: number;
  inputs: Record<string, string>;
  status: string;
  null_reason?: string | null;
}

export interface Finding {
  rep: number;
  criterion_id: string;
  criterion_name: string;
  plain_name: string;
  source: { reference_pages: number[]; sections: string[] };
  assessability: string;
  evaluation_mode: string;
  result: VerdictResult;
  cannot_assess_reason: string | null;
  limitation_source: 'video' | 'document' | null;
  tolerance_label: string | null;
  evidence: {
    id: string | null;
    frame: number | null;
    timestamp_s: number | null;
    measurement: MeasurementDetail | null;
  };
  confidence_tier: 'high' | 'medium' | 'low' | null;
  error_priority: number;
  explanation: string;
  feedback: string;
  uncertainty: string;
  text_origin: 'llm' | 'template';
}

export interface CapabilityMapEntry {
  criterion_id: string;
  criterion_name: string;
  plain_name: string;
  reference_pages: number[];
  sections: string[];
  assessability: string;
  evaluation_mode: string;
  tolerance_label: string | null;
  counts: {
    meets_standard: number;
    does_not_meet_standard: number;
    cannot_assess: number;
  };
  status_summary: string;
  reason: string;
}

export interface FixFirstItem {
  rep: number;
  criterion_id: string;
  criterion_name: string;
  error_priority: number;
  reference_pages: number[];
  timestamp_s: number | null;
  frame: number | null;
  feedback: string;
}

export interface ResultsEnvelope {
  job_id: string;
  skill_version: string;
  standard_name: string;
  reps_detected: number;
  reps: RepInfo[];
  counts_by_criterion: Record<string, { meets_standard: number; does_not_meet_standard: number; cannot_assess: number }>;
  not_assessed: Array<{ criterion_id: string; criterion_name: string; reasons: string[]; limitation_sources: string[] }>;
  key_observations: string[];
  fix_first: FixFirstItem[];
  next_steps: string[];
  overall_narrative: string;
  narrative_origin: 'llm' | 'template';
  capability_map: CapabilityMapEntry[];
  product_notices: Array<{ id: string; text: string }>;
  disclosures: {
    skill_version: string;
    llm_narration: Record<string, unknown>;
    mocked: string[];
    manual_steps: string[];
    approximations: string[];
    parameters: Record<string, number | string>;
    privacy: string;
  };
  warnings: JobWarning[];
  findings: Finding[];
}

export interface SkillCriterion {
  id: string;
  name: string;
  plain_name: string;
  source: { reference_pages: number[]; sections: string[] };
  statement: string;
  assessability: string;
  assessability_reason: string;
  measurements: string[];
  evaluation_mode: string;
  tolerance: Record<string, unknown> | null;
  approximation_notes?: string;
}

export interface SkillDocument {
  version: string;
  content_hash: string;
  full_version: string;
  standard_name: string;
  standard_scope: string;
  global_rules: Record<string, unknown>;
  product_notices: Array<{ id: string; text: string }>;
  glossary: Array<{ term: string; gloss: string }>;
  source_index: Record<string, string>;
  criteria: SkillCriterion[];
}
