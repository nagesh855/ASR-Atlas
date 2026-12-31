import type { LocationCaptureStatus } from "../domain/inspection";
import { getErrorMessage } from "../domain/inspection";

export interface PermissionSnapshot {
  granted: boolean;
  canAskAgain: boolean;
}

export type CameraPermissionView =
  { state: "checking" } | { state: "granted" } | { state: "denied"; canAskAgain: boolean };

export function cameraPermissionView(permission: PermissionSnapshot | null): CameraPermissionView {
  if (!permission) return { state: "checking" };
  if (permission.granted) return { state: "granted" };
  return { state: "denied", canAskAgain: permission.canAskAgain };
}

export interface LocationFix {
  latitude: number;
  longitude: number;
  accuracy: number | null;
  timestamp: number;
}

export interface LocationCapture {
  status: LocationCaptureStatus;
  latitude: number | null;
  longitude: number | null;
  accuracyMeters: number | null;
  capturedAt: string | null;
  error: string | null;
}

export interface LocationProvider {
  requestPermission(): Promise<PermissionSnapshot>;
  servicesEnabled(): Promise<boolean>;
  getCurrentPosition(): Promise<LocationFix>;
}

export async function captureCurrentLocation(provider: LocationProvider): Promise<LocationCapture> {
  try {
    const permission = await provider.requestPermission();
    if (!permission.granted) {
      return {
        status: "denied",
        latitude: null,
        longitude: null,
        accuracyMeters: null,
        capturedAt: null,
        error: permission.canAskAgain
          ? "Location permission was denied. Grant permission to capture coordinates."
          : "Location permission is blocked. Enable it in device settings.",
      };
    }
    if (!(await provider.servicesEnabled())) {
      return {
        status: "unavailable",
        latitude: null,
        longitude: null,
        accuracyMeters: null,
        capturedAt: null,
        error: "Device location services are turned off.",
      };
    }
    const position = await provider.getCurrentPosition();
    return {
      status: "captured",
      latitude: position.latitude,
      longitude: position.longitude,
      accuracyMeters:
        position.accuracy !== null && Number.isFinite(position.accuracy) && position.accuracy >= 0
          ? position.accuracy
          : null,
      capturedAt: new Date(position.timestamp).toISOString(),
      error: null,
    };
  } catch (error) {
    return {
      status: "unavailable",
      latitude: null,
      longitude: null,
      accuracyMeters: null,
      capturedAt: null,
      error: `Unable to acquire GPS location: ${getErrorMessage(error)}`,
    };
  }
}
