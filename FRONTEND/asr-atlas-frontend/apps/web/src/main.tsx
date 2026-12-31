import React from "react";
import ReactDOM from "react-dom/client";
import { I18nextProvider } from "react-i18next";
import App from "./App";
import { atlasI18nRuntime } from "./i18n";
import "./styles.css";
import "@fontsource/noto-sans-telugu/400.css";
import "@fontsource/noto-sans-telugu/700.css";
import "@fontsource/noto-sans-devanagari/400.css";
import "@fontsource/noto-sans-devanagari/700.css";

const root = ReactDOM.createRoot(document.getElementById("root")!);

void atlasI18nRuntime.ready
  .then(() => {
    document.documentElement.lang =
      atlasI18nRuntime.i18n.resolvedLanguage ?? atlasI18nRuntime.i18n.language;
    root.render(
      <React.StrictMode>
        <I18nextProvider i18n={atlasI18nRuntime.i18n}>
          <App />
        </I18nextProvider>
      </React.StrictMode>,
    );
  })
  .catch((error: unknown) => {
    root.render(
      <main role="alert">
        <h1>Unable to initialize application translations</h1>
        <p>{error instanceof Error ? error.message : "Translation initialization failed."}</p>
      </main>,
    );
  });
