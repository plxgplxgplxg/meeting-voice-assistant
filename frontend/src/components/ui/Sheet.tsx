"use client";

import React, { useId, type ReactNode } from "react";
import { X } from "lucide-react";
import { Button } from "./Button";
import { ModalPortal } from "./ModalPortal";
import { Overlay } from "./Overlay";

interface SheetProps {
  title: string;
  onClose: () => void;
  children: ReactNode;
}

/**
 * Right-hand drawer with the same dismissal behaviour as {@link Modal}.
 *
 * @param props - Heading, close handler and scrollable body.
 * @returns The drawer.
 */
export function Sheet({ title, onClose, children }: SheetProps) {
  const titleId = useId();
  return (
    <ModalPortal onClose={onClose}>
      <Overlay onDismiss={onClose} align="end">
        <aside
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
          className="flex h-full w-full max-w-md animate-slide-in-right flex-col bg-white shadow-float"
        >
          <div className="flex items-center justify-between border-b border-line px-5 py-4">
            <h2 id={titleId} className="text-base font-medium tracking-tight text-ink">
              {title}
            </h2>
            <Button variant="ghost" size="icon-sm" aria-label="Đóng" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
          <div className="flex-1 overflow-y-auto p-5">{children}</div>
        </aside>
      </Overlay>
    </ModalPortal>
  );
}
