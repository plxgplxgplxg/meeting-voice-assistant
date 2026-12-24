"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowLeft, Check, CheckCircle2, Copy } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button, buttonStyles } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageSpinner, Spinner } from "@/components/ui/Spinner";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { useCheckoutOrder, useOrderStatus, usePlans } from "@/hooks/useSubscription";
import { getErrorMessage } from "@/lib/api";
import { formatCountdown, secondsLeft } from "@/lib/checkout";
import { cn } from "@/lib/utils";
import type { CheckoutDetails } from "@/types/api";

const CURRENCY = new Intl.NumberFormat("vi-VN");

interface TransferRowProps {
  label: string;
  value: string;
  /** Text to put on the clipboard; without it the row has no copy button. */
  copyValue?: string;
  copied: boolean;
  onCopy: (value: string) => void;
}

function TransferRow({ label, value, copyValue, copied, onCopy }: TransferRowProps) {
  return (
    <div className="flex min-h-14 items-center justify-between gap-4 py-2">
      <div className="min-w-0">
        <dt className="text-xs text-ink-muted">{label}</dt>
        <dd className="break-all text-[15px] font-medium tabular-nums text-ink">{value}</dd>
      </div>
      {copyValue && (
        <Button size="sm" onClick={() => onCopy(copyValue)} aria-label={`Sao chép ${label.toLowerCase()}`} className="shrink-0">
          {copied ? <Check aria-hidden="true" className="h-3.5 w-3.5 text-success" /> : <Copy aria-hidden="true" className="h-3.5 w-3.5" />}
          {copied ? "Đã chép" : "Chép"}
        </Button>
      )}
    </div>
  );
}

function PaidView({ planName }: { planName: string }) {
  return (
    <Card className="mx-auto max-w-md space-y-4 py-12 text-center">
      <CheckCircle2 aria-hidden="true" className="mx-auto h-12 w-12 text-success" />
      <div role="status">
        <h1 className="text-xl font-medium text-ink">Đã nhận thanh toán</h1>
        <p className="mt-1 text-sm text-ink-muted">{planName} đã được kích hoạt.</p>
      </div>
      <Link href="/home" className={buttonStyles({ variant: "primary", size: "lg" })}>Về trang chủ</Link>
    </Card>
  );
}

function TransferView({ order, planName, onRenew, onPaid }: {
  order: CheckoutDetails;
  planName: string;
  onRenew: () => void;
  onPaid: () => void;
}) {
  const { copiedKey, copy } = useCopyToClipboard<string>();
  const status = useOrderStatus(order.order_code);
  const [now, setNow] = useState(() => Date.now());
  const paid = status.data?.status === "completed";
  const remaining = secondsLeft(order.expires_at, now);
  const expired = remaining === 0;

  useEffect(() => {
    if (paid) {
      onPaid();
      return;
    }
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [paid, onPaid]);

  if (paid) return <PaidView planName={planName} />;

  const row = (key: string) => ({ copied: copiedKey === key, onCopy: (value: string) => void copy(key, value) });

  return (
    <Card padded={false} className="grid overflow-hidden md:grid-cols-2">
      <section aria-label="Mã QR" className="flex flex-col items-center justify-center gap-4 border-b border-line bg-surface/60 p-6 md:border-b-0 md:border-r md:p-8">
        <div className="relative rounded-2xl bg-white p-3 shadow-hairline">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={order.qr_url} alt={`Mã VietQR chuyển ${CURRENCY.format(order.amount)} đồng`}
            className={cn("h-64 w-64 object-contain", expired && "opacity-10")} />
          {expired && (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3">
              <p className="text-sm font-medium text-ink">Mã đã hết hạn</p>
              <Button variant="primary" onClick={onRenew}>Tạo mã mới</Button>
            </div>
          )}
        </div>
        {!expired && (
          <p className="flex items-center gap-2 text-sm text-ink-soft">
            <Spinner className="h-3.5 w-3.5" />
            Đang chờ chuyển khoản
            <span className="tabular-nums text-ink-muted">{formatCountdown(remaining)}</span>
          </p>
        )}
        <a href={order.qr_url} target="_blank" rel="noreferrer" className="text-sm underline underline-offset-4 md:hidden">Mở ảnh QR để lưu</a>
      </section>

      <section aria-label="Thông tin chuyển khoản" className="p-6 md:p-8">
        <p className="text-sm text-ink-muted">{planName}, 1 tháng</p>
        <p className="mt-1 text-3xl font-medium tracking-tight tabular-nums text-ink">{CURRENCY.format(order.amount)}₫</p>
        <dl className="mt-5 divide-y divide-line border-y border-line">
          <TransferRow label="Ngân hàng" value={order.bank_code} {...row("bank")} />
          <TransferRow label="Chủ tài khoản" value={order.account_name} {...row("name")} />
          <TransferRow label="Số tài khoản" value={order.account_number} copyValue={order.account_number} {...row("account")} />
          <TransferRow label="Số tiền" value={`${CURRENCY.format(order.amount)}₫`} copyValue={String(order.amount)} {...row("amount")} />
          <TransferRow label="Nội dung" value={order.transfer_content} copyValue={order.transfer_content} {...row("content")} />
        </dl>
        <p className="mt-4 text-[13px] text-ink-muted">Nhập đúng nội dung để gói được kích hoạt tự động.</p>
        {status.isError && <Alert className="mt-4" tone="warning">Chưa kiểm tra được giao dịch. Hệ thống sẽ tự thử lại.</Alert>}
      </section>
    </Card>
  );
}

/**
 * Bank transfer page: QR code on one side, the same details with copy buttons on the other.
 *
 * The page polls the order and switches to the confirmation as soon as SePay reports the transfer.
 *
 * @returns The checkout page body.
 */
export function CheckoutPanel() {
  const planSlug = useSearchParams().get("plan");
  const plans = usePlans(true);
  const { data: order, error, isLoading, isFetching, renew, forget } = useCheckoutOrder(planSlug);
  const planName = plans.data?.find((plan) => plan.slug === planSlug)?.name ?? "Gói trả phí";

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <Link href="/settings/billing" className="inline-flex items-center gap-1.5 text-sm text-ink-muted hover:text-ink">
        <ArrowLeft aria-hidden="true" className="h-4 w-4" />
        Gói cước
      </Link>
      <h1 className="sr-only">Thanh toán</h1>
      {!planSlug && <Alert tone="info">Hãy chọn một gói ở trang Gói cước.</Alert>}
      {error && (
        <Alert action={<Button size="sm" onClick={renew} loading={isFetching}>Thử lại</Button>}>
          {getErrorMessage(error, "Không tạo được mã thanh toán.")}
        </Alert>
      )}
      {isLoading && <PageSpinner className="py-24" />}
      {order && !error && <TransferView key={order.order_code} order={order} planName={planName} onRenew={renew} onPaid={forget} />}
    </div>
  );
}
