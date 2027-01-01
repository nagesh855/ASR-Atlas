import type { Geometry } from "geojson";
import type { AtlasFeature, AtlasFeatureCollection, AtlasKind, AtlasProperties } from "../features/atlas/atlasData";
import { webApiClient } from "./runtime";

interface ApiSourceFeature {
  id: string;
  properties: Record<string, unknown>;
  geometry: Geometry | null;
}

interface LayerResponse {
  type: "FeatureCollection";
  features: ApiSourceFeature[];
  count: number;
}

const sourceGroups = ["boundaries", "workbook"] as const;

function normalizedKey(value: string): string {
  return value.toLocaleLowerCase().replace(/[^a-z0-9]/g, "");
}

function sourceField(fields: Record<string, unknown>, ...names: string[]): string {
  const keys = new Set(names.map(normalizedKey));
  const value = Object.entries(fields).find(([key, entry]) => keys.has(normalizedKey(key)) && entry != null)?.[1];
  return value == null ? "" : String(value);
}

function featureFromSource(source: ApiSourceFeature): AtlasFeature {
  const row = source.properties;
  const metadata =
    typeof row.properties === "object" && row.properties !== null
      ? (row.properties as Record<string, unknown>)
      : {};
  const fields =
    typeof metadata.source_fields === "object" && metadata.source_fields !== null
      ? (metadata.source_fields as Record<string, unknown>)
      : {};
  const extendedData =
    typeof metadata.extended_data === "object" && metadata.extended_data !== null
      ? (metadata.extended_data as Record<string, unknown>)
      : {};
  const sourceDetails = {
    ...fields,
    ...extendedData,
    ...(typeof metadata.description === "string"
      ? { description: metadata.description }
      : {}),
    ...(Array.isArray(metadata.quality_flags)
      ? { quality_flags: metadata.quality_flags }
      : {}),
  };
  const qualityFlags = Array.isArray(metadata.quality_flags)
    ? metadata.quality_flags.filter((item): item is string => typeof item === "string")
    : [];
  const sourceLayer = String(row.source_layer ?? "");
  const sourceGroup = String(row.source_group ?? "");
  const sourceName = String(row.source_name ?? "");
  const mandal =
    String(metadata.source_mandal ?? "") || sourceField(fields, "Mandal") || "";
  const gramPanchayat =
    String(metadata.source_gram_panchayat ?? "") ||
    sourceField(fields, "Gram Panchayat", "GP") ||
    "";
  const habitation =
    String(metadata.source_habitation ?? "") || sourceField(fields, "Habitation") || "";
  const kind: AtlasKind = sourceLayer.toLocaleLowerCase().includes("road")
    ? "road"
    : sourceLayer === "Mandal_GP_Habitations" || sourceLayer === "Habitations_No_Road"
      ? "habitation"
      : "source";
  const properties: AtlasProperties = {
    id: source.id,
    kind,
    name: sourceName || "Unnamed source record",
    mandal,
    gramPanchayat,
    habitation,
    department: sourceField(fields, "Department"),
    workStatus: "Not applicable",
    sourceGroup,
    sourceLayer,
    sourceFilename: String(row.source_filename ?? ""),
    sourcePath: String(row.source_path ?? ""),
    needsFieldVerification: row.needs_field_verification === true,
    outsideDistrictBoundaries: qualityFlags.some((flag) =>
      flag.toLocaleLowerCase().includes("outside the supplied mandal boundaries"),
    ),
    suspectedNoRoad: sourceLayer === "Habitations_No_Road",
    sourceDetails,
  };
  return {
    type: "Feature",
    id: source.id,
    geometry: source.geometry,
    properties,
  };
}

export async function getOfficialAtlasData(
  signal?: AbortSignal,
  atlasRevision: "atlas_original" | "atlas_alternate" = "atlas_original",
): Promise<AtlasFeatureCollection> {
  const responses = await Promise.all(
    [...sourceGroups, atlasRevision].map(async (source_group) => {
      const { data } = await webApiClient.post<LayerResponse>(
        "/gis/layers",
        { layer: "source_records", source_group, limit: 20000 },
        { signal },
      );
      return data.features.map(featureFromSource);
    }),
  );
  return { type: "FeatureCollection", features: responses.flat() };
}

export const gisService = {
  moduleName: "gis" as const,
  configured: true as const,
  requireContract(): void {},
};
