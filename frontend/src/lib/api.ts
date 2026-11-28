import type {
  Activity,
  AdaptationOutcome,
  AnonymizationResult,
  ApiError as ApiErrorPayload,
  AuthSession,
  ClassAgentFeedback,
  ClassroomContext,
  ClassroomLayout,
  ClassroomResource,
  JudgeSynthesisOutput,
  LessonDocument,
  MaterialUse,
  NoiseLevel,
  PeiSuggestion,
  PhotoSignals,
  PiiEntityMatch,
  PostLessonRecord,
  RoomMap,
  RoomReading,
  SheetOrigin,
  SheetTeacherView,
  SheetVersion,
  SimulationEvent,
  SimulationStatus,
  SimulationTelemetry,
  StudentParticipation,
  StudentProfile,
  StudentSheetCopy,
  StudentSimulationFeedback,
  TeacherProfile,
  Transcript,
} from "../types/domain";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

export class ApiRequestError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string;
  readonly retryable: boolean;
  readonly details: Record<string, unknown> | null;

  constructor(
    payload: Partial<ApiErrorPayload>,
    status: number,
    requestId: string,
  ) {
    super(payload.message ?? "Não foi possível concluir a requisição.");
    this.name = "ApiRequestError";
    this.status = status;
    this.code = payload.code ?? "INTERNAL_ERROR";
    this.requestId = payload.request_id ?? requestId;
    this.retryable = payload.retryable ?? status >= 500;
    this.details = payload.details ?? null;
  }
}

export interface ListResponse<T> {
  schema_version: string;
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthResponse {
  schema_version: string;
  status: "ok" | "error";
  checks: {
    database: string;
    spacy_model: string;
    privacy_gate_ready: boolean;
    llm_provider: string;
    llm_key_present: boolean;
  };
  version: string;
  uptime_s: number;
}

export interface ClassroomConstraintsResponse {
  schema_version: string;
  classroom: ClassroomContext;
  constraint_fingerprint: string;
  active_rules: string[];
}

export interface ClassroomInput {
  schema_version?: string;
  name: string;
  grade_level: string;
  subject: string;
  duration_minutes: number;
  student_count: number;
  noise_level: NoiseLevel;
  available_resources: ClassroomResource[];
  teaching_assistant_present: boolean;
  notes?: string;
  is_preset?: boolean;
}

export type ClassroomPatch = Partial<Omit<ClassroomInput, "schema_version">>;

export interface ExamPreviewPage {
  page_index: number;
  sanitized_text: string;
  text_quality: "GOOD" | "PARTIAL" | "POOR";
  has_pii_header: boolean;
  entities_removed: PiiEntityMatch[];
  entity_counts: Record<string, number>;
}

/** Como cada campo do perfil fica depois da retirada de nomes e documentos. */
export interface SanitizedProfileFields {
  cognitive_profile: string;
  teacher_observations: string;
  sensory_triggers: string[];
  mastered_skills: string[];
  barriers: string[];
  supports: string[];
}

export interface PreviewPrivacyResponse {
  schema_version: string;
  privacy: AnonymizationResult;
  pseudonym: string;
  fields: SanitizedProfileFields;
  exam_preview: { pages: ExamPreviewPage[] };
}

/** O que o professor escreve sobre um aluno. O nome nunca é gravado no servidor. */
export interface StudentDraft {
  studentName?: string;
  cognitiveProfile?: string;
  teacherObservations?: string;
  sensoryTriggers?: string[];
  masteredSkills?: string[];
  barriers?: string[];
  supports?: string[];
}

export interface StudentCreationResponse {
  schema_version: string;
  student: StudentProfile;
  privacy: AnonymizationResult;
  gap_extraction: { status: string; is_fallback: boolean };
}

export interface LessonUploadResponse {
  schema_version: string;
  lesson: LessonDocument;
  privacy: AnonymizationResult;
}

export interface SimulationRunInput {
  classroom_id: string;
  lesson_id: string;
  student_ids: string[];
  reviewed?: boolean;
}

export interface SwitchContextInput {
  base_simulation_id: string;
  target_classroom_id: string;
  mode: "full" | "judge_only";
}

export interface AcceptedSimulation {
  schema_version: string;
  simulation_id: string;
  status: SimulationStatus;
  events_url: string;
  result_url: string;
}

export interface SimulationRecord {
  schema_version: string;
  id: string;
  status: SimulationStatus;
  classroom: ClassroomContext;
  lesson: LessonDocument;
  students: StudentProfile[];
  parallel_feedback: {
    class: ClassAgentFeedback | null;
    students: StudentSimulationFeedback[];
  } | null;
  judge_output: JudgeSynthesisOutput | null;
  telemetry: SimulationTelemetry | null;
  failed_agents: string[];
  reused_parallel_feedback: boolean;
  error: { code: string; message: string; retryable?: boolean } | null;
  created_at: string;
  finished_at: string | null;
}

export interface PreviewPrivacyInput extends StudentDraft {
  examFile?: File | null;
  /** Na edição: mantém o pseudônimo que o perfil já tem. */
  studentId?: string;
}

export interface CreateStudentInput extends StudentDraft {
  classroomId: string;
  cognitiveProfile: string;
  examFile?: File | null;
  reviewed?: boolean;
}

function draftForm(input: StudentDraft): FormData {
  const form = new FormData();
  form.set("student_name", input.studentName ?? "");
  form.set("cognitive_profile", input.cognitiveProfile ?? "");
  form.set("teacher_observations", input.teacherObservations ?? "");
  form.set("sensory_triggers", JSON.stringify(input.sensoryTriggers ?? []));
  form.set("mastered_skills", JSON.stringify(input.masteredSkills ?? []));
  form.set("barriers", JSON.stringify(input.barriers ?? []));
  form.set("supports", JSON.stringify(input.supports ?? []));
  return form;
}

type RequestBody = BodyInit | object | null | undefined;

interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: RequestBody;
}

