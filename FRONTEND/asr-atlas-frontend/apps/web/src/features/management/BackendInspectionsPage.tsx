import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  Badge,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  Pagination,
} from "@asr-atlas/shared-ui";
import {
  getInspectionPage,
  type InspectionImageRecord,
  type InspectionRecord,
} from "../../api/inspections";

const pageSize = 50;

function formatTimestamp(value: string | null, notProvided: string): string {
  if (!value) return notProvided;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function InspectionDetails({ inspection }: { inspection: InspectionRecord }) {
  const { t } = useTranslation();
  const notProvided = t("common.notProvided");
  const fields: Array<[string, string]> = [
    [t("management.inspectionUuid"), inspection.inspection_uuid],
    [t("management.workDetails"), inspection.work_id],
    [t("management.inspectorId"), inspection.inspector_user_id],
    [t("management.deviceId"), inspection.device_uuid ?? notProvided],
    [t("management.deviceCapturedAt"), formatTimestamp(inspection.device_timestamp, notProvided)],
    [t("management.serverReceivedAt"), formatTimestamp(inspection.server_receipt_at, notProvided)],
    [t("management.captureSource"), inspection.source],
    [t("management.syncStatus"), inspection.sync_status],
    [
      t("management.conflictDetected"),
      t(inspection.conflict_detected ? "common.yes" : "common.no"),
    ],
    [
      t("management.gpsAccuracy"),
      inspection.gps_accuracy_meters === null ? notProvided : `${inspection.gps_accuracy_meters} m`,
    ],
    [
      t("management.visibleProgressReport"),
      inspection.visible_progress === null
        ? notProvided
        : t(inspection.visible_progress ? "common.yes" : "common.no"),
    ],
  ];

  return (
    <div className="review-detail">
      <dl className="management-detail-grid">
        {fields.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>
              {label === t("management.workDetails") ? (
                <Link to={`/works/${value}`}>{value}</Link>
              ) : (
                value
              )}
            </dd>
          </div>
        ))}
        <div className="management-detail-grid__wide">
          <dt>{t("management.fieldRemarks")}</dt>
          <dd>{inspection.remarks || notProvided}</dd>
        </div>
        {inspection.no_visible_progress_reason ? (
          <div className="management-detail-grid__wide">
            <dt>{t("management.noProgressReason")}</dt>
            <dd>{inspection.no_visible_progress_reason}</dd>
          </div>
        ) : null}
        {inspection.sync_error ? (
          <div className="management-detail-grid__wide">
            <dt>{t("management.syncError")}</dt>
            <dd>{inspection.sync_error}</dd>
          </div>
        ) : null}
      </dl>

      <section className="review-detail__section">
        <h3>{t("management.inspectionImages")}</h3>
        <p className="management-detail-note">{t("management.inspectionImagesUnavailable")}</p>
        <DataTable<InspectionImageRecord>
          caption={t("management.inspectionImages")}
          columns={[
            { key: "image_role", header: t("management.imageRole") },
            {
              key: "original_filename",
              header: t("management.originalFilename"),
              render: (image) => image.original_filename || notProvided,
            },
            {
              key: "image_mime_type",
              header: t("management.imageType"),
              render: (image) => image.image_mime_type || notProvided,
            },
            {
              key: "image_size_bytes",
              header: t("management.imageSize"),
              render: (image) =>
                image.image_size_bytes === null
                  ? notProvided
                  : `${image.image_size_bytes.toLocaleString()} bytes`,
            },
            {
              key: "captured_at",
              header: t("management.deviceCapturedAt"),
              render: (image) => formatTimestamp(image.captured_at, notProvided),
            },
          ]}
          rows={inspection.images}
          empty={t("management.noInspectionImages")}
        />
      </section>
    </div>
  );
}

export function BackendInspectionsPage() {
  const { t } = useTranslation();
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["backend-inspections", page],
    queryFn: ({ signal }) => getInspectionPage(page, pageSize, signal),
  });
  const [selected, setSelected] = useState<InspectionRecord | null>(null);

  if (query.isPending) return <LoadingSkeleton lines={6} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("nav.inspections")}
        description={query.error instanceof Error ? query.error.message : t("common.error")}
        onRetry={() => void query.refetch()}
      />
    );
  }

  const data = query.data;
  const columns = [
    {
      key: "inspection_uuid",
      header: t("management.inspectionUuid"),
      render: (inspection: InspectionRecord) => (
        <button
          className="management-record-link review-detail-button"
          type="button"
          onClick={() => setSelected(inspection)}
        >
          {inspection.inspection_uuid}
        </button>
      ),
    },
    {
      key: "work_id",
      header: t("dashboard.work"),
      render: (inspection: InspectionRecord) => (
        <Link to={`/works/${inspection.work_id}`}>{inspection.work_id}</Link>
      ),
    },
    {
      key: "device_timestamp",
      header: t("management.deviceCapturedAt"),
      render: (inspection: InspectionRecord) =>
        formatTimestamp(inspection.device_timestamp, t("common.notProvided")),
    },
    {
      key: "sync_status",
      header: t("management.syncStatus"),
      render: (inspection: InspectionRecord) => <Badge>{inspection.sync_status}</Badge>,
    },
    {
      key: "images",
      header: t("management.inspectionImages"),
      render: (inspection: InspectionRecord) => inspection.images.length,
    },
    {
      key: "actions",
      header: t("common.actions"),
      render: (inspection: InspectionRecord) => (
        <button
          className="ds-button ds-button--ghost"
          type="button"
          onClick={() => setSelected(inspection)}
        >
          {t("common.view")}
        </button>
      ),
    },
  ];

  return (
    <section className="management-page">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">{t("management.backendRecords")}</p>
          <h1>{t("nav.inspections")}</h1>
          <p className="management-heading__description">
            {t("management.backendInspectionDescription")}
          </p>
        </div>
      </header>
      <section className="ds-card management-card">
        {data.total === 0 ? (
          <EmptyState
            title={t("management.noBackendInspections")}
            description={t("management.noBackendInspectionsDescription")}
          />
        ) : (
          <>
            <div className="management-result-count" aria-live="polite">
              {t("management.resultCount", {
                count: data.total,
                unit: t(data.total === 1 ? "common.record" : "common.records"),
              })}
            </div>
            <DataTable<InspectionRecord>
              caption={t("nav.inspections")}
              columns={columns}
              rows={data.items}
              empty={t("management.noBackendInspections")}
            />
            <Pagination
              page={page}
              totalPages={Math.max(1, Math.ceil(data.total / pageSize))}
              onPageChange={setPage}
            />
          </>
        )}
      </section>
      <Modal
        open={Boolean(selected)}
        title={t("management.inspectionDetails")}
        description={selected?.inspection_uuid ?? ""}
        onClose={() => setSelected(null)}
      >
        {selected ? <InspectionDetails inspection={selected} /> : null}
      </Modal>
    </section>
  );
}
