export type Language = "en" | "hi" | "kn";

export interface Department {
  id: number;
  slug: string;
  name: string;
  name_hi: string;
  name_kn: string;
  description: string;
  location: string;
  phone: string;
  doctor_count: number;
}

export interface Doctor {
  id: number;
  name: string;
  slug: string;
  department_id: number;
  department: string | null;
  department_slug: string | null;
  specialization: string;
  qualifications: string;
  bio: string;
  languages: string[];
  experience_years: number;
  consultation_fee: number;
  appointment_duration_minutes: number;
  available_days: number[];
  active: boolean;
}

export interface Slot {
  id: number;
  doctor_id: number;
  start_time: string;
  end_time: string;
  status: string;
}

export interface Appointment {
  id: number;
  reference: string;
  status: "confirmed" | "completed" | "cancelled" | "no_show";
  reason: string | null;
  created_at: string;
  updated_at: string;
  cancelled_at: string | null;
  patient: { id: number; name: string; contact: string };
  doctor: { id: number; name: string; specialization: string; department: string | null };
  slot: { id: number; start_time: string; end_time: string };
}

export interface Escalation {
  id: number;
  reference: string;
  conversation_id: string;
  reason: string;
  priority: "urgent" | "high" | "normal";
  status: "pending" | "acknowledged" | "resolved";
  assigned_staff: string | null;
  summary: string;
  patient_contact: string | null;
  created_at: string;
  updated_at: string;
  language?: Language | null;
}

export interface DepartmentCard {
  id: number;
  slug: string;
  name: string;
  local_name: string;
  description: string;
  location: string;
  doctor_count: number;
}

export interface SlotOption {
  slot_id: number;
  doctor_id: number;
  doctor_name: string;
  department: string;
  start_time: string;
  label: string;
  local_date: string;
}

export type ChatCard =
  | { type: "departments"; items: DepartmentCard[] }
  | { type: "doctors"; items: Doctor[] }
  | { type: "slots"; items: SlotOption[] }
  | { type: "appointment"; appointment: Appointment }
  | { type: "escalation"; escalation: Escalation };

export interface SafetyInfo {
  category: string;
  priority: string;
  emergency: boolean;
  reason: string;
}

export interface MessageMeta {
  quick_replies?: string[];
  cards?: ChatCard[];
  provider?: string;
  safety?: SafetyInfo | null;
  ai_note?: string | null;
  tools_used?: string[];
  appointment_reference?: string | null;
  escalation_reference?: string | null;
}

export interface ChatMessage {
  id: number | string;
  role: "patient" | "assistant";
  message: string;
  timestamp: string;
  intent?: string | null;
  meta?: MessageMeta | null;
  optimistic?: boolean;
  failed?: boolean;
}

export interface ChatResponse {
  conversation_id: string;
  message: ChatMessage;
  reply: string;
  intent: string;
  language: Language;
  stage: string;
  status: string;
  quick_replies: string[];
  cards: ChatCard[];
  appointment: Appointment | null;
  escalation: Escalation | null;
  safety: SafetyInfo | null;
  provider: string;
  ai_note: string | null;
  tools_used: string[];
}

export interface ConversationSummary {
  id: string;
  channel: string;
  language: Language;
  started_at: string;
  ended_at: string | null;
  summary: string | null;
  intent: string;
  stage: string;
  status: string;
  escalation_status: string;
  ai_provider: string;
  collected: Record<string, unknown>;
  message_count: number;
}

export interface ConversationDetail extends ConversationSummary {
  messages: ChatMessage[];
}

export interface StaffUser {
  id: number;
  name: string;
  email: string;
  role: string;
}

export interface AppConfig {
  hospital: { name: string; phone: string; address: string; timezone: string };
  demo_mode: boolean;
  demo_notice: string;
  ai: {
    provider: string;
    gemini_configured: boolean;
    fallback: string;
    model: string | null;
  };
  voice: {
    mode: string;
    stt: string;
    tts: string;
    languages: string[];
    note: string;
  };
  languages: Language[];
}

export interface AnalyticsOverview {
  totals: {
    appointments: number;
    today: number;
    confirmed: number;
    completed: number;
    cancelled: number;
    pending_escalations: number;
    conversations: number;
    doctors: number;
    departments: number;
    booked_today: number;
  };
  appointment_series: { date: string; appointments: number }[];
  escalation_series: { date: string; escalations: number }[];
  department_distribution: { department: string; appointments: number }[];
  intent_distribution: { intent: string; count: number }[];
  generated_at: string;
  timezone: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}
