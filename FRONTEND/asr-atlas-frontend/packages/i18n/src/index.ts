import i18next, { type i18n, type TFunction } from "i18next";
import { initReactI18next } from "react-i18next";
import {
  languageNames,
  supportedLanguages,
  translationKeys,
  translationResources,
  type SupportedLanguage,
} from "./resources";
export { translateDemoLabel } from "./demoLabels";

export { languageNames, supportedLanguages, translationKeys, type SupportedLanguage };
export { translationResources };

export const languagePreferenceKey = "asr-atlas.language";

export interface LanguagePreferenceStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export interface AtlasI18nRuntime {
  i18n: i18n;
  ready: Promise<TFunction>;
  setLanguage(language: SupportedLanguage): Promise<void>;
}

export function isSupportedLanguage(language: string): language is SupportedLanguage {
  return supportedLanguages.includes(language as SupportedLanguage);
}

export function createAtlasI18n(storage: LanguagePreferenceStorage): AtlasI18nRuntime {
  const storedLanguage = storage.getItem(languagePreferenceKey);
  const initialLanguage =
    storedLanguage && isSupportedLanguage(storedLanguage) ? storedLanguage : "en";
  const instance = i18next.createInstance();
  const ready = instance.use(initReactI18next).init({
    resources: translationResources,
    lng: initialLanguage,
    fallbackLng: "en",
    supportedLngs: [...supportedLanguages],
    defaultNS: "translation",
    keySeparator: false,
    nsSeparator: false,
    interpolation: { escapeValue: false },
    returnNull: false,
    initImmediate: false,
  });

  return {
    i18n: instance,
    ready,
    async setLanguage(language) {
      if (!isSupportedLanguage(language)) {
        throw new Error(`Unsupported language: ${language}`);
      }
      await instance.changeLanguage(language);
      storage.setItem(languagePreferenceKey, language);
    },
  };
}
