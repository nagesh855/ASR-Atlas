interface TokenResponse {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: string;
}

interface StoredApiSession {
  accessToken: string;
  refreshToken: string;
  expiresAt: number;
  remember: boolean;
}

const storageKey = "asr-atlas.api-session";

function storageFor(remember: boolean): Storage {
  return remember ? localStorage : sessionStorage;
}

export function readApiSession(): StoredApiSession | null {
  const stored =
    localStorage.getItem(storageKey) ?? sessionStorage.getItem(storageKey);
  if (!stored) return null;
  let value: unknown;
  try {
    value = JSON.parse(stored);
  } catch {
    throw new Error("The saved API session is invalid. Sign in again.");
  }
  if (
    typeof value !== "object" ||
    value === null ||
    !("accessToken" in value) ||
    typeof value.accessToken !== "string" ||
    !("refreshToken" in value) ||
    typeof value.refreshToken !== "string" ||
    !("expiresAt" in value) ||
    typeof value.expiresAt !== "number" ||
    !("remember" in value) ||
    typeof value.remember !== "boolean"
  ) {
    throw new Error("The saved API session is invalid. Sign in again.");
  }
  return value as StoredApiSession;
}

export function saveApiSession(tokens: TokenResponse, remember: boolean): void {
  const session: StoredApiSession = {
    accessToken: tokens.access_token,
    refreshToken: tokens.refresh_token,
    expiresAt: Date.now() + tokens.expires_in * 1000,
    remember,
  };
  clearApiSession();
  storageFor(remember).setItem(storageKey, JSON.stringify(session));
}

export function clearApiSession(): void {
  localStorage.removeItem(storageKey);
  sessionStorage.removeItem(storageKey);
}

export async function getValidAccessToken(baseUrl?: string): Promise<string | undefined> {
  const session = readApiSession();
  if (!session) return undefined;
  if (session.expiresAt > Date.now() + 30_000) return session.accessToken;
  if (!baseUrl) throw new Error("API base URL is required to refresh the session.");

  const response = await fetch(`${baseUrl.replace(/\/+$/, "")}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ refresh_token: session.refreshToken }),
  });
  if (!response.ok) {
    clearApiSession();
    throw new Error(`The API session refresh failed with HTTP ${response.status}. Sign in again.`);
  }
  const tokens = (await response.json()) as TokenResponse;
  if (
    typeof tokens.access_token !== "string" ||
    typeof tokens.refresh_token !== "string" ||
    typeof tokens.expires_in !== "number"
  ) {
    clearApiSession();
    throw new Error("The API returned an invalid session refresh response.");
  }
  saveApiSession(tokens, session.remember);
  return tokens.access_token;
}
