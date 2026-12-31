import { describe, expect, it } from "vitest";
import {
  SqliteInspectionStore,
  type SqliteAdapter,
  type SqliteValue,
} from "../data/inspectionStore";
import type { InspectionRecord, NewInspectionRecord } from "../domain/inspection";
import { locationAccuracyLabel } from "../domain/inspection";
import {
  cameraPermissionView,
  captureCurrentLocation,
  type LocationProvider,
} from "./deviceCapture";
import {
  createInspectionSyncCoordinator,
  unconfiguredInspectionTransport,
  type NetworkMonitor,
  type NetworkStatus,
} from "./inspectionSync";
import { saveInspectionOffline } from "./inspectionSubmission";

class MemorySqlite implements SqliteAdapter {
  readonly rows = new Map<string, InspectionRecord>();

  async execAsync(sql: string): Promise<void> {
    if (sql.includes("UPDATE inspections SET status = 'pending'")) {
      for (const [id, record] of this.rows) {
        if (record.status === "syncing") this.rows.set(id, { ...record, status: "pending" });
      }
    }
  }

  async runAsync(sql: string, ...params: SqliteValue[]): Promise<{ changes: number }> {
    if (sql.includes("INSERT INTO inspections")) {
      const id = this.stringParam(params, 0);
      const idempotencyKey = this.stringParam(params, 1);
      if (
        [...this.rows.values()].some(
          (record) => record.id === id || record.idempotencyKey === idempotencyKey,
        )
      ) {
        throw new Error("UNIQUE constraint failed: inspections.idempotency_key");
      }
      const record: InspectionRecord = {
        id,
        idempotencyKey,
        workId: this.stringParam(params, 2),
        workName: this.stringParam(params, 3),
        photoUri: this.stringParam(params, 4),
        photoWidth: this.numberParam(params, 5),
        photoHeight: this.numberParam(params, 6),
        photoCapturedAt: this.stringParam(params, 7),
        deviceTimestamp: this.stringParam(params, 8),
        previousPhotoUri: this.nullableStringParam(params, 9),
        latitude: this.nullableNumberParam(params, 10),
        longitude: this.nullableNumberParam(params, 11),
        accuracyMeters: this.nullableNumberParam(params, 12),
        locationCapturedAt: this.nullableStringParam(params, 13),
        locationStatus: this.stringParam(params, 14) as InspectionRecord["locationStatus"],
        locationError: this.nullableStringParam(params, 15),
        remarks: this.stringParam(params, 16),
        progressObservation: this.stringParam(
          params,
          17,
        ) as InspectionRecord["progressObservation"],
        noVisibleProgressReason: this.nullableStringParam(params, 18),
        status: "pending",
        attemptCount: 0,
        lastError: null,
        createdAt: this.stringParam(params, 19),
        syncedAt: null,
      };
      this.rows.set(id, record);
      return { changes: 1 };
    }
    if (sql.includes("SET status = 'syncing'")) {
      const id = this.stringParam(params, 0);
      const record = this.rows.get(id);
      if (!record || !["pending", "failed"].includes(record.status)) return { changes: 0 };
      this.rows.set(id, {
        ...record,
        status: "syncing",
        attemptCount: record.attemptCount + 1,
        lastError: null,
      });
      return { changes: 1 };
    }
    if (sql.includes("SET status = 'synced'")) {
      const syncedAt = this.stringParam(params, 0);
      const id = this.stringParam(params, 1);
      const record = this.rows.get(id);
      if (!record || record.status !== "syncing") return { changes: 0 };
      this.rows.set(id, { ...record, status: "synced", syncedAt, lastError: null });
      return { changes: 1 };
    }
    if (sql.includes("SET status = 'failed'")) {
      const message = this.stringParam(params, 0);
      const id = this.stringParam(params, 1);
      const record = this.rows.get(id);
      if (!record || record.status !== "syncing") return { changes: 0 };
      this.rows.set(id, { ...record, status: "failed", lastError: message });
      return { changes: 1 };
    }
    throw new Error(`Unhandled test SQL statement: ${sql}`);
  }

  async getAllAsync<T>(sql: string, ...params: SqliteValue[]): Promise<T[]> {
    let records = [...this.rows.values()];
    if (sql.includes("WHERE id = ?")) {
      records = records.filter((record) => record.id === params[0]);
    } else if (sql.includes("WHERE status IN")) {
      records = records.filter((record) => ["pending", "failed"].includes(record.status));
    } else {
      records.sort((left, right) => left.createdAt.localeCompare(right.createdAt));
    }
    return records as T[];
  }

  private stringParam(params: SqliteValue[], index: number): string {
    const value = params[index];
    if (typeof value !== "string") throw new Error(`Expected string SQLite parameter ${index}.`);
    return value;
  }

