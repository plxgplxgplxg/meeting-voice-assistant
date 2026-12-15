"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson, type CalendarState } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";

/** View and manage the user's Calendar connection. */
export default function IntegrationsPage() {
  const { t, locale } = useI18n();
  const queries = useQueryClient();
  const key = ["integrations"];
  const calendar = useQuery({ queryKey: key, queryFn: () => fetchApi<CalendarState>("/integrations") });
  const change = useMutation({
    mutationFn: async (connected: boolean) => {
      if (connected) {
        await mutateJson("/integrations/google-calendar", "DELETE");
        return;
      }
      const result = await mutateJson<{ auth_url: string }>("/integrations/google-calendar", "POST");
      window.location.assign(result.auth_url);
    },
    onSuccess: () => queries.invalidateQueries({ queryKey: key }),
  });
  const account = calendar.data?.google_calendar;
  return <section className="space-y-5">
    <h1 className="text-2xl font-semibold">{locale === "vi" ? "Tích hợp" : "Integrations"}</h1>
    <div className="flex max-w-xl flex-wrap items-center justify-between gap-4 rounded-xl border border-line bg-white p-5">
      <div><h2 className="font-medium">Google Calendar</h2>{account?.account_email && <p className="text-sm text-ink-muted">{account.account_email}</p>}</div>
      {account && <Button loading={change.isPending} onClick={() => change.mutate(account.connected)}>
        {account.connected ? (locale === "vi" ? "Ngắt kết nối" : "Disconnect") : t("connect")}
      </Button>}
    </div>
    {(calendar.error || change.error) && <p role="alert">{getErrorMessage(calendar.error || change.error, t("gcal"))}</p>}
  </section>;
}
