import { Button } from "./Button";
import { useTranslation } from "react-i18next";

export function LoadingSkeleton({ lines = 3 }: { lines?: number }) {
  const { t } = useTranslation();
  return (
    <div className="ds-skeleton" role="status" aria-label={t("common.loading")} aria-busy="true">
      {Array.from({ length: lines }, (_, index) => (
        <span key={index} />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
  headingLevel = 3,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
  headingLevel?: 2 | 3 | 4;
}) {
  const Heading = `h${headingLevel}` as const;
  return (
    <div className="ds-state">
      <div className="ds-state__icon" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path d="M4 7h16v10H4zM8 7V5h8v2M9 12h6" />
        </svg>
      </div>
      <Heading>{title}</Heading>
      <p>{description}</p>
      {action}
    </div>
  );
}

export function ErrorState({
  title,
  description,
  onRetry,
}: {
  title?: string;
  description?: string;
  onRetry?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="ds-state ds-state--error" role="alert">
      <div className="ds-state__icon" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path d="M12 8v5m0 3v.01M10.2 4.1 3.5 18.2A1.4 1.4 0 0 0 4.7 20h14.6a1.4 1.4 0 0 0 1.2-1.8L13.8 4.1a2 2 0 0 0-3.6 0Z" />
        </svg>
      </div>
      <h3>{title ?? t("common.loadViewError")}</h3>
      <p>{description ?? t("common.retry")}</p>
      {onRetry ? (
        <Button type="button" variant="secondary" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      ) : null}
    </div>
  );
}
