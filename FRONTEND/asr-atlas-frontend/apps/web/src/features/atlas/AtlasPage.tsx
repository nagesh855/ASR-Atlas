import { useMemo, useState } from "react";
import {
  Badge,
  Button,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  SearchInput,
} from "@asr-atlas/shared-ui";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { translateDemoLabel } from "@asr-atlas/i18n";
import { demoMandals } from "../dashboard/demoData";
import {
  demoAtlasData,
  demoGramPanchayats,
  demoHabitations,
  emptyAtlasFilters,
  filterAtlasFeatures,
  getAtlasData,
  type AtlasFeature,
  type AtlasKind,
  type AtlasProperties,
} from "./atlasData";
import { DistrictMap } from "./DistrictMap";
import "maplibre-gl/dist/maplibre-gl.css";
import "./atlas.css";

type ViewMode = "map" | "list";

const layerOptions: Array<{ kind: AtlasKind; label: string }> = [
  { kind: "road", label: "nav.roads" },
  { kind: "building", label: "nav.buildings" },
  { kind: "work", label: "atlas.workLocations" },
  { kind: "habitation", label: "nav.habitations" },
  { kind: "connectivity", label: "atlas.connectivityDemo" },
];

const mapRowColumns = [
  { key: "id", header: "dashboard.reference" },
  { key: "kind", header: "atlas.featureType" },
  { key: "name", header: "atlas.name" },
  { key: "mandal", header: "dashboard.mandal" },
  { key: "department", header: "dashboard.department" },
  { key: "workStatus", header: "atlas.workStatus" },
];

