import { lazy, Suspense, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  Badge,
  Button,
  DashboardCard,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  StatCard,
} from "@asr-atlas/shared-ui";
import { useDashboardData } from "./useDashboardData";
import { translateDemoLabel } from "@asr-atlas/i18n";
import { demoMandals, type DemoWork } from "./demoData";
import { demoAtlasData, type AtlasKind } from "../atlas/atlasData";
import "maplibre-gl/dist/maplibre-gl.css";
import "../atlas/atlas.css";

const DashboardMap = lazy(() =>
  import("../atlas/DistrictMap").then((module) => ({ default: module.DistrictMap })),
);

function StatusChart({ works }: { works: DemoWork[] }) {
  const { t } = useTranslation();
  const counts = [
    {
      label: t("status.ongoing"),
      count: works.filter((work) => work.status === "Ongoing").length,
      color: "green",
    },
    {
      label: t("status.completed"),
      count: works.filter((work) => work.status === "Completed").length,
      color: "blue",
    },
    {
      label: t("status.delayed"),
      count: works.filter((work) => work.status === "Delayed").length,
      color: "amber",
    },
  ];
  const total = Math.max(works.length, 1);
  return (
    <div
      className="dash-status-chart"
      role="img"
      aria-label={t("dashboard.statusAria", {
        summary: counts.map(({ label, count }) => `${label} ${count}`).join(", "),
      })}
    >
      {counts.map(({ label, count, color }) => (
        <div className="dash-status-row" key={label}>
          <div className="dash-status-row__label">
            <span>{label}</span>
            <strong>{count}</strong>
          </div>
          <div className="dash-bar-track">
            <span
              className={`dash-bar dash-bar--${color}`}
              style={{ width: `${(count / total) * 100}%` }}
            />
          </div>
        </div>
      ))}
      <p className="dash-chart-note">{t("dashboard.distributionDemo")}</p>
    </div>
  );
}

