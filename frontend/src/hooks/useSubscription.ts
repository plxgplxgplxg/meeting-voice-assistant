"use client";

import { useCallback, useEffect, useRef } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createCheckout,
  getMySubscription,
  getOrderStatus,
  listPlans,
} from "@/lib/api/billing";
import { useAuth } from "@/lib/auth-context";
import { readPendingOrder } from "@/lib/checkout";
import { allowedExportFormats } from "@/lib/plan-display";
import { queryKeys } from "@/lib/query-keys";

const ORDER_POLL_INTERVAL_MS = 2500;

/**
 * Load the plan and quota usage of the signed-in user.
 *
 * @returns Subscription query, disabled while signed out.
 */
export function useSubscription() {
  const { user } = useAuth();
  const userId = user?.id ?? null;

  return useQuery({
    queryKey: queryKeys.subscription(userId),
    queryFn: getMySubscription,
    enabled: userId !== null,
  });
}

/**
 * Load the purchasable plans.
 *
 * @param enabled - Whether the pricing view is open.
 * @returns Plans query.
 */
export function usePlans(enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.plans,
    queryFn: listPlans,
    enabled,
  });
}

/**
 * Payment order of a plan: reuses the unexpired order of this tab, otherwise creates one.
 *
 * Keeping the order in ``sessionStorage`` means reloading the page shows the same QR code, so a
 * transfer already sent still matches the order on screen.
 *
 * @param planSlug - Slug of the plan to buy, or null when none was chosen.
 * @returns Query with the bank transfer details; ``renew`` discards the order and creates another.
 */
export function useCheckoutOrder(planSlug: string | null) {
  const { user } = useAuth();
  const userId = user?.id ?? null;
  const storageKey = `checkout:${userId}:${planSlug}`;
  const query = useQuery({
    queryKey: ["checkout", userId, planSlug],
    queryFn: async () => {
      const saved = readPendingOrder(sessionStorage.getItem(storageKey), Date.now());
      if (saved) return saved;
      const created = await createCheckout(planSlug ?? "");
      sessionStorage.setItem(storageKey, JSON.stringify(created));
      return created;
    },
    enabled: userId !== null && planSlug !== null,
    staleTime: Infinity,
    retry: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
  const forget = useCallback((): void => sessionStorage.removeItem(storageKey), [storageKey]);
  const renew = (): void => {
    forget();
    void query.refetch();
  };
  return { ...query, renew, forget };
}

/**
 * Poll a payment order until it completes, then refresh the subscription.
 *
 * @param orderCode - Order to watch, or null when no checkout is open.
 * @returns Order status query.
 */
export function useOrderStatus(orderCode: string | null) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const refreshedOrder = useRef<string | null>(null);

  const query = useQuery({
    queryKey: queryKeys.order(orderCode ?? ""),
    queryFn: () => getOrderStatus(orderCode ?? ""),
    enabled: orderCode !== null,
    staleTime: 0,
    gcTime: 0,
    refetchInterval: (current) =>
      current.state.data?.status === "completed" ? false : ORDER_POLL_INTERVAL_MS,
  });

  const isCompleted = query.data?.status === "completed";
  const userId = user?.id ?? null;

  useEffect(() => {
    if (!isCompleted || !orderCode || refreshedOrder.current === orderCode) return;
    refreshedOrder.current = orderCode;
    void queryClient.invalidateQueries({ queryKey: queryKeys.subscription(userId) });
  }, [isCompleted, orderCode, userId, queryClient]);

  return query;
}

/**
 * Export formats the current viewer's plan allows.
 *
 * Share-link guests are served by the Free plan, so they get its formats.
 *
 * @returns The allowed formats, or null while the plan is unknown.
 */
export function useAllowedExportFormats(): ReadonlySet<string> | null {
  const { user } = useAuth();
  const subscription = useSubscription();
  const plans = usePlans(true);
  const planSlug = user ? subscription.data?.plan_slug : "free";

  return allowedExportFormats(plans.data, planSlug);
}