function isFormData(value: unknown): value is FormData {
  return typeof FormData !== "undefined" && value instanceof FormData;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, ...init } = options;
  const jsonBody =
    body !== undefined &&
    body !== null &&
    !isFormData(body) &&
    typeof body !== "string";
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      Accept: "application/json",
      ...(jsonBody ? { "Content-Type": "application/json" } : {}),
      ...headers,
    },
    body: jsonBody ? JSON.stringify(body) : (body as BodyInit | null | undefined),
  });
  const requestId = response.headers.get("X-Request-ID") ?? "";
  if (!response.ok) {
    let payload: Partial<ApiErrorPayload> = {};
    try {
      payload = (await response.json()) as ApiErrorPayload;
    } catch {
      payload = {};
    }
    throw new ApiRequestError(payload, response.status, requestId);
  }
  if (response.status === 204) return undefined as T;
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    return (await response.json()) as T;
  }
  return (await response.text()) as T;
}

export function health(): Promise<HealthResponse> {
  return request<HealthResponse>("/health");
}

export interface RegisterAccountInput {
  name: string;
  email: string;
  password: string;
  role: TeacherProfile["role"];
  school?: string;
  network?: TeacherProfile["network"];
  stages?: TeacherProfile["stages"];
  subjects?: string;
}

export interface ProfilePatch {
  name?: string;
  role?: TeacherProfile["role"];
  school?: string;
  network?: TeacherProfile["network"];
  stages?: TeacherProfile["stages"];
  subjects?: string;
}

function authHeaders(token: string): Record<string, string> {
  return { Authorization: `Bearer ${token}` };
}

export function registerAccount(input: RegisterAccountInput): Promise<AuthSession> {
  return request<AuthSession>("/api/auth/register", {
    method: "POST",
    body: input,
  });
}

export function loginAccount(input: {
  email: string;
  password: string;
}): Promise<AuthSession> {
  return request<AuthSession>("/api/auth/login", {
    method: "POST",
    body: input,
  });
}

export function fetchAccount(token: string): Promise<TeacherProfile> {
  return request<TeacherProfile>("/api/auth/me", { headers: authHeaders(token) });
}

export function updateAccount(
  token: string,
  patch: ProfilePatch,
): Promise<TeacherProfile> {
  return request<TeacherProfile>("/api/auth/me", {
    method: "PUT",
    headers: authHeaders(token),
    body: patch,
  });
}

