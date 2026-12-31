import { useTranslation } from "react-i18next";

export function Breadcrumb({ items }: { items: Array<{ label: string; href?: string }> }) {
  const { t } = useTranslation();
  return (
    <nav className="ds-breadcrumb" aria-label={t("common.breadcrumb")}>
      <ol>
        {items.map((item, index) => (
          <li key={`${item.label}-${index}`}>
            {item.href ? (
              <a href={item.href}>{item.label}</a>
            ) : (
              <span aria-current="page">{item.label}</span>
            )}
            {index < items.length - 1 ? <span aria-hidden="true">/</span> : null}
          </li>
        ))}
      </ol>
    </nav>
  );
}
