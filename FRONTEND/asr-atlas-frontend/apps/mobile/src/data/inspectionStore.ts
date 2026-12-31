import type {
  InspectionRecord,
  InspectionSyncStatus,
  LocationCaptureStatus,
  NewInspectionRecord,
  ProgressObservation,
} from "../domain/inspection";

export type SqliteValue = string | number | null;

export interface SqliteAdapter {
  execAsync(sql: string): Promise<void>;
  runAsync(sql: string, ...params: SqliteValue[]): Promise<{ changes: number }>;
  getAllAsync<T>(sql: string, ...params: SqliteValue[]): Promise<T[]>;
}

interface InspectionSqlRow {
  id: string;
  idempotencyKey: string;
  workId: string;
  workName: string;
  photoUri: string;
  photoWidth: number;
  photoHeight: number;
  photoCapturedAt: string;
  deviceTimestamp: string;
  previousPhotoUri: string | null;
  latitude: number | null;
  longitude: number | null;
  accuracyMeters: number | null;
  locationCapturedAt: string | null;
  locationStatus: string;
  locationError: string | null;
  remarks: string;
  progressObservation: string;
  noVisibleProgressReason: string | null;
  status: string;
  attemptCount: number;
  lastError: string | null;
  createdAt: string;
  syncedAt: string | null;
}

const SELECT_COLUMNS = `
  id,
  idempotency_key AS idempotencyKey,
  work_id AS workId,
  work_name AS workName,
  photo_uri AS photoUri,
  photo_width AS photoWidth,
  photo_height AS photoHeight,
  photo_captured_at AS photoCapturedAt,
  device_timestamp AS deviceTimestamp,
  previous_photo_uri AS previousPhotoUri,
  latitude,
  longitude,
  accuracy_meters AS accuracyMeters,
  location_captured_at AS locationCapturedAt,
  location_status AS locationStatus,
  location_error AS locationError,
  remarks,
  progress_observation AS progressObservation,
  no_visible_progress_reason AS noVisibleProgressReason,
  status,
  attempt_count AS attemptCount,
  last_error AS lastError,
  created_at AS createdAt,
  synced_at AS syncedAt
`;

function enumValue<T extends string>(value: string, supported: readonly T[], label: string): T {
  if (!supported.includes(value as T)) {
    throw new Error(`Stored inspection has an unsupported ${label} value.`);
  }
  return value as T;
}

function mapRow(row: InspectionSqlRow): InspectionRecord {
  const statuses: readonly InspectionSyncStatus[] = ["pending", "syncing", "synced", "failed"];
  const locationStatuses: readonly LocationCaptureStatus[] = [
    "not_attempted",
    "acquiring",
    "captured",
    "denied",
    "unavailable",
  ];
  const progressValues: readonly ProgressObservation[] = [
    "visible_progress",
    "no_visible_progress",
  ];
  return {
    ...row,
    locationStatus: enumValue(row.locationStatus, locationStatuses, "location status"),
    progressObservation: enumValue(row.progressObservation, progressValues, "progress observation"),
    status: enumValue(row.status, statuses, "sync status"),
  };
}

export class SqliteInspectionStore {
  constructor(private readonly database: SqliteAdapter) {}

  async initialize(): Promise<void> {
    await this.database.execAsync(`
      CREATE TABLE IF NOT EXISTS inspections (
        id TEXT PRIMARY KEY NOT NULL,
        idempotency_key TEXT NOT NULL UNIQUE,
        work_id TEXT NOT NULL,
        work_name TEXT NOT NULL,
        photo_uri TEXT NOT NULL,
        photo_width INTEGER NOT NULL,
        photo_height INTEGER NOT NULL,
        photo_captured_at TEXT NOT NULL,
        device_timestamp TEXT NOT NULL,
        previous_photo_uri TEXT,
        latitude REAL,
        longitude REAL,
        accuracy_meters REAL,
        location_captured_at TEXT,
        location_status TEXT NOT NULL,
        location_error TEXT,
        remarks TEXT NOT NULL,
        progress_observation TEXT NOT NULL,
        no_visible_progress_reason TEXT,
        status TEXT NOT NULL CHECK (status IN ('pending', 'syncing', 'synced', 'failed')),
        attempt_count INTEGER NOT NULL DEFAULT 0,
        last_error TEXT,
        created_at TEXT NOT NULL,
        synced_at TEXT
      );
      CREATE INDEX IF NOT EXISTS inspections_sync_status_created_idx
        ON inspections(status, created_at);
      UPDATE inspections SET status = 'pending' WHERE status = 'syncing';
    `);
  }