function exportFile(filename: string, content: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

function FeatureDetails({ feature }: { feature: AtlasProperties }) {
  const { t } = useTranslation();
  return (
    <aside className="atlas-details" aria-label={t("atlas.selectedDetails")}>
      <div className="atlas-details__header">
        <div>
          <span className="atlas-details__eyebrow">{t("atlas.mockDetails")}</span>
          <h3>{translateDemoLabel(feature.name, t)}</h3>
        </div>
      </div>
      <dl>
        <div>
          <dt>{t("atlas.featureType")}</dt>
          <dd>{t(`atlas.kind.${feature.kind}`)}</dd>
        </div>
        <div>
          <dt>{t("dashboard.mandal")}</dt>
          <dd>{translateDemoLabel(feature.mandal, t)}</dd>
        </div>
        <div>
          <dt>{t("atlas.gramPanchayat")}</dt>
          <dd>{translateDemoLabel(feature.gramPanchayat, t)}</dd>
        </div>
        <div>
          <dt>{t("nav.habitations")}</dt>
          <dd>{translateDemoLabel(feature.habitation, t)}</dd>
        </div>
        <div>
          <dt>{t("dashboard.department")}</dt>
          <dd>{translateDemoLabel(feature.department, t)}</dd>
        </div>
        <div>
          <dt>{t("atlas.workStatus")}</dt>
          <dd>
            {feature.workStatus
              ? feature.workStatus === "Not applicable"
                ? t("demo.notApplicable")
                : t(`atlas.status.${feature.workStatus.toLowerCase()}`)
              : t("common.notProvided")}
          </dd>
        </div>
        {feature.kind === "habitation" ? (
          <>
            <div>
              <dt>{t("atlas.connectivitySignal")}</dt>
              <dd>
                {feature.suspectedNoRoad ? (
                  <Badge tone="amber">{t("atlas.suspectedSignal")}</Badge>
                ) : (
                  t("atlas.noSuspectedSignal")
                )}
              </dd>
            </div>
            <div>
              <dt>{t("atlas.nearestMotorableRoad")}</dt>
              <dd>
                {feature.nearestMotorableRoad
                  ? translateDemoLabel(feature.nearestMotorableRoad, t)
                  : t("common.notProvided")}
              </dd>
            </div>
            <div>
              <dt>{t("atlas.doliStatus")}</dt>
              <dd>
                {feature.doliStatus
                  ? translateDemoLabel(feature.doliStatus, t)
                  : t("common.unknown")}
              </dd>
            </div>
          </>
        ) : null}
      </dl>
    </aside>
  );
}

export function AtlasPage() {
  const { t } = useTranslation();
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["atlas", "demo"],
    queryFn: getAtlasData,
    staleTime: 30_000,
  });
  const [filters, setFilters] = useState(emptyAtlasFilters);
  const [view, setView] = useState<ViewMode>("map");
  const [selectedFeature, setSelectedFeature] = useState<AtlasProperties | null>(null);
  const [visibleLayers, setVisibleLayers] = useState<Record<AtlasKind, boolean>>({
    road: true,
    building: true,
    work: true,
    habitation: true,
    connectivity: true,
  });

  const features = data?.features ?? demoAtlasData.features;
  const filteredFeatures = useMemo(
    () => filterAtlasFeatures(features, filters),
    [features, filters],
  );
  const filteredMapFeatures = useMemo(
    () => filterAtlasFeatures(features, filters, new Set(layerOptions.map((layer) => layer.kind))),
    [features, filters],
  );
  const gramPanchayats = useMemo(() => demoGramPanchayats(filters.mandal), [filters.mandal]);
  const habitations = useMemo(
    () => demoHabitations(filters.gramPanchayat),
    [filters.gramPanchayat],
  );
  const departments = useMemo(
    () =>
      Array.from(
        new Set(demoAtlasData.features.map((feature) => feature.properties.department)),
      ).sort(),
    [],
  );
  const workStatuses = ["Ongoing", "Completed", "Delayed"];

  function updateFilter<K extends keyof typeof filters>(key: K, value: (typeof filters)[K]) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function handleExport(format: "csv" | "geojson") {
    if (format === "geojson") {
      exportFile(
        "asr-atlas-demo-features.geojson",
        JSON.stringify(
          {
            type: "FeatureCollection",
            features: filteredFeatures,
            metadata: {
              source: "DEVELOPMENT MOCK DATA",
              warning:
                "Synthetic coordinates and records. Not real Paderu geography or infrastructure data.",
            },
          },
          null,
          2,
        ),
        "application/geo+json",
      );
      return;
    }
    const header = [
      "id",
      "kind",
      "name",
      "mandal",
      "gramPanchayat",
      "habitation",
      "department",
      "workStatus",
      "suspectedNoRoad",
      "nearestMotorableRoad",
      "doliStatus",
    ];
    const csv = [
      header.join(","),
      ...filteredFeatures.map((feature) =>
        header
          .map((key) =>
            JSON.stringify(
              String(feature.properties[key as keyof typeof feature.properties] ?? ""),
            ),
          )
          .join(","),
      ),
    ].join("\r\n");
    exportFile("asr-atlas-demo-features.csv", csv, "text/csv;charset=utf-8");
  }

  if (isLoading) {
    return (
      <div className="atlas-loading">
        <LoadingSkeleton lines={6} />
        <p>{t("atlas.loadingDemo")}</p>
      </div>
    );
  }
  if (isError) {
    return (
      <ErrorState
        title={t("atlas.loadError")}
        description={error instanceof Error ? error.message : t("common.retry")}
        onRetry={() => void refetch()}
      />
    );
  }

  return (
    <section className="atlas-page" aria-labelledby="atlas-title">
      <header className="atlas-heading">
        <div>
          <p className="ds-eyebrow">{t("atlas.eyebrow")}</p>
          <h1 id="atlas-title">{t("atlas.title")}</h1>
          <p>{t("atlas.description")}</p>
        </div>
        <div className="atlas-heading__actions">
          <span className="atlas-demo-tag">{t("atlas.demoTag")}</span>
          <div className="atlas-view-switch" role="group" aria-label={t("atlas.view")}>
            <button type="button" aria-pressed={view === "map"} onClick={() => setView("map")}>
              {t("atlas.map")}
            </button>
            <button type="button" aria-pressed={view === "list"} onClick={() => setView("list")}>
              {t("atlas.list")}
            </button>
          </div>
          <select
            aria-label={t("atlas.exportDemo")}
            className="ds-select atlas-export"
            defaultValue=""
            onChange={(event) => {
              if (event.target.value === "csv" || event.target.value === "geojson")
                handleExport(event.target.value);
              event.target.value = "";
            }}
          >
            <option value="" disabled>
              {t("atlas.export")}
            </option>
            <option value="csv">{t("atlas.downloadCsv")}</option>
            <option value="geojson">{t("atlas.downloadGeoJson")}</option>
          </select>
        </div>
      </header>

      <div className="atlas-disclaimer" role="note">
        <strong>{t("atlas.schematicOnly")}</strong> {t("atlas.backendDisclaimer")}
      </div>

      <div className="atlas-filters" aria-label={t("atlas.mapFilters")}>
        <div className="atlas-filter atlas-filter--search">
          <label htmlFor="atlas-search">{t("atlas.searchLabel")}</label>
          <SearchInput
            id="atlas-search"
            label={t("atlas.searchLabel")}
            placeholder={t("atlas.searchPlaceholder")}
            value={filters.search}
            onChange={(event) => updateFilter("search", event.target.value)}
          />
        </div>
        <div className="atlas-filter">
          <label htmlFor="atlas-mandal">{t("dashboard.mandal")}</label>
          <select
            id="atlas-mandal"
            className="ds-select"
            value={filters.mandal}
            onChange={(event) =>
              setFilters((current) => ({
                ...current,
                mandal: event.target.value,
                gramPanchayat: "",
                habitation: "",
              }))
            }
          >
            <option value="">{t("atlas.allMandalsDemo")}</option>
            {demoMandals.map((mandal) => (
              <option key={mandal} value={mandal}>
                {translateDemoLabel(mandal, t)}
              </option>
            ))}
          </select>
        </div>
        <div className="atlas-filter">
          <label htmlFor="atlas-gp">{t("atlas.gramPanchayat")}</label>
          <select
            id="atlas-gp"
            className="ds-select"
            value={filters.gramPanchayat}
            onChange={(event) =>
              setFilters((current) => ({
                ...current,
                gramPanchayat: event.target.value,
                habitation: "",
              }))
            }
          >
            <option value="">{t("atlas.allGramPanchayatsDemo")}</option>
            {gramPanchayats.map((gp) => (
              <option key={gp} value={gp}>
                {translateDemoLabel(gp, t)}
              </option>
            ))}
          </select>
        </div>
        <div className="atlas-filter">
          <label htmlFor="atlas-habitation">{t("nav.habitations")}</label>
          <select
            id="atlas-habitation"
            className="ds-select"
            value={filters.habitation}
            onChange={(event) => updateFilter("habitation", event.target.value)}
          >
            <option value="">{t("atlas.allHabitationsDemo")}</option>
            {habitations.map((habitation) => (
              <option key={habitation} value={habitation}>
                {translateDemoLabel(habitation, t)}
              </option>
            ))}
          </select>
        </div>
        <div className="atlas-filter">
          <label htmlFor="atlas-department">{t("dashboard.department")}</label>
          <select
            id="atlas-department"
            className="ds-select"
            value={filters.department}
            onChange={(event) => updateFilter("department", event.target.value)}
          >
            <option value="">{t("atlas.allDepartments")}</option>
            {departments.map((department) => (
              <option key={department} value={department}>
                {translateDemoLabel(department, t)}
              </option>
            ))}
          </select>
        </div>
        <div className="atlas-filter">
          <label htmlFor="atlas-status">{t("atlas.workStatus")}</label>
          <select
            id="atlas-status"
            className="ds-select"
            value={filters.workStatus}
            onChange={(event) => updateFilter("workStatus", event.target.value)}
          >
            <option value="">{t("atlas.allWorkStatuses")}</option>
            {workStatuses.map((status) => (
              <option key={status} value={status}>
                {t(`atlas.status.${status.toLowerCase()}`)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {view === "map" ? (
        <div className="atlas-workspace">
          <div className="atlas-map-column">
            <div className="atlas-layer-bar" aria-label={t("atlas.mapLayers")}>
              <strong>{t("atlas.layers")}</strong>
              {layerOptions.map(({ kind, label }) => (
                <label key={kind} className="atlas-layer-toggle">
                  <input
                    type="checkbox"
                    checked={visibleLayers[kind]}
                    onChange={(event) =>
                      setVisibleLayers((current) => ({ ...current, [kind]: event.target.checked }))
                    }
                  />
                  {t(label)}
                </label>
              ))}
            </div>
            {filteredMapFeatures.length > 0 ? (
              <div className="atlas-map-frame">
                <DistrictMap
                  features={filteredMapFeatures}
                  visibleLayers={visibleLayers}
                  onFeatureSelect={setSelectedFeature}
                />
                <div className="atlas-map-caption">{t("atlas.mapCaption")}</div>
                <div className="atlas-legend" aria-label={t("atlas.legend")}>
                  <strong>{t("atlas.legend")}</strong>
                  <span>
                    <i className="legend-dot legend-dot--work" />
                    {t("atlas.workLocationDemo")}
                  </span>
                  <span>
                    <i className="legend-dot legend-dot--building" />
                    {t("atlas.buildingDemo")}
                  </span>
                  <span>
                    <i className="legend-dot legend-dot--habitation" />
                    {t("atlas.habitationDemo")}
                  </span>
                  <span>
                    <i className="legend-dot legend-dot--suspected" />
                    {t("atlas.suspectedNoRoad")}
                  </span>
                  <span>
                    <i className="legend-line" />
                    {t("atlas.roadSegmentDemo")}
                  </span>
                </div>
              </div>
            ) : (
              <div className="atlas-empty">
                <EmptyState
                  title={t("atlas.noMatchingMapFeatures")}
                  description={t("atlas.changeFiltersDemo")}
                  action={
                    <Button variant="secondary" onClick={() => setFilters(emptyAtlasFilters)}>
                      {t("atlas.clearFilters")}
                    </Button>
                  }
                />
              </div>
            )}
          </div>
          {selectedFeature ? (
            <FeatureDetails feature={selectedFeature} />
          ) : (
            <aside className="atlas-selection-hint">
              <strong>{t("atlas.featureDetails")}</strong>
              <p>{t("atlas.selectMarkerHint")}</p>
              <p>{t("atlas.mapControlHint")}</p>
            </aside>
          )}
        </div>
      ) : filteredFeatures.length > 0 ? (
        <div className="ds-card atlas-list-card">
          <DataTable<AtlasFeature>
            caption={t("atlas.filteredTable")}
            columns={mapRowColumns.map((column) => ({
              ...column,
              header: t(column.header),
              render: (feature) => {
                const value = feature.properties[column.key as keyof typeof feature.properties];
                if (column.key === "kind") return t(`atlas.kind.${String(value)}`);
                if (column.key === "workStatus" && value) {
                  const status = t(`atlas.status.${String(value).toLowerCase()}`);
                  return value === "Delayed" ? <Badge tone="amber">{status}</Badge> : status;
                }
                return value === undefined || value === null
                  ? ""
                  : translateDemoLabel(String(value), t);
              },
            }))}
            rows={filteredFeatures}
            empty={t("atlas.noMatchingMockFeatures")}
          />
        </div>
      ) : (
        <div className="atlas-empty">
          <EmptyState
            title={t("atlas.noMatchingRecords")}
            description={t("atlas.changeFilters")}
            action={
              <Button variant="secondary" onClick={() => setFilters(emptyAtlasFilters)}>
                {t("atlas.clearFilters")}
              </Button>
            }
          />
        </div>
      )}

      <p className="atlas-result-count" aria-live="polite">
        {t("atlas.showingFeatures", { count: filteredFeatures.length })}
      </p>
    </section>
  );
}
