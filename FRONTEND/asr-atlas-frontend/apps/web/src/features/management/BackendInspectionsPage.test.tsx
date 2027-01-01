/** @vitest-environment jsdom */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { ToastProvider } from "@asr-atlas/shared-ui";
import { AuthProvider, useAuth } from "../../auth/AuthContext";
import { mockAuthAdapter } from "../../auth/mockAuthAdapter";
import { BackendInspectionsPage } from "./BackendInspectionsPage";

const inspectionApiMocks = vi.hoisted(() => ({ getInspectionPage: vi.fn() }));
vi.mock("../../api/inspections", () => inspectionApiMocks);

const inspection = {
  id: "inspection-id",
  inspection_uuid: "inspection-uuid",
  work_id: "work-id",
  inspector_user_id: "inspector-id",
  device_uuid: "device-id",
  device_info: { platform: "Android" },
  device_timestamp: "2026-10-01T10:00:00Z",
  server_receipt_at: "2026-10-01T10:01:00Z",
  inspection_date: "2026-10-01T10:00:00Z",
  remarks: "Road work visible",
  visible_progress: true,
  no_visible_progress_reason: null,
  gps_accuracy_meters: 8,
  source: "offline",
  sync_status: "synced",
  sync_error: null,
  conflict_detected: false,
  images: [
    {
      id: "image-id",
      image_role: "current",
      original_filename: "capture.jpg",
      image_mime_type: "image/jpeg",
      image_size_bytes: 1024,
      image_width: 640,
      image_height: 480,
      checksum: "abc",
      captured_at: "2026-10-01T10:00:00Z",
      device_timestamp: "2026-10-01T10:00:00Z",
    },
  ],
};

function AuthReady({ children }: { children: React.ReactNode }) {
  const { loading } = useAuth();
  return loading ? <p>Loading session</p> : children;
}

function renderWithSession() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>
            <AuthReady>
              <BackendInspectionsPage />
            </AuthReady>
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  inspectionApiMocks.getInspectionPage.mockReset();
  inspectionApiMocks.getInspectionPage.mockResolvedValue({
    items: [inspection],
    total: 1,
    skip: 0,
    limit: 50,
  });
});

afterEach(async () => {
  cleanup();
  await mockAuthAdapter.logout();
});

describe("backend inspections page", () => {
  it("shows persisted inspection and sync metadata without fabricating image previews", async () => {
    await mockAuthAdapter.login("super.admin", "test-password", false);
    renderWithSession();

    expect(await screen.findByText("inspection-uuid")).toBeInTheDocument();
    expect(screen.getByText("synced")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "View" }));

    expect(await screen.findByText("capture.jpg")).toBeInTheDocument();
    expect(screen.getByText("Road work visible")).toBeInTheDocument();
    expect(screen.getByText(/Only image metadata is returned by this API/)).toBeInTheDocument();
  });
});
