import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";
import { useTranslation } from "react-i18next";

export function FormField({
  label,
  htmlFor,
  hint,
  error,
  children,
}: {
  label: string;
  htmlFor: string;
  hint?: string;
  error?: string;
  children: ReactNode;
}) {
  return (
    <div className="ds-form-field">
      <label htmlFor={htmlFor}>{label}</label>
      {children}
      {error ? (
        <p className="ds-field-error" id={`${htmlFor}-error`}>
          {error}
        </p>
      ) : hint ? (
        <p className="ds-field-hint" id={`${htmlFor}-hint`}>
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input className="ds-input" {...props} />;
}

export function DateInput(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input className="ds-input" type="date" {...props} />;
}

export function Select({ children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className="ds-select" {...props}>
      {children}
    </select>
  );
}

export function SearchInput({
  label,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label?: string }) {
  const { t } = useTranslation();
  return (
    <div className="ds-search">
      <svg aria-hidden="true" viewBox="0 0 24 24">
        <path d="m21 21-4.35-4.35m1.35-5.15a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0Z" />
      </svg>
      <input
        aria-label={label ?? t("common.search")}
        className="ds-input"
        type="search"
        {...props}
      />
    </div>
  );
}
