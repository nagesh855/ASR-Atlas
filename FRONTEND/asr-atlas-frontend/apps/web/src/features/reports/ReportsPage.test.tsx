/** @vitest-environment jsdom */
import { fireEvent, render, screen } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup } from "@testing-library/react";
import { ReportsPage } from "./ReportsPage";

const authHarness = vi.hoisted(() => ({ canExport: true }));

vi.mock("../../auth/AuthContext", () => ({
  useAuth: () => ({ hasPermission: () => authHarness.canExport }),
}));

afterEach(() => cleanup());

describe("reports contract-unavailable state", () => {
  it("keeps exports disabled even when the session has the export permission", () => {
    authHarness.canExport = true;
    render(<ReportsPage />);

    expect(screen.getByRole("button", { name: "Export Excel" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Export PDF" })).toBeDisabled();
    expect(screen.getByLabelText("Start date")).toBeDisabled();
    expect(screen.getByLabelText("End date")).toBeDisabled();
    expect(screen.getByText(/No mock data is exported/i)).toBeInTheDocument();
  });

  it("shows the missing export-permission notice without exposing export actions", () => {
    authHarness.canExport = false;
    render(<ReportsPage />);

    expect(screen.getByText(/reports:export permission/i)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Select report"), {
      target: { value: "financial" },
    });
    expect(screen.getByRole("heading", { name: "Financial report" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Export Excel" })).toBeDisabled();
  });
});
