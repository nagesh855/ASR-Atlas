import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router-dom";
import { z } from "zod";
import { translateDemoLabel } from "@asr-atlas/i18n";
import { demoDataEnabled } from "../../api/runtime";
import { BackendReviewQueue } from "./BackendReviewQueue";
import { BackendInspectionsPage } from "./BackendInspectionsPage";
import {
  Badge,
  Button,
  ConfirmDialog,
  DataTable,
  EmptyState,
  ErrorState,
  FormField,
  Input,
  LoadingSkeleton,
  Modal,
  Pagination,
  SearchInput,
  Select,
  useToast,
} from "@asr-atlas/shared-ui";
import { useAuth } from "../../auth/AuthContext";
import { demoDashboardData } from "../dashboard/demoData";
import { BackendWorkDetailPage, BackendWorksPage } from "./BackendWorkPages";
import {
  filterAndPaginateRecords,
  mockManagementApi,
  type ManagedRecord,
  type RecordInput,
  type ResourceId,
} from "./mockManagementApi";
import { resourceConfig } from "./resourceConfig";
import "./management.css";
export { resourceConfig } from "./resourceConfig";

const recordSchema = z.object({
  name: z.string().trim().min(3, "validation.nameMin"),
  category: z.string().trim().min(2, "validation.categoryRequired"),
});

type RecordFormValues = z.infer<typeof recordSchema>;
const EMPTY_RECORDS: ManagedRecord[] = [];

