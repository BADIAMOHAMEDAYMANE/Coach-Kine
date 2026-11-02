/* Généré depuis contracts/schemas : ne pas modifier, lancer npm run gen:types */

export type Correct = number;
export type Event = "analysis.completed";
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "Exercise".
 */
export type Exercise = "squat" | "arm_abduction";
export type KineId = string | null;
export type OccurredAt = string;
export type PatientId = string;
export type Repetitions = number;
export type SchemaVersion = "1.0";
export type Status = "done" | "failed";
export type VideoId = string;
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "FailureCode".
 */
export type FailureCode =
  "NO_PERSON_DETECTED" | "LOW_VISIBILITY" | "VIDEO_TOO_LONG" | "UNSUPPORTED_FORMAT" | "INTERNAL_ERROR";
export type Detail = string;
/**
 * Chemin relatif au stockage vidéo
 */
export type AnnotatedVideo = string | null;
export type Correct1 = number;
export type DurationS = number;
export type Fps = number;
/**
 * <modèle MLflow>@<version>, ex. squat-classifier@3
 */
export type ModelVersion = string | null;
export type Repetitions1 = number;
export type EndS = number;
/**
 * Codes du catalogue C5 de l'exercice
 */
export type Errors = string[];
export type Index = number;
/**
 * Angle principal à l'instant clé
 */
export type KeyAngleDeg = number | null;
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "RepLabel".
 */
export type RepLabel = "correct" | "incorrect";
export type StartS = number;
export type Reps = Repetition[];
export type SchemaVersion1 = "1.0";
export type Status1 = "done" | "failed";
/**
 * ex. NOT_FOUND, FORBIDDEN, VALIDATION_ERROR
 */
export type Code = string;
export type Detail1 = string;
/**
 * Comment corriger, en une phrase
 */
export type AdviceFr = string;
export type Code1 = string;
/**
 * Ce qui ne va pas, en une phrase
 */
export type MessageFr = string;
export type ValidatedByKine = boolean;
export type Text = string;
export type CreatedAt = string;
export type Id = string;
export type KineId1 = string;
export type Text1 = string;
export type VideoId1 = string;
export type AdviceFr1 = string;
export type Code2 = string;
export type MessageFr1 = string;
export type RepIndex = number;
export type KineId2 = string;
export type Patients = number;
export type Videos = number;
export type Email = string;
export type Password = string;
export type Email1 = string;
export type FullName = string;
export type FrequencyPerWeek = number;
export type Instructions = string;
export type Reps1 = number;
export type Sets = number;
export type Items = ProgramItem[];
export type PatientId1 = string;
export type UpdatedAt = string;
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "Role".
 */
export type Role = "patient" | "kine" | "admin";
export type KineId3 = string;
export type PatientId2 = string;
export type Links = SeedLink[];
export type Items1 = ProgramItem[];
export type PatientId3 = string;
export type Programs = SeedProgram[];
export type Email2 = string;
export type FullName1 = string;
export type Id1 = string;
export type Password1 = string;
export type Users = SeedUser[];
/**
 * Statut d'une vidéo et de son analyse.
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "Status".
 */
export type Status2 = "pending" | "processing" | "done" | "failed";
export type AccessToken = string;
export type TokenType = string;
export type ActiveUsers = number;
export type ByKine = KineUsage[];
export type MinutesAnalyzed = number;
export type Videos1 = number;
export type WeekStart = string;
export type ByWeek = WeekUsage[];
export type MinutesAnalyzed1 = number;
export type PeriodEnd = string;
export type PeriodStart = string;
export type VideosUploaded = number;
export type Active = boolean;
export type Email3 = string;
export type FullName2 = string;
export type Id2 = string;
export type AnnotatedVideoUrl = string | null;
export type Comments = CommentOut[];
export type DurationS1 = number | null;
export type Feedback1 = Feedback[];
export type Id3 = string;
export type PatientId4 = string;
export type UploadedAt = string;
export type DurationS2 = number | null;
export type Id4 = string;
export type PatientId5 = string;
export type UploadedAt1 = string;
export type Event1 = "usage.weekly_report";
export type OccurredAt1 = string;
export type SchemaVersion2 = "1.0";

export interface CoachContracts {
  [k: string]: unknown;
}
/**
 * Workflow W1 : notifier le kiné qu'une analyse de son patient est terminée.
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "AnalysisCompleted".
 */
