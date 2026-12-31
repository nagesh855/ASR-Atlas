/** @vitest-environment jsdom */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "../../auth/AuthContext";
import { mockAuthAdapter } from "../../auth/mockAuthAdapter";
import { ToastProvider } from "@asr-atlas/shared-ui";
import {
  ApprovalQueuePage,
  InspectionsPage,
  ManagementPage,
  WorkDetailPage,
} from "./ManagementPages";
import {
  filterAndPaginateRecords,
  mockManagementApi,
  type ManagedRecord,
} from "./mockManagementApi";

function AuthReady({ children }: { children: React.ReactNode }) {
  const { loading } = useAuth();
  return loading ? <p>Loading session</p> : children;
}

function renderWithSession(element: React.ReactNode, path = "/") {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={[path]}>
            <AuthReady>{element}</AuthReady>
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>,
  );
}

async function signInAs(identifier: string) {
  return mockAuthAdapter.login(identifier, "test-password", false);
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  mockManagementApi.resetForTests();
});

afterEach(async () => {
  cleanup();
  await mockAuthAdapter.logout();
});

describe("Phase 5 management demonstrations", () => {
  it("validates and creates a demo record, then allows editing and deletion", async () => {
    await signInAs("super.admin");
    renderWithSession(<ManagementPage resource="mandals" />);

    await screen.findByRole("row", { name: /Mandal 01 \(demo\)/ });
    fireEvent.click(screen.getByRole("button", { name: "Add mandal" }));
    fireEvent.click(screen.getByRole("button", { name: "Create record" }));
    expect(await screen.findByText("Enter at least 3 characters.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("mandal name"), {
      target: { value: "Mandal Test (demo)" },
    });
    fireEvent.change(screen.getByLabelText("Category or type"), {
      target: { value: "Test area" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create record" }));
    await screen.findByText("Mandal Test (demo)");

    fireEvent.click(screen.getByRole("button", { name: "Edit Mandal Test (demo)" }));
    fireEvent.change(screen.getByLabelText("mandal name"), {
      target: { value: "Mandal Updated (demo)" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    await screen.findByText("Mandal Updated (demo)");

    fireEvent.click(screen.getByRole("button", { name: "Delete Mandal Updated (demo)" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete demo record" }));
    await waitFor(() =>
      expect(screen.queryByText("Mandal Updated (demo)")).not.toBeInTheDocument(),
    );
  });

  it("hides mutation controls for a read-only role", async () => {
    const session = await signInAs("viewer");
    expect(session.user.permissions).not.toContain("locations:manage");
    renderWithSession(<ManagementPage resource="mandals" />);

    await screen.findByRole("row", { name: /Mandal 01 \(demo\)/ });
    expect(screen.queryByRole("button", { name: "Add mandal" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Edit Mandal 01 (demo)" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "View Mandal 01 (demo)" })).toBeInTheDocument();
  });

  it("filters and paginates the resource rows", () => {
    const records: ManagedRecord[] = Array.from({ length: 12 }, (_, index) => ({
      id: `ROW-${index + 1}`,
      name: `Road ${index + 1}`,
      mandal: "Mandal demo",
      category: index < 7 ? "Road" : "Bridge",
      status: index % 2 ? "Ongoing" : "Delayed",
      updated: "Demo fixture",
      detail: "Synthetic test record.",
    }));
    const firstPage = filterAndPaginateRecords(records, "road", "Road", "all", 1, 5);
    const secondPage = filterAndPaginateRecords(records, "road", "Road", "all", 2, 5);
    const filtered = filterAndPaginateRecords(records, "road", "Road", "Ongoing", 1, 5);
    expect(firstPage.items).toHaveLength(5);
    expect(firstPage.pageCount).toBe(2);
    expect(secondPage.items).toHaveLength(2);
    expect(filtered.total).toBe(3);
    expect(filtered.items.every((record) => record.status === "Ongoing")).toBe(true);
  });

  it("shows searchable, paginated pending inspection demo work without inventing inspection events", async () => {
    await signInAs("viewer");
    renderWithSession(<InspectionsPage />);

    expect(await screen.findByRole("heading", { name: "Inspections" })).toBeInTheDocument();
    expect(
      screen.getByText("These are not verified inspection events.", { exact: false }),
    ).toBeInTheDocument();
    expect(screen.getByRole("row", { name: /DEMO-001/ })).toBeInTheDocument();

    fireEvent.change(screen.getByRole("searchbox", { name: "Search Inspections records" }), {
      target: { value: "DEMO-009" },
    });
    expect(screen.getByRole("row", { name: /DEMO-009/ })).toBeInTheDocument();
    expect(screen.queryByRole("row", { name: /DEMO-001/ })).not.toBeInTheDocument();
  });

  it("shows work progress separately from handover and leaves absent financial data unavailable", async () => {
    await signInAs("authorized.viewer");
    renderWithSession(
      <Routes>
        <Route path="/works/:workId" element={<WorkDetailPage />} />
      </Routes>,
      "/works/DEMO-004",
    );
    expect(await screen.findByText("100%", { exact: true })).toBeInTheDocument();
    expect(screen.getByText("Not supplied; tracked separately from progress")).toBeInTheDocument();
    expect(
      screen.getByText(/100% progress does not establish completion or handover/i),
    ).toBeInTheDocument();
    expect(screen.getByText("Sanction amount")).toBeInTheDocument();
    expect(screen.getAllByText(/no demo value fabricated/i).length).toBeGreaterThan(0);
    expect(screen.getByText("Contractor")).toBeInTheDocument();
    for (const field of [
      "Gram Panchayat",
      "Habitation",
      "Work type",
      "Agreement details",
      "Assigned officer",
      "Start date",
      "Expected completion date",
      "Extensions",
      "Expenditure",
      "Bills",
      "Certified payments",
      "Pending payments",
      "Bottlenecks",
      "Action owner",
      "Action deadline",
      "Handover status",
    ]) {
      expect(screen.getAllByText(field).length).toBeGreaterThan(0);
    }
  });

  it("does not fabricate contractor identities or financial records", async () => {
    await signInAs("viewer");
    const { rerender } = renderWithSession(<ManagementPage resource="contractors" />);
    expect(await screen.findByText("No contractor records supplied")).toBeInTheDocument();
    expect(screen.getByText(/No contractor identities are included/i)).toBeInTheDocument();

    rerender(
      <QueryClientProvider
        client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
      >
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={["/"]}>
              <AuthReady>
                <ManagementPage resource="finance" />
              </AuthReady>
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </QueryClientProvider>,
    );
    expect(await screen.findByText("No financial data supplied")).toBeInTheDocument();
    expect(screen.getByText(/payments are not fabricated/i)).toBeInTheDocument();
  });

  it("requires review permission before enabling approval actions", async () => {
    await signInAs("viewer");
    renderWithSession(<ApprovalQueuePage />);
    const approveButton = await screen.findByRole("button", {
      name: "Approve Demo review item for DEMO-002",
    });
    expect(approveButton).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Request changes for Demo review item for DEMO-002" }),
    ).toBeDisabled();
  });

  it("confirms human review decisions without claiming financial or completion certification", async () => {
    await signInAs("super.admin");
    renderWithSession(<ApprovalQueuePage />);
    fireEvent.click(
      await screen.findByRole("button", {
        name: "Approve Demo review item for DEMO-002",
      }),
    );
    expect(screen.getByText(/not a real approval or backend action/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Confirm demo decision" }));
    expect(await screen.findByText("Approved (demo)")).toBeInTheDocument();
  });
});