export function logoutAccount(token: string): Promise<void> {
  return request<void>("/api/auth/logout", {
    method: "POST",
    headers: authHeaders(token),
  });
}

export function deleteAccount(token: string): Promise<void> {
  return request<void>("/api/auth/me", {
    method: "DELETE",
    headers: authHeaders(token),
  });
}

export function fetchClassrooms(
  params: { limit?: number; offset?: number } = {},
): Promise<ListResponse<ClassroomContext>> {
  const query = new URLSearchParams();
  if (params.limit !== undefined) query.set("limit", String(params.limit));
  if (params.offset !== undefined) query.set("offset", String(params.offset));
  const suffix = query.size ? `?${query}` : "";
  return request<ListResponse<ClassroomContext>>(`/api/classrooms${suffix}`);
}

export function fetchClassroom(id: string): Promise<ClassroomConstraintsResponse> {
  return request<ClassroomConstraintsResponse>(
    `/api/classrooms/${encodeURIComponent(id)}`,
  );
}

export function createClassroom(
  input: ClassroomInput,
): Promise<ClassroomConstraintsResponse> {
  return request<ClassroomConstraintsResponse>("/api/classrooms", {
    method: "POST",
    body: input,
  });
}

export function updateClassroom(
  id: string,
  patch: ClassroomPatch,
): Promise<ClassroomConstraintsResponse> {
  return request<ClassroomConstraintsResponse>(
    `/api/classrooms/${encodeURIComponent(id)}`,
    { method: "PUT", body: patch },
  );
}

export function fetchStudents(
  classroomId?: string,
): Promise<ListResponse<StudentProfile>> {
  const query = classroomId
    ? `?${new URLSearchParams({ classroom_id: classroomId })}`
    : "";
  return request<ListResponse<StudentProfile>>(`/api/students${query}`);
}

export function previewPrivacy(
  input: PreviewPrivacyInput,
): Promise<PreviewPrivacyResponse> {
  const form = draftForm(input);
  if (input.studentId) form.set("student_id", input.studentId);
  if (input.examFile) form.set("exam_file", input.examFile);
  return request<PreviewPrivacyResponse>("/api/students/preview-privacy", {
    method: "POST",
    body: form,
  });
}

export function createStudent(
  input: CreateStudentInput,
  idempotencyKey?: string,
): Promise<StudentCreationResponse> {
  const form = draftForm(input);
  form.set("classroom_id", input.classroomId);
  form.set("reviewed", input.reviewed ? "true" : "false");
  if (input.examFile) form.set("exam_file", input.examFile);
  return request<StudentCreationResponse>("/api/students", {
    method: "POST",
    body: form,
    headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
  });
}

export function updateStudent(
  id: string,
  input: StudentDraft & { reviewed?: boolean },
): Promise<Omit<StudentCreationResponse, "gap_extraction">> {
  return request(`/api/students/${encodeURIComponent(id)}`, {
    method: "PUT",
    body: {
      student_name: input.studentName ?? "",
      cognitive_profile: input.cognitiveProfile,
      teacher_observations: input.teacherObservations,
      sensory_triggers: input.sensoryTriggers,
      mastered_skills: input.masteredSkills,
      barriers: input.barriers,
      supports: input.supports,
      reviewed: Boolean(input.reviewed),
    },
  });
}

export function deleteStudent(id: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(
    `/api/students/${encodeURIComponent(id)}`,
    { method: "DELETE" },
  );
}

export function fetchLayout(classroomId: string): Promise<ClassroomLayout> {
  return request<ClassroomLayout>(
    `/api/classrooms/${encodeURIComponent(classroomId)}/layout`,
  );
}

export function saveLayout(
  classroomId: string,
  roomMap: RoomMap,
): Promise<ClassroomLayout> {
  return request<ClassroomLayout>(
    `/api/classrooms/${encodeURIComponent(classroomId)}/layout`,
    { method: "PUT", body: roomMap },
  );
}

/** Envia só as medidas das fotos (grade de claridade e cor). A imagem não sai do navegador. */
export function readRoomPhotos(
  classroomId: string,
  photos: PhotoSignals[],
  attestedNoPeople: boolean,
): Promise<RoomReading> {
  return request<RoomReading>(
    `/api/classrooms/${encodeURIComponent(classroomId)}/room-reading`,
    {
      method: "POST",
      body: { photos, attested_no_people: attestedNoPeople },
    },
  );
}

