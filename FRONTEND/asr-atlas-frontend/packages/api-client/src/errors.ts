import axios from "axios";

export type ApiClientErrorKind =
  | "configuration"
  | "network"
  | "timeout"
  | "unauthorized"
  | "forbidden"
  | "http"
  | "cancelled"
  | "unknown";

export class ApiClientError extends Error {
  constructor(
    message: string,
    readonly kind: ApiClientErrorKind,
    readonly status?: number,
    readonly retryable = false,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

export class ApiContractUnavailableError extends Error {
  constructor(readonly moduleName: string) {
    super(`The ${moduleName} API contract is not available. No endpoint or request was assumed.`);
    this.name = "ApiContractUnavailableError";
  }
}

export function normalizeApiError(error: unknown): ApiClientError {
  if (error instanceof ApiClientError) return error;
  if (!axios.isAxiosError(error)) {
    return new ApiClientError("An unexpected API client error occurred.", "unknown");
  }
  if (error.code === "ERR_CANCELED") {
    return new ApiClientError("The API request was cancelled.", "cancelled");
  }
  if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") {
    return new ApiClientError("The API request timed out.", "timeout", undefined, true);
  }

  const status = error.response?.status;
  if (status === 401) {
    return new ApiClientError(
      "The API rejected this request as unauthenticated (HTTP 401). The session may have expired; refresh behavior is not configured.",
      "unauthorized",
      status,
    );
  }
  if (status === 403) {
    return new ApiClientError(
      "The API rejected this request as forbidden (HTTP 403).",
      "forbidden",
      status,
    );
  }
  if (status !== undefined) {
    const retryable = status === 429 || status >= 500;
    return new ApiClientError(
      `The API request failed with HTTP ${status}.`,
      "http",
      status,
      retryable,
    );
  }
  return new ApiClientError(
    "The API could not be reached. Check the connection and configured API URL.",
    "network",
    undefined,
    true,
  );
}

export function shouldRetryApiError(error: unknown, failureCount: number): boolean {
  return failureCount < 1 && error instanceof ApiClientError && error.retryable;
}
