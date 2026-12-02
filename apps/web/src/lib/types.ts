export type Role = "patient" | "doctor";
export type Lang = "en" | "hi" | "ar";

export type User = {
  id: string;
  email: string;
  name: string;
  role: Role;
  language: Lang;
};

export type Factor = { code: string; points: number };

export type Screening = {
  age: number;
  sex: string;
  height_cm: number;
  weight_kg: number;
  bmi: number;
  answers: Record<string, string | number | boolean>;
  points: number;
  factors: Factor[];
  acr_pattern: boolean;
  red_flags: string[];
  risk_level: string;
  recommendation: string;
  notes: string[];
};

export type ChairStand = {
  repetitions: number;
  duration_seconds: number;
  band: string;
  norm_low: number | null;
  norm_high: number | null;
  source: string;
  age: number;
  sex: string;
};

export type StudyImage = {
  id: string;
  filename: string;
  quality_ok: boolean;
  quality_issues: string[];
  grading_status: string;
  preview_url: string;
  ai_grade?: number | null;
  ai_confidence?: number | null;
  ai_probabilities?: number[] | null;
  demo_mode?: boolean | null;
  low_confidence?: boolean;
  model_version?: string | null;
  heatmap_kind?: string | null;
  heatmap_url?: string | null;
  disclaimer?: string | null;
};

export type Exercise = { id: string; name: string; detail: string; dose: string };

export type CarePlan = {
  language: string;
  kind: string;
  title: string;
  summary: string;
  exercises: Exercise[];
  weight_guidance: string;
  floor_sitting: string;
  squatting: string;
  prayer: string;
  safety: string;
  disclaimer: string;
  doctor_note: string;
  doctor_grade: number;
  doctor_name: string;
  approved_at: string;
};

export type Review = {
  grade: number;
  notes: string;
  decision: string;
  corrected: boolean;
  doctor_name: string;
};

export type Correction = {
  id: string;
  ai_grade: number | null;
  doctor_grade: number;
  notes: string;
};

export type AuditEvent = {
  id: string;
  action: string;
  actor_name: string;
  detail: Record<string, unknown>;
  created_at: string;
};

export type CaseFile = {
  id: string;
  status: string;
  next_step: string;
  patient: User;
  screening: Screening | null;
  chair_stand: ChairStand | null;
  images: StudyImage[];
  review: Review | null;
  care_plan: CarePlan | null;
  corrections: Correction[];
  audit: AuditEvent[];
};

export type CaseSummary = {
  id: string;
  status: string;
  updated_at: string;
  patient: { id: string; name: string; language: string };
  risk_level: string | null;
  recommendation: string | null;
  red_flags: string[];
  chair_band: string | null;
  ai_grade: number | null;
  demo_mode: boolean | null;
  doctor_grade: number | null;
};
