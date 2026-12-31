import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, DateInput, EmptyState, FormField, Select } from "@asr-atlas/shared-ui";
import { useAuth } from "../../auth/AuthContext";
import "./reports.css";

const reportTypes = [
  ["weekly", "reports.weekly"],
  ["mandal", "reports.mandal"],
  ["department", "reports.department"],
  ["contractor", "reports.contractor"],
  ["financial", "reports.financial"],
  ["inspection", "reports.inspection"],
  ["work-status", "reports.workStatus"],
] as const;

export function ReportsPage() {
  const { t } = useTranslation();
  const { hasPermission } = useAuth();
  const [reportType, setReportType] = useState<(typeof reportTypes)[number][0]>("weekly");
  const canExport = hasPermission("reports:export");

  return (
    <section className="reports-page" aria-labelledby="reports-title">
      <header className="ds-page-heading">
        <div>
          <p className="ds-eyebrow">{t("reports.template")}</p>
          <h1 id="reports-title">{t("reports.title")}</h1>
          <p>{t("reports.subtitle")}</p>
        </div>
      </header>

      <section className="ds-card reports-controls">
        <FormField label={t("reports.selectType")} htmlFor="report-type">
          <Select
            id="report-type"
            value={reportType}
            onChange={(event) =>
              setReportType(event.target.value as (typeof reportTypes)[number][0])
            }
          >
            {reportTypes.map(([value, key]) => (
              <option key={value} value={value}>
                {t(key)}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label={t("reports.startDate")} htmlFor="report-start-date">
          <DateInput id="report-start-date" disabled />
        </FormField>
        <FormField label={t("reports.endDate")} htmlFor="report-end-date">
          <DateInput id="report-end-date" disabled />
        </FormField>
        <div className="reports-export-actions" aria-describedby="report-export-status">
          <Button type="button" disabled>
            {t("reports.exportExcel")}
          </Button>
          <Button type="button" variant="secondary" disabled>
            {t("reports.exportPdf")}
          </Button>
        </div>
        <p className="reports-export-status" id="report-export-status" role="status">
          {t("reports.exportBlocked")}
        </p>
        {!canExport ? (
          <p className="reports-permission-note" role="note">
            {t("reports.exportPermission")}
          </p>
        ) : null}
      </section>

      <section className="ds-card">
        <EmptyState
          title={t(reportTypes.find(([value]) => value === reportType)?.[1] ?? "reports.weekly")}
          description={t("reports.noResults")}
          headingLevel={2}
        />
      </section>
    </section>
  );
}
