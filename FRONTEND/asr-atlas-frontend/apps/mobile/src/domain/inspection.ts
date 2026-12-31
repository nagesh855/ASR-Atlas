export type InspectionSyncStatus = "pending" | "syncing" | "synced" | "failed";
export type ProgressObservation = "visible_progress" | "no_visible_progress";
export type LocationCaptureStatus =
  "not_attempted" | "acquiring" | "captured" | "denied" | "unavailable";

export interface InspectionRecord {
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
  locationStatus: LocationCaptureStatus;
  locationError: string | null;
  remarks: string;
  progressObservation: ProgressObservation;
  noVisibleProgressReason: string | null;
  status: InspectionSyncStatus;
  attemptCount: number;
  lastError: string | null;
  createdAt: string;
  syncedAt: string | null;
}

export type NewInspectionRecord = Omit<
  InspectionRecord,
  "status" | "attemptCount" | "lastError" | "createdAt" | "syncedAt"
>;

export interface AssignedWork {
  id: string;
  name: string;
  mandal: string;
  department: string;
  status: "Ongoing" | "Delayed";
  progress: number;
  previousPhotoUri?: string;
}

export const demoAssignedWorks: AssignedWork[] = [
  {
    id: "DEMO-MOBILE-001",
    name: "Demo road improvement",
    mandal: "Mandal 01 (demo)",
    department: "Roads (demo)",
    status: "Ongoing",
    progress: 42,
  },
  {
    id: "DEMO-MOBILE-002",
    name: "Demo school repair",
    mandal: "Mandal 02 (demo)",
    department: "Education (demo)",
    status: "Delayed",
    progress: 27,
  },
];

export function locationAccuracyLabel(accuracyMeters: number | null): string {
  if (accuracyMeters === null || !Number.isFinite(accuracyMeters) || accuracyMeters < 0) {
    return "Accuracy unknown";
  }
  return `±${accuracyMeters.toFixed(1)} m`;
}

export function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "An unexpected device error occurred.";
}
