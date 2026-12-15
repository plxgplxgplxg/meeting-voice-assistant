"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useEffect, useRef, type FormEvent } from "react";
import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";
import { getErrorMessage } from "@/lib/api";
import { searchWorkspace, type SearchResponse } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { foldText } from "@/lib/text-fold";

const groupKeys = { meetings: "g_meetings", moments: "g_moments", tasks: "g_tasks" } as const;
const groups = ["meetings", "moments", "tasks"] as const;
const tokens = new RegExp("[\\p{L}\\p{N}]+", "gu");
const splitWords = new RegExp("([\\p{L}\\p{M}\\p{N}]+)", "gu");

function MatchText({ text, terms }: { text: string; terms: string[] }) {
  const words = terms.flatMap((term) => foldText(term).match(tokens) ?? []);
  return text.split(splitWords).map((part, index) => {
    const token = foldText(part);
    return words.some((word) => word.length <= 3 ? token === word : token.includes(word))
      ? <mark key={index} className="rounded-sm bg-warning-soft text-ink">{part}</mark> : part;
  });
}

/** Search meetings or transfer a question to the workspace assistant. */
export function CommandPalette({ onClose }: { onClose: () => void }) {
  const { t, locale } = useI18n();
  const router = useRouter();
  const projectId = usePathname().match(/^\/projects\/([0-9a-f-]{36})(?:\/|$)/i)?.[1];
  const [allProjects, setAllProjects] = useState(false);
  const scope = projectId && !allProjects ? `project:${projectId}` : "all";
  const [query, setQuery] = useState("");
  const [ask, setAsk] = useState(false);
  const [selection, setSelection] = useState<string>();
  const searchMode = useRef<HTMLButtonElement>(null);
  const askMode = useRef<HTMLButtonElement>(null);
  const [state, setState] = useState<{ query: string; scope: string; result?: SearchResponse; error?: string }>();
  const result = state?.query === query && state.scope === scope ? state.result : undefined;

  useEffect(() => {
    if (!query.trim() || ask) return;
    const controller = new AbortController();
    let hasHybrid = false;
    const show = (mode: "lexical" | "hybrid") => {
      void searchWorkspace(query, mode, controller.signal, scope).then((found) => {
        if (controller.signal.aborted || (mode === "lexical" && hasHybrid)) return;
        hasHybrid ||= mode === "hybrid";
        setState({ query, scope, result: found });
      }).catch((cause: unknown) => {
        if (mode === "lexical" && !controller.signal.aborted && !hasHybrid) {
          setState({ query, scope, error: getErrorMessage(cause, t("no_results")) });
        }
      });
    };
    const lexical = setTimeout(() => show("lexical"), 120);
    const hybrid = setTimeout(() => show("hybrid"), 450);
    return () => { controller.abort(); clearTimeout(lexical); clearTimeout(hybrid); };
  }, [query, ask, t, scope]);

  const entries = groups.flatMap((group) => (result?.groups[group] ?? []).map((hit) => {
    const params = new URLSearchParams();
    if (group === "tasks") params.set("task", hit.result_id);
    if (hit.start_time !== null) params.set("t", String(hit.start_time));
    return { group, hit, href: `/meetings/${hit.meeting_id}${params.size ? "?" + params : ""}` };
  }));

  const index = entries.findIndex((entry) => entry.hit.result_id === selection);
  const cursor = Math.max(0, index);
  const meetingIds = Array.from(new Set(entries.map((entry) => entry.hit.meeting_id))).slice(0, 50);
  const searchScope = new URLSearchParams({ q: query, meetings: meetingIds.join(",") });

  function submit(event: FormEvent): void {
    event.preventDefault();
    const prompt = new URLSearchParams({ q: query.trim() });
    if (scope !== "all" && projectId) prompt.set("project", projectId);
    const next = ask && query.trim() ? `/assistant?${prompt}` : entries[cursor]?.href;
    if (!next) return;
    onClose();
    router.push(next);
  }

  return <Modal title={t("search_ph")} onClose={onClose} size="lg">
    <form className="space-y-3" onSubmit={submit}>
      <div className="flex gap-2">
        <Button ref={searchMode} type="button" variant={ask ? "ghost" : "secondary"} onClick={() => setAsk(false)}>{t("mode_search")}</Button>
        <Button ref={askMode} type="button" variant={ask ? "secondary" : "ghost"} onClick={() => setAsk(true)}>{t("mode_ask")}</Button>
      </div>
      {projectId && <Button type="button" size="sm" variant="secondary" onClick={() => {
        setSelection(undefined);
        setAllProjects(!allProjects);
      }}>{allProjects
        ? (locale === "vi" ? "Chỉ tìm trong dự án này" : "Search this project")
        : (locale === "vi" ? "Mở rộng ra tất cả" : "Search all meetings")}</Button>}
      <input autoFocus maxLength={300} aria-label={t("search_ph")} value={query} placeholder={t(ask ? "ask_ph" : "search_ph")}
        className="w-full rounded-lg border border-line px-3 py-2.5"
        onChange={(event) => { setQuery(event.target.value); setSelection(undefined); }}
        onKeyDown={(event) => {
          if (event.key === "Tab" && !event.shiftKey) {
            event.preventDefault();
            setAsk(!ask);
            (ask ? searchMode : askMode).current?.focus();
          } else if (!ask && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
            event.preventDefault();
            const offset = event.key === "ArrowDown" ? 1 : -1;
            setSelection(entries[Math.max(0, Math.min(entries.length - 1, cursor + offset))]?.hit.result_id);
          }
        }} />
      {ask ? <Button type="submit">{t("ask")}</Button> : <>
        <div className="flex flex-wrap gap-2">{[
          ...(result?.parsed.tags ?? []).map((tag) => "#" + tag),
          ...(result?.parsed.people ?? []).map((person) => "@" + person),
          ...(result?.parsed.project_labels ?? []),
          ...(result?.parsed.period ? [result.parsed.period.map((value) =>
            new Date(value).toLocaleDateString(locale, { timeZone: "Asia/Ho_Chi_Minh" })).join(" – ")] : []),
        ].map((label) => <span key={label} className="rounded-full bg-surface px-2 py-1 text-xs">{label}</span>)}</div>
        {state?.query === query && state.scope === scope && state.error && <p role="alert">{state.error}</p>}
        {result && entries.length === 0 && <p className="text-sm text-ink-muted">{t("no_results")}</p>}
        {meetingIds.length > 0 && <Link onClick={onClose} className="inline-block text-sm underline"
          href={`/assistant?${searchScope}`}>
          {locale === "vi" ? "Hỏi AI về các kết quả này" : "Ask AI about these results"}
        </Link>}
        {groups.map((group) => entries.some((row) => row.group === group) && <section key={group}>
          <h3 className="my-2 text-sm font-medium">{t(groupKeys[group])}</h3>
          <ul>{entries.map((entry, index) => entry.group === group && <li key={entry.hit.result_id}>
            <Link onClick={onClose} href={entry.href} onMouseEnter={() => setSelection(entry.hit.result_id)}
              className={`block rounded-lg px-3 py-2 text-sm ${cursor === index ? "bg-surface" : ""}`}>
              <span className="block break-words"><MatchText text={entry.hit.text} terms={result?.parsed.terms ?? []} /></span>
              {group !== "meetings" && <small className="text-ink-muted">{entry.hit.meeting_title}</small>}
            </Link>
          </li>)}</ul>
        </section>)}
      </>}
    </form>
  </Modal>;
}
