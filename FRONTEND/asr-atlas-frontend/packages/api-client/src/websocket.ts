export type RealtimeConnectionStatus = "idle" | "connecting" | "open" | "reconnecting" | "closed";

export interface RealtimeSocket {
  readyState: number;
  onopen: ((event: Event) => void) | null;
  onmessage: ((event: MessageEvent) => void) | null;
  onerror: ((event: Event) => void) | null;
  onclose: ((event: CloseEvent) => void) | null;
  send(data: string): void;
  close(): void;
}

export interface ReconnectingWebSocketOptions {
  url: string;
  createSocket?: (url: string) => RealtimeSocket;
  initialDelayMs?: number;
  maxDelayMs?: number;
  maxRetries?: number;
  onStatusChange?: (status: RealtimeConnectionStatus) => void;
  onOpen?: () => void;
  onMessage?: (data: MessageEvent["data"]) => void;
  onError?: (error: unknown) => void;
  onClose?: (event: CloseEvent) => void;
  onReconnectExhausted?: () => void;
}

export function createReconnectingWebSocket({
  url,
  createSocket = (socketUrl) => new WebSocket(socketUrl),
  initialDelayMs = 500,
  maxDelayMs = 15_000,
  maxRetries = 5,
  onStatusChange,
  onOpen,
  onMessage,
  onError,
  onClose,
  onReconnectExhausted,
}: ReconnectingWebSocketOptions) {
  let socket: RealtimeSocket | null = null;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  let stopped = true;
  let retryCount = 0;
  let status: RealtimeConnectionStatus = "idle";

  function setStatus(next: RealtimeConnectionStatus) {
    status = next;
    onStatusChange?.(next);
  }

  function scheduleReconnect() {
    if (stopped) {
      setStatus("closed");
      return;
    }
    if (retryCount >= maxRetries) {
      setStatus("closed");
      onReconnectExhausted?.();
      return;
    }
    const delay = Math.min(maxDelayMs, initialDelayMs * 2 ** retryCount);
    retryCount += 1;
    setStatus("reconnecting");
    reconnectTimer = setTimeout(() => {
      reconnectTimer = null;
      connect();
    }, delay);
  }

  function connect() {
    if (stopped) return;
    setStatus(retryCount === 0 ? "connecting" : "reconnecting");
    try {
      const nextSocket = createSocket(url);
      socket = nextSocket;
      nextSocket.onopen = () => {
        retryCount = 0;
        setStatus("open");
        onOpen?.();
      };
      nextSocket.onmessage = (event) => onMessage?.(event.data);
      nextSocket.onerror = (event) => onError?.(event);
      nextSocket.onclose = (event) => {
        if (socket === nextSocket) socket = null;
        onClose?.(event);
        scheduleReconnect();
      };
    } catch (error) {
      onError?.(error);
      scheduleReconnect();
    }
  }

  return {
    start() {
      if (!stopped) return;
      stopped = false;
      retryCount = 0;
      connect();
    },
    stop() {
      stopped = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      reconnectTimer = null;
      const activeSocket = socket;
      socket = null;
      activeSocket?.close();
      setStatus("closed");
    },
    send(data: string) {
      if (!socket || status !== "open") {
        throw new Error("The WebSocket is not connected.");
      }
      socket.send(data);
    },
    getStatus: () => status,
  };
}
