const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

let memoryCsrfToken: string | null = null;

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

function getCsrfToken(): string | null {
  const fromCookie = getCookie("udaan_csrf");
  if (fromCookie) return fromCookie;
  if (memoryCsrfToken) return memoryCsrfToken;
  if (typeof window !== "undefined") {
    return window.localStorage.getItem("udaan_csrf_token") || window.sessionStorage.getItem("udaan_csrf_token");
  }
  return null;
}

function saveCsrfToken(token: string | null) {
  if (!token) return;
  memoryCsrfToken = token;
  if (typeof window !== "undefined") {
    window.localStorage.setItem("udaan_csrf_token", token);
    window.sessionStorage.setItem("udaan_csrf_token", token);
  }
}

async function refreshCsrfToken(): Promise<string | null> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/auth/csrf`, {
      method: "GET",
      credentials: "include",
    });
    if (!res.ok) return null;
    const headerTok = res.headers.get("X-CSRF-Token");
    const body = await res.json().catch(() => null);
    const tok = headerTok || body?.csrf_token || null;
    saveCsrfToken(tok);
    return tok;
  } catch {
    return null;
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}, _retriedCsrf = false): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const isMutating = ["POST", "PUT", "PATCH", "DELETE"].includes(method);
  const needsCsrf = isMutating && !path.startsWith("/auth/login") && !path.startsWith("/auth/register");
  const headers = new Headers(init.headers || {});
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (needsCsrf) {
    let csrf = getCsrfToken();
    if (!csrf) {
      csrf = await refreshCsrfToken();
    }
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }

  const res = await fetch(`${API_BASE}/api/v1${path}`, {
    ...init,
    headers,
    credentials: "include",
  });

  saveCsrfToken(res.headers.get("X-CSRF-Token"));

  if (!res.ok) {
    let code = "REQUEST_FAILED";
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.error) {
        code = data.error.code || code;
        message = data.error.message || message;
      }
    } catch {
      // keep fallback message
    }
    if (code === "CSRF_VALIDATION_FAILED" && needsCsrf && !_retriedCsrf) {
      const fresh = await refreshCsrfToken();
      if (fresh) {
        return apiFetch<T>(path, init, true);
      }
    }
    throw new ApiError(res.status, code, message);
  }

  if (res.status === 204) return undefined as T;
  const data = await res.json();
  if (data && typeof data === "object" && "csrf_token" in data && typeof data.csrf_token === "string") {
    saveCsrfToken(data.csrf_token);
  }
  return data as T;
}

export interface UserMe {
  id: string;
  email: string;
  phone: string | null;
  full_name: string;
  is_verified: boolean;
  mfa_enabled: boolean;
  institute_id: string | null;
  role: string | null;
  permissions: string[];
}

export interface LoginResult {
  status: "AUTHENTICATED" | "MFA_REQUIRED" | "MFA_SETUP_REQUIRED";
  challenge_token?: string | null;
  user_id: string;
  institute_id?: string | null;
  role?: string | null;
  mfa_verified: boolean;
}

export interface Enquiry {
  id: string;
  institute_id: string;
  course_id: string | null;
  student_name: string;
  contact_phone: string;
  contact_email: string | null;
  guardian_contact: string | null;
  source: string;
  status: string;
  notes: string;
  next_follow_up_date: string | null;
  assigned_staff_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Course {
  id: string;
  title: string;
  code: string;
  description: string;
  duration_months: number;
  is_active: boolean;
}

export interface StaffMember {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  status: string;
}

export interface AdminAppointment {
  id: string;
  appointee_user_id: string;
  scoped_permissions: string[];
  status: string;
  created_at: string;
  approved_at: string | null;
  revoked_at: string | null;
}

export interface TrustedDevice {
  id: string;
  user_id: string;
  device_registration_id: string;
  device_label: string;
  platform: string;
  status: string;
  created_at: string;
}

export interface AuditLogEntry {
  id: string;
  actor_user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  ip_address: string;
  created_at: string;
}
