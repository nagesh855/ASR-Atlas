import { StyleSheet, Text as NativeText, type TextProps } from "react-native";
import { useTranslation } from "react-i18next";

const fontFamilies = {
  te: { regular: "NotoSansTelugu_400Regular", bold: "NotoSansTelugu_700Bold" },
  hi: { regular: "NotoSansDevanagari_400Regular", bold: "NotoSansDevanagari_700Bold" },
  en: { regular: "System", bold: "System" },
} as const;

export function MobileText({ style, ...props }: TextProps) {
  const { i18n } = useTranslation();
  const language = i18n.resolvedLanguage ?? i18n.language;
  const family =
    fontFamilies[language.startsWith("te") ? "te" : language.startsWith("hi") ? "hi" : "en"];
  const weight = StyleSheet.flatten(style)?.fontWeight;
  const fontFamily =
    weight === "bold" || (typeof weight === "string" && Number(weight) >= 600)
      ? family.bold
      : family.regular;

  return <NativeText {...props} style={[style, { fontFamily }]} />;
}
