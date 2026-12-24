"use client";

import React, { useId, type ReactNode } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "./Button";
import { ModalPortal } from "./ModalPortal";
import { Overlay } from "./Overlay";

export type ModalSize = "sm" | "md" | "lg" | "xl";

const SIZE_CLASSES: Record<ModalSize, string> = {
  sm: "max-w-sm",
  md: "max-w-md",
  lg: "max-w-lg",
  xl: "max-w-4xl",
};

interface ModalProps {
  title: string;
  subtitle?: ReactNode;
  size?: ModalSize;
  showCloseButton?: boolean;
  onClose: () => void;
  children: ReactNode;
}

/**
 * Centered dialog: portal, scrim, focus-safe heading, Escape and outside-click to close.
 *
 * Mount it conditionally (``{open && <Modal ... />}``); every dialog of the app goes through
 * here so they all share the same keyboard and accessibility behaviour.
 *
 * @param props - Heading, size, whether to show the close icon, close handler and body.
 * @returns The dialog.
 */
export function Modal({
  title,
  subtitle,
  size = "md",
  showCloseButton = true,
  onClose,
  children,
}: ModalProps) {
  const titleId = useId();
  return (
    <ModalPortal onClose={onClose}>
      <Overlay onDismiss={onClose}>
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
          className={cn(
            "flex max-h-[90vh] w-full animate-pop-in flex-col overflow-hidden rounded-3xl bg-white shadow-float",
            SIZE_CLASSES[size]
          )}
        >
          <div className="flex items-start justify-between gap-4 px-6 pb-3 pt-6">
            <div className="min-w-0">
              <h2 id={titleId} className="text-lg font-medium tracking-tight text-ink">
                {title}
              </h2>
              {subtitle && <div className="mt-0.5 text-[13px] text-ink-muted">{subtitle}</div>}
            </div>
            {showCloseButton && (
              <Button variant="ghost" size="icon-sm" aria-label="Đóng" onClick={onClose} className="-mr-2 -mt-1">
                <X className="h-4 w-4" />
              </Button>
            )}
          </div>
          <div className="overflow-y-auto px-6 pb-6 pt-1.5">{children}</div>
        </div>
      </Overlay>
    </ModalPortal>
  );
}

/**
 * Right-aligned row for the Cancel and Confirm buttons of a dialog.
 *
 * @param props - The buttons.
 * @returns The footer row.
 */
export function ModalActions({ children }: { children: ReactNode }) {
  return <div className="flex justify-end gap-2 pt-2">{children}</div>;
}
