import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import {
  Badge,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Pagination,
} from "@asr-atlas/shared-ui";
import { useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import { getWorkFile, getWorkPage, type WorkRecord } from "../../api/works";

const pageSize = 50;

function formatAmount(value: string | number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value));
}

function valueOrNotProvided(value: string | null | undefined, notProvided: string): string {
  return value || notProvided;
}

function badgeTone(value: string): "neutral" | "blue" | "green" | "amber" | "red" {
  const normalized = value.toLocaleLowerCase();
  if (normalized.includes("complete") || normalized.includes("accepted")) return "green";
  if (normalized.includes("delay") || normalized.includes("return")) return "amber";
  if (normalized.includes("ongoing") || normalized.includes("pending")) return "blue";
  return "neutral";
}

export function BackendWorksPage() {
  const { t } = useTranslation();
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["backend-works", page],
    queryFn: ({ signal }) => getWorkPage(page, pageSize, signal),
  });

  if (query.isLoading) return <LoadingSkeleton lines={6} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("common.loadViewError")}
        description={query.error instanceof Error ? query.error.message : t("common.error")}
        onRetry={() => void query.refetch()}
      />
    );
  }

  const data = query.data;
  if (!data || data.total === 0) {
    return (
      <section className="management-page">
        <header className="ds-page-heading management-heading">
          <div>
            <p className="ds-eyebrow">{t("management.backendRecords")}</p>
            <h1>{t("nav.works")}</h1>
            <p className="management-heading__description">
              {t("management.backendWorkListDescription")}
            </p>
          </div>
        </header>
        <section className="ds-card">
          <EmptyState
            title={t("management.backendNoWorksTitle")}
            description={t("management.backendNoWorksDescription")}
          />
        </section>
      </section>
    );
  }

  const columns = [
    {
      key: "work_code",
      header: t("management.workCode"),
      render: (work: WorkRecord) => (
        <Link className="management-record-link" to={`/works/${work.id}`}>
          <strong>{work.work_code}</strong>
          <span>{work.name}</span>
        </Link>
      ),
    },
    { key: "work_type", header: t("management.workType") },
    {
      key: "status",
      header: t("management.workStatus"),
      render: (work: WorkRecord) => <Badge tone={badgeTone(work.status)}>{work.status}</Badge>,
    },
    {
      key: "mandal_id",
      header: t("management.mandalId"),
    },
    {
      key: "sanction_amount",
      header: t("management.sanctionAmount"),
      render: (work: WorkRecord) => formatAmount(work.sanction_amount),
    },
    {
      key: "expected_completion_date",
      header: t("management.expectedCompletionDate"),
      render: (work: WorkRecord) =>
        valueOrNotProvided(work.expected_completion_date, t("common.notProvided")),
    },
    {
      key: "handover_status",
      header: t("management.handoverStatus"),
      render: (work: WorkRecord) => <Badge>{work.handover_status}</Badge>,
    },
  ];

  return (
    <section className="management-page">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">{t("management.backendRecords")}</p>
          <h1>{t("nav.works")}</h1>
          <p className="management-heading__description">
            {t("management.backendWorkListDescription")}
          </p>
        </div>
      </header>
      <section className="ds-card management-card">
        <div className="management-result-count" aria-live="polite">
          {t("management.resultCount", {
            count: data.total,
            unit: t(data.total === 1 ? "common.record" : "common.records"),
          })}
        </div>
        <DataTable<WorkRecord>
          caption={t("nav.works")}
          columns={columns}
          rows={data.items}
          empty={t("management.backendNoWorksDescription")}
        />
        <Pagination
          page={page}
          totalPages={Math.max(1, Math.ceil(data.total / pageSize))}
          onPageChange={setPage}
        />
      </section>
    </section>
  );
}

