const LOOPBACK_NAMES = new Set(["localhost", "127.0.0.1", "[::1]"]);

export function resolveApiBase(page: URL, isDev: boolean): string {
  if (isDev && page.protocol === "http:" && page.port === "5173" && LOOPBACK_NAMES.has(page.hostname)) {
    return "http://localhost:8000";
  }
  return page.origin;
}

export const API_URL = typeof window === "undefined"
  ? ""
  : resolveApiBase(new URL(window.location.href), import.meta.env.DEV);

const TOKEN_KEY = "chatarchive_api_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

let onUnauthorized: (() => void) | null = null;

export function setUnauthorizedHandler(handler: () => void): void {
  onUnauthorized = handler;
}

export async function apiFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(url, { ...init, headers });

  if (response.status === 401) {
    clearToken();
    onUnauthorized?.();
  }

  return response;
}

export function apiErrorMessage(errorData: unknown, fallback: string): string {
  if (!errorData || typeof errorData !== "object") {
    return fallback;
  }
  const detail = (errorData as { detail?: unknown }).detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (detail && typeof detail === "object" && "message" in detail) {
    const message = String((detail as { message: unknown }).message);
    if (message.trim()) return message;
  }
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object" && "msg" in item) {
          return String((item as { msg: unknown }).msg);
        }
        return "";
      })
      .filter(Boolean);
    if (parts.length) return parts.join("; ");
  }
  return fallback;
}
