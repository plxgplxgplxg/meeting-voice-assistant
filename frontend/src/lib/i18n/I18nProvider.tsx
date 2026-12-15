"use client";

import { createContext, useContext, useState, type ReactNode } from "react";
import { translate, type Locale, type Translate } from "./index";

const I18n = createContext<{ locale: Locale; setLocale: (locale: Locale) => void; t: Translate }>({
  locale: "vi",
  setLocale: () => undefined,
  t: (key, vars) => translate("vi", key, vars),
});

/** Provide the meeting interface locale and persist changes across visits. */
export function I18nProvider({ initial, children }: { initial: Locale; children: ReactNode }) {
  const [locale, update] = useState(initial);
  function setLocale(value: Locale): void {
    update(value);
    document.documentElement.lang = value;
    document.cookie = `mv-lang=${value}; Path=/; Max-Age=31536000; SameSite=Lax`;
  }
  return <I18n.Provider value={{ locale, setLocale, t: (key, vars) => translate(locale, key, vars) }}>{children}</I18n.Provider>;
}

/** Read the current locale, translator, and language setter. */
export function useI18n() {
  return useContext(I18n);
}
