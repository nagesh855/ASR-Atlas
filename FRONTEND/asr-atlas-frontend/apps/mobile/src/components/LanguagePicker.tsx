import { useState } from "react";
import { Pressable, View } from "react-native";
import { languageNames, supportedLanguages, type SupportedLanguage } from "@asr-atlas/i18n";
import { useTranslation } from "react-i18next";
import { mobileI18nRuntime } from "../i18n";
import { MobileText } from "./MobileText";

export function LanguagePicker() {
  const { t, i18n } = useTranslation();
  const [error, setError] = useState("");
  const currentLanguage = i18n.resolvedLanguage ?? i18n.language;

  async function selectLanguage(language: SupportedLanguage) {
    setError("");
    try {
      await mobileI18nRuntime.setLanguage(language);
    } catch {
      setError(t("settings.languageError"));
    }
  }

  return (
    <View style={{ gap: 6 }}>
      <MobileText accessibilityRole="text" style={{ fontSize: 12, fontWeight: "700" }}>
        {t("language.label")}
      </MobileText>
      <View
        accessibilityRole="radiogroup"
        style={{ flexDirection: "row", flexWrap: "wrap", gap: 6 }}
      >
        {supportedLanguages.map((language) => (
          <Pressable
            accessibilityRole="radio"
            accessibilityState={{ checked: currentLanguage === language }}
            key={language}
            onPress={() => void selectLanguage(language)}
            style={{
              borderColor: currentLanguage === language ? "#176b87" : "#d8e2e6",
              borderRadius: 7,
              borderWidth: 1,
              paddingHorizontal: 10,
              paddingVertical: 7,
            }}
          >
            <MobileText style={{ fontSize: 12, fontWeight: "700" }}>
              {languageNames[language]}
            </MobileText>
          </Pressable>
        ))}
      </View>
      {error ? (
        <MobileText accessibilityRole="alert" style={{ color: "#9a3029", fontSize: 12 }}>
          {error}
        </MobileText>
      ) : null}
    </View>
  );
}
