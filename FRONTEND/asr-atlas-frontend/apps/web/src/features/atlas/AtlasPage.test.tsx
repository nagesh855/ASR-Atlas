/** @vitest-environment jsdom */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { AtlasFeature, AtlasKind, AtlasProperties } from "./atlasData";
import { AtlasPage } from "./AtlasPage";
import { demoAtlasData, emptyAtlasFilters, filterAtlasFeatures } from "./atlasData";

vi.mock("./DistrictMap", () => ({
  DistrictMap: ({
    features,
    visibleLayers,
    onFeatureSelect,
  }: {
    features: AtlasFeature[];
    visibleLayers: Record<AtlasKind, boolean>;
    onFeatureSelect: (properties: AtlasProperties | null) => void;
  }) => (
    <div data-testid="mock-map" data-feature-count={features.length}>
      {Object.entries(visibleLayers).map(([kind, visible]) => (
        <span key={kind} data-testid={`layer-${kind}`}>
          {String(visible)}
        </span>
      ))}
      <button
        type="button"
        onClick={() =>
          onFeatureSelect(
            features.find((feature) => feature.properties.kind === "habitation")?.properties ??
              null,
          )
        }
      >
        Select mock marker
      </button>
    </div>
  ),
}));

vi.mock("../../api/runtime", () => ({ demoDataEnabled: true }));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <AtlasPage />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.clearAllMocks();
});

describe("GIS Atlas demonstration UI", () => {
  it("renders the map and all eleven clearly marked mock mandal filters", async () => {
    renderPage();
    expect(await screen.findByTestId("mock-map")).toBeInTheDocument();
    expect(screen.getByText(/synthetic.*actual ITDA Paderu locations/i)).toBeInTheDocument();
    const mandalSelect = screen.getByLabelText("Mandal") as HTMLSelectElement;
    expect(within(mandalSelect).getAllByRole("option")).toHaveLength(12);
  });

  it("updates dependent Gram Panchayat and habitation filter options", async () => {
    renderPage();
    await screen.findByTestId("mock-map");
    fireEvent.change(screen.getByLabelText("Mandal"), { target: { value: "Mandal 03 (demo)" } });
    const gpSelect = screen.getByLabelText("Gram Panchayat") as HTMLSelectElement;
    expect(within(gpSelect).getByRole("option", { name: "GP 03 (demo)" })).toBeInTheDocument();
    fireEvent.change(gpSelect, { target: { value: "GP 03 (demo)" } });
    expect(
      within(screen.getByLabelText("Habitations", { selector: "select" })).getByRole("option", {
        name: "Habitation 03 (demo)",
      }),
    ).toBeInTheDocument();
  });

  it("supports layer visibility controls and marker detail selection", async () => {
    renderPage();
    await screen.findByTestId("mock-map");
    fireEvent.click(screen.getByLabelText("Roads"));
    expect(screen.getByTestId("layer-road")).toHaveTextContent("false");
    fireEvent.click(screen.getByRole("button", { name: "Select mock marker" }));
    expect(screen.getByText("Mock feature details")).toBeInTheDocument();
    expect(screen.getByText("Doli status")).toBeInTheDocument();
    expect(screen.getByText("Nearest motorable road")).toBeInTheDocument();
    expect(screen.getByText(/unverified mock signal/i)).toBeInTheDocument();
  });

  it("switches between map and list and presents an empty filtered state", async () => {
    renderPage();
    await screen.findByTestId("mock-map");
    fireEvent.click(screen.getByRole("button", { name: "List" }));
    expect(
      screen.getByRole("table", { name: "Filtered GIS atlas demonstration features" }),
    ).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Search map data"), {
      target: { value: "not-a-real-feature" },
    });
    expect(screen.getByText("No matching records")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
    await waitFor(() =>
      expect(
        screen.getByRole("table", { name: "Filtered GIS atlas demonstration features" }),
      ).toBeInTheDocument(),
    );
  });

  it("filters mock GeoJSON by department and work status without dropping road context", () => {
    const result = filterAtlasFeatures(demoAtlasData.features, {
      ...emptyAtlasFilters,
      workStatus: "Ongoing",
    });
    expect(result.some((feature) => feature.properties.kind === "road")).toBe(true);
    expect(
      result
        .filter((feature) => feature.properties.kind === "work")
        .every((feature) => feature.properties.workStatus === "Ongoing"),
    ).toBe(true);
  });
});
