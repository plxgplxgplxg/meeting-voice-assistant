"use client";

import { useI18n } from "@/lib/i18n/I18nProvider";

/** Let the user select Vietnamese or English. */
export function LanguageToggle() {
  const { locale, setLocale, t } = useI18n();
  return (
    <div role="group" aria-label={t("lang")} className="flex gap-1 text-xs">
      {(["vi", "en"] as const).map((value) => (
        <button key={value} type="button" lang={value} aria-pressed={value === locale}
          className="rounded px-2 py-2 aria-pressed:bg-surface aria-pressed:font-semibold"
          onClick={() => setLocale(value)}>{value.toUpperCase()}</button>
      ))}
    </div>
  );
}
