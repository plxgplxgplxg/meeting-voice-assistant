import { vi } from "./dict.vi.ts";
import { en } from "./dict.en.ts";

export type I18nKey = keyof typeof vi;
export type Locale = "vi" | "en";
export type Translate = (key: I18nKey, vars?: Record<string, string | number>) => string;

const dictionaries: Record<Locale, Record<I18nKey, string>> = { vi, en };

/** Translate a prototype label and interpolate supplied variables. */
export function translate(locale: Locale, key: I18nKey, vars: Record<string, string | number> = {}): string {
  return dictionaries[locale][key].replace(/\{(\w+)\}/g, (placeholder, name: string) =>
    Object.hasOwn(vars, name) ? String(vars[name]) : placeholder
  );
}
