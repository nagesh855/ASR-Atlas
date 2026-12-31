import { useEffect, useRef, useState } from "react";
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import type { GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";
import { useTranslation } from "react-i18next";
import {
  asFeatureCollection,
  type AtlasFeature,
  type AtlasFeatureCollection,
  type AtlasKind,
  type AtlasProperties,
} from "./atlasData";

const sourceId = "demo-atlas";
const selectableLayers = ["demo-work", "demo-building", "demo-habitation", "demo-suspected"];

interface DistrictMapProps {
  features: AtlasFeature[];
  visibleLayers: Record<AtlasKind, boolean>;
  onFeatureSelect: (properties: AtlasProperties | null) => void;
}

function createStyle() {
  return {
    version: 8 as const,
    sources: {},
    layers: [
      {
        id: "demo-background",
        type: "background" as const,
        paint: { "background-color": "#edf3f1" },
      },
    ],
  };
}

export function DistrictMap({ features, visibleLayers, onFeatureSelect }: DistrictMapProps) {
  const { t } = useTranslation();
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const featuresRef = useRef(features);
  const onFeatureSelectRef = useRef(onFeatureSelect);
  const translateRef = useRef(t);
  const [ready, setReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);

  useEffect(() => {
    featuresRef.current = features;
    onFeatureSelectRef.current = onFeatureSelect;
  }, [features, onFeatureSelect]);

  useEffect(() => {
    translateRef.current = t;
  }, [t]);

  useEffect(() => {
    if (!containerRef.current) return;
    let disposed = false;
    let map: MapLibreMap | null = null;
    let resizeObserver: ResizeObserver | null = null;

    void import("maplibre-gl")
      .then((maplibregl) => {
        if (disposed || !containerRef.current) return;
        try {
          maplibregl.setWorkerUrl(maplibreWorkerUrl);
          map = new maplibregl.Map({
            container: containerRef.current,
            style: createStyle(),
            center: [0, 0],
            zoom: 8.4,
            minZoom: 6,
            maxZoom: 16,
            attributionControl: false,
          });
        } catch (error) {
          setMapError(
            error instanceof Error ? error.message : translateRef.current("common.error"),
          );
          return;
        }

        mapRef.current = map;
        map.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-right");
        map.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-right");
        map.on("error", (event) => {
          setMapError(event.error.message);
        });
        map.on("load", () => {
          map?.addSource(sourceId, {
            type: "geojson",
            data: asFeatureCollection(featuresRef.current) as AtlasFeatureCollection,
          });
          map?.addLayer({
            id: "demo-connectivity",
            type: "line",
            source: sourceId,
            filter: ["==", ["get", "kind"], "connectivity"],
            paint: { "line-color": "#9a7bca", "line-width": 2, "line-dasharray": [2, 2] },
          });
          map?.addLayer({
            id: "demo-roads",
            type: "line",
            source: sourceId,
            filter: ["==", ["get", "kind"], "road"],
            paint: { "line-color": "#586f7c", "line-width": 3 },
          });
          map?.addLayer({
            id: "demo-building",
            type: "circle",
            source: sourceId,
            filter: ["==", ["get", "kind"], "building"],
            paint: {
              "circle-radius": 7,
              "circle-color": "#2675a6",
              "circle-stroke-color": "#fff",
              "circle-stroke-width": 2,
            },
          });
          map?.addLayer({
            id: "demo-work",
            type: "circle",
            source: sourceId,
            filter: ["==", ["get", "kind"], "work"],
            paint: {
              "circle-radius": 8,
              "circle-color": "#23835f",
              "circle-stroke-color": "#fff",
              "circle-stroke-width": 2,
            },
          });
          map?.addLayer({
            id: "demo-habitation",
            type: "circle",
            source: sourceId,
            filter: [
              "all",
              ["==", ["get", "kind"], "habitation"],
              ["!=", ["get", "suspectedNoRoad"], true],
            ],
            paint: {
              "circle-radius": 6,
              "circle-color": "#7663a8",
              "circle-stroke-color": "#fff",
              "circle-stroke-width": 2,
            },
          });
          map?.addLayer({
            id: "demo-suspected",
            type: "circle",
            source: sourceId,
            filter: [
              "all",
              ["==", ["get", "kind"], "habitation"],
              ["==", ["get", "suspectedNoRoad"], true],
            ],
            paint: {
              "circle-radius": 9,
              "circle-color": "#d5892e",
              "circle-stroke-color": "#fff",
              "circle-stroke-width": 2,
            },
          });
          map?.on("click", (event) => {
            const feature = map?.queryRenderedFeatures(event.point, {
              layers: selectableLayers,
            })[0];
            onFeatureSelectRef.current(
              feature?.properties ? (feature.properties as AtlasProperties) : null,
            );
          });
          setReady(true);
        });

        resizeObserver =
          typeof ResizeObserver === "undefined" ? null : new ResizeObserver(() => map?.resize());
        resizeObserver?.observe(containerRef.current);
      })
      .catch((error: unknown) => {
        if (!disposed) {
          setMapError(
            error instanceof Error ? error.message : translateRef.current("common.error"),
          );
        }
      });
    return () => {
      disposed = true;
      resizeObserver?.disconnect();
      map?.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const source = map.getSource(sourceId) as GeoJSONSource | undefined;
    source?.setData(asFeatureCollection(features) as AtlasFeatureCollection);
  }, [features, ready]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const layerIds: Record<AtlasKind, string> = {
      road: "demo-roads",
      building: "demo-building",
      work: "demo-work",
      habitation: "demo-habitation",
      connectivity: "demo-connectivity",
    };
    for (const [kind, id] of Object.entries(layerIds) as Array<[AtlasKind, string]>) {
      if (map.getLayer(id)) {
        map.setLayoutProperty(id, "visibility", visibleLayers[kind] ? "visible" : "none");
      }
    }
    if (map.getLayer("demo-suspected")) {
      map.setLayoutProperty(
        "demo-suspected",
        "visibility",
        visibleLayers.habitation ? "visible" : "none",
      );
    }
  }, [ready, visibleLayers]);

  if (mapError) {
    return (
      <div className="atlas-map-error" role="alert">
        {t("atlas.mapUnavailable", { message: mapError })}
      </div>
    );
  }

  return (
    <div
      className="atlas-map-canvas"
      data-testid="atlas-map-canvas"
      ref={containerRef}
      aria-label={t("atlas.schematicMap")}
    />
  );
}
