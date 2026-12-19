export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function getCookie(name: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }
  const cookies = document.cookie ? document.cookie.split("; ") : [];
  const prefix = `${name}=`;
  for (const cookie of cookies) {
    if (cookie.startsWith(prefix)) {
      return decodeURIComponent(cookie.slice(prefix.length));
    }
  }
  return null;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers);

  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (method !== "GET" && method !== "HEAD" && method !== "OPTIONS") {
    // A first-time visitor has no security cookie yet (sign-up, password reset):
    // fetch it once before sending anything that changes data.
    if (!getCookie("csrftoken")) {
      await fetch("/api/auth/csrf", { credentials: "include" }).catch(() => undefined);
    }
    const csrfToken = getCookie("csrftoken");
    if (csrfToken) {
      headers.set("X-CSRFToken", csrfToken);
    }
  }

  const response = await fetch(path, {
    ...options,
    method,
    headers,
    credentials: "include",
  });

  if (!response.ok) {
    let message =
      response.status === 401
        ? "Your session has ended. Please log in again."
        : response.status === 403
          ? "This isn't open to your account. If the page was open a long time, reload it and try again."
        : response.status === 404
          ? "We couldn't find that. It may have been removed."
          : response.status === 429
            ? "Too many tries. Please wait a minute and try again."
            : response.status >= 500
              ? "Something went wrong on our side. Please try again in a moment."
              : "That didn't work. Please check and try again.";
    try {
      const data: unknown = await response.json();
      if (
        typeof data === "object" &&
        data !== null &&
        "detail" in data &&
        typeof data.detail === "string" &&
        data.detail.trim().length > 0
      ) {
        message = data.detail;
      } else if (typeof data === "object" && data !== null) {
        // DRF field errors look like {"phone": ["Enter a valid phone number."]}
        const first = Object.entries(data as Record<string, unknown>).find(
          ([, v]) => Array.isArray(v) && typeof v[0] === "string"
        );
        if (first) {
          const label = first[0].replace(/_/g, " ");
          message = `${label.charAt(0).toUpperCase()}${label.slice(1)}: ${(first[1] as string[])[0]}`;
        }
      }
    } catch {
      // Response body was not JSON; keep generic message.
    }
    throw new ApiError(response.status, message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
