import type { InspectionRecord } from "../domain/inspection";
import { getErrorMessage } from "../domain/inspection";

export type NetworkStatus = "checking" | "online" | "offline" | "unknown";

export interface InspectionRepository {
  listSyncCandidates(): Promise<InspectionRecord[]>;
  markSyncing(id: string): Promise<void>;
  markSynced(id: string): Promise<void>;
  markFailed(id: string, message: string): Promise<void>;
}

export interface NetworkMonitor {
  getStatus(): Promise<NetworkStatus>;
  subscribe(listener: (status: NetworkStatus) => void): () => void;
}

export interface InspectionTransport {
  submit(record: InspectionRecord, idempotencyKey: string): Promise<void>;
}

export interface SyncResult {
  synced: number;
  failed: number;
}

export interface SyncCoordinatorOptions {
  repository: InspectionRepository;
  network: NetworkMonitor;
  transport: InspectionTransport;
  onNetworkStatus?: (status: NetworkStatus) => void;
  onSyncingChange?: (syncing: boolean) => void;
  onRecordsChange?: () => void;
  onError?: (message: string) => void;
}

export function createInspectionSyncCoordinator({
  repository,
  network,
  transport,
  onNetworkStatus,
  onSyncingChange,
  onRecordsChange,
  onError,
}: SyncCoordinatorOptions) {
  let syncing = false;
  let networkStatus: NetworkStatus = "checking";

  async function syncNow(): Promise<SyncResult> {
    if (syncing) return { synced: 0, failed: 0 };
    syncing = true;
    onSyncingChange?.(true);
    onRecordsChange?.();

    const result: SyncResult = { synced: 0, failed: 0 };
    try {
      const candidates = await repository.listSyncCandidates();
      for (const candidate of candidates) {
        await repository.markSyncing(candidate.id);
        onRecordsChange?.();
        try {
          await transport.submit(candidate, candidate.idempotencyKey);
        } catch (error) {
          const message = getErrorMessage(error);
          await repository.markFailed(candidate.id, message);
          result.failed += 1;
          onError?.(message);
          onRecordsChange?.();
          continue;
        }
        await repository.markSynced(candidate.id);
        result.synced += 1;
        onRecordsChange?.();
      }
      return result;
    } finally {
      syncing = false;
      onSyncingChange?.(false);
      onRecordsChange?.();
    }
  }

  function start(): () => void {
    let active = true;
    let previousStatus: NetworkStatus = "checking";

    function receiveStatus(status: NetworkStatus) {
      if (!active) return;
      networkStatus = status;
      onNetworkStatus?.(status);
      const reconnected = status === "online" && previousStatus !== "online";
      previousStatus = status;
      if (reconnected) void syncNow().catch((error: unknown) => onError?.(getErrorMessage(error)));
    }

    const unsubscribe = network.subscribe(receiveStatus);
    void network
      .getStatus()
      .then(receiveStatus)
      .catch((error: unknown) => {
        if (active) onError?.(getErrorMessage(error));
      });

    return () => {
      active = false;
      unsubscribe();
    };
  }

  return {
    start,
    syncNow,
    getNetworkStatus: () => networkStatus,
  };
}

export const unconfiguredInspectionTransport: InspectionTransport = {
  async submit() {
    throw new Error(
      "No approved inspection submission contract is configured. No network request was made.",
    );
  },
};
