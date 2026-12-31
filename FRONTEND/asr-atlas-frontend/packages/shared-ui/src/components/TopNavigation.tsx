import type { ReactNode, Ref } from "react";
import { useTranslation } from "react-i18next";

export function TopNavigation({
  onMenuClick,
  onCollapseToggle,
  sidebarCollapsed = false,
  menuExpanded = false,
  menuButtonRef,
  title,
  subtitle,
  actions,
}: {
  onMenuClick: () => void;
  onCollapseToggle: () => void;
  sidebarCollapsed?: boolean;
  menuExpanded?: boolean;
  menuButtonRef?: Ref<HTMLButtonElement>;
  title: string;
  subtitle?: string;
  actions?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <header className="ds-topbar">
      <div className="ds-topbar__left">
        <button
          type="button"
          className="ds-sidebar-collapse"
          aria-label={sidebarCollapsed ? t("nav.expandSidebar") : t("nav.collapseSidebar")}
          aria-controls="primary-navigation"
          aria-expanded={!sidebarCollapsed}
          onClick={onCollapseToggle}
        >
          <svg aria-hidden="true" viewBox="0 0 24 24">
            <path d="M4 5h16v14H4zM9 5v14" />
            <path d={sidebarCollapsed ? "m14 9 3 3-3 3" : "m16 9-3 3 3 3"} />
          </svg>
        </button>
        <button
          id="open-primary-navigation"
          type="button"
          className="ds-menu-button"
          aria-label={t("nav.open")}
          aria-controls="primary-navigation"
          aria-expanded={menuExpanded}
          ref={menuButtonRef}
          onClick={onMenuClick}
        >
          <svg aria-hidden="true" viewBox="0 0 24 24">
            <path d="M4 7h16M4 12h16M4 17h16" />
          </svg>
        </button>
        <span className="ds-topbar__office">
          <strong>{title}</strong>
          {subtitle ? <span>{subtitle}</span> : null}
        </span>
      </div>
      <div className="ds-topbar__actions">{actions}</div>
    </header>
  );
}
