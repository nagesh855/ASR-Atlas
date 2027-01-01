import { webApiClient } from "./runtime";

export interface InspectionImageRecord {
  id: string;
  image_role: string;
  original_filename: string | null;
  image_mime_type: string | null;
  image_size_bytes: number | null;
  image_width: number | null;
  image_height: number | null;
  checksum: string | null;
  captured_at: string;
  device_timestamp: string | null;
}

export interface InspectionRecord {
  id: string;
  inspection_uuid: string;
  work_id: string;
  inspector_user_id: string;
  device_uuid: string | null;
  device_info: Record<string, unknown> | null;
  device_timestamp: string;
  server_receipt_at: string;
  inspection_date: string;
  remarks: string | null;
  visible_progress: boolean | null;
  no_visible_progress_reason: string | null;
  gps_accuracy_meters: number | null;
  source: string;
  sync_status: string;
  sync_error: string | null;
  conflict_detected: boolean;
  images: InspectionImageRecord[];
}

interface InspectionPage {
  items: InspectionRecord[];
  total: number;
  skip: number;
  limit: number;
}

export async function getInspectionPage(
  page: number,
  pageSize: number,
  signal?: AbortSignal,
): Promise<InspectionPage> {
  const { data } = await webApiClient.get<InspectionPage>("/inspections", {
    params: { skip: (page - 1) * pageSize, limit: pageSize },
    signal,
  });
  return data;
}

export const inspectionApiService = {
  moduleName: "inspections" as const,
  configured: true as const,
  requireContract(): void {},
};
