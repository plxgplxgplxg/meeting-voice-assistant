"use client";

import React from "react";
import { Check, CheckCircle2, Copy } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { Spinner } from "@/components/ui/Spinner";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { useOrderStatus } from "@/hooks/useSubscription";
import { cn } from "@/lib/utils";
import type { CheckoutDetails } from "@/types/api";

interface VietQRModalProps {
  isOpen: boolean;
  onClose: () => void;
  checkout: CheckoutDetails | null;
}

type CopyField = "account" | "amount" | "content";

interface DetailRowProps {
  label: string;
  value: string;
  mono?: boolean;
  emphasised?: boolean;
  copyLabel?: string;
  copied?: boolean;
  onCopy?: () => void;
}

function DetailRow({ label, value, mono, emphasised, copyLabel, copied, onCopy }: DetailRowProps) {
  return (
    <div
      className={cn(
        "flex items-center justify-between gap-3 rounded-xl px-3.5 py-2.5 text-sm",
        emphasised ? "bg-surface-hover" : "bg-surface"
      )}
    >
      <span className="text-ink-muted">{label}</span>
      <div className="flex min-w-0 items-center gap-1.5">
        <span className={cn("truncate font-medium text-ink", mono && "font-mono", emphasised && "font-semibold")}>
          {value}
        </span>
        {onCopy && (
          <Button variant="ghost" size="icon-sm" aria-label={copyLabel} title={copyLabel} onClick={onCopy}>
            {copied ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
          </Button>
        )}
      </div>
    </div>
  );
}

const CURRENCY = new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND" });

/**
 * Bank-transfer dialog: QR code, transfer details with copy buttons and live payment status.
 *
 * @param props - Visibility, close handler and the checkout returned by the backend.
 * @returns The dialog, or null when closed.
 */
export function VietQRModal({ isOpen, onClose, checkout }: VietQRModalProps) {
  const { copiedKey, copy } = useCopyToClipboard<CopyField>();
  const order = useOrderStatus(isOpen && checkout ? checkout.order_code : null);
  const isCompleted = order.data?.status === "completed";

  if (!isOpen || !checkout) return null;

  return (
    <Modal title="Thanh Toán VietQR" subtitle={`Mã đơn: ${checkout.order_code}`} size="lg" onClose={onClose}>
      {isCompleted ? (
        <div className="space-y-4 py-8 text-center">
          <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-success-soft text-success">
            <CheckCircle2 aria-hidden="true" className="h-8 w-8" />
          </span>
          <h3 className="text-lg font-medium text-ink">Thanh Toán Thành Công</h3>
          <Button variant="primary" size="lg" onClick={onClose}>
            Đóng
          </Button>
        </div>
      ) : (
        <div className="space-y-5 pt-2">
          <div className="flex flex-col items-center gap-3 rounded-2xl bg-surface p-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={checkout.qr_url}
              alt="Mã VietQR Chuyển Khoản"
              className="h-56 w-56 rounded-xl bg-white object-contain p-2 shadow-hairline"
            />
            <span className="flex items-center gap-2 rounded-full bg-white px-3 py-1 text-[13px] font-medium text-ink-soft shadow-hairline">
              <Spinner className="h-3.5 w-3.5" />
              <span>Đang chờ chuyển khoản</span>
            </span>
          </div>

          <div className="space-y-2">
            <DetailRow label="Ngân Hàng:" value={checkout.bank_code} />
            <DetailRow label="Chủ Tài Khoản:" value={checkout.account_name} />
            <DetailRow
              label="Số Tài Khoản:"
              value={checkout.account_number}
              mono
              copyLabel="Sao chép số tài khoản"
              copied={copiedKey === "account"}
              onCopy={() => void copy("account", checkout.account_number)}
            />
            <DetailRow
              label="Số Tiền:"
              value={CURRENCY.format(checkout.amount)}
              mono
              copyLabel="Sao chép số tiền"
              copied={copiedKey === "amount"}
              onCopy={() => void copy("amount", checkout.amount.toString())}
            />
            <DetailRow
              label="Nội Dung Chuyển Khoản:"
              value={checkout.transfer_content}
              mono
              emphasised
              copyLabel="Sao chép nội dung chuyển khoản"
              copied={copiedKey === "content"}
              onCopy={() => void copy("content", checkout.transfer_content)}
            />
          </div>

          <Alert tone="warning">
            <span>
              Giữ nguyên nội dung chuyển khoản <strong>{checkout.transfer_content}</strong>
            </span>
          </Alert>
        </div>
      )}
    </Modal>
  );
}
