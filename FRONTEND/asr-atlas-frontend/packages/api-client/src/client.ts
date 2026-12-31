import axios, {
  type AxiosAdapter,
  type AxiosInstance,
  type AxiosRequestConfig,
  type InternalAxiosRequestConfig,
} from "axios";
import { ApiClientError, normalizeApiError } from "./errors";

export interface ApiClientConfig {
  baseUrl?: string;
  timeoutMs?: number;
  allowInsecureHttp?: boolean;
  adapter?: AxiosAdapter;
  prepareRequest?: (
    config: InternalAxiosRequestConfig,
  ) => InternalAxiosRequestConfig | Promise<InternalAxiosRequestConfig>;
}

function validateBaseUrl(baseUrl: string, allowInsecureHttp: boolean): void {
  let parsed: URL;
  try {
    parsed = new URL(baseUrl);
  } catch {
    throw new ApiClientError(
      "The configured API base URL is not a valid absolute URL.",
      "configuration",
    );
  }
  if (
    (parsed.protocol !== "https:" && !(allowInsecureHttp && parsed.protocol === "http:")) ||
    parsed.username.length > 0 ||
    parsed.password.length > 0 ||
    parsed.hash.length > 0
  ) {
    throw new ApiClientError(
      "The API base URL must use HTTPS outside development and must not contain credentials or a fragment.",
      "configuration",
    );
  }
}

export function createApiClient({
  baseUrl,
  timeoutMs = 30_000,
  allowInsecureHttp = false,
  adapter,
  prepareRequest,
}: ApiClientConfig): AxiosInstance {
  const normalizedBaseUrl = baseUrl?.trim();
  if (normalizedBaseUrl) validateBaseUrl(normalizedBaseUrl, allowInsecureHttp);
  const instance = axios.create({
    ...(normalizedBaseUrl ? { baseURL: normalizedBaseUrl } : {}),
    timeout: timeoutMs,
    headers: { Accept: "application/json" },
    ...(adapter ? { adapter } : {}),
  });

  instance.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
    if (!normalizedBaseUrl) {
      throw new ApiClientError("The API base URL is not configured.", "configuration");
    }
    return prepareRequest ? prepareRequest(config) : config;
  });
  instance.interceptors.response.use(
    (response) => response,
    (error: unknown) => Promise.reject(normalizeApiError(error)),
  );
  return instance;
}

export interface MultipartRequest {
  url: string;
  method: NonNullable<AxiosRequestConfig["method"]>;
  data: FormData;
  signal?: AbortSignal;
  onUploadProgress?: AxiosRequestConfig["onUploadProgress"];
}

export async function uploadMultipart<TResponse>(
  client: AxiosInstance,
  request: MultipartRequest,
): Promise<TResponse> {
  const response = await client.request<TResponse>({
    url: request.url,
    method: request.method,
    data: request.data,
    signal: request.signal,
    onUploadProgress: request.onUploadProgress,
  });
  return response.data;
}
