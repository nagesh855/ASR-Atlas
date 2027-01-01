import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  Badge,
  Button,
  ConfirmDialog,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  Pagination,
  useToast,
} from "@asr-atlas/shared-ui";
import { useAuth } from "../../auth/AuthContext";
import { acceptReview, getReviewPage, returnReview, type ReviewRecord } from "../../api/reviews";

const pageSize = 50;

function ReviewDetails({ review }: { review: ReviewRecord }) {
  const { t } = useTranslation();
  const notProvided = t("common.notProvided");
  const ai = review.ai_comparison;

  return (
    <div className="review-detail">
      <dl className="management-detail-grid">
        <div>
          <dt>{t("management.workDetails")}</dt>
          <dd>
            <Link to={`/works/${review.work_id}`}>{review.work_id}</Link>
          </dd>
        </div>
        <div>
          <dt>{t("management.inspectionId")}</dt>
          <dd>{review.inspection_uuid}</dd>
        </div>
        <div>
          <dt>{t("management.inspectorId")}</dt>
          <dd>{review.inspector_user_id}</dd>
        </div>
        <div>
          <dt>{t("management.deviceCapturedAt")}</dt>
          <dd>{review.device_timestamp}</dd>
        </div>
        <div>
          <dt>{t("management.serverReceivedAt")}</dt>
          <dd>{review.server_receipt_at}</dd>
        </div>
        <div>
          <dt>{t("management.visibleProgressReport")}</dt>
          <dd>
            {review.visible_progress === null
              ? notProvided
              : t(review.visible_progress ? "common.yes" : "common.no")}
          </dd>
        </div>
        <div className="management-detail-grid__wide">
          <dt>{t("management.fieldRemarks")}</dt>
          <dd>{valueOrNotProvided(review.remarks, notProvided)}</dd>
        </div>
        {review.no_visible_progress_reason ? (
          <div className="management-detail-grid__wide">
            <dt>{t("management.noProgressReason")}</dt>
            <dd>{review.no_visible_progress_reason}</dd>
          </div>
        ) : null}
        <div>
          <dt>{t("management.reviewStatus")}</dt>
          <dd>{review.review_status}</dd>
        </div>
        <div>
          <dt>{t("management.correctionDeadline")}</dt>
          <dd>{valueOrNotProvided(review.correction_deadline, notProvided)}</dd>
        </div>
      </dl>

      <section className="review-detail__section">
        <h3>{t("management.aiFinding")}</h3>
        {ai ? (
          <>
            <p>
              <strong>{ai.result_category}</strong>
            </p>
            <p>{valueOrNotProvided(ai.explanation, notProvided)}</p>
            <p>
              {t("management.aiModel")}: {valueOrNotProvided(ai.model_version, notProvided)} ·{" "}
              {t("management.aiComparedAt")}: {ai.comparison_at}
            </p>
            <p>
              {t("management.viewpointMatch")}:{" "}
              {ai.viewpoint_match === null
                ? notProvided
                : t(ai.viewpoint_match ? "common.yes" : "common.no")}
            </p>
          </>
        ) : (
          <EmptyState
            title={t("management.aiComparisonUnavailable")}
            description={t("management.aiComparisonPending")}
            headingLevel={4}
          />
        )}
        <p className="management-detail-note">{t("management.reviewImagesUnavailable")}</p>
        <p className="management-detail-note">{t("management.reviewDescription")}</p>
      </section>

      <section className="review-detail__section">
        <h3>{t("management.decisionHistory")}</h3>
        <DataTable
          caption={t("management.decisionHistory")}
          columns={[
            { key: "decision", header: t("management.humanDecision") },
            { key: "reviewer_user_id", header: t("management.reviewerId") },
            { key: "created_at", header: t("management.decisionDate") },
            {
              key: "return_reason",
              header: t("management.returnReason"),
              render: (item) => valueOrNotProvided(item.return_reason, notProvided),
            },
            {
              key: "correction_deadline",
              header: t("management.correctionDeadline"),
              render: (item) => valueOrNotProvided(item.correction_deadline, notProvided),
            },
          ]}
          rows={review.decisions}
          empty={t("management.noDecisionHistory")}
        />
      </section>
    </div>
  );
}

function valueOrNotProvided(value: string | null, notProvided: string): string {
  return value || notProvided;
}