export function BackendWorkDetailPage() {
  const { t } = useTranslation();
  const { workId } = useParams();
  const { hasPermission } = useAuth();
  const includeFinance = hasPermission("finance:view");
  const query = useQuery({
    queryKey: ["backend-work-file", workId, includeFinance],
    queryFn: ({ signal }) => getWorkFile(workId ?? "", includeFinance, signal),
    enabled: Boolean(workId),
  });

  if (query.isLoading) return <LoadingSkeleton lines={8} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("management.workDetails")}
        description={query.error instanceof Error ? query.error.message : t("common.error")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (!query.data) {
    return (
      <EmptyState
        title={t("management.workNotFound")}
        description={t("management.backendWorkNotFound")}
      />
    );
  }

  const { work, progress, extensions, bottlenecks, actions, finance } = query.data;
  const latestProgress = [...progress].sort((left, right) =>
    right.progress_date.localeCompare(left.progress_date),
  )[0];
  const notProvided = t("common.notProvided");
  const fields: Array<[string, string]> = [
    [t("management.workCode"), work.work_code],
    [t("management.recordId"), work.id],
    [t("management.mandalId"), work.mandal_id],
    [t("management.gramPanchayatId"), valueOrNotProvided(work.gram_panchayat_id, notProvided)],
    [t("management.habitationId"), valueOrNotProvided(work.habitation_id, notProvided)],
    [t("management.departmentId"), work.department_id],
    [t("management.grantId"), valueOrNotProvided(work.grant_id, notProvided)],
    [t("management.assignedOfficerId"), valueOrNotProvided(work.assigned_officer_id, notProvided)],
    [t("management.workType"), work.work_type],
    [t("management.sanctionAmount"), formatAmount(work.sanction_amount)],
    [t("management.startDate"), valueOrNotProvided(work.start_date, notProvided)],
    [
      t("management.expectedCompletionDate"),
      valueOrNotProvided(work.expected_completion_date, notProvided),
    ],
  ];

  const financialSummary = finance
    ? ([
        ["management.sanctionAmount", finance.summary.sanction_amount],
        ["management.sanctionRecordTotal", finance.summary.sanction_record_total],
        ["management.agreementAmountTotal", finance.summary.agreement_amount_total],
        ["management.billAmountTotal", finance.summary.bill_amount_total],
        ["management.netPassedAmountTotal", finance.summary.net_passed_amount_total],
        ["management.certifiedPaymentTotal", finance.summary.certified_payment_total],
        ["management.pendingCertifiedPayment", finance.summary.pending_certified_payment],
        ["management.uncertifiedClaimTotal", finance.summary.uncertified_claim_total],
        ["management.expenditure", finance.summary.expenditure],
      ] as const)
    : [];

  return (
    <section className="management-page">
      <header className="ds-page-heading management-heading">
        <div>
          <p className="ds-eyebrow">
            {t("management.backendRecords")} · {work.work_code}
          </p>
          <h1>{work.name}</h1>
          <p className="management-heading__description">
            {work.mandal_id} · {work.department_id}
          </p>
        </div>
        <Link className="ds-button ds-button--secondary" to="/works">
          {t("management.backToWorks")}
        </Link>
      </header>

      <p className="management-demo-notice" role="note">
        {t("management.backendWorkFileNotice")}
      </p>

      <section className="ds-card work-detail-card">
        <div className="work-detail-progress">
          <div>
            <span>{t("management.progress")}</span>
            <strong>
              {latestProgress ? `${latestProgress.physical_progress_percent}%` : notProvided}
            </strong>
          </div>
          {latestProgress ? (
            <p>
              {t("management.progressDate")}: {latestProgress.progress_date}
            </p>
          ) : null}
          <div className="work-detail-statuses">
            <span>
              {t("management.workStatus")}{" "}
              <Badge tone={badgeTone(work.status)}>{work.status}</Badge>
            </span>
            <span>
              {t("management.handoverStatus")} <Badge>{work.handover_status}</Badge>
            </span>
          </div>
          <p>{t("management.progressHandoverNote")}</p>
        </div>
        <dl className="management-detail-grid work-field-grid">
          {fields.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="ds-card">
        <h2>{t("management.progress")}</h2>
        <DataTable
          caption={t("management.progress")}
          columns={[
            { key: "progress_date", header: t("management.progressDate") },
            {
              key: "physical_progress_percent",
              header: t("management.physicalProgress"),
              render: (item) => `${item.physical_progress_percent}%`,
            },
            {
              key: "physical_progress_description",
              header: t("management.progressDescription"),
              render: (item) => valueOrNotProvided(item.physical_progress_description, notProvided),
            },
            {
              key: "is_100_percent_complete",
              header: t("management.reportedFullCompletion"),
              render: (item) => t(item.is_100_percent_complete ? "common.yes" : "common.no"),
            },
          ]}
          rows={progress}
          empty={t("management.noBackendRecords")}
        />
      </section>

      <section className="ds-card">
        <h2>{t("management.extensions")}</h2>
        <DataTable
          caption={t("management.extensions")}
          columns={[
            { key: "extension_reference", header: t("management.extensionReference") },
            { key: "original_expected_completion_date", header: t("management.originalTarget") },
            { key: "revised_expected_completion_date", header: t("management.revisedTarget") },
            { key: "reason", header: t("management.reason") },
            {
              key: "approved_by",
              header: t("management.approvedBy"),
              render: (item) => valueOrNotProvided(item.approved_by, notProvided),
            },
          ]}
          rows={extensions}
          empty={t("management.noBackendRecords")}
        />
      </section>

      <section className="ds-card">
        <h2>{t("management.bottlenecks")}</h2>
        <DataTable
          caption={t("management.bottlenecks")}
          columns={[
            { key: "bottleneck_type", header: t("management.bottleneckType") },
            { key: "description", header: t("management.reason") },
            {
              key: "status",
              header: t("common.status"),
              render: (item) => <Badge tone={badgeTone(item.status)}>{item.status}</Badge>,
            },
            { key: "identified_at", header: t("management.identifiedAt") },
            {
              key: "resolved_at",
              header: t("management.resolvedAt"),
              render: (item) => valueOrNotProvided(item.resolved_at, notProvided),
            },
          ]}
          rows={bottlenecks}
          empty={t("management.noBackendRecords")}
        />
      </section>

      <section className="ds-card">
        <h2>{t("management.followUpActions")}</h2>
        <DataTable
          caption={t("management.followUpActions")}
          columns={[
            { key: "action_description", header: t("management.actionDescription") },
            {
              key: "action_owner_name",
              header: t("management.actionOwner"),
              render: (item) =>
                valueOrNotProvided(
                  item.action_owner_name,
                  item.action_owner_user_id ?? notProvided,
                ),
            },
            { key: "deadline", header: t("management.deadline") },
            {
              key: "status",
              header: t("common.status"),
              render: (item) => <Badge tone={badgeTone(item.status)}>{item.status}</Badge>,
            },
          ]}
          rows={actions}
          empty={t("management.noBackendRecords")}
        />
      </section>

      {finance ? (
        <>
          <section className="ds-card">
            <h2>{t("management.financialSummary")}</h2>
            <dl className="management-detail-grid">
              {financialSummary.map(([key, value]) => (
                <div key={key}>
                  <dt>{t(key)}</dt>
                  <dd>{formatAmount(value)}</dd>
                </div>
              ))}
            </dl>
          </section>
          <section className="ds-card">
            <h2>{t("management.sanctionRecords")}</h2>
            <DataTable
              caption={t("management.sanctionRecords")}
              columns={[
                { key: "sanction_number", header: t("management.sanctionNumber") },
                { key: "sanction_date", header: t("management.sanctionDate") },
                {
                  key: "sanction_amount",
                  header: t("management.sanctionAmount"),
                  render: (item) => formatAmount(item.sanction_amount),
                },
                {
                  key: "source_reference",
                  header: t("management.sourceReference"),
                  render: (item) => valueOrNotProvided(item.source_reference, notProvided),
                },
              ]}
              rows={finance.sanctions}
              empty={t("management.noBackendRecords")}
            />
          </section>
          <section className="ds-card">
            <h2>{t("management.agreements")}</h2>
            <DataTable
              caption={t("management.agreements")}
              columns={[
                { key: "agreement_number", header: t("management.agreementNumber") },
                { key: "agreement_date", header: t("management.agreementDate") },
                {
                  key: "agreement_amount",
                  header: t("management.agreementAmount"),
                  render: (item) => formatAmount(item.agreement_amount),
                },
                { key: "contractor_id", header: t("management.contractorId") },
              ]}
              rows={finance.agreements}
              empty={t("management.noBackendRecords")}
            />
          </section>
          <section className="ds-card">
            <h2>{t("management.billsAndPayments")}</h2>
            {finance.bills.map(({ bill, payments }) => (
              <article className="management-bill-record" key={bill.id}>
                <h3>
                  {bill.bill_number} · {bill.bill_date}
                </h3>
                <p>
                  {t("management.billAmount")}: {formatAmount(bill.bill_amount)} ·{" "}
                  {t("management.netPassedAmount")}:{" "}
                  {bill.net_passed_amount === null
                    ? notProvided
                    : formatAmount(bill.net_passed_amount)}
                </p>
                <p>
                  {t("common.status")}: {bill.status} · {bill.certified_bill_status}
                </p>
                {payments.length ? (
                  <ul>
                    {payments.map((payment) => (
                      <li key={payment.id}>
                        {payment.payment_reference} · {payment.certified_date} ·{" "}
                        {formatAmount(payment.certified_amount)}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>{t("management.noPaymentsForBill")}</p>
                )}
              </article>
            ))}
            {finance.bills.length === 0 ? <p>{t("management.noBackendRecords")}</p> : null}
          </section>
          <section className="ds-card">
            <h2>{t("management.uncertifiedClaims")}</h2>
            <DataTable
              caption={t("management.uncertifiedClaims")}
              columns={[
                { key: "claim_reference", header: t("management.claimReference") },
                { key: "claim_date", header: t("management.claimDate") },
                {
                  key: "claim_amount",
                  header: t("management.claimAmount"),
                  render: (item) => formatAmount(item.claim_amount),
                },
                { key: "status", header: t("common.status") },
                {
                  key: "description",
                  header: t("management.reason"),
                  render: (item) => valueOrNotProvided(item.description, notProvided),
                },
              ]}
              rows={finance.claims}
              empty={t("management.noBackendRecords")}
            />
          </section>
        </>
      ) : null}
    </section>
  );
}
