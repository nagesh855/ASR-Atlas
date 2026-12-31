import Storage from "expo-sqlite/kv-store";
import { createAtlasI18n } from "@asr-atlas/i18n";

export const mobileI18nRuntime = createAtlasI18n({
  getItem: (key) => Storage.getItemSync(key),
  setItem: (key, value) => Storage.setItemSync(key, value),
});
