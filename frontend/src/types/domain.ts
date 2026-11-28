// Gerado por scripts/domain_types.py a partir dos contratos Pydantic.

export interface TeacherProfile {
  name: string;
  email: string;
  role: "regente" | "aee" | "coordenacao" | "gestao" | "outra";
  school: string;
  network: "" | "municipal" | "estadual" | "federal" | "privada";
  stages: Array<"infantil" | "iniciais" | "finais" | "medio" | "eja">;
  subjects: string;
  created_at: string;
}

export interface AuthSession {
  schema_version: string;
  token: string;
  expires_at: string;
  profile: TeacherProfile;
}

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

export interface PedagogicalIntent {
  schema_version: string;
  stage: string | null;
  subject: string | null;
  theme: string | null;
  learning_objective: string;
  curriculum_skill: string | null;
  assessment_evidence: string | null;
}

export interface MapZone {
  id: string;
  label: string;
  condition: string | null;
}

export interface Placement {
  student_id: string;
  seat: string | null;
  zone_id: string | null;
  group: string | null;
  description: string | null;
}

export interface ResourceAllocation {
  resource: string;
  quantity: number;
  used_by: string | null;
}

export interface RoomMap {
  zones: Array<MapZone>;
  placements: Array<Placement>;
  resources: Array<ResourceAllocation>;
  canvas: Record<string, unknown>;
}

export interface ClassroomLayout {
  schema_version: string;
  classroom_id: string;
  room_map: RoomMap;
  anonymization_audit_id: string | null;
  updated_at: string | null;
}

export interface EncounterSetup {
  schema_version: string;
  present_count: number | null;
  duration_minutes: number | null;
  noise_level: NoiseLevel | null;
  teaching_assistant_present: boolean | null;
  available_resources: Array<ClassroomResource> | null;
  room_map: RoomMap | null;
  notes: string | null;
}

export interface EncounterSnapshot {
  schema_version: string;
  present_count: number | null;
  duration_minutes: number | null;
  noise_level: NoiseLevel | null;
  teaching_assistant_present: boolean | null;
  available_resources: Array<ClassroomResource> | null;
  room_map: RoomMap | null;
  notes: string | null;
  room_map_origin: "ENCOUNTER" | "HABITUAL" | null;
}

export interface MaterialLocator {
  student_id: string | null;
  page_index: number | null;
  question_id: string | null;
  excerpt: string | null;
}

export interface MaterialUse {
  material_id: string;
  kind: "LESSON" | "EXAM" | "SHEET";
  role: "LESSON" | "REFERENCE" | "EVIDENCE";
  origin: "PRESET" | "UPLOAD" | "STUDENT_RECORD" | "GENERATED";
  title: string | null;
  content_hash: string | null;
  locators: Array<MaterialLocator>;
  note: string | null;
  snapshot: Record<string, unknown> | null;
}

export interface Activity {
  schema_version: string;
  id: string;
  simulation_id: string;
  page_index: number | null;
  position: number;
  title: string;
  description: string | null;
  grouping: string | null;
  adaptation_ids: Array<string>;
  anonymization_audit_id: string | null;
  created_at: string;
}

export interface SheetOrigin {
  material_id: string | null;
  page_index: number | null;
  question_id: string | null;
  excerpt: string | null;
}

export interface SheetTeacherView {
  evidence: Array<EvidenceRef>;
  observations: string | null;
  rationale: string | null;
}

export interface SheetVersion {
  schema_version: string;
  id: string;
  simulation_id: string;
  activity_id: string;
  kind: "BASE" | "ADAPTED";
  base_sheet_id: string | null;
  derived_from: string | null;
  status: "DRAFT" | "APPROVED";
  title: string;
  recipients: Array<string>;
  recipient_pseudonyms: Array<string>;
  origin: SheetOrigin | null;
  applied_supports: Array<string>;
  content: Record<string, unknown>;
  teacher_view: SheetTeacherView;
  anonymization_audit_id: string | null;
  created_at: string;
  updated_at: string;
  approved_at: string | null;
}

export interface StudentSheetCopy {
  schema_version: string;
  sheet_id: string;
  title: string;
  content: Record<string, unknown>;
  approved_at: string;
}

export interface Transcript {
  duration_s: number;
  language: string;
  transcriber: string;
}

export interface AdaptationOutcome {
  adaptation_id: string;
  applied: boolean;
  worked: "YES" | "PARTIALLY" | "NO" | null;
  note: string | null;
}

export interface StudentParticipation {
  student_id: string;
  pseudonym: string | null;
  attended: boolean;
  participated: "YES" | "PARTIALLY" | "NO" | null;
  completed_activity: "YES" | "PARTIALLY" | "NO" | null;
  needed_support: boolean | null;
  note: string | null;
}

export interface SuggestionBasis {
  kind: "ADAPTATION" | "PARTICIPATION" | "ACCOUNT";
  adaptation_id: string | null;
  excerpt: string | null;
}

export interface PeiSuggestion {
  id: string;
  record_id: string;
  simulation_id: string;
  student_id: string;
  pseudonym: string;
  text: string;
  autonomy: "TO_VERIFY" | "WITH_SUPPORT" | "AUTONOMOUS" | null;
  basis: Array<SuggestionBasis>;
  status: "PENDING" | "APPROVED" | "REJECTED";
  created_at: string;
  decided_at: string | null;
}

export interface PostLessonRecord {
  schema_version: string;
  id: string;
  simulation_id: string;
  account: string | null;
  account_source: "TEXT" | "AUDIO";
  transcript: Transcript | null;
  actual_duration_minutes: number | null;
  not_covered_pages: Array<number>;
  unforeseen: string | null;
  adaptations: Array<AdaptationOutcome>;
  participation: Array<StudentParticipation>;
  applied_any_adaptation: boolean;
  unlinked_mentions: Array<string>;
  pei_suggestions: Array<PeiSuggestion>;
  anonymization_audit_id: string | null;
  created_at: string;
  disclaimer: string;
}

export interface PeiSuggestionDraft {
  student_id: string;
  text: string;
  autonomy: "TO_VERIFY" | "WITH_SUPPORT" | "AUTONOMOUS" | null;
  basis: Array<SuggestionBasis>;
}

export interface PostLessonSynthesis {
  schema_version: string;
  suggestions: Array<PeiSuggestionDraft>;
  latency_ms: number;
  is_fallback: boolean;
}

export interface PhotoSignals {
  width: number;
  height: number;
  luma: Array<number>;
  saturation: Array<number>;
  hue: Array<number>;
  faces_checked: boolean;
  faces_found: number;
}

export interface RoomFeatures {
  rows: number;
  cols: number;
  board: boolean;
  teacher_desk: boolean;
  door: "left" | "right" | "none";
  windows: "left" | "right" | "none";
  window_count: number;
  floor: "wood" | "tile";
  lighting: "dim" | "even" | "bright";
  glare: "none" | "board" | "windows";
  outlets: boolean;
}

export interface RoomFinding {
  field: string;
  basis: "PHOTO" | "DECLARED";
  confidence: number;
  note: string;
}

export interface RoomReading {
  schema_version: string;
  classroom_id: string;
  photo_count: number;
  features: RoomFeatures;
  noise_level: NoiseLevel;
  student_count: number;
  available_resources: Array<ClassroomResource>;
  findings: Array<RoomFinding>;
  requires_human_review: boolean;
  latency_ms: number;
  is_fallback: boolean;
}
