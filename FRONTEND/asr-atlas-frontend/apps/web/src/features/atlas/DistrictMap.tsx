import { useEffect, useRef, useState } from "react";
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import type { GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";
import type { Feature, FeatureCollection, Geometry } from "geojson";
import { useTranslation } from "react-i18next";
import { type AtlasFeature, type AtlasKind, type AtlasProperties } from "./atlasData";

const sourceId = "demo-atlas";
const selectableLayers = [
  "demo-work",
  "demo-building",
  "demo-habitation",
  "demo-suspected",
  "source-points",
  "source-lines",
  "source-polygons",
];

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

function mapFeatureCollection(
  features: AtlasFeature[],
): FeatureCollection<Geometry, AtlasProperties> {
  return {
    type: "FeatureCollection",
    features: features.filter(
      (feature): feature is Feature<Geometry, AtlasProperties> => feature.geometry !== null,
    ),
  };
}

function mapBounds(features: AtlasFeature[]): [[number, number], [number, number]] | null {
  let minLongitude = Number.POSITIVE_INFINITY;
  let minLatitude = Number.POSITIVE_INFINITY;
  let maxLongitude = Number.NEGATIVE_INFINITY;
  let maxLatitude = Number.NEGATIVE_INFINITY;
  function collect(value: unknown): void {
    if (!Array.isArray(value)) return;
    if (value.length >= 2 && typeof value[0] === "number" && typeof value[1] === "number") {
      minLongitude = Math.min(minLongitude, value[0]);
      minLatitude = Math.min(minLatitude, value[1]);
      maxLongitude = Math.max(maxLongitude, value[0]);
      maxLatitude = Math.max(maxLatitude, value[1]);
      return;
    }
    value.forEach(collect);
  }
  for (const feature of features) {
    const geometry = feature.geometry;
    if (!geometry) continue;
    switch (geometry.type) {
      case "GeometryCollection":
        geometry.geometries.forEach((child) =>
          collect("coordinates" in child ? child.coordinates : null),
        );
        break;
      case "Point":
      case "MultiPoint":
      case "LineString":
      case "MultiLineString":
      case "Polygon":
      case "MultiPolygon":
        collect("coordinates" in geometry ? geometry.coordinates : null);
        break;
    }
  }
  if (!Number.isFinite(minLongitude)) return null;
  return [
    [minLongitude, minLatitude],
    [maxLongitude, maxLatitude],
  ];
}

export function DistrictMap({ features, visibleLayers, onFeatureSelect }: DistrictMapProps) {
  const { t } = useTranslation();
  const hasOfficialSources = features.some((feature) => feature.properties.sourceGroup);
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
            center: [82.8, 18.2],
            zoom: 7,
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
            data: mapFeatureCollection(featuresRef.current),
          });
          map?.addLayer({
            id: "source-polygons",
            type: "fill",
            source: sourceId,
            filter: [
              "all",
              ["==", ["get", "kind"], "source"],
              ["==", ["geometry-type"], "Polygon"],
            ],
            paint: {
              "fill-color": "#398a72",
              "fill-opacity": 0.14,
              "fill-outline-color": "#35715f",
            },
          });
          map?.addLayer({
            id: "source-lines",
            type: "line",
            source: sourceId,
            filter: [
              "all",
              ["==", ["get", "kind"], "source"],
              ["==", ["geometry-type"], "LineString"],
            ],
            paint: { "line-color": "#2675a6", "line-width": 2.5 },
          });
          map?.addLayer({
            id: "source-points",
            type: "circle",
            source: sourceId,
            filter: ["all", ["==", ["get", "kind"], "source"], ["==", ["geometry-type"], "Point"]],
            paint: {
              "circle-radius": 5,
              "circle-color": "#2675a6",
              "circle-stroke-color": "#fff",
              "circle-stroke-width": 1.5,
            },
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
          const bounds = mapBounds(featuresRef.current);
          if (bounds) map?.fitBounds(bounds, { padding: 40, maxZoom: 11, duration: 0 });
          map?.on("click", (event) => {
            const feature = map?.queryRenderedFeatures(event.point, {
              layers: selectableLayers,
            })[0];
            const selected = featuresRef.current.find(
              (item) =>
                String(item.id ?? item.properties.id) ===
                String(feature?.id ?? feature?.properties?.id),
            );
            onFeatureSelectRef.current(selected?.properties ?? null);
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
    source?.setData(mapFeatureCollection(features));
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
      source: "source-points",
    };
    for (const [kind, id] of Object.entries(layerIds) as Array<[AtlasKind, string]>) {
      if (kind !== "source" && map.getLayer(id)) {
        map.setLayoutProperty(id, "visibility", visibleLayers[kind] ? "visible" : "none");
      }
    }
    for (const id of ["source-points", "source-lines", "source-polygons"]) {
      if (map.getLayer(id)) {
        map.setLayoutProperty(id, "visibility", visibleLayers.source ? "visible" : "none");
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
      aria-label={t(hasOfficialSources ? "atlas.officialMap" : "atlas.schematicMap")}
    />
  );
}
