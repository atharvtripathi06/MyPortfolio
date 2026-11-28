import type {
  AnalyticsOverview,
  AppConfig,
  Appointment,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
  Department,
  Doctor,
  Escalation,
  Language,
  Paginated,
  Slot,
  StaffUser,
} from "@/types";

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "/api";
const TOKEN_KEY = "mediflow_staff_token";

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  auth = false,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (auth) {
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(
      "Cannot reach the MediFlow service. Check that the backend is running.",
      0,
      "network_error",
    );
  }
  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }
  if (!response.ok) {
    const error = (data as { error?: { message?: string; code?: string }; detail?: unknown })?.error;
    let message = error?.message;
    if (!message) {
      const detail = (data as { detail?: unknown })?.detail;
      if (typeof detail === "string") message = detail;
      else if (Array.isArray(detail) && detail.length) {
        message = detail
          .map((item) => (typeof item === "object" && item && "msg" in item ? String(item.msg) : ""))
          .filter(Boolean)
          .join("; ");
      }
    }
    if (response.status === 401) {
      window.dispatchEvent(new Event("mediflow:unauthorized"));
    }
    throw new ApiError(message || "The request could not be completed.", response.status, error?.code);
  }
  return data as T;
}

export const api = {
  getConfig: () => request<AppConfig>("/config"),

  startChat: (language: Language) =>
    request<ConversationDetail>("/chat/sessions", {
      method: "POST",
      body: JSON.stringify({ language, channel: "web" }),
    }),

  getChat: (conversationId: string) =>
    request<ConversationDetail>(`/chat/sessions/${conversationId}`),

  sendChat: (conversationId: string, message: string, language: Language) =>
    request<ChatResponse>("/chat/messages", {
      method: "POST",
      body: JSON.stringify({ conversation_id: conversationId, message, language }),
    }),

  setChatLanguage: (conversationId: string, language: Language) =>
    request<{ conversation_id: string; language: Language }>(
      `/chat/sessions/${conversationId}/language`,
      { method: "PATCH", body: JSON.stringify({ language }) },
    ),

  getDepartments: () => request<{ items: Department[] }>("/departments"),

  getDoctors: (department?: string, activeOnly = true) => {
    const query = new URLSearchParams({ active_only: String(activeOnly) });
    if (department) query.set("department", department);
    return request<{ items: Doctor[] }>(`/doctors?${query.toString()}`);
  },

  getDoctorSlots: (doctorId: number, date?: string) =>
    request<{ doctor: Doctor; date: string; slots: Slot[] }>(
      `/doctors/${doctorId}/slots${date ? `?date=${date}` : ""}`,
    ),

  login: (email: string, password: string) =>
    request<{ access_token: string; token_type: string; expires_in_minutes: number; staff: StaffUser }>(
      "/auth/login",
      { method: "POST", body: JSON.stringify({ email, password }) },
    ),

  me: () => request<StaffUser>("/auth/me", {}, true),

  analytics: () => request<AnalyticsOverview>("/analytics/overview", {}, true),

  getAppointments: (params: {
    search?: string;
    status?: string;
    department?: string;
    date?: string;
    limit?: number;
    offset?: number;
  }) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "" && value !== null) query.set(key, String(value));
    });
    return request<Paginated<Appointment>>(`/appointments?${query.toString()}`, {}, true);
  },

  getAppointment: (reference: string) =>
    request<Appointment>(`/appointments/${reference}`, {}, true),

  cancelAppointment: (reference: string, reason?: string) =>
    request<Appointment>(
      `/appointments/${reference}/cancel`,
      { method: "POST", body: JSON.stringify({ reason: reason ?? null }) },
      true,
    ),

  setAppointmentStatus: (reference: string, status: string) =>
    request<Appointment>(
      `/appointments/${reference}/status`,
      { method: "PATCH", body: JSON.stringify({ status }) },
      true,
    ),

  rescheduleAppointment: (reference: string, newSlotId: number) =>
    request<{ appointment: Appointment }>(
      `/appointments/${reference}/reschedule`,
      { method: "POST", body: JSON.stringify({ new_slot_id: newSlotId, confirm: true }) },
      true,
    ),

  getEscalations: (status?: string) =>
    request<{ items: Escalation[]; total: number }>(
      `/escalations${status ? `?status=${status}` : ""}`,
      {},
      true,
    ),

  updateEscalation: (
    id: number,
    payload: { status?: string; assigned_staff?: string | null },
  ) =>
    request<Escalation>(`/escalations/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }, true),

  getConversations: (params: { status?: string; language?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "") query.set(key, String(value));
    });
    return request<Paginated<ConversationSummary>>(`/conversations?${query.toString()}`, {}, true);
  },

  getConversation: (id: string) =>
    request<ConversationDetail>(`/conversations/${id}`, {}, true),

  createDoctor: (payload: Record<string, unknown>) =>
    request<Doctor>("/doctors", { method: "POST", body: JSON.stringify(payload) }, true),

  updateDoctor: (id: number, payload: Record<string, unknown>) =>
    request<Doctor>(`/doctors/${id}`, { method: "PATCH", body: JSON.stringify(payload) }, true),

  createSlots: (doctorId: number, date: string, times: string[]) =>
    request<{ created: number; skipped: number; date: string; slots: unknown[] }>(
      `/doctors/${doctorId}/slots`,
      { method: "POST", body: JSON.stringify({ date, times }) },
      true,
    ),
};

export { API_BASE, TOKEN_KEY };