export interface AnalysisCompleted {
  correct: Correct;
  event?: Event;
  exercise: Exercise;
  kine_id?: KineId;
  occurred_at: OccurredAt;
  patient_id: PatientId;
  repetitions: Repetitions;
  schema_version?: SchemaVersion;
  status: Status;
  video_id: VideoId;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "AnalysisFailure".
 */
export interface AnalysisFailure {
  code: FailureCode;
  detail: Detail;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "AnalysisResult".
 */
export interface AnalysisResult {
  annotated_video?: AnnotatedVideo;
  correct: Correct1;
  duration_s: DurationS;
  exercise: Exercise;
  failure?: AnalysisFailure | null;
  fps: Fps;
  model_version?: ModelVersion;
  repetitions: Repetitions1;
  reps?: Reps;
  schema_version?: SchemaVersion1;
  status: Status1;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "Repetition".
 */
export interface Repetition {
  end_s: EndS;
  errors?: Errors;
  index: Index;
  key_angle_deg?: KeyAngleDeg;
  label: RepLabel;
  start_s: StartS;
}
/**
 * Format unique de toutes les erreurs HTTP (4xx, 5xx).
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "ApiError".
 */
export interface ApiError {
  code: Code;
  detail: Detail1;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "CatalogEntry".
 */
export interface CatalogEntry {
  advice_fr: AdviceFr;
  code: Code1;
  exercise: Exercise;
  message_fr: MessageFr;
  validated_by_kine?: ValidatedByKine;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "CommentIn".
 */
export interface CommentIn {
  text: Text;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "CommentOut".
 */
export interface CommentOut {
  created_at: CreatedAt;
  id: Id;
  kine_id: KineId1;
  text: Text1;
  video_id: VideoId1;
}
/**
 * Message du catalogue C5 associé à une erreur d'une répétition.
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "Feedback".
 */
export interface Feedback {
  advice_fr: AdviceFr1;
  code: Code2;
  message_fr: MessageFr1;
  rep_index: RepIndex;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "KineUsage".
 */
export interface KineUsage {
  kine_id: KineId2;
  patients: Patients;
  videos: Videos;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "LoginRequest".
 */
export interface LoginRequest {
  email: Email;
  password: Password;
}
/**
 * Le kiné ajoute un patient par e-mail.
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "PatientCreate".
 */
export interface PatientCreate {
  email: Email1;
  full_name: FullName;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "Program".
 */
export interface Program {
  items: Items;
  patient_id: PatientId1;
  updated_at: UpdatedAt;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "ProgramItem".
 */
export interface ProgramItem {
  exercise: Exercise;
  frequency_per_week: FrequencyPerWeek;
  instructions?: Instructions;
  reps: Reps1;
  sets: Sets;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "SeedData".
 */
export interface SeedData {
  links?: Links;
  programs?: Programs;
  users: Users;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "SeedLink".
 */
export interface SeedLink {
  kine_id: KineId3;
  patient_id: PatientId2;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "SeedProgram".
 */
export interface SeedProgram {
  items: Items1;
  patient_id: PatientId3;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "SeedUser".
 */
export interface SeedUser {
  email: Email2;
  full_name: FullName1;
  id: Id1;
  password: Password1;
  role: Role;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "TokenResponse".
 */
export interface TokenResponse {
  access_token: AccessToken;
  role: Role;
  token_type?: TokenType;
}
/**
 * Aucun contenu : ni vidéo, ni résultat, ni commentaire, ni nom de patient.
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "UsageStats".
 */
export interface UsageStats {
  active_users: ActiveUsers;
  by_kine?: ByKine;
  by_week?: ByWeek;
  minutes_analyzed: MinutesAnalyzed1;
  period_end: PeriodEnd;
  period_start: PeriodStart;
  videos_uploaded: VideosUploaded;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "WeekUsage".
 */
export interface WeekUsage {
  minutes_analyzed: MinutesAnalyzed;
  videos: Videos1;
  week_start: WeekStart;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "UserOut".
 */
export interface UserOut {
  active?: Active;
  email: Email3;
  full_name: FullName2;
  id: Id2;
  role: Role;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "VideoDetail".
 */
export interface VideoDetail {
  analysis?: AnalysisResult | null;
  annotated_video_url?: AnnotatedVideoUrl;
  comments?: Comments;
  duration_s?: DurationS1;
  exercise: Exercise;
  feedback?: Feedback1;
  id: Id3;
  patient_id: PatientId4;
  status: Status2;
  uploaded_at: UploadedAt;
}
/**
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "VideoOut".
 */
export interface VideoOut {
  duration_s?: DurationS2;
  exercise: Exercise;
  id: Id4;
  patient_id: PatientId5;
  status: Status2;
  uploaded_at: UploadedAt1;
}
/**
 * Workflow W2 : rapport d'usage hebdomadaire envoyé aux administrateurs.
 *
 * This interface was referenced by `CoachContracts`'s JSON-Schema
 * via the `definition` "WeeklyUsageReport".
 */
export interface WeeklyUsageReport {
  event?: Event1;
  occurred_at: OccurredAt1;
  schema_version?: SchemaVersion2;
  stats: UsageStats;
}
