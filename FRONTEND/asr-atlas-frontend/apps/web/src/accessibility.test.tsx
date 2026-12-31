/** @vitest-environment jsdom */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import axe from "axe-core";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import "@testing-library/jest-dom/vitest";
import { MemoryRouter } from "react-router-dom";
import { cleanup, render, screen } from "./test-utils";
import { AuthProvider } from "./auth/AuthContext";
import { mockAuthAdapter } from "./auth/mockAuthAdapter";
import App from "./App";
import { AtlasPage } from "./features/atlas/AtlasPage";
import { DashboardHome } from "./features/dashboard/DashboardHome";
import { ManagementPage } from "./features/management/ManagementPages";
import { NotificationsPage } from "./features/notifications/NotificationsPage";
import { ReportsPage } from "./features/reports/ReportsPage";
import { ToastProvider } from "@asr-atlas/shared-ui";

vi.mock("./features/atlas/DistrictMap", () => ({
  DistrictMap: () => <div role="region" aria-label="Interactive demonstration map" />,
}));

function renderAccessiblePage(ui: React.ReactNode) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>{ui}</MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>,
  );
}

async function expectNoAccessibilityViolations(container: HTMLElement) {
  const { violations } = await axe.run(container, {
    rules: { "color-contrast": { enabled: false } },
  });
  expect(
    violations.map((violation) => ({
      id: violation.id,
      impact: violation.impact,
      nodes: violation.nodes.map((node) => node.target),
    })),
  ).toEqual([]);
}

describe("automated accessibility checks", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  afterEach(async () => {
    cleanup();
    await mockAuthAdapter.logout();
  });

  it("checks the login route", async () => {
    window.history.replaceState({}, "", "/login");
    const { container } = render(<App />);
    await screen.findByRole("heading", { name: "Sign in to ASR ATLAS" });
    await expectNoAccessibilityViolations(container);
  });

  it("checks dashboard, Atlas, management, reports, and notification interfaces", async () => {
    await mockAuthAdapter.login("super.admin", "password123", false);

    const dashboard = renderAccessiblePage(<DashboardHome />);
    await screen.findByRole("heading", { name: "Infrastructure monitoring" });
    await expectNoAccessibilityViolations(dashboard.container);
    dashboard.unmount();

    const atlas = renderAccessiblePage(<AtlasPage />);
    await screen.findByRole("region", { name: "Interactive demonstration map" });
    await expectNoAccessibilityViolations(atlas.container);
    atlas.unmount();

    const management = renderAccessiblePage(<ManagementPage resource="works" />);
    await screen.findByRole("heading", { name: "Work management" });
    await expectNoAccessibilityViolations(management.container);
    management.unmount();

    const reports = renderAccessiblePage(<ReportsPage />);
    await screen.findByRole("heading", { name: "Reports" });
    await expectNoAccessibilityViolations(reports.container);
    reports.unmount();

    const notifications = renderAccessiblePage(<NotificationsPage />);
    await screen.findByRole("heading", { name: "Notifications" });
    await expectNoAccessibilityViolations(notifications.container);
  });
});