  async insert(record: NewInspectionRecord): Promise<InspectionRecord> {
    const createdAt = new Date().toISOString();
    await this.database.runAsync(
      `INSERT INTO inspections (
        id, idempotency_key, work_id, work_name, photo_uri, photo_width, photo_height,
        photo_captured_at, device_timestamp, previous_photo_uri, latitude, longitude, accuracy_meters,
        location_captured_at, location_status, location_error, remarks,
        progress_observation, no_visible_progress_reason, status, attempt_count,
        last_error, created_at, synced_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0, NULL, ?, NULL)`,
      record.id,
      record.idempotencyKey,
      record.workId,
      record.workName,
      record.photoUri,
      record.photoWidth,
      record.photoHeight,
      record.photoCapturedAt,
      record.deviceTimestamp,
      record.previousPhotoUri,
      record.latitude,
      record.longitude,
      record.accuracyMeters,
      record.locationCapturedAt,
      record.locationStatus,
      record.locationError,
      record.remarks,
      record.progressObservation,
      record.noVisibleProgressReason,
      createdAt,
    );
    return {
      ...record,
      status: "pending",
      attemptCount: 0,
      lastError: null,
      createdAt,
      syncedAt: null,
    };
  }

  async getById(id: string): Promise<InspectionRecord | null> {
    const rows = await this.database.getAllAsync<InspectionSqlRow>(
      `SELECT ${SELECT_COLUMNS} FROM inspections WHERE id = ? LIMIT 1`,
      id,
    );
    return rows[0] ? mapRow(rows[0]) : null;
  }

  async listAll(): Promise<InspectionRecord[]> {
    const rows = await this.database.getAllAsync<InspectionSqlRow>(
      `SELECT ${SELECT_COLUMNS} FROM inspections ORDER BY created_at DESC`,
    );
    return rows.map(mapRow);
  }

  async listSyncCandidates(): Promise<InspectionRecord[]> {
    const rows = await this.database.getAllAsync<InspectionSqlRow>(
      `SELECT ${SELECT_COLUMNS}
       FROM inspections
       WHERE status IN ('pending', 'failed')
       ORDER BY created_at ASC`,
    );
    return rows.map(mapRow);
  }

  async markSyncing(id: string): Promise<void> {
    const result = await this.database.runAsync(
      `UPDATE inspections
       SET status = 'syncing', attempt_count = attempt_count + 1, last_error = NULL
       WHERE id = ? AND status IN ('pending', 'failed')`,
      id,
    );
    if (result.changes !== 1) {
      throw new Error(`Inspection ${id} is not available for synchronization.`);
    }
  }

  async markSynced(id: string): Promise<void> {
    const result = await this.database.runAsync(
      `UPDATE inspections
       SET status = 'synced', last_error = NULL, synced_at = ?
       WHERE id = ? AND status = 'syncing'`,
      new Date().toISOString(),
      id,
    );
    if (result.changes !== 1) throw new Error(`Inspection ${id} could not be marked synced.`);
  }

  async markFailed(id: string, message: string): Promise<void> {
    const result = await this.database.runAsync(
      `UPDATE inspections SET status = 'failed', last_error = ?
       WHERE id = ? AND status = 'syncing'`,
      message,
      id,
    );
    if (result.changes !== 1) throw new Error(`Inspection ${id} could not be marked failed.`);
  }
}
