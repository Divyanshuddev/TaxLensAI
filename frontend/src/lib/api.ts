export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000/api/v1";

export function apiOrigin(): string {
  if (API_BASE.startsWith("/")) return "";
  return API_BASE.replace(/\/api\/v1$/, "");
}

const CSRF_STORAGE_KEY = "taxlens_csrf_token";
let memoryCsrfToken: string | null = null;

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
  return match ? decodeURIComponent(match[1]) : null;
}

function getCsrfToken(): string | null {
  if (memoryCsrfToken) return memoryCsrfToken;
  if (typeof window !== "undefined") {
    const stored = window.sessionStorage.getItem(CSRF_STORAGE_KEY);
    if (stored) {
      memoryCsrfToken = stored;
      return stored;
    }
  }
  return getCookie("taxlens_csrf");
}

function setCsrfToken(token: string | null): void {
  memoryCsrfToken = token;
  if (typeof window !== "undefined") {
    if (token) window.sessionStorage.setItem(CSRF_STORAGE_KEY, token);
    else window.sessionStorage.removeItem(CSRF_STORAGE_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  retryOn401 = true
): Promise<T> {
  const headers = new Headers(options.headers || {});
  const method = (options.method || "GET").toUpperCase();

  if (!(options.body instanceof FormData) && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCsrfToken();
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (res.status === 401 && retryOn401 && !path.startsWith("/auth/")) {
    const refreshed = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      credentials: "include",
    });
    if (refreshed.ok) {
      try {
        const refreshData = await refreshed.json();
        if (typeof refreshData?.csrf_token === "string") setCsrfToken(refreshData.csrf_token);
      } catch {
        // ignore parse issue
      }
      return apiFetch<T>(path, options, false);
    }
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") message = data.detail;
      else if (typeof data?.message === "string") message = data.message;
      else if (Array.isArray(data?.detail)) message = data.detail.map((d: { msg?: string }) => d.msg).join("; ");
    } catch {
      // keep default
    }
    throw new ApiError(message, res.status);
  }

  if (path === "/auth/logout") {
    setCsrfToken(null);
  }

  if (res.status === 204) return undefined as T;
  const data = (await res.json()) as T;
  if (
    (path === "/auth/login" || path === "/auth/register" || path === "/auth/refresh") &&
    data &&
    typeof data === "object" &&
    "csrf_token" in data &&
    typeof (data as { csrf_token?: unknown }).csrf_token === "string"
  ) {
    setCsrfToken((data as { csrf_token: string }).csrf_token);
  }
  return data;
}

export function resolveBackendUrl(pathOrUrl: string | null | undefined): string {
  if (!pathOrUrl) return "";
  if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")) return pathOrUrl;
  return `${apiOrigin()}${pathOrUrl.startsWith("/") ? "" : "/"}${pathOrUrl}`;
}
