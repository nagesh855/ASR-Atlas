import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

export interface TableColumn<T> {
  key: string;
  header: string;
  render?: (row: T) => ReactNode;
  align?: "left" | "right";
}

export function DataTable<T extends object>({
  columns,
  rows,
  caption,
  empty,
}: {
  columns: TableColumn<T>[];
  rows: T[];
  caption?: string;
  empty?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="ds-table-wrap">
      <table className="ds-table">
        {caption ? <caption>{caption}</caption> : null}
        <thead>
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                className={column.align === "right" ? "ds-table__right" : undefined}
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length}>{empty ?? t("common.noRecords")}</td>
            </tr>
          ) : (
            rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {columns.map((column) => (
                  <td
                    key={column.key}
                    className={column.align === "right" ? "ds-table__right" : undefined}
                  >
                    {column.render
                      ? column.render(row)
                      : String((row as Record<string, unknown>)[column.key] ?? "")}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
