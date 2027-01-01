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
import { demoDataEnabled } from "../../api/runtime";
import { getOfficialAtlasData } from "../../api/gis";
import { demoMandals } from "../dashboard/demoData";
import {
  demoAtlasData,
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
  { kind: "source", label: "atlas.sourceRecords" },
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
  const sourceFields = Object.entries(feature.sourceDetails ?? {});
  return (
    <aside className="atlas-details" aria-label={t("atlas.selectedDetails")}>
      <div className="atlas-details__header">
        <div>
          <span className="atlas-details__eyebrow">
            {feature.sourceGroup ? t("atlas.sourceRecordDetails") : t("atlas.mockDetails")}
          </span>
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
                  <Badge tone="amber">
                    {demoDataEnabled ? t("atlas.suspectedSignal") : t("atlas.needsFieldCheck")}
                  </Badge>
                ) : (
                  t(demoDataEnabled ? "atlas.noSuspectedSignal" : "common.notProvided")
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
        {feature.sourceGroup ? (
          <>
            <div>
              <dt>{t("atlas.sourceFile")}</dt>
              <dd>{feature.sourceFilename}</dd>
            </div>
            <div>
              <dt>{t("atlas.sourceLayer")}</dt>
              <dd>{feature.sourceLayer}</dd>
            </div>
            {feature.sourcePath ? (
              <div>
                <dt>{t("atlas.sourcePath")}</dt>
                <dd>{feature.sourcePath}</dd>
              </div>
            ) : null}
            {feature.needsFieldVerification ? (
              <div>
                <dt>{t("atlas.dataQuality")}</dt>
                <dd>{t("atlas.needsFieldCheck")}</dd>
              </div>
            ) : null}
            {sourceFields.map(([key, value]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{typeof value === "string" ? value : JSON.stringify(value)}</dd>
              </div>
            ))}
          </>
        ) : null}
      </dl>
    </aside>
  );
}

