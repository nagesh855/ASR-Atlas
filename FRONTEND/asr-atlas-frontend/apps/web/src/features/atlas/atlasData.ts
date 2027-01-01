import type { Feature, FeatureCollection, Geometry } from "geojson";
import { demoMandals } from "../dashboard/demoData";

export type AtlasKind =
  | "road"
  | "building"
  | "work"
  | "habitation"
  | "connectivity"
  | "source";
export type DemoWorkStatus = "Ongoing" | "Completed" | "Delayed";

export interface AtlasProperties {
  id: string;
  kind: AtlasKind;
  name: string;
  mandal: string;
  gramPanchayat: string;
  habitation: string;
  department: string;
  workStatus: DemoWorkStatus | "Not applicable";
  suspectedNoRoad?: boolean;
  nearestMotorableRoad?: string;
  doliStatus?: "Reported" | "Not reported" | "Unknown";
  sourceGroup?: string;
  sourceLayer?: string;
  sourceFilename?: string;
  sourcePath?: string;
  needsFieldVerification?: boolean;
  outsideDistrictBoundaries?: boolean;
  sourceDetails?: Record<string, unknown>;
}

export type AtlasFeature = Feature<Geometry | null, AtlasProperties>;
export type AtlasFeatureCollection = FeatureCollection<Geometry | null, AtlasProperties>;

const demoPoints: Array<{
  kind: "work" | "building" | "habitation";
  name: string;
  mandalIndex: number;
  offset: number;
  department: string;
  workStatus: DemoWorkStatus | "Not applicable";
  suspectedNoRoad?: boolean;
  doliStatus?: "Reported" | "Not reported" | "Unknown";
}> = [
  {
    kind: "work",
    name: "Demo road improvement",
    mandalIndex: 0,
    offset: 0,
    department: "Roads (demo)",
    workStatus: "Ongoing",
  },
  {
    kind: "building",
    name: "Demo school building",
    mandalIndex: 1,
    offset: 1,
    department: "Education (demo)",
    workStatus: "Not applicable",
  },
  {
    kind: "habitation",
    name: "Habitation Alpha (demo)",
    mandalIndex: 2,
    offset: 2,
    department: "Unassigned (demo)",
    workStatus: "Not applicable",
    suspectedNoRoad: true,
    doliStatus: "Unknown",
  },
  {
    kind: "work",
    name: "Demo water structure",
    mandalIndex: 3,
    offset: 3,
    department: "Water (demo)",
    workStatus: "Delayed",
  },
  {
    kind: "habitation",
    name: "Habitation Bravo (demo)",
    mandalIndex: 4,
    offset: 4,
    department: "Unassigned (demo)",
    workStatus: "Not applicable",
    suspectedNoRoad: false,
    doliStatus: "Reported",
  },
  {
    kind: "building",
    name: "Demo clinic building",
    mandalIndex: 5,
    offset: 5,
    department: "Health (demo)",
    workStatus: "Not applicable",
  },
  {
    kind: "work",
    name: "Demo access path",
    mandalIndex: 6,
    offset: 6,
    department: "Roads (demo)",
    workStatus: "Completed",
  },
  {
    kind: "habitation",
    name: "Habitation Charlie (demo)",
    mandalIndex: 7,
    offset: 7,
    department: "Unassigned (demo)",
    workStatus: "Not applicable",
    suspectedNoRoad: true,
    doliStatus: "Not reported",
  },
  {
    kind: "work",
    name: "Demo bridge maintenance",
    mandalIndex: 8,
    offset: 8,
    department: "Roads (demo)",
    workStatus: "Ongoing",
  },
  {
    kind: "building",
    name: "Demo community building",
    mandalIndex: 9,
    offset: 9,
    department: "Buildings (demo)",
    workStatus: "Not applicable",
  },
  {
    kind: "habitation",
    name: "Habitation Delta (demo)",
    mandalIndex: 10,
    offset: 10,
    department: "Unassigned (demo)",
    workStatus: "Not applicable",
    suspectedNoRoad: false,
    doliStatus: "Unknown",
  },
];

function pointCoordinates(offset: number): [number, number] {
  return [-0.34 + (offset % 4) * 0.18, -0.27 + Math.floor(offset / 4) * 0.16];
}

function properties(
  id: string,
  kind: AtlasKind,
  name: string,
  mandalIndex: number,
  department: string,
  workStatus: DemoWorkStatus | "Not applicable",
  extras: Partial<AtlasProperties> = {},
): AtlasProperties {
  const number = String(mandalIndex + 1).padStart(2, "0");
  return {
    id,
    kind,
    name,
    mandal: demoMandals[mandalIndex] ?? "Unknown mandal (demo)",
    gramPanchayat: `GP ${number} (demo)`,
    habitation: `Habitation ${number} (demo)`,
    department,
    workStatus,
    ...extras,
  };
}

