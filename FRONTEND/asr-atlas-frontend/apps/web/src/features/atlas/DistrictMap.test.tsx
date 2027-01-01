/** @vitest-environment jsdom */
import { act, render, screen, waitFor } from "../../test-utils";
import "@testing-library/jest-dom/vitest";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  demoAtlasData,
  type AtlasFeature,
  type AtlasKind,
  type AtlasProperties,
} from "./atlasData";
import { DistrictMap } from "./DistrictMap";

const mapHarness = vi.hoisted(() => ({
  instance: null as null | {
    handlers: Record<string, (event: { point: object; error: Error }) => void>;
    addedLayers: string[];
    visibilityChanges: Array<[string, string]>;
  },
  selectedFeature: null as null | { properties: AtlasProperties },
}));

vi.mock("maplibre-gl", () => {
  class FakeMap {
    handlers: Record<string, (event: { point: object; error: Error }) => void> = {};
    addedLayers: string[] = [];
    visibilityChanges: Array<[string, string]> = [];
    sources: Record<string, { setData: () => void }> = {};
    layers = new Set<string>();

    constructor() {
      mapHarness.instance = this;
    }

    addControl() {}
    on(event: string, handler: (event: { point: object; error: Error }) => void) {
      this.handlers[event] = handler;
      if (event === "load") queueMicrotask(() => handler({ point: {}, error: new Error() }));
      return this;
    }
    addSource(id: string) {
      this.sources[id] = { setData: vi.fn() };
    }
    getSource(id: string) {
      return this.sources[id];
    }
    addLayer(layer: { id: string }) {
      this.addedLayers.push(layer.id);
      this.layers.add(layer.id);
    }
    getLayer(id: string) {
      return this.layers.has(id) ? { id } : undefined;
    }
    setLayoutProperty(id: string, _name: string, value: string) {
      this.visibilityChanges.push([id, value]);
    }
    queryRenderedFeatures() {
      return mapHarness.selectedFeature ? [mapHarness.selectedFeature] : [];
    }
    resize() {}
    fitBounds() {}
    remove() {}
  }
  return {
    Map: FakeMap,
    NavigationControl: class {},
    AttributionControl: class {},
    setWorkerUrl: vi.fn(),
  };
});

describe("MapLibre schematic renderer", () => {
  beforeEach(() => {
    mapHarness.instance = null;
    mapHarness.selectedFeature = null;
  });

  it("initializes the map layers and exposes marker selection", async () => {
    const selected = vi.fn();
    const visibleLayers: Record<AtlasKind, boolean> = {
      road: true,
      building: true,
      work: true,
      habitation: true,
      connectivity: true,
      source: true,
    };
    render(
      <DistrictMap
        features={demoAtlasData.features as AtlasFeature[]}
        visibleLayers={visibleLayers}
        onFeatureSelect={selected}
      />,
    );

    expect(screen.getByTestId("atlas-map-canvas")).toHaveAttribute(
      "aria-label",
      "Schematic map with mock demonstration features",
    );
    await waitFor(() => {
      expect(mapHarness.instance?.addedLayers).toEqual(
        expect.arrayContaining([
          "demo-roads",
          "demo-building",
          "demo-work",
          "demo-habitation",
          "demo-suspected",
          "demo-connectivity",
          "source-polygons",
          "source-lines",
          "source-points",
        ]),
      );
    });

    mapHarness.selectedFeature = {
      properties: demoAtlasData.features.find((feature) => feature.properties.kind === "work")!
        .properties,
    };
    act(() => {
      mapHarness.instance?.handlers.click?.({ point: {}, error: new Error() });
    });
    expect(selected).toHaveBeenCalledWith(mapHarness.selectedFeature.properties);
  });

  it("applies layer visibility changes to MapLibre", async () => {
    const initial: Record<AtlasKind, boolean> = {
      road: true,
      building: true,
      work: true,
      habitation: true,
      connectivity: true,
      source: true,
    };
    const { rerender } = render(
      <DistrictMap
        features={demoAtlasData.features as AtlasFeature[]}
        visibleLayers={initial}
        onFeatureSelect={() => undefined}
      />,
    );

    await waitFor(() => expect(mapHarness.instance?.addedLayers.length).toBe(9));
    rerender(
      <DistrictMap
        features={demoAtlasData.features as AtlasFeature[]}
        visibleLayers={{ ...initial, road: false }}
        onFeatureSelect={() => undefined}
      />,
    );
    await waitFor(() =>
      expect(mapHarness.instance?.visibilityChanges).toContainEqual(["demo-roads", "none"]),
    );
  });
});