export function fetchLessons(): Promise<ListResponse<LessonDocument>> {
  return request<ListResponse<LessonDocument>>("/api/lessons");
}

export function uploadLesson(
  file: File,
  reviewed = false,
): Promise<LessonUploadResponse> {
  const form = new FormData();
  form.set("file", file);
  form.set("reviewed", reviewed ? "true" : "false");
  return request<LessonUploadResponse>("/api/lessons/upload", {
    method: "POST",
    body: form,
  });
}

export function deleteLesson(id: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(
    `/api/lessons/${encodeURIComponent(id)}`,
    { method: "DELETE" },
  );
}

export function runSimulation(
  input: SimulationRunInput,
  idempotencyKey?: string,
): Promise<AcceptedSimulation> {
  return request<AcceptedSimulation>("/api/simulations/run", {
    method: "POST",
    body: input,
    headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
  });
}

export function getSimulation(id: string): Promise<SimulationRecord> {
  return request<SimulationRecord>(`/api/simulations/${encodeURIComponent(id)}`);
}

export function listSimulations(
  params: { classroomId?: string; limit?: number; offset?: number } = {},
): Promise<ListResponse<SimulationRecord>> {
  const query = new URLSearchParams();
  if (params.classroomId) query.set("classroom_id", params.classroomId);
  if (params.limit !== undefined) query.set("limit", String(params.limit));
  if (params.offset !== undefined) query.set("offset", String(params.offset));
  const suffix = query.size ? `?${query}` : "";
  return request<ListResponse<SimulationRecord>>(`/api/simulations${suffix}`);
}

export function cancelSimulation(id: string): Promise<AcceptedSimulation> {
  return request<AcceptedSimulation>(
    `/api/simulations/${encodeURIComponent(id)}/cancel`,
    { method: "POST" },
  );
}

export function deleteSimulation(id: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(
    `/api/simulations/${encodeURIComponent(id)}`,
    { method: "DELETE" },
  );
}

export function switchContext(
  input: SwitchContextInput,
): Promise<AcceptedSimulation> {
  return request<AcceptedSimulation>("/api/simulations/switch-context", {
    method: "POST",
    body: input,
  });
}

export function exportMarkdown(id: string): Promise<string> {
  return request<string>(
    `/api/simulations/${encodeURIComponent(id)}/export.md`,
  );
}

export function exportJson(id: string): Promise<string> {
  return request<string>(
    `/api/simulations/${encodeURIComponent(id)}/export.json`,
  );
}

export function isSimulationEvent(value: unknown): value is SimulationEvent {
  return (
    typeof value === "object" &&
    value !== null &&
    "event_id" in value &&
    "type" in value &&
    "status" in value
  );
}