function RecordForm({
  resource,
  record,
  isSaving,
  onSubmit,
  onCancel,
}: {
  resource: ResourceId;
  record?: ManagedRecord;
  isSaving: boolean;
  onSubmit: (values: RecordInput) => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RecordFormValues>({
    resolver: zodResolver(recordSchema),
    defaultValues: { name: record?.name ?? "", category: record?.category ?? "" },
  });
  const config = resourceConfig[resource];

  return (
    <form
      className="ds-form-grid management-form"
      noValidate
      onSubmit={handleSubmit((values) => onSubmit(values))}
    >
      <p className="management-form__notice">{t("management.formNotice")}</p>
      <FormField
        label={t("management.name", { item: t(config.singular) })}
        htmlFor="record-name"
        error={errors.name?.message ? t(errors.name.message) : undefined}
      >
        <Input
          id="record-name"
          placeholder={t("management.enterName", { item: t(config.singular) })}
          aria-invalid={Boolean(errors.name)}
          aria-describedby={errors.name ? "record-name-error" : undefined}
          {...register("name")}
        />
      </FormField>
      <FormField
        label={t("management.categoryType")}
        htmlFor="record-category"
        error={errors.category?.message ? t(errors.category.message) : undefined}
      >
        <Input
          id="record-category"
          placeholder={t("management.enterCategory")}
          aria-invalid={Boolean(errors.category)}
          {...register("category")}
        />
      </FormField>
      <div className="ds-modal__actions">
        <Button type="button" variant="secondary" onClick={onCancel}>
          {t("common.cancel")}
        </Button>
        <Button type="submit" disabled={isSaving}>
          {t(
            isSaving
              ? "management.saving"
              : record
                ? "management.saveChanges"
                : "management.create",
          )}
        </Button>
      </div>
    </form>
  );
}

function getBadgeTone(status: string): "neutral" | "blue" | "green" | "amber" | "red" {
  if (status.includes("Completed") || status.includes("Approved")) return "green";
  if (status.includes("Delayed") || status.includes("Changes requested")) return "amber";
  if (status.includes("Ongoing") || status.includes("Pending")) return "blue";
  return "neutral";
}

export function ManagementPage({ resource }: { resource: ResourceId }) {
  return !demoDataEnabled && resource === "works" ? (
    <BackendWorksPage />
  ) : (
    <DemoManagementPage resource={resource} />
  );
}

function DemoManagementPage({ resource }: { resource: ResourceId }) {
  const { t } = useTranslation();
  const { hasPermission } = useAuth();
  const config = resourceConfig[resource];
  const canManage = hasPermission(config.managePermission);
  const queryClient = useQueryClient();
  const notify = useToast();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [status, setStatus] = useState("all");
  const [page, setPage] = useState(1);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<ManagedRecord | undefined>();
  const [detail, setDetail] = useState<ManagedRecord | undefined>();
  const [deleting, setDeleting] = useState<ManagedRecord | undefined>();

  const recordsQuery = useQuery({
    queryKey: ["management", resource],
    queryFn: () => mockManagementApi.list(resource),
  });
  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["management", resource] });
  const createMutation = useMutation({
    mutationFn: (input: RecordInput) => mockManagementApi.create(resource, input),
    onSuccess: () => {
      void invalidate();
      setFormOpen(false);
      notify(t("management.created"), "success");
    },
    onError: () => notify(t("management.createFailed"), "error"),
  });
  const updateMutation = useMutation({
    mutationFn: ({ id, input }: { id: string; input: RecordInput }) =>
      mockManagementApi.update(resource, id, input),
    onSuccess: () => {
      void invalidate();
      setEditing(undefined);
      notify(t("management.updated"), "success");
    },
    onError: () => notify(t("management.updateFailed"), "error"),
  });
  const deleteMutation = useMutation({
    mutationFn: (id: string) => mockManagementApi.remove(resource, id),
    onSuccess: () => {
      void invalidate();
      setDeleting(undefined);
      notify(t("management.removed"), "success");
    },
    onError: () => notify(t("management.removeFailed"), "error"),
  });

  const records = recordsQuery.data ?? EMPTY_RECORDS;
  const categories = useMemo(
    () => [...new Set(records.map((record) => record.category))].sort(),
    [records],
  );
  const statuses = useMemo(
    () => [...new Set(records.map((record) => record.status))].sort(),
    [records],
  );
  const result = filterAndPaginateRecords(records, search, category, status, page);

  if (!hasPermission(config.permission)) return <Navigate to="/unauthorized" replace />;

  function openCreate() {
    setEditing(undefined);
    setFormOpen(true);
  }

  function submitRecord(values: RecordInput) {
    if (editing) updateMutation.mutate({ id: editing.id, input: values });
    else createMutation.mutate(values);
  }

  const columns = [
    {
      key: "name",
      header: t(resource === "works" ? "dashboard.work" : "management.nameColumn"),
      render: (record: ManagedRecord) =>
        resource === "works" && record.workId ? (
          <Link className="management-record-link" to={`/works/${record.workId}`}>
            <strong>{translateDemoLabel(record.name, t)}</strong>
            <span>{record.id}</span>
          </Link>
        ) : (
          <div className="management-record-name">
            <strong>{translateDemoLabel(record.name, t)}</strong>
            <span>{record.id}</span>
          </div>
        ),
    },
    {
      key: "mandal",
      header: t("dashboard.mandal"),
      render: (record: ManagedRecord) => translateDemoLabel(record.mandal, t),
    },
    {
      key: "category",
      header: t("management.category"),
      render: (record: ManagedRecord) => translateDemoLabel(record.category, t),
    },
    {
      key: "status",
      header: t("common.status"),
      render: (record: ManagedRecord) => (
        <Badge tone={getBadgeTone(record.status)}>{translateDemoLabel(record.status, t)}</Badge>
      ),
    },
    {
      key: "actions",
      header: t("common.actions"),
      render: (record: ManagedRecord) => (
        <div className="management-row-actions">
          <Button
            type="button"
            variant="ghost"
            onClick={() => setDetail(record)}
            aria-label={t("management.viewRecord", { name: translateDemoLabel(record.name, t) })}
          >
            {t("common.view")}
          </Button>
          {canManage ? (
            <>
              <Button
                type="button"
                variant="ghost"
                onClick={() => setEditing(record)}
                aria-label={t("management.editRecord", {
                  name: translateDemoLabel(record.name, t),
                })}
              >
                {t("common.edit")}
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={() => setDeleting(record)}
                aria-label={t("management.deleteRecord", {
                  name: translateDemoLabel(record.name, t),
                })}
              >
                {t("common.delete")}
              </Button>
            </>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <section className="management-page">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">{t("management.mockEyebrow")}</p>
          <h1>{t(config.title)}</h1>
          <p className="management-heading__description">{t(config.description)}</p>
        </div>
        {canManage ? (
          <Button type="button" onClick={openCreate}>
            {t("management.add", { item: t(config.singular) })}
          </Button>
        ) : null}
      </header>

      <div className="management-demo-notice" role="note">
        {t("management.mockNotice")}
      </div>

      {recordsQuery.isLoading ? (
        <section className="ds-card">
          <LoadingSkeleton lines={5} />
        </section>
      ) : recordsQuery.isError ? (
        <section className="ds-card">
          <ErrorState
            description={t("management.loadDemoError")}
            onRetry={() => void recordsQuery.refetch()}
          />
        </section>
      ) : records.length === 0 ? (
        <section className="ds-card">
          <EmptyState
            title={t(config.emptyTitle)}
            description={t(config.emptyDescription)}
            action={
              canManage ? (
                <Button onClick={openCreate}>
                  {t("management.add", { item: t(config.singular) })}
                </Button>
              ) : undefined
            }
          />
        </section>
      ) : (
        <section className="ds-card management-card">
          <div className="management-filters">
            <SearchInput
              label={t("management.search", { title: t(config.title) })}
              placeholder={t("management.searchRecords", { item: t(config.singular) })}
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setPage(1);
              }}
            />
            <label className="management-filter">
              <span>{t("management.category")}</span>
              <Select
                aria-label={t("management.filterCategory")}
                value={category}
                onChange={(event) => {
                  setCategory(event.target.value);
                  setPage(1);
                }}
              >
                <option value="all">{t("management.allCategories")}</option>
                {categories.map((item) => (
                  <option key={item} value={item}>
                    {translateDemoLabel(item, t)}
                  </option>
                ))}
              </Select>
            </label>
            <label className="management-filter">
              <span>{t("common.status")}</span>
              <Select
                aria-label={t("management.filterStatus")}
                value={status}
                onChange={(event) => {
                  setStatus(event.target.value);
                  setPage(1);
                }}
              >
                <option value="all">{t("management.allStatuses")}</option>
                {statuses.map((item) => (
                  <option key={item} value={item}>
                    {translateDemoLabel(item, t)}
                  </option>
                ))}
              </Select>
            </label>
          </div>
          <div className="management-result-count" aria-live="polite">
            {t("management.resultCount", {
              count: result.total,
              unit: t(result.total === 1 ? "record" : "records"),
            })}
          </div>
          <DataTable
            caption={t("management.tableCaption", { title: t(config.title) })}
            columns={columns}
            rows={result.items}
            empty={t("management.noMatchingRecords")}
          />
          <Pagination page={result.page} totalPages={result.pageCount} onPageChange={setPage} />
        </section>
      )}

      <Modal
        open={formOpen || Boolean(editing)}
        title={t(editing ? "management.edit" : "management.add", { item: t(config.singular) })}
        description={t("management.formDescription")}
        onClose={() => {
          setFormOpen(false);
          setEditing(undefined);
        }}
      >
        <RecordForm
          key={editing?.id ?? `${resource}-new`}
          resource={resource}
          record={editing}
          isSaving={createMutation.isPending || updateMutation.isPending}
          onSubmit={submitRecord}
          onCancel={() => {
            setFormOpen(false);
            setEditing(undefined);
          }}
        />
      </Modal>

      <Modal
        open={Boolean(detail)}
        title={detail ? translateDemoLabel(detail.name, t) : t("management.recordDetails")}
        description={t("management.syntheticRecord")}
        onClose={() => setDetail(undefined)}
      >
        {detail ? (
          <dl className="management-detail-grid">
            <div>
              <dt>{t("management.recordId")}</dt>
              <dd>{detail.id}</dd>
            </div>
            <div>
              <dt>{t("dashboard.mandal")}</dt>
              <dd>{translateDemoLabel(detail.mandal, t)}</dd>
            </div>
            <div>
              <dt>{t("management.category")}</dt>
              <dd>{translateDemoLabel(detail.category, t)}</dd>
            </div>
            <div>
              <dt>{t("common.status")}</dt>
              <dd>{translateDemoLabel(detail.status, t)}</dd>
            </div>
            <div>
              <dt>{t("management.lastUpdated")}</dt>
              <dd>{translateDemoLabel(detail.updated, t)}</dd>
            </div>
            <div className="management-detail-grid__wide">
              <dt>{t("management.notes")}</dt>
              <dd>{translateDemoLabel(detail.detail, t)}</dd>
            </div>
          </dl>
        ) : null}
      </Modal>

      <ConfirmDialog
        open={Boolean(deleting)}
        title={t("management.deleteDemoTitle")}
        description={t("management.deleteDemoDescription", {
          name: deleting ? translateDemoLabel(deleting.name, t) : t("management.thisRecord"),
        })}
        confirmLabel={t(
          deleteMutation.isPending ? "management.deleting" : "management.deleteDemoConfirm",
        )}
        onConfirm={() => deleting && deleteMutation.mutate(deleting.id)}
        onClose={() => setDeleting(undefined)}
      />
    </section>
  );
}

export function InspectionsPage() {
  return demoDataEnabled ? <DemoInspectionsPage /> : <BackendInspectionsPage />;
}

function DemoInspectionsPage() {
  const { t } = useTranslation();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const pageSize = 5;
  const records = useMemo(
    () =>
      demoDashboardData.works.filter(
        (work) =>
          work.inspectionPending &&
          [work.id, work.name, work.mandal]
            .join(" ")
            .toLocaleLowerCase()
            .includes(search.trim().toLocaleLowerCase()),
      ),
    [search],
  );
  const totalPages = Math.max(1, Math.ceil(records.length / pageSize));
  const pageItems = records.slice((page - 1) * pageSize, page * pageSize);

  return (
    <section className="management-page" aria-labelledby="inspections-title">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">{t("management.mockEyebrow")}</p>
          <h1 id="inspections-title">{t("nav.inspections")}</h1>
          <p className="management-heading__description">{t("inspections.pendingDescription")}</p>
        </div>
      </header>
      <div className="management-demo-notice" role="note">
        {t("management.mockNotice")}
      </div>
      <section className="ds-card management-card">
        <div className="management-filters management-filters--inspections">
          <SearchInput
            label={t("management.searchRecords", { item: t("nav.inspections") })}
            placeholder={t("management.searchRecords", { item: t("nav.inspections") })}
            value={search}
            onChange={(event) => {
              setSearch(event.currentTarget.value);
              setPage(1);
            }}
          />
        </div>
        <div className="management-result-count" aria-live="polite">
          {t("management.resultCount", { count: records.length, unit: t("common.records") })}
        </div>
        <DataTable
          caption={t("inspections.pendingTitle")}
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
              key: "status",
              header: t("dashboard.status"),
              render: () => <Badge tone="amber">{t("inspections.pendingStatus")}</Badge>,
            },
            {
              key: "updated",
              header: t("management.lastUpdated"),
              render: (work) => translateDemoLabel(work.updated, t),
            },
          ]}
          rows={pageItems}
          empty={t("management.noMatchingRecords")}
        />
        <Pagination
          page={Math.min(page, totalPages)}
          totalPages={totalPages}
          onPageChange={setPage}
        />
      </section>
    </section>
  );
}