export function BackendReviewQueue() {
  const { t } = useTranslation();
  const { hasPermission } = useAuth();
  const notify = useToast();
  const queryClient = useQueryClient();
  const canDecide = hasPermission("reviews:approve");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<ReviewRecord | null>(null);
  const [accepting, setAccepting] = useState<ReviewRecord | null>(null);
  const [returning, setReturning] = useState<ReviewRecord | null>(null);
  const [returnReason, setReturnReason] = useState("");
  const [correctionDate, setCorrectionDate] = useState("");
  const query = useQuery({
    queryKey: ["backend-reviews", page],
    queryFn: ({ signal }) => getReviewPage(page, pageSize, signal),
  });
  const decisionMutation = useMutation({
    mutationFn: async (
      decision:
        | { kind: "accept"; review: ReviewRecord }
        | { kind: "return"; review: ReviewRecord; reason: string; deadline: string },
    ) => {
      if (decision.kind === "accept") return acceptReview(decision.review.inspection_id);
      return returnReview(decision.review.inspection_id, decision.reason, decision.deadline);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["backend-reviews"] });
      setAccepting(null);
      setReturning(null);
      setReturnReason("");
      setCorrectionDate("");
      notify(t("management.backendDecisionSaved"), "success");
    },
    onError: () => notify(t("management.backendDecisionFailed"), "error"),
  });

  if (query.isPending) return <LoadingSkeleton lines={6} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("management.reviewTitle")}
        description={query.error instanceof Error ? query.error.message : t("common.error")}
        onRetry={() => void query.refetch()}
      />
    );
  }

  const data = query.data;
  const columns = [
    {
      key: "inspection_uuid",
      header: t("management.inspectionId"),
      render: (review: ReviewRecord) => (
        <button
          className="management-record-link review-detail-button"
          type="button"
          onClick={() => setSelected(review)}
        >
          {review.inspection_uuid}
        </button>
      ),
    },
    {
      key: "work_id",
      header: t("dashboard.work"),
      render: (review: ReviewRecord) => (
        <Link to={`/works/${review.work_id}`}>{review.work_id}</Link>
      ),
    },
    { key: "server_receipt_at", header: t("management.serverReceivedAt") },
    {
      key: "ai_comparison",
      header: t("management.aiFinding"),
      render: (review: ReviewRecord) =>
        review.ai_comparison?.result_category ?? t("management.aiComparisonUnavailable"),
    },
    {
      key: "review_status",
      header: t("management.reviewStatus"),
      render: (review: ReviewRecord) => <Badge>{review.review_status}</Badge>,
    },
    {
      key: "actions",
      header: t("common.actions"),
      render: (review: ReviewRecord) => (
        <div className="management-row-actions">
          <Button type="button" variant="ghost" onClick={() => setSelected(review)}>
            {t("common.view")}
          </Button>
          {canDecide ? (
            <>
              <Button
                type="button"
                variant="ghost"
                disabled={decisionMutation.isPending}
                onClick={() => setAccepting(review)}
              >
                {t("management.acceptReport")}
              </Button>
              <Button
                type="button"
                variant="ghost"
                disabled={decisionMutation.isPending}
                onClick={() => {
                  setReturning(review);
                  setReturnReason("");
                  setCorrectionDate("");
                }}
              >
                {t("management.returnReport")}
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
          <p className="ds-eyebrow">{t("management.backendRecords")}</p>
          <h1>{t("management.reviewTitle")}</h1>
          <p className="management-heading__description">{t("management.reviewDescription")}</p>
        </div>
      </header>
      <section className="ds-card management-card">
        {data.total === 0 ? (
          <EmptyState
            title={t("management.noReviewSubmissions")}
            description={t("management.noReviewSubmissionsDescription")}
          />
        ) : (
          <>
            <div className="management-result-count" aria-live="polite">
              {t("management.resultCount", {
                count: data.total,
                unit: t(data.total === 1 ? "common.record" : "common.records"),
              })}
            </div>
            <DataTable<ReviewRecord>
              caption={t("management.reviewTitle")}
              columns={columns}
              rows={data.items}
              empty={t("management.noReviewSubmissions")}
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
        title={t("management.reviewDetails")}
        description={selected?.inspection_uuid ?? ""}
        onClose={() => setSelected(null)}
      >
        {selected ? <ReviewDetails review={selected} /> : null}
      </Modal>

      <ConfirmDialog
        open={Boolean(accepting)}
        title={t("management.confirmAcceptReport")}
        description={t("management.confirmAcceptReportDescription")}
        confirmLabel={t(
          decisionMutation.isPending ? "management.saving" : "management.acceptReport",
        )}
        onConfirm={() =>
          accepting && decisionMutation.mutate({ kind: "accept", review: accepting })
        }
        onClose={() => setAccepting(null)}
      />

      <Modal
        open={Boolean(returning)}
        title={t("management.returnReport")}
        description={t("management.returnReportDescription")}
        onClose={() => {
          setReturning(null);
          setReturnReason("");
          setCorrectionDate("");
        }}
      >
        <form
          className="ds-form-grid management-form"
          onSubmit={(event: FormEvent<HTMLFormElement>) => {
            event.preventDefault();
            if (!returning || !event.currentTarget.reportValidity()) return;
            const deadline = new Date(correctionDate);
            if (!Number.isFinite(deadline.getTime())) return;
            decisionMutation.mutate({
              kind: "return",
              review: returning,
              reason: returnReason.trim(),
              deadline: deadline.toISOString(),
            });
          }}
        >
          <label className="review-return-field">
            <span>{t("management.returnReason")}</span>
            <textarea
              required
              minLength={2}
              maxLength={5000}
              value={returnReason}
              onChange={(event) => setReturnReason(event.currentTarget.value)}
            />
          </label>
          <label className="review-return-field">
            <span>{t("management.correctionDeadline")}</span>
            <input
              type="datetime-local"
              required
              value={correctionDate}
              onChange={(event) => setCorrectionDate(event.currentTarget.value)}
            />
          </label>
          <div className="ds-modal__actions">
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setReturning(null);
                setReturnReason("");
                setCorrectionDate("");
              }}
            >
              {t("common.cancel")}
            </Button>
            <Button type="submit" disabled={decisionMutation.isPending}>
              {t(decisionMutation.isPending ? "management.saving" : "management.returnReport")}
            </Button>
          </div>
        </form>
      </Modal>
    </section>
  );
}
