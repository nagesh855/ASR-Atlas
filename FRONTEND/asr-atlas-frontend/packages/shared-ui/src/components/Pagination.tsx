import { useTranslation } from "react-i18next";

export function Pagination({
  page,
  totalPages,
  onPageChange,
}: {
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}) {
  const { t } = useTranslation();
  return (
    <nav className="ds-pagination" aria-label={t("common.pagination")}>
      <button
        type="button"
        className="ds-pagination__button"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
      >
        {t("common.previous")}
      </button>
      <span>
        {t("common.page")} <strong>{page}</strong> {t("common.of")} <strong>{totalPages}</strong>
      </span>
      <button
        type="button"
        className="ds-pagination__button"
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
      >
        {t("common.next")}
      </button>
    </nav>
  );
}
