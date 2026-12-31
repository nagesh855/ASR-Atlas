/** @vitest-environment jsdom */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { DashboardHome } from "./DashboardHome";

const navigateMock = vi.hoisted(() => vi.fn());
vi.mock("../atlas/DistrictMap", () => ({
  DistrictMap: () => <div data-testid="dashboard-schematic-map" />,
}));
vi.mock("react-router-dom", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return { ...actual, useNavigate: () => navigateMock };
});

describe("dashboard demonstration view", () => {
  it("renders summary cards, charts, activity and opens the GIS Atlas", async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <MemoryRouter>
          <DashboardHome />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(
      await screen.findByRole("heading", { name: "Infrastructure monitoring" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/not actual ITDA Paderu information/i)).toBeInTheDocument();
    expect(screen.getByText("Total infrastructure works")).toBeInTheDocument();
    expect(screen.getByText("Total mandals")).toBeInTheDocument();
    expect(screen.getByText("Total Gram Panchayats")).toBeInTheDocument();
    expect(screen.getByText("Total habitations")).toBeInTheDocument();
    expect(screen.getByText("Total roads")).toBeInTheDocument();
    expect(screen.getByText("Government buildings")).toBeInTheDocument();
    expect(screen.getByText("Pending works")).toBeInTheDocument();
    expect(screen.getByText("District GIS preview")).toBeInTheDocument();
    expect(await screen.findByTestId("dashboard-schematic-map")).toBeInTheDocument();
    expect(screen.getAllByText("Mandal-wise work summary").length).toBeGreaterThan(0);
    expect(screen.getByText("Department-wise summary")).toBeInTheDocument();
    expect(screen.getByText("Grant-wise summary")).toBeInTheDocument();
    expect(screen.getByText("Inspection submitted")).toBeInTheDocument();

    const openAtlasButton = screen
      .getAllByRole("button", { name: "Open GIS Atlas" })
      .find((button) => button.closest(".ds-page-heading"));
    if (!openAtlasButton) throw new Error("The dashboard Atlas action was not rendered.");
    fireEvent.click(openAtlasButton);
    expect(navigateMock).toHaveBeenCalledWith("/atlas");
  });
});
