import { describe, expect, it } from "vitest";
import { supportedLanguages, translationKeys, translationResources } from "@asr-atlas/i18n";
import { createAtlasI18n } from "@asr-atlas/i18n";
import { loginSchema } from "./auth/schemas";

describe("shared localization", () => {
  it("provides a non-empty translation for every key in all supported languages", () => {
    for (const language of supportedLanguages) {
      const resources = translationResources[language].translation;
      for (const key of translationKeys) {
        expect(resources[key], `${language} translation for ${key}`).toBeTruthy();
      }
    }
  });

  it("switches language immediately and persists the preference", async () => {
    let persistedLanguage: string | null = null;
    const runtime = createAtlasI18n({
      getItem: () => persistedLanguage,
      setItem: (_key, value) => {
        persistedLanguage = value;
      },
    });
    await runtime.ready;

    await runtime.setLanguage("te");
    expect(runtime.i18n.t("nav.overview")).toBe("సారాంశం");
    expect(persistedLanguage).toBe("te");

    await runtime.setLanguage("hi");
    expect(runtime.i18n.t("nav.overview")).toBe("अवलोकन");
    expect(persistedLanguage).toBe("hi");
  });

  it("localizes validation messages from schema keys", async () => {
    const runtime = createAtlasI18n({
      getItem: () => null,
      setItem: () => undefined,
    });
    await runtime.ready;
    const issue = loginSchema.safeParse({ identifier: "", password: "short", remember: false })
      .error?.issues[0];

    expect(issue).toBeDefined();
    await runtime.setLanguage("te");
    expect(runtime.i18n.t(issue!.message)).toBe("మీ ఇమెయిల్ లేదా వినియోగదారు పేరును నమోదు చేయండి.");
    await runtime.setLanguage("hi");
    expect(runtime.i18n.t(issue!.message)).toBe("अपना ईमेल या उपयोगकर्ता नाम दर्ज करें।");
  });
});
