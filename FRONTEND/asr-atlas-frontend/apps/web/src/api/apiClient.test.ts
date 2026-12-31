import { AxiosError, AxiosHeaders, type AxiosAdapter } from "axios";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ApiClientError,
  ApiContractUnavailableError,
  createApiClient,
  createReconnectingWebSocket,
  dashboardService,
  isDemoDataAllowed,
  normalizePageSelection,
  paginateItems,
  shouldRetryApiError,
  uploadMultipart,
  type RealtimeSocket,
} from "@asr-atlas/api-client";

describe("API client foundation", () => {
  afterEach(() => vi.useRealTimers());

  it("makes a configured request and returns its response data", async () => {
    const adapter: AxiosAdapter = async (config) => ({
      data: { ready: true },
      status: 200,
      statusText: "OK",
      headers: AxiosHeaders.from({}),
      config,
    });
    const client = createApiClient({ baseUrl: "https://api.example.test", adapter });

    await expect(client.get("/status")).resolves.toMatchObject({ data: { ready: true } });
  });

  it("rejects requests without an API base URL before transport", async () => {
    const adapter = vi.fn<AxiosAdapter>();
    const client = createApiClient({ adapter });

    await expect(client.get("/works")).rejects.toMatchObject({
      name: "ApiClientError",
      kind: "configuration",
    });
    expect(adapter).not.toHaveBeenCalled();
  });

  it("rejects insecure API URLs outside development", () => {
    expect(() => createApiClient({ baseUrl: "http://api.example.test" })).toThrow("must use HTTPS");
    expect(() =>
      createApiClient({ baseUrl: "http://localhost:8000", allowInsecureHttp: true }),
    ).not.toThrow();
  });

  it("normalizes unauthorized errors without including response data", async () => {
    const adapter: AxiosAdapter = async (config) => {
      throw new AxiosError("Request failed", "ERR_BAD_REQUEST", config, undefined, {
        data: { access_token: "must-not-leak" },
        status: 401,
        statusText: "Unauthorized",
        headers: AxiosHeaders.from({}),
        config,
      });
    };
    const client = createApiClient({ baseUrl: "https://api.example.test", adapter });

    const error = await client.get("/private").catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiClientError);
    expect(error).toMatchObject({ kind: "unauthorized", status: 401 });
    if (!(error instanceof Error)) throw new Error("The API rejection was not an Error.");
    expect(error.message).not.toContain("must-not-leak");
  });

  it("normalizes network failures and only retries explicitly retryable errors", async () => {
    const adapter: AxiosAdapter = async (config) => {
      throw new AxiosError("Network Error", "ERR_NETWORK", config);
    };
    const client = createApiClient({ baseUrl: "https://api.example.test", adapter });
    const error = await client.get("/status").catch((reason: unknown) => reason);

    expect(error).toMatchObject({ kind: "network", retryable: true });
    expect(shouldRetryApiError(error, 0)).toBe(true);
    expect(shouldRetryApiError(error, 1)).toBe(false);
  });

  it("uploads multipart data and returns the typed response body", async () => {
    const adapter: AxiosAdapter = async (config) => ({
      data: { accepted: true },
      status: 201,
      statusText: "Created",
      headers: AxiosHeaders.from({}),
      config,
    });
    const client = createApiClient({ baseUrl: "https://api.example.test", adapter });
    const form = new FormData();
    form.append("photo", new Blob(["image"]));

    await expect(
      uploadMultipart<{ accepted: boolean }>(client, {
        url: "/upload",
        method: "post",
        data: form,
      }),
    ).resolves.toEqual({ accepted: true });
  });

  it("provides safe local pagination utilities", () => {
    expect(normalizePageSelection(-2, 0)).toEqual({ page: 1, pageSize: 1 });
    expect(paginateItems(["a", "b", "c"], { page: 2, pageSize: 2 })).toEqual({
      items: ["c"],
      page: 2,
      pageSize: 2,
      total: 3,
    });
  });

  it("keeps demo data development-only and marks missing service contracts", () => {
    expect(isDemoDataAllowed(true)).toBe(true);
    expect(isDemoDataAllowed(true, "false")).toBe(false);
    expect(isDemoDataAllowed(false, "true")).toBe(false);
    expect(() => dashboardService.requireContract()).toThrow(ApiContractUnavailableError);
  });

  it("reconnects after a WebSocket closes and stops cleanly", () => {
    vi.useFakeTimers();
    const sockets: FakeSocket[] = [];
    const connection = createReconnectingWebSocket({
      url: "wss://api.example.test/events",
      initialDelayMs: 10,
      maxRetries: 1,
      createSocket: () => {
        const socket = new FakeSocket();
        sockets.push(socket);
        return socket;
      },
    });

    connection.start();
    expect(sockets).toHaveLength(1);
    const firstSocket = sockets[0];
    if (!firstSocket) throw new Error("The initial WebSocket was not created.");
    firstSocket.close();
    expect(connection.getStatus()).toBe("reconnecting");
    vi.advanceTimersByTime(10);
    expect(sockets).toHaveLength(2);
    connection.stop();
    expect(connection.getStatus()).toBe("closed");
  });
});

class FakeSocket implements RealtimeSocket {
  readyState = 0;
  onopen: RealtimeSocket["onopen"] = null;
  onmessage: RealtimeSocket["onmessage"] = null;
  onerror: RealtimeSocket["onerror"] = null;
  onclose: RealtimeSocket["onclose"] = null;

  send() {}

  close() {
    this.readyState = 3;
    this.onclose?.({} as CloseEvent);
  }
}
