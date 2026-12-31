import { TextInput as NativeTextInput, type TextInputProps } from "react-native";
import { useTranslation } from "react-i18next";

const fontFamilies = {
  te: "NotoSansTelugu_400Regular",
  hi: "NotoSansDevanagari_400Regular",
  en: "System",
} as const;

export function MobileTextInput({ style, ...props }: TextInputProps) {
  const { i18n } = useTranslation();
  const language = i18n.resolvedLanguage ?? i18n.language;
  const fontFamily =
    fontFamilies[language.startsWith("te") ? "te" : language.startsWith("hi") ? "hi" : "en"];

  return <NativeTextInput {...props} style={[style, { fontFamily }]} />;
}