export function downloadBlob(filename: string, blob: Blob) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function downloadText(
  filename: string,
  text: string,
  type = "text/plain;charset=utf-8",
) {
  const blob = new Blob([text], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

// Materiais por atividade (Spec 10)

export interface MaterialsResponse {
  schema_version: string;
  simulation_id: string;
  intent: Record<string, unknown> | null;
  used: MaterialUse[];
  activities: Array<{ activity: Activity; sheets: SheetVersion[] }>;
}

export interface ActivityInput {
  title: string;
  page_index?: number | null;
  description?: string | null;
  grouping?: string | null;
  adaptation_ids?: string[];
}

export interface SheetInput {
  kind: "BASE" | "ADAPTED";
  title: string;
  content: Record<string, unknown>;
  recipients?: string[];
  base_sheet_id?: string | null;
  derived_from?: string | null;
  origin?: SheetOrigin | null;
  applied_supports?: string[];
  teacher_view?: SheetTeacherView;
}

export interface SheetUpdate {
  title?: string;
  content?: Record<string, unknown>;
  recipients?: string[];
  origin?: SheetOrigin | null;
  applied_supports?: string[];
  teacher_view?: SheetTeacherView;
}

export function fetchMaterials(simulationId: string): Promise<MaterialsResponse> {
  return request<MaterialsResponse>(
    `/api/simulations/${encodeURIComponent(simulationId)}/materials`,
  );
}

export function createActivity(
  simulationId: string,
  input: ActivityInput,
  idempotencyKey?: string,
): Promise<Activity> {
  return request<Activity>(
    `/api/simulations/${encodeURIComponent(simulationId)}/activities`,
    {
      method: "POST",
      body: input,
      headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
    },
  );
}

export function deleteActivity(activityId: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(
    `/api/activities/${encodeURIComponent(activityId)}`,
    { method: "DELETE" },
  );
}

export function createSheet(
  activityId: string,
  input: SheetInput,
  idempotencyKey?: string,
): Promise<SheetVersion> {
  return request<SheetVersion>(
    `/api/activities/${encodeURIComponent(activityId)}/sheets`,
    {
      method: "POST",
      body: input,
      headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
    },
  );
}

export function updateSheet(
  sheetId: string,
  patch: SheetUpdate,
): Promise<SheetVersion> {
  return request<SheetVersion>(`/api/sheets/${encodeURIComponent(sheetId)}`, {
    method: "PUT",
    body: patch,
  });
}

export function deleteSheet(sheetId: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(
    `/api/sheets/${encodeURIComponent(sheetId)}`,
    { method: "DELETE" },
  );
}

export function approveSheet(sheetId: string): Promise<SheetVersion> {
  return request<SheetVersion>(`/api/sheets/${encodeURIComponent(sheetId)}/approve`, {
    method: "POST",
  });
}

export function getStudentCopy(sheetId: string): Promise<StudentSheetCopy> {
  return request<StudentSheetCopy>(
    `/api/sheets/${encodeURIComponent(sheetId)}/student-copy`,
  );
}

// Registro pós-aula

export interface PostLessonPreviewResponse {
  schema_version: string;
  account_source: "TEXT" | "AUDIO";
  transcript: Transcript | null;
  privacy: AnonymizationResult;
  unlinked_mentions: string[];
}

/** Entrada de participação: o pseudônimo é preenchido pelo servidor. */
export type PostLessonParticipationInput = Omit<StudentParticipation, "pseudonym">;

export interface PostLessonInput {
  account?: string | null;
  account_source?: "TEXT" | "AUDIO";
  transcript?: Transcript | null;
  reviewed: boolean;
  actual_duration_minutes?: number | null;
  not_covered_pages?: number[];
  unforeseen?: string | null;
  adaptations?: AdaptationOutcome[];
  participation?: PostLessonParticipationInput[];
}

export interface PostLessonCreateResponse {
  schema_version: string;
  record: PostLessonRecord;
  pei_generation: { status: string; is_fallback: boolean };
}

export function previewPostLesson(
  simulationId: string,
  input: { account?: string; audioFile?: File },
): Promise<PostLessonPreviewResponse> {
  const form = new FormData();
  if (input.audioFile) form.set("audio_file", input.audioFile);
  else if (input.account !== undefined) form.set("account", input.account);
  return request<PostLessonPreviewResponse>(
    `/api/simulations/${encodeURIComponent(simulationId)}/post-lesson/preview`,
    { method: "POST", body: form },
  );
}

export function createPostLesson(
  simulationId: string,
  input: PostLessonInput,
  idempotencyKey?: string,
): Promise<PostLessonCreateResponse> {
  return request<PostLessonCreateResponse>(
    `/api/simulations/${encodeURIComponent(simulationId)}/post-lesson`,
    {
      method: "POST",
      body: input,
      headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
    },
  );
}

export function getPostLesson(simulationId: string): Promise<PostLessonRecord> {
  return request<PostLessonRecord>(
    `/api/simulations/${encodeURIComponent(simulationId)}/post-lesson`,
  );
}

export function deletePostLesson(
  simulationId: string,
): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(
    `/api/simulations/${encodeURIComponent(simulationId)}/post-lesson`,
    { method: "DELETE" },
  );
}

export function decidePeiSuggestion(
  suggestionId: string,
  decision: "APPROVED" | "REJECTED",
): Promise<PeiSuggestion> {
  return request<PeiSuggestion>(
    `/api/pei-suggestions/${encodeURIComponent(suggestionId)}/decision`,
    { method: "POST", body: { decision } },
  );
}
