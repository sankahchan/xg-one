import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./en.json";
import my from "./my.json";

const language = localStorage.getItem("xg-lang") || "en";

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    my: { translation: my },
  },
  lng: language,
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

export default i18n;