const points: AtlasFeature[] = demoPoints.map((point) => {
  const coordinates = pointCoordinates(point.offset);
  const featureProperties = properties(
    `DEMO-${point.kind.toUpperCase()}-${String(point.offset + 1).padStart(2, "0")}`,
    point.kind,
    point.name,
    point.mandalIndex,
    point.department,
    point.workStatus,
    {
      suspectedNoRoad: point.suspectedNoRoad,
      nearestMotorableRoad:
        point.kind === "habitation"
          ? `Demo road segment ${String(point.offset + 1).padStart(2, "0")}`
          : undefined,
      doliStatus: point.doliStatus,
    },
  );
  return {
    type: "Feature",
    id: featureProperties.id,
    geometry: { type: "Point", coordinates },
    properties: featureProperties,
  };
});

const roads: AtlasFeature[] = [
  {
    type: "Feature",
    id: "DEMO-ROAD-01",
    geometry: {
      type: "LineString",
      coordinates: [
        [-0.5, -0.32],
        [-0.18, -0.12],
        [0.06, 0.04],
        [0.42, 0.26],
      ],
    },
    properties: properties(
      "DEMO-ROAD-01",
      "road",
      "Demo road segment 01",
      0,
      "Roads (demo)",
      "Not applicable",
    ),
  },
  {
    type: "Feature",
    id: "DEMO-ROAD-02",
    geometry: {
      type: "LineString",
      coordinates: [
        [-0.43, 0.3],
        [-0.12, 0.1],
        [0.12, -0.08],
        [0.45, -0.28],
      ],
    },
    properties: properties(
      "DEMO-ROAD-02",
      "road",
      "Demo road segment 02",
      4,
      "Roads (demo)",
      "Not applicable",
    ),
  },
];

const connectivity: AtlasFeature[] = demoPoints
  .filter((point) => point.kind === "habitation")
  .map((point) => {
    const start = pointCoordinates(point.offset);
    const end: [number, number] = [start[0] + 0.065, start[1] + 0.045];
    return {
      type: "Feature",
      id: `DEMO-CONNECTIVITY-${point.offset + 1}`,
      geometry: { type: "LineString", coordinates: [start, end] },
      properties: properties(
        `DEMO-CONNECTIVITY-${point.offset + 1}`,
        "connectivity",
        `Demo connectivity line ${point.offset + 1}`,
        point.mandalIndex,
        "Connectivity (demo)",
        "Not applicable",
      ),
    };
  });

export const demoAtlasData: AtlasFeatureCollection = {
  type: "FeatureCollection",
  features: [...roads, ...connectivity, ...points],
};

export interface AtlasFilters {
  mandal: string;
  gramPanchayat: string;
  habitation: string;
  department: string;
  workStatus: string;
  search: string;
}

export const emptyAtlasFilters: AtlasFilters = {
  mandal: "",
  gramPanchayat: "",
  habitation: "",
  department: "",
  workStatus: "",
  search: "",
};

export function filterAtlasFeatures(
  features: AtlasFeature[],
  filters: AtlasFilters,
  visibleKinds?: Set<AtlasKind>,
): AtlasFeature[] {
  const search = filters.search.trim().toLocaleLowerCase();
  return features.filter((feature) => {
    const item = feature.properties;
    if (visibleKinds && !visibleKinds.has(item.kind)) return false;
    if (filters.mandal && item.mandal !== filters.mandal) return false;
    if (filters.gramPanchayat && item.gramPanchayat !== filters.gramPanchayat) return false;
    if (filters.habitation && item.habitation !== filters.habitation) return false;
    if (filters.department && item.department !== filters.department) return false;
    if (filters.workStatus && item.kind === "work" && item.workStatus !== filters.workStatus) {
      return false;
    }
    if (
      search &&
      !`${item.name} ${item.mandal} ${item.gramPanchayat} ${item.habitation} ${JSON.stringify(item.sourceDetails ?? {})}`
        .toLocaleLowerCase()
        .includes(search)
    )
      return false;
    return true;
  });
}

export function demoGramPanchayats(mandal: string): string[] {
  if (!mandal)
    return Array.from(
      new Set(demoAtlasData.features.map((feature) => feature.properties.gramPanchayat)),
    ).sort();
  return Array.from(
    new Set(
      demoAtlasData.features
        .filter((feature) => feature.properties.mandal === mandal)
        .map((feature) => feature.properties.gramPanchayat),
    ),
  ).sort();
}

export function demoHabitations(gramPanchayat: string): string[] {
  const habitationFeatures = demoAtlasData.features.filter(
    (feature) => feature.properties.kind === "habitation",
  );
  return Array.from(
    new Set(
      habitationFeatures
        .filter((feature) => !gramPanchayat || feature.properties.gramPanchayat === gramPanchayat)
        .map((feature) => feature.properties.habitation),
    ),
  );
}

export function getAtlasData(): Promise<AtlasFeatureCollection> {
  return new Promise((resolve) => {
    window.setTimeout(() => resolve(demoAtlasData), 220);
  });
}

export function asFeatureCollection(features: AtlasFeature[]): AtlasFeatureCollection {
  return { type: "FeatureCollection", features };
}