  private numberParam(params: SqliteValue[], index: number): number {
    const value = params[index];
    if (typeof value !== "number") throw new Error(`Expected number SQLite parameter ${index}.`);
    return value;
  }

  private nullableStringParam(params: SqliteValue[], index: number): string | null {
    const value = params[index];
    if (value !== null && typeof value !== "string") {
      throw new Error(`Expected nullable string SQLite parameter ${index}.`);
    }
    return value;
  }

  private nullableNumberParam(params: SqliteValue[], index: number): number | null {
    const value = params[index];
    if (value !== null && typeof value !== "number") {
      throw new Error(`Expected nullable number SQLite parameter ${index}.`);
    }
    return value;
  }
}

class FakeNetwork implements NetworkMonitor {
  private readonly listeners = new Set<(status: NetworkStatus) => void>();

  constructor(private status: NetworkStatus) {}

  async getStatus(): Promise<NetworkStatus> {
    return this.status;
  }

  subscribe(listener: (status: NetworkStatus) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  emit(status: NetworkStatus) {
    this.status = status;
    for (const listener of this.listeners) listener(status);
  }
}

function makeNewRecord(id = "11111111-1111-4111-8111-111111111111"): NewInspectionRecord {
  return {
    id,
    idempotencyKey: id,
    workId: "DEMO-WORK-01",
    workName: "Synthetic work",
    photoUri: "file:///private/inspection.jpg",
    photoWidth: 1280,
    photoHeight: 960,
    photoCapturedAt: "2026-12-31T10:00:00.000Z",
    deviceTimestamp: "2026-12-31T10:01:00.000Z",
    previousPhotoUri: null,
    latitude: null,
    longitude: null,
    accuracyMeters: null,
    locationCapturedAt: null,
    locationStatus: "not_attempted",
    locationError: null,
    remarks: "Synthetic field note",
    progressObservation: "visible_progress",
    noVisibleProgressReason: null,
  };
}

async function createStore() {
  const sqlite = new MemorySqlite();
  const store = new SqliteInspectionStore(sqlite);
  await store.initialize();
  return { sqlite, store };
}

describe("Phase 6 capture and offline services", () => {
  it("reports camera permission states without offering a gallery fallback", () => {
    expect(cameraPermissionView(null)).toEqual({ state: "checking" });
    expect(cameraPermissionView({ granted: true, canAskAgain: true })).toEqual({
      state: "granted",
    });
    expect(cameraPermissionView({ granted: false, canAskAgain: false })).toEqual({
      state: "denied",
      canAskAgain: false,
    });
  });

  it("handles denied, unavailable and unknown-accuracy GPS results explicitly", async () => {
    const deniedProvider: LocationProvider = {
      async requestPermission() {
        return { granted: false, canAskAgain: true };
      },
      async servicesEnabled() {
        throw new Error("Must not query services after permission denial.");
      },
      async getCurrentPosition() {
        throw new Error("Must not read coordinates after permission denial.");
      },
    };
    const denied = await captureCurrentLocation(deniedProvider);
    expect(denied.status).toBe("denied");
    expect(denied.latitude).toBeNull();

    const unavailable = await captureCurrentLocation({
      async requestPermission() {
        return { granted: true, canAskAgain: true };
      },
      async servicesEnabled() {
        return false;
      },
      async getCurrentPosition() {
        throw new Error("Must not read position when services are off.");
      },
    });
    expect(unavailable.status).toBe("unavailable");
    expect(unavailable.error).toMatch(/turned off/);

    const unknownAccuracy = await captureCurrentLocation({
      async requestPermission() {
        return { granted: true, canAskAgain: true };
      },
      async servicesEnabled() {
        return true;
      },
      async getCurrentPosition() {
        return {
          latitude: -1.25,
          longitude: 2.5,
          accuracy: null,
          timestamp: Date.parse("2026-12-31T10:00:00.000Z"),
        };
      },
    });
    expect(unknownAccuracy.status).toBe("captured");
    expect(unknownAccuracy.accuracyMeters).toBeNull();
    expect(locationAccuracyLabel(unknownAccuracy.accuracyMeters)).toBe("Accuracy unknown");

    const positionFailure = await captureCurrentLocation({
      async requestPermission() {
        return { granted: true, canAskAgain: true };
      },
      async servicesEnabled() {
        return true;
      },
      async getCurrentPosition() {
        throw new Error("GPS provider unavailable.");
      },
    });
    expect(positionFailure.status).toBe("unavailable");
    expect(positionFailure.error).toMatch(/GPS provider unavailable/);
  });

  it("stores offline captures and rejects duplicate UUID idempotency keys", async () => {
    const { store } = await createStore();
    const removed: string[] = [];
    const photoStorage = {
      async persistTemporaryPhoto(_sourceUri: string, id: string) {
        return `file:///documents/inspections/${id}.jpg`;
      },
      async remove(uri: string) {
        removed.push(uri);
      },
    };
    const draft = {
      ...makeNewRecord(),
      temporaryPhotoUri: "file:///cache/camera-capture.jpg",
    };
    await saveInspectionOffline(store, photoStorage, draft);
    const record = await store.getById(draft.id);
    expect(record?.status).toBe("pending");
    expect(record?.photoUri).toContain(draft.id);
    expect(record?.idempotencyKey).toBe(draft.id);

    await expect(saveInspectionOffline(store, photoStorage, draft)).rejects.toThrow(
      /UNIQUE constraint/i,
    );
    expect(removed).toHaveLength(1);
    expect(await store.listAll()).toHaveLength(1);
  });

  it("recovers an interrupted syncing row to pending after database initialization", async () => {
    const { sqlite, store } = await createStore();
    await store.insert(makeNewRecord());
    await store.markSyncing("11111111-1111-4111-8111-111111111111");
    expect((await store.getById("11111111-1111-4111-8111-111111111111"))?.status).toBe("syncing");
    await store.initialize();
    expect((await store.listSyncCandidates())[0]?.status).toBe("pending");
    expect(sqlite.rows.size).toBe(1);
  });

  it("sends the stable UUID idempotency key and marks successful records synced", async () => {
    const { store } = await createStore();
    const record = makeNewRecord();
    await store.insert(record);
    const sentKeys: string[] = [];
    const coordinator = createInspectionSyncCoordinator({
      repository: store,
      network: new FakeNetwork("online"),
      transport: {
        async submit(_inspection, idempotencyKey) {
          sentKeys.push(idempotencyKey);
        },
      },
    });

    await expect(coordinator.syncNow()).resolves.toEqual({ synced: 1, failed: 0 });
    expect(sentKeys).toEqual([record.id]);
    expect((await store.getById(record.id))?.status).toBe("synced");
  });

  it("preserves failed records and retries them with the same idempotency key", async () => {
    const { store } = await createStore();
    const record = makeNewRecord();
    await store.insert(record);
    const sentKeys: string[] = [];
    let attempts = 0;
    const coordinator = createInspectionSyncCoordinator({
      repository: store,
      network: new FakeNetwork("online"),
      transport: {
        async submit(_inspection, idempotencyKey) {
          sentKeys.push(idempotencyKey);
          attempts += 1;
          if (attempts === 1) throw new Error("Server temporarily unavailable.");
        },
      },
    });

    await expect(coordinator.syncNow()).resolves.toEqual({ synced: 0, failed: 1 });
    const failed = await store.getById(record.id);
    expect(failed?.status).toBe("failed");
    expect(failed?.lastError).toMatch(/temporarily unavailable/);
    expect(await store.listAll()).toHaveLength(1);

    await expect(coordinator.syncNow()).resolves.toEqual({ synced: 1, failed: 0 });
    expect(sentKeys).toEqual([record.id, record.id]);
    expect((await store.getById(record.id))?.attemptCount).toBe(2);
  });

  it("automatically retries queued records when network connectivity returns", async () => {
    const { store } = await createStore();
    const record = makeNewRecord();
    await store.insert(record);
    const network = new FakeNetwork("offline");
    const syncedKeys: string[] = [];
    const coordinator = createInspectionSyncCoordinator({
      repository: store,
      network,
      transport: {
        async submit(_inspection, key) {
          syncedKeys.push(key);
        },
      },
    });
    const stop = coordinator.start();
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(syncedKeys).toHaveLength(0);
    network.emit("online");
    await new Promise((resolve) => setTimeout(resolve, 0));
    stop();
    expect(syncedKeys).toEqual([record.id]);
    expect((await store.getById(record.id))?.status).toBe("synced");
  });

  it("does not send requests without an approved backend contract and retains the failure", async () => {
    const { store } = await createStore();
    const record = makeNewRecord();
    await store.insert(record);
    const errors: string[] = [];
    const coordinator = createInspectionSyncCoordinator({
      repository: store,
      network: new FakeNetwork("online"),
      transport: unconfiguredInspectionTransport,
      onError: (message) => errors.push(message),
    });

    await expect(coordinator.syncNow()).resolves.toEqual({ synced: 0, failed: 1 });
    expect(errors[0]).toMatch(/No network request was made/);
    expect(await store.getById(record.id)).toMatchObject({
      status: "failed",
      lastError: expect.stringContaining("No network request was made"),
    });
  });
});
