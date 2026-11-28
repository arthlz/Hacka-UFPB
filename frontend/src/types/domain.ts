// Gerado por scripts/domain_types.py a partir dos contratos Pydantic.

export type SimulationStatus = "CREATED" | "ANONYMIZING" | "SIMULATING_PARALLEL" | "JUDGING_CONSTRAINTS" | "COMPLETED" | "FAILED" | "CANCELLED";

export interface ApiError {
  schema_version: string;
  code: string;
  message: string;
  details: Record<string, unknown> | null;
  request_id: string;
  retryable: boolean;
}

export type SimulationEventType = "STATUS_CHANGED" | "AGENT_COMPLETED" | "COMPLETED" | "FAILED" | "HEARTBEAT";

export interface SimulationEvent {
  schema_version: string;
  event_id: string;
  simulation_id: string;
  type: SimulationEventType;
  status: SimulationStatus;
  progress_pct: number;
  message: string;
  agent: string | null;
  payload: Record<string, unknown>;
  emitted_at: string;
}

export type NoiseLevel = "low" | "moderate" | "high";

export type ClassroomResource = "whiteboard" | "printed_handouts" | "projector" | "internet" | "individual_tablets" | "audio_system";

export interface ClassroomContext {
  schema_version: string;
  id: string;
  name: string;
  grade_level: string;
  subject: string;
  duration_minutes: number;
  student_count: number;
  noise_level: NoiseLevel;
  available_resources: Array<ClassroomResource>;
  teaching_assistant_present: boolean;
  notes: string;
  is_preset: boolean;
}

export interface LessonPage {
  page_index: number;
  title_guess: string;
  sanitized_text: string;
  word_count: number;
  has_dense_text: boolean;
  has_exercises: boolean;
  has_images: boolean;
  extraction_method: "pymupdf" | "pdfplumber" | "ocr" | "manual";
  text_quality: "GOOD" | "PARTIAL" | "POOR";
  content_hash: string;
}

export interface LessonDocument {
  schema_version: string;
  id: string;
  filename: string;
  total_pages: number;
  pages: Array<LessonPage>;
  anonymization_audit_id: string | null;
  created_at: string;
}

export interface PiiEntityMatch {
  entity_type: "PERSON" | "CPF" | "SCHOOL_ID" | "EMAIL" | "PHONE" | "ORG" | "ADDRESS" | "DATE_OF_BIRTH" | "OTHER";
  detector: "regex" | "ner" | "context_rule" | "manual";
  confidence: number;
  original_span: [number, number];
  sanitized_span: [number, number];
  masked_preview: string;
  replacement_token: string;
}

export interface AnonymizationResult {
  schema_version: string;
  audit_id: string;
  mode: "fast_regex" | "full_ner";
  sanitized_text: string;
  masked_text: string | null;
  entities_removed: Array<PiiEntityMatch>;
  entity_counts: Record<string, number>;
  token_map_hash: string;
  latency_ms: number;
  latency_breakdown: Record<string, number>;
  residual_risk_notes: Array<string>;
  requires_human_review: boolean;
}

export interface EvidenceRef {
  source: "exam" | "teacher_observation" | "lesson";
  question_id: string | null;
  page_index: number | null;
  excerpt: string;
  note: string;
}

export interface ErrorPattern {
  topic: string;
  barrier_type: "PREREQUISITE_GAP" | "TEXT_COMPREHENSION" | "WORKING_MEMORY" | "SENSORY_OVERLOAD" | "ATTENTION_REGULATION";
  severity: "HIGH" | "MEDIUM" | "LOW";
  evidence: Array<EvidenceRef>;
  confidence: number;
}

export interface TechnicalGapMap {
  schema_version: string;
  mastered_skills: Array<string>;
  error_patterns: Array<ErrorPattern>;
  recommended_scaffolding: Array<string>;
  source_exam_id: string | null;
  extraction_notes: Array<string>;
}

export interface StudentProfile {
  schema_version: string;
  id: string;
  classroom_id: string | null;
  pseudonym: string;
  display_label: string;
  cognitive_profile: string;
  teacher_observations: string;
  sensory_triggers: Array<string>;
  gap_map: TechnicalGapMap;
  data_origin: "preset" | "teacher_input";
  is_preset: boolean;
  created_at: string;
}

export type FrictionSeverity = "BLOCKER" | "FRICTION" | "OK";

export interface PageFrictionPoint {
  page_index: number;
  severity: FrictionSeverity;
  barrier_category: string;
  why_it_breaks: string;
  linked_exam_evidence: EvidenceRef | null;
  internal_monologue_quote: string;
  confidence: number;
}

export interface StudentSimulationFeedback {
  schema_version: string;
  student_id: string;
  pseudonym: string;
  cognitive_profile: string;
  overall_risk: "HIGH" | "MEDIUM" | "LOW";
  friction_points: Array<PageFrictionPoint>;
  latency_ms: number;
  is_fallback: boolean;
}

export interface ClassAgentFeedback {
  schema_version: string;
  bncc_alignment_notes: string;
  estimated_pace_minutes: number;
  collective_bottlenecks: Array<string>;
  pages_at_risk: Array<number>;
  latency_ms: number;
  is_fallback: boolean;
}

export interface MicroAdaptation {
  id: string;
  page_index: number;
  target_pseudonyms: Array<string>;
  action_title: string;
  concrete_instruction: string;
  uses_only_allowed_resources: boolean;
  required_resources: Array<ClassroomResource>;
  estimated_extra_prep_minutes: number;
  priority: "MUST" | "SHOULD" | "NICE";
  success_criterion: string;
  fallback_if_unavailable: string;
}

export interface ConstraintViolation {
  rule_id: string;
  adaptation_id: string | null;
  detail: string;
  action: "rejected" | "repaired" | "flagged";
}

export interface PageJudgeSummary {
  page_index: number;
  original_excerpt: string;
  risk_level: "HIGH" | "MEDIUM" | "LOW";
  blocked_students: Array<string>;
  adapted_plan_for_page: string;
  micro_adaptations: Array<MicroAdaptation>;
  assumptions: Array<string>;
}

export interface SimulationTelemetry {
  schema_version: string;
  total_latency_ms: number;
  anonymization_ms: number;
  parallel_roleplay_ms: number;
  judge_ms: number;
  total_input_tokens: number;
  total_output_tokens: number;
  by_tier: Record<string, Record<string, unknown>>;
  cache_hits: number;
  estimated_cost_usd: number;
  estimated_cost_brl: number;
  usd_to_brl: number;
  is_fallback: boolean;
  provider: string;
}

export interface JudgeSynthesisOutput {
  schema_version: string;
  simulation_id: string;
  classroom_context_id: string;
  context_fingerprint: string;
  hard_constraints_applied: Array<string>;
  rejected_utopian_ideas: Array<string>;
  constraint_violations: Array<ConstraintViolation>;
  consolidated_lesson_plan: string;
  plan_total_minutes: number;
  page_by_page_plan: Array<PageJudgeSummary>;
  living_pei_updates: Record<string, Array<string>>;
  reused_parallel_feedback: boolean;
  disclaimer: string;
  telemetry: SimulationTelemetry;
}
