import type { ReactElement, ReactNode } from "react";
import { render as testingLibraryRender, type RenderOptions } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import { createAtlasI18n } from "@asr-atlas/i18n";

const testI18nRuntime = createAtlasI18n({
  getItem: () => "en",
  setItem: () => undefined,
});

function TestProvider({ children }: { children: ReactNode }) {
  return <I18nextProvider i18n={testI18nRuntime.i18n}>{children}</I18nextProvider>;
}

export function render(ui: ReactElement, options?: Omit<RenderOptions, "wrapper">) {
  return testingLibraryRender(ui, { wrapper: TestProvider, ...options });
}

export * from "@testing-library/react";