export function WorkDetailPage() {
  return demoDataEnabled ? <DemoWorkDetailPage /> : <BackendWorkDetailPage />;
}

function DemoWorkDetailPage() {
  const { t } = useTranslation();
  const { workId } = useParams();
  const { hasPermission } = useAuth();
  if (!hasPermission("works:view")) return <Navigate to="/unauthorized" replace />;
  const work = demoDashboardData.works.find((item) => item.id === workId);
  if (!work) {
    return (
      <section className="ds-card">
        <EmptyState
          title={t("management.workNotFound")}
          description={t("management.workDemoNotFound")}
          action={
            <Link className="ds-button ds-button--secondary" to="/works">
              {t("management.backToWorks")}
            </Link>
          }
        />
      </section>
    );
  }

  const unavailable = t("management.unavailableField");
  const fields: Array<[string, string]> = [
    ["Work ID", work.id],
    ["Work name", work.name],
    ["Mandal", work.mandal],
    ["Gram Panchayat", unavailable],
    ["Habitation", unavailable],
    ["Department", work.department],
    ["Work type", unavailable],
    ["Grant", work.grant],
    ["Sanction amount", unavailable],
    ["Agreement details", unavailable],
    ["Contractor", unavailable],
    ["Assigned officer", unavailable],
    ["Start date", unavailable],
    ["Expected completion date", unavailable],
    ["Extensions", unavailable],
    ["Expenditure", unavailable],
    ["Bills", unavailable],
    ["Certified payments", unavailable],
    ["Pending payments", unavailable],
    ["Bottlenecks", unavailable],
    ["Action owner", unavailable],
    ["Action deadline", unavailable],
    ["Handover status", "Not supplied; tracked separately from progress"],
  ];

  return (
    <section className="management-page">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">{t("management.syntheticWork", { id: work.id })}</p>
          <h1>{translateDemoLabel(work.name, t)}</h1>
          <p className="management-heading__description">
            {translateDemoLabel(work.mandal, t)} · {translateDemoLabel(work.department, t)}
          </p>
        </div>
        <Link className="ds-button ds-button--secondary" to="/works">
          {t("management.backToWorks")}
        </Link>
      </header>
      <div className="management-demo-notice" role="note">
        {t("management.workMockNotice")}
      </div>
      <p>{t("management.noDemoFinancialValue")}</p>
      <section className="ds-card work-detail-card">
        <div className="work-detail-progress">
          <div>
            <span>{t("management.progress")}</span>
            <strong>{work.progress}%</strong>
          </div>
          <div className="work-detail-progress__track" aria-label={`Progress ${work.progress}%`}>
            <span style={{ width: `${work.progress}%` }} />
          </div>
          <div className="work-detail-statuses">
            <span>
              {t("management.workStatus")}{" "}
              <Badge tone={getBadgeTone(work.status)}>
                {t(`status.${work.status.toLowerCase()}`)} ({t("common.mockOnly")})
              </Badge>
            </span>
            <span>
              {t("management.handoverStatus")} <Badge>{t("common.notProvided")}</Badge>
            </span>
          </div>
          <p>{t("management.progressHandoverNote")}</p>
        </div>
        <dl className="management-detail-grid work-field-grid">
          {fields.map(([label, value]) => (
            <div key={label}>
              <dt>{t(label)}</dt>
              <dd>
                {value === work.id
                  ? value
                  : value === unavailable
                    ? value
                    : translateDemoLabel(value, t)}
              </dd>
            </div>
          ))}
          <div>
            <dt>{t("management.progress")}</dt>
            <dd>{t("management.progressDemo", { progress: work.progress })}</dd>
          </div>
          <div>
            <dt>{t("management.workStatus")}</dt>
            <dd>
              {" "}
              {t("management.statusDemo", { status: t(`status.${work.status.toLowerCase()}`) })}
            </dd>
          </div>
        </dl>
      </section>
    </section>
  );
}