function ProgressChart({ works }: { works: DemoWork[] }) {
  const { t } = useTranslation();
  const data = works.slice(0, 8);
  return (
    <div className="dash-progress-chart" role="img" aria-label={t("dashboard.progressAria")}>
      {data.map((work) => (
        <div className="dash-progress-item" key={work.id}>
          <div className="dash-progress-item__label">
            <span>{work.id}</span>
            <strong>{work.progress}%</strong>
          </div>
          <div className="dash-bar-track">
            <span className="dash-bar dash-bar--blue" style={{ width: `${work.progress}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

function SummaryBars({
  items,
  label,
}: {
  items: Array<{ label: string; value: number }>;
  label: string;
}) {
  const { t } = useTranslation();
  const max = Math.max(...items.map((item) => item.value), 1);
  return (
    <div className="dash-summary-bars" role="img" aria-label={label}>
      {items.map((item) => (
        <div className="dash-summary-bars__item" key={item.label}>
          <div>
            <span>{translateDemoLabel(item.label, t)}</span>
            <strong>{item.value}</strong>
          </div>
          <div className="dash-bar-track">
            <span
              className="dash-bar dash-bar--green"
              style={{ width: `${(item.value / max) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function MetricIcon({ kind }: { kind: "locations" | "roads" | "buildings" | "works" }) {
  const paths = {
    locations: "M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6",
    roads: "M7 3 4 21m13-18 3 18M12 5v3m0 4v3m0 4v2",
    buildings: "M4 21V5l8-2v18m0-12h8v12M2 21h20",
    works: "M4 7h16v14H4zM8 7V4h8v3M8 12h8m-8 4h5",
  } satisfies Record<string, string>;
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
      <path d={paths[kind]} />
    </svg>
  );
}

export function DashboardHome() {
  const { t } = useTranslation();
  const { data, isLoading, isError, error, refetch } = useDashboardData();
  const navigate = useNavigate();
  const summaries = useMemo(() => {
    if (!data) return null;
    const groupCount = (key: "mandal" | "department" | "grant") => {
      const grouped = new Map<string, number>();
      for (const work of data.works) grouped.set(work[key], (grouped.get(work[key]) ?? 0) + 1);
      return Array.from(grouped, ([label, value]) => ({ label, value })).sort(
        (a, b) => b.value - a.value,
      );
    };
    return {
      mandals: groupCount("mandal"),
      departments: groupCount("department"),
      grants: groupCount("grant"),
    };
  }, [data]);

  if (isLoading)
    return (
      <div className="dash-loading">
        <LoadingSkeleton lines={7} />
        <p>{t("dashboard.loading")}</p>
      </div>
    );
  if (isError)
    return (
      <ErrorState
        title={t("dashboard.loadError")}
        description={error instanceof Error ? t(error.message) : t("common.retry")}
        onRetry={() => void refetch()}
      />
    );
  if (!data || data.works.length === 0)
    return (
      <EmptyState title={t("dashboard.emptyTitle")} description={t("dashboard.emptyDescription")} />
    );
  if (!summaries) return null;

  const works = data.works;
  const pendingInspectionWorks = works.filter((work) => work.inspectionPending).slice(0, 4);
  const counts = {
    total: works.length,
    completed: works.filter((work) => work.status === "Completed").length,
    pendingWorks: works.filter((work) => work.status !== "Completed").length,
  };
  const atlasFeatures = demoAtlasData.features;
  const countAtlasKind = (kind: AtlasKind) =>
    atlasFeatures.filter((feature) => feature.properties.kind === kind).length;
  const countDistinctAtlasValues = (key: "gramPanchayat" | "habitation") =>
    new Set(atlasFeatures.map((feature) => feature.properties[key])).size;
  const atlasLayers = {
    road: true,
    building: true,
    work: true,
    habitation: true,
    connectivity: true,
    source: false,
  };

  return (
    <section className="dashboard-home" aria-labelledby="dashboard-title">
      <div className="ds-page-heading">
        <div>
          <p className="ds-eyebrow">{t("dashboard.eyebrow")}</p>
          <h1 id="dashboard-title">{t("dashboard.title")}</h1>
          <p>{t("dashboard.description")}</p>
        </div>
        <Button onClick={() => navigate("/atlas")}>{t("dashboard.openAtlas")}</Button>
      </div>

      <div className="dash-demo-banner" role="note">
        {t("dashboard.demoBanner")}
      </div>

      <section
        className="ds-stat-grid dash-stat-grid"
        aria-label={t("dashboard.infrastructureSummary")}
      >
        <StatCard
          label={t("dashboard.totalMandals")}
          value={String(demoMandals.length)}
          detail={t("dashboard.demoRecords")}
          tone="blue"
          icon={<MetricIcon kind="locations" />}
        />
        <StatCard
          label={t("dashboard.totalGramPanchayats")}
          value={String(countDistinctAtlasValues("gramPanchayat"))}
          detail={t("dashboard.demoRecords")}
          tone="green"
          icon={<MetricIcon kind="locations" />}
        />
        <StatCard
          label={t("dashboard.totalHabitations")}
          value={String(countDistinctAtlasValues("habitation"))}
          detail={t("dashboard.demoRecords")}
          tone="blue"
          icon={<MetricIcon kind="locations" />}
        />
        <StatCard
          label={t("dashboard.totalRoads")}
          value={String(countAtlasKind("road"))}
          detail={t("dashboard.demoRecords")}
          tone="amber"
          icon={<MetricIcon kind="roads" />}
        />
        <StatCard
          label={t("dashboard.totalBuildings")}
          value={String(countAtlasKind("building"))}
          detail={t("dashboard.demoRecords")}
          tone="green"
          icon={<MetricIcon kind="buildings" />}
        />
        <StatCard
          label={t("dashboard.totalWorks")}
          value={String(counts.total)}
          detail={t("dashboard.demoRecords")}
          tone="blue"
          icon={<MetricIcon kind="works" />}
        />
        <StatCard
          label={t("dashboard.completedWorks")}
          value={String(counts.completed)}
          detail={t("dashboard.demoRecords")}
          tone="blue"
          icon={<MetricIcon kind="works" />}
        />
        <StatCard
          label={t("dashboard.pendingWorks")}
          value={String(counts.pendingWorks)}
          detail={t("dashboard.demoRecords")}
          tone="amber"
          icon={<MetricIcon kind="works" />}
        />
      </section>

      <div className="dash-chart-grid">
        <DashboardCard
          title={t("dashboard.infrastructureStatus")}
          subtitle={t("dashboard.ongoingCompletedDelayed")}
        >
          <StatusChart works={works} />
        </DashboardCard>
        <DashboardCard
          title={t("dashboard.workProgress")}
          subtitle={t("dashboard.illustrativeProgress")}
        >
          <ProgressChart works={works} />
        </DashboardCard>
      </div>

      <div className="dash-summary-grid">
        <DashboardCard title={t("dashboard.mandalSummary")} subtitle={t("dashboard.mandalMock")}>
          <SummaryBars
            items={summaries.mandals.slice(0, 6)}
            label={t("dashboard.mandalDevelopment")}
          />
        </DashboardCard>
        <DashboardCard
          title={t("dashboard.departmentSummary")}
          subtitle={t("dashboard.demoLabels")}
        >
          <SummaryBars items={summaries.departments} label={t("dashboard.departmentSummary")} />
        </DashboardCard>
        <DashboardCard
          title={t("dashboard.grantSummary")}
          subtitle={t("dashboard.noFinancialValues")}
        >
          <SummaryBars items={summaries.grants} label={t("dashboard.grantSummary")} />
        </DashboardCard>
      </div>

      <DashboardCard
        title={t("dashboard.mapPreviewTitle")}
        subtitle={t("dashboard.mapPreviewDescription")}
        action={
          <Button variant="secondary" onClick={() => navigate("/atlas")}>
            {t("dashboard.openAtlas")}
          </Button>
        }
        className="dash-map-card"
      >
        <div className="dash-map-preview">
          <Suspense fallback={<LoadingSkeleton lines={4} />}>
            <DashboardMap
              features={atlasFeatures}
              visibleLayers={atlasLayers}
              onFeatureSelect={(feature) => {
                if (feature) navigate("/atlas");
              }}
            />
          </Suspense>
          <span className="dash-map-preview__label">{t("atlas.mapCaption")}</span>
        </div>
      </DashboardCard>

      <DashboardCard title={t("dashboard.recentActivity")} subtitle={t("dashboard.generatedFeed")}>
        <div className="dash-activity-list">
          {data.activities.map((activity) => (
            <article className="dash-activity" key={activity.id}>
              <span
                className={`dash-activity__marker dash-activity__marker--${activity.tone}`}
                aria-hidden="true"
              />
              <div>
                <strong>{translateDemoLabel(activity.label, t)}</strong>
                <span>{translateDemoLabel(activity.location, t)}</span>
              </div>
              <time>{translateDemoLabel(activity.time, t)}</time>
            </article>
          ))}
        </div>
      </DashboardCard>

      <DashboardCard
        title={t("dashboard.pendingInspections")}
        subtitle={t("inspections.pendingDescription")}
      >
        <DataTable
          caption={t("dashboard.pendingInspections")}
          columns={[
            { key: "id", header: t("dashboard.reference") },
            {
              key: "name",
              header: t("dashboard.work"),
              render: (work) => translateDemoLabel(work.name, t),
            },
            {
              key: "mandal",
              header: t("dashboard.mandal"),
              render: (work) => translateDemoLabel(work.mandal, t),
            },
            {
              key: "inspectionPending",
              header: t("dashboard.status"),
              render: () => <Badge tone="amber">{t("inspections.pendingStatus")}</Badge>,
            },
          ]}
          rows={pendingInspectionWorks}
        />
      </DashboardCard>

      <div className="dash-recent-works">
        <DashboardCard title={t("dashboard.recentWorks")} subtitle={t("dashboard.sampleRows")}>
          <DataTable
            caption={t("dashboard.recentWorks")}
            columns={[
              { key: "id", header: t("dashboard.reference") },
              {
                key: "name",
                header: t("dashboard.work"),
                render: (work) => translateDemoLabel(work.name, t),
              },
              {
                key: "mandal",
                header: t("dashboard.mandal"),
                render: (work) => translateDemoLabel(work.mandal, t),
              },
              {
                key: "department",
                header: t("dashboard.department"),
                render: (work) => translateDemoLabel(work.department, t),
              },
              {
                key: "status",
                header: t("dashboard.status"),
                render: (work) => (
                  <Badge
                    tone={
                      work.status === "Delayed"
                        ? "amber"
                        : work.status === "Completed"
                          ? "green"
                          : "blue"
                    }
                  >
                    {t(`status.${work.status.toLowerCase()}`)}
                  </Badge>
                ),
              },
            ]}
            rows={works.slice(0, 5)}
          />
        </DashboardCard>
      </div>
    </section>
  );
}
