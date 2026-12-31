import { createAtlasI18n } from "@asr-atlas/i18n";

export const atlasI18nRuntime = createAtlasI18n({
  getItem(key) {
    return typeof window === "undefined" ? null : window.localStorage.getItem(key);
  },
  setItem(key, value) {
    if (typeof window === "undefined") {
      throw new Error("Language preferences can only be saved in a browser.");
    }
    window.localStorage.setItem(key, value);
  },
});