type ReviewDecision = "Approved (demo)" | "Changes requested (demo)";

export function ApprovalQueuePage() {
  const { hasPermission } = useAuth();
  if (!hasPermission("reviews:view")) return <Navigate to="/unauthorized" replace />;
  return demoDataEnabled ? <DemoApprovalQueuePage /> : <BackendReviewQueue />;
}

function DemoApprovalQueuePage() {
  const { t } = useTranslation();
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const notify = useToast();
  const [decision, setDecision] = useState<{ record: ManagedRecord; value: ReviewDecision }>();
  const canApprove = hasPermission("reviews:approve");
  const query = useQuery({
    queryKey: ["management", "reviews"],
    queryFn: () => mockManagementApi.list("reviews"),
  });
  const decideMutation = useMutation({
    mutationFn: ({ id, value }: { id: string; value: ReviewDecision }) =>
      mockManagementApi.decideReview(id, value),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["management", "reviews"] });
      setDecision(undefined);
      notify(t("management.reviewDecisionSaved"), "success");
    },
    onError: () => notify(t("management.reviewDecisionFailed"), "error"),
  });

  if (!hasPermission("reviews:view")) return <Navigate to="/unauthorized" replace />;
  const rows = query.data ?? [];
  const columns = [
    {
      key: "name",
      header: t("management.reviewItem"),
      render: (record: ManagedRecord) => (
        <div className="management-record-name">
          <strong>{translateDemoLabel(record.name, t)}</strong>
          <span>{record.id}</span>
        </div>
      ),
    },
    {
      key: "mandal",
      header: t("dashboard.mandal"),
      render: (record: ManagedRecord) => translateDemoLabel(record.mandal, t),
    },
    {
      key: "status",
      header: t("management.reviewStatus"),
      render: (record: ManagedRecord) => (
        <Badge tone={getBadgeTone(record.status)}>{translateDemoLabel(record.status, t)}</Badge>
      ),
    },
    {
      key: "workId",
      header: t("dashboard.work"),
      render: (record: ManagedRecord) =>
        record.workId ? (
          <Link to={`/works/${record.workId}`}>{record.workId}</Link>
        ) : (
          t("demo.notLinked")
        ),
    },
    {
      key: "actions",
      header: t("management.humanDecision"),
      render: (record: ManagedRecord) => (
        <div className="management-row-actions">
          <Button
            type="button"
            variant="ghost"
            onClick={() => setDecision({ record, value: "Approved (demo)" })}
            disabled={!canApprove || record.status !== "Pending (demo)"}
            aria-label={t("management.approveRecord", { name: translateDemoLabel(record.name, t) })}
          >
            {t("management.approve")}
          </Button>
          <Button
            type="button"
            variant="ghost"
            onClick={() => setDecision({ record, value: "Changes requested (demo)" })}
            disabled={!canApprove || record.status !== "Pending (demo)"}
            aria-label={t("management.requestChangesFor", {
              name: translateDemoLabel(record.name, t),
            })}
          >
            {t("management.requestChanges")}
          </Button>
        </div>
      ),
    },
  ];

  return (
    <section className="management-page">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">{t("management.humanReviewDemo")}</p>
          <h1>{t("management.reviewTitle")}</h1>
          <p className="management-heading__description">{t("management.reviewDescription")}</p>
        </div>
      </header>
      <div className="management-demo-notice" role="note">
        {t("management.reviewNotice")}
      </div>
      <section className="ds-card management-card">
        {query.isLoading ? (
          <LoadingSkeleton lines={4} />
        ) : query.isError ? (
          <ErrorState
            description={t("management.reviewLoadError")}
            onRetry={() => void query.refetch()}
          />
        ) : rows.length ? (
          <DataTable caption={t("management.reviewTable")} columns={columns} rows={rows} />
        ) : (
          <EmptyState
            title={t("No review items")}
            description={t("No review items are available in this demonstration.")}
          />
        )}
      </section>
      <ConfirmDialog
        open={Boolean(decision)}
        title={t(
          decision?.value === "Approved (demo)"
            ? "management.confirmDemoApproval"
            : "management.requestDemoChanges",
        )}
        description={t("management.confirmDecisionDescription", {
          decision: t(
            decision?.value === "Approved (demo)"
              ? "management.approve"
              : "management.requestChanges",
          ),
          name: decision
            ? translateDemoLabel(decision.record.name, t)
            : t("management.selectedItem"),
        })}
        confirmLabel={t(decideMutation.isPending ? "management.saving" : "management.confirmDemo")}
        onConfirm={() =>
          decision && decideMutation.mutate({ id: decision.record.id, value: decision.value })
        }
        onClose={() => setDecision(undefined)}
      />
    </section>
  );
}