export function AtlasPage() {
  const { t } = useTranslation();
  const [filters, setFilters] = useState(emptyAtlasFilters);
  const [view, setView] = useState<ViewMode>("map");
  const [atlasRevision, setAtlasRevision] = useState<"atlas_original" | "atlas_alternate">(
    "atlas_original",
  );
  const [selectedFeature, setSelectedFeature] = useState<AtlasProperties | null>(null);
  const [visibleLayers, setVisibleLayers] = useState<Record<AtlasKind, boolean>>({
    road: true,
    building: true,
    work: true,
    habitation: true,
    connectivity: true,
    source: true,
  });
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["atlas", demoDataEnabled ? "demo" : "official", atlasRevision],
    queryFn: ({ signal }) =>
      demoDataEnabled ? getAtlasData() : getOfficialAtlasData(signal, atlasRevision),
    staleTime: 30_000,
  });

  const features = data?.features ?? demoAtlasData.features;
  const filteredFeatures = useMemo(
    () => filterAtlasFeatures(features, filters),
    [features, filters],
  );
  const filteredMapFeatures = useMemo(
    () =>
      filterAtlasFeatures(
        features.filter(
          (feature) => feature.geometry !== null && !feature.properties.outsideDistrictBoundaries,
        ),
        filters,
        new Set(
          (demoDataEnabled
            ? layerOptions
            : [
                { kind: "road" as const },
                { kind: "habitation" as const },
                { kind: "source" as const },
              ]
          ).map((layer) => layer.kind),
        ),
      ),
    [features, filters],
  );
  const mandals = useMemo(
    () =>
      demoDataEnabled
        ? demoMandals
        : Array.from(
            new Set(features.map((feature) => feature.properties.mandal).filter(Boolean)),
          ).sort(),
    [features],
  );
  const gramPanchayats = useMemo(
    () =>
      Array.from(
        new Set(
          features
            .filter(
              (feature) =>
                (!filters.mandal || feature.properties.mandal === filters.mandal) &&
                feature.properties.gramPanchayat,
            )
            .map((feature) => feature.properties.gramPanchayat),
        ),
      ).sort(),
    [features, filters.mandal],
  );
  const habitations = useMemo(
    () =>
      Array.from(
        new Set(
          features
            .filter(
              (feature) =>
                (!filters.gramPanchayat ||
                  feature.properties.gramPanchayat === filters.gramPanchayat) &&
                feature.properties.habitation,
            )
            .map((feature) => feature.properties.habitation),
        ),
      ).sort(),
    [features, filters.gramPanchayat],
  );
  const departments = useMemo(
    () =>
      Array.from(
        new Set(features.map((feature) => feature.properties.department).filter(Boolean)),
      ).sort(),
    [features],
  );
  const workStatuses = demoDataEnabled ? ["Ongoing", "Completed", "Delayed"] : [];
  const visibleLayerOptions = demoDataEnabled
    ? layerOptions
    : [
        { kind: "road" as const, label: "nav.roads" },
        { kind: "habitation" as const, label: "nav.habitations" },
        { kind: "source" as const, label: "atlas.sourceRecords" },
      ];

  function updateFilter<K extends keyof typeof filters>(key: K, value: (typeof filters)[K]) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function handleExport(format: "csv" | "geojson") {
    if (format === "geojson") {
      exportFile(
        `asr-atlas-${demoDataEnabled ? "demo" : "official"}-features.geojson`,
        JSON.stringify(
          {
            type: "FeatureCollection",
            features: filteredFeatures,
            metadata: {
              source: demoDataEnabled
                ? "DEVELOPMENT MOCK DATA"
                : "Imported ASR source KML and workbook records",
              warning: demoDataEnabled
                ? "Synthetic coordinates and records. Not real Paderu geography or infrastructure data."
                : "Source attributes are preserved; records flagged for field verification are not confirmed facts.",
            },
          },
          null,
          2,
        ),
        "application/geo+json",
      );
      return;
    }
    const fixedHeader = [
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
      "sourceGroup",
      "sourceLayer",
      "sourceFilename",
      "sourcePath",
      "needsFieldVerification",
    ];
    const sourceHeaders = Array.from(
      new Set(
        filteredFeatures.flatMap((feature) => Object.keys(feature.properties.sourceDetails ?? {})),
      ),
    );
    const header = [...fixedHeader, ...sourceHeaders];
    const csvValue = (value: unknown) =>
      JSON.stringify(
        value !== null && typeof value === "object" ? JSON.stringify(value) : String(value ?? ""),
      );
    const csv = [
      header.join(","),
      ...filteredFeatures.map((feature) =>
        header
          .map((key) =>
            csvValue(
              key in feature.properties
                ? feature.properties[key as keyof typeof feature.properties]
                : feature.properties.sourceDetails?.[key],
            ),
          )
          .join(","),
      ),
    ].join("\r\n");
    exportFile(
      `asr-atlas-${demoDataEnabled ? "demo" : "official"}-features.csv`,
      csv,
      "text/csv;charset=utf-8",
    );
  }

  if (isLoading) {
    return (
      <div className="atlas-loading">
        <LoadingSkeleton lines={6} />
        <p>{t(demoDataEnabled ? "atlas.loadingDemo" : "atlas.loadingOfficial")}</p>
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
          <p className="ds-eyebrow">
            {t(demoDataEnabled ? "atlas.eyebrow" : "atlas.officialEyebrow")}
          </p>
          <h1 id="atlas-title">{t("atlas.title")}</h1>
          <p>{t(demoDataEnabled ? "atlas.description" : "atlas.officialDescription")}</p>
        </div>
        <div className="atlas-heading__actions">
          <span className="atlas-demo-tag">
            {t(demoDataEnabled ? "atlas.demoTag" : "atlas.officialTag")}
          </span>
          <div className="atlas-view-switch" role="group" aria-label={t("atlas.view")}>
            <button type="button" aria-pressed={view === "map"} onClick={() => setView("map")}>
              {t("atlas.map")}
            </button>
            <button type="button" aria-pressed={view === "list"} onClick={() => setView("list")}>
              {t("atlas.list")}
            </button>
          </div>
          <select
            aria-label={t(demoDataEnabled ? "atlas.exportDemo" : "atlas.exportOfficial")}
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
          {!demoDataEnabled ? (
            <select
              aria-label={t("atlas.sourceRevision")}
              className="ds-select atlas-export"
              value={atlasRevision}
              onChange={(event) =>
                setAtlasRevision(
                  event.target.value === "atlas_alternate" ? "atlas_alternate" : "atlas_original",
                )
              }
            >
              <option value="atlas_original">{t("atlas.atlasOriginal")}</option>
              <option value="atlas_alternate">{t("atlas.atlasAlternate")}</option>
            </select>
          ) : null}
        </div>
      </header>

      <div className="atlas-disclaimer" role="note">
        <strong>
          {t(demoDataEnabled ? "atlas.schematicOnly" : "atlas.officialDisclaimerTitle")}
        </strong>{" "}
        {t(demoDataEnabled ? "atlas.backendDisclaimer" : "atlas.officialDisclaimer")}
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
            <option value="">
              {t(demoDataEnabled ? "atlas.allMandalsDemo" : "atlas.allMandals")}
            </option>
            {mandals.map((mandal) => (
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
            <option value="">
              {t(demoDataEnabled ? "atlas.allGramPanchayatsDemo" : "atlas.allGramPanchayats")}
            </option>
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
            <option value="">
              {t(demoDataEnabled ? "atlas.allHabitationsDemo" : "atlas.allHabitations")}
            </option>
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
        {demoDataEnabled ? (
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
        ) : null}
      </div>

      {view === "map" ? (
        <div className="atlas-workspace">
          <div className="atlas-map-column">
            <div className="atlas-layer-bar" aria-label={t("atlas.mapLayers")}>
              <strong>{t("atlas.layers")}</strong>
              {visibleLayerOptions.map(({ kind, label }) => (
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
                <div className="atlas-map-caption">
                  {t(demoDataEnabled ? "atlas.mapCaption" : "atlas.mapCaptionOfficial")}
                </div>
                <div className="atlas-legend" aria-label={t("atlas.legend")}>
                  <strong>{t("atlas.legend")}</strong>
                  {demoDataEnabled ? (
                    <>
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
                    </>
                  ) : (
                    <span>
                      <i className="legend-dot legend-dot--source" />
                      {t("atlas.sourceRecords")}
                    </span>
                  )}
                </div>
              </div>
            ) : (
              <div className="atlas-empty">
                <EmptyState
                  title={t("atlas.noMatchingMapFeatures")}
                  description={t(
                    demoDataEnabled ? "atlas.changeFiltersDemo" : "atlas.changeFilters",
                  )}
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
              <p>
                {t(demoDataEnabled ? "atlas.selectMarkerHint" : "atlas.selectOfficialFeatureHint")}
              </p>
              <p>{t("atlas.mapControlHint")}</p>
            </aside>
          )}
        </div>
      ) : filteredFeatures.length > 0 ? (
        <div className="ds-card atlas-list-card">
          <DataTable<AtlasFeature>
            caption={t(demoDataEnabled ? "atlas.filteredTable" : "atlas.filteredOfficialTable")}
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
            empty={t(demoDataEnabled ? "atlas.noMatchingMockFeatures" : "atlas.noMatchingRecords")}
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
        {t(demoDataEnabled ? "atlas.showingFeatures" : "atlas.showingOfficialFeatures", {
          count: filteredFeatures.length,
        })}
      </p>
    </section>
  );
}
