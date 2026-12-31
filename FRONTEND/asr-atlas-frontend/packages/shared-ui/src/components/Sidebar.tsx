import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

export interface SidebarItem {
  label: string;
  icon: ReactNode;
  active?: boolean;
  badge?: string;
  href?: string;
}

export function Sidebar({
  open,
  collapsed = false,
  items,
  onClose,
}: {
  open: boolean;
  collapsed?: boolean;
  items: SidebarItem[];
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <>
      <button
        type="button"
        className={`ds-sidebar-backdrop ${open ? "is-open" : ""}`}
        aria-label={t("nav.close")}
        onClick={onClose}
        tabIndex={open ? 0 : -1}
      />
      <aside
        id="primary-navigation"
        className={`ds-sidebar ${open ? "is-open" : ""} ${collapsed ? "is-collapsed" : ""}`}
        aria-label={t("nav.primary")}
      >
        <div className="ds-sidebar__brand">
          <div className="ds-sidebar__mark" aria-hidden="true">
            A
          </div>
          <div>
            <strong>ASR ATLAS</strong>
            <span>{t("common.officePaderu")}</span>
          </div>
          <button
            type="button"
            className="ds-sidebar__close"
            aria-label={t("nav.close")}
            onClick={onClose}
          >
            ×
          </button>
        </div>
        <nav>
          {items.map((item) => (
            <Link
              key={item.label}
              className={`ds-sidebar__item ${item.active ? "is-active" : ""}`}
              to={item.href ?? "/dashboard"}
              title={collapsed ? item.label : undefined}
              aria-label={item.label}
              aria-current={item.active ? "page" : undefined}
              onClick={() => {
                if (open) onClose();
              }}
            >
              <span className="ds-sidebar__icon">{item.icon}</span>
              <span>{item.label}</span>
              {item.badge ? <span className="ds-sidebar__badge">{item.badge}</span> : null}
            </Link>
          ))}
        </nav>
        <div className="ds-sidebar__footer">
          <span className="ds-sidebar__avatar" aria-hidden="true">
            IO
          </span>
          <div>
            <strong>{t("common.itdaOffice")}</strong>
            <span>{t("common.paderu")}</span>
          </div>
        </div>
      </aside>
    </>
  );
}
