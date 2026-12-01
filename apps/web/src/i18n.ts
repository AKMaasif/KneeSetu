import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import ar from "./i18n/ar.json";
import en from "./i18n/en.json";
import hi from "./i18n/hi.json";

const stored = localStorage.getItem("kneesetu.lang");
const initial = stored === "hi" || stored === "ar" || stored === "en" ? stored : "en";

void i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    hi: { translation: hi },
    ar: { translation: ar },
  },
  lng: initial,
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

export function applyLanguage(lang: string) {
  const next = lang === "hi" || lang === "ar" ? lang : "en";
  void i18n.changeLanguage(next);
  localStorage.setItem("kneesetu.lang", next);
  document.documentElement.lang = next;
  document.documentElement.dir = next === "ar" ? "rtl" : "ltr";
}

applyLanguage(initial);

export default i18n;
