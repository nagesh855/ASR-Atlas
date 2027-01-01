/** @vitest-environment jsdom */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { ToastProvider } from "@asr-atlas/shared-ui";
import { AuthProvider, useAuth } from "../../auth/AuthContext";
import { mockAuthAdapter } from "../../auth/mockAuthAdapter";
import { BackendReviewQueue } from "./BackendReviewQueue";

const reviewApiMocks = vi.hoisted(() => ({
  getReviewPage: vi.fn(),
  acceptReview: vi.fn(),
  returnReview: vi.fn(),
}));

vi.mock("../../api/reviews", () => reviewApiMocks);

const review = {
  inspection_id: "inspection-id",
  inspection_uuid: "inspection-uuid",
  work_id: "work-id",
  inspector_user_id: "inspector-id",
  review_status: "pending_review",
  correction_deadline: null,
  accepted_at: null,
  returned_at: null,
  resubmission_of_inspection_id: null,
  resubmission_count: 0,
  device_timestamp: "2026-10-01T10:00:00Z",
  server_receipt_at: "2026-10-01T10:01:00Z",
  remarks: "Progress visible at the work site",
  visible_progress: true,
  no_visible_progress_reason: null,
  previous_inspection_id: null,
  previous_inspection_uuid: null,
  previous_device_timestamp: null,
  ai_comparison: null,
  decisions: [
    {
      id: "decision-id",
      inspection_id: "inspection-id",
      comparison_id: null,
      reviewer_user_id: "reviewer-id",
      decision: "returned",
      comments: null,
      return_reason: "Need a clearer location photo",
      correction_deadline: "2026-10-05T10:00:00Z",
      reviewer_comments: null,
      review_status: "returned",
      created_at: "2026-10-02T10:00:00Z",
    },
  ],
};

function AuthReady({ children }: { children: React.ReactNode }) {
  const { loading } = useAuth();
  return loading ? <p>Loading session</p> : children;
}

function renderWithSession() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>
            <AuthReady>
              <BackendReviewQueue />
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
  reviewApiMocks.getReviewPage.mockReset();
  reviewApiMocks.acceptReview.mockReset();
  reviewApiMocks.returnReview.mockReset();
  reviewApiMocks.getReviewPage.mockResolvedValue({
    items: [review],
    total: 1,
    skip: 0,
    limit: 50,
  });
  reviewApiMocks.acceptReview.mockResolvedValue({});
  reviewApiMocks.returnReview.mockResolvedValue({});
});

afterEach(async () => {
  cleanup();
  await mockAuthAdapter.logout();
});

describe("backend review queue", () => {
  it("shows backend decision history with the field report details", async () => {
    await mockAuthAdapter.login("super.admin", "test-password", false);
    renderWithSession();

    expect(await screen.findByText("inspection-uuid")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "View" }));

    expect(await screen.findByText("Need a clearer location photo")).toBeInTheDocument();
    expect(screen.getByText("Progress visible at the work site")).toBeInTheDocument();
    expect(screen.getByText("reviewer-id")).toBeInTheDocument();
  });

  it("submits the correction reason and deadline through the backend decision API", async () => {
    await mockAuthAdapter.login("super.admin", "test-password", false);
    renderWithSession();

    fireEvent.click(await screen.findByRole("button", { name: "Return for correction" }));
    fireEvent.change(screen.getByLabelText("Reason for return"), {
      target: { value: "Please attach a clear location photo" },
    });
    fireEvent.change(screen.getByLabelText("Correction deadline"), {
      target: { value: "2026-10-05T10:00" },
    });
    const returnButtons = screen.getAllByRole("button", { name: "Return for correction" });
    expect(returnButtons).toHaveLength(2);
    fireEvent.click(returnButtons[1]!);

    await waitFor(() =>
      expect(reviewApiMocks.returnReview).toHaveBeenCalledWith(
        "inspection-id",
        "Please attach a clear location photo",
        new Date("2026-10-05T10:00").toISOString(),
      ),
    );
  });
});
