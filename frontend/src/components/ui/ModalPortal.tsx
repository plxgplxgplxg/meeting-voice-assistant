"use client";

import React, { useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

interface ModalPortalProps {
  children: ReactNode;
  onClose: () => void;
}

/** Open modals, innermost last, so Escape closes only the topmost one. */
const openModals: symbol[] = [];

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

function focusableIn(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter((el) => el.offsetParent !== null);
}

/** First field to focus: an explicit target, then the first text control, then the first control. */
function initialFocusTarget(dialog: HTMLElement): HTMLElement {
  const explicit = dialog.querySelector<HTMLElement>("[data-autofocus]");
  if (explicit) return explicit;
  const items = focusableIn(dialog);
  return items.find((el) => /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) ?? items[0] ?? dialog;
}

/**
 * Render a modal at the end of `document.body`, close it with Escape and manage focus.
 *
 * On mount focus moves into the dialog, Tab and Shift+Tab cycle inside it, and on unmount focus
 * returns to the element that opened it.
 *
 * A `position: fixed` overlay rendered inside an ancestor that has `backdrop-filter`
 * or `transform` (such as the sticky app header) is positioned against that ancestor
 * instead of the viewport, which clips the dialog. Portalling to `body` avoids it.
 *
 * @param props - Modal content and the handler invoked when Escape is pressed.
 * @returns A portal, or null while rendering on the server.
 */
export function ModalPortal({ children, onClose }: ModalPortalProps) {
  const onCloseRef = useRef(onClose);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    const id = Symbol("modal");
    openModals.push(id);
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const dialog = containerRef.current?.querySelector<HTMLElement>('[role="dialog"]') ?? null;
    if (dialog) {
      if (!dialog.hasAttribute("tabindex")) dialog.setAttribute("tabindex", "-1");
      initialFocusTarget(dialog).focus();
    }

    const handleKeyDown = (event: KeyboardEvent): void => {
      if (openModals[openModals.length - 1] !== id) return;
      if (event.key === "Escape") {
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab" || !dialog) return;
      const items = focusableIn(dialog);
      if (items.length === 0) {
        event.preventDefault();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      const active = document.activeElement;
      if (event.shiftKey && (active === first || !dialog.contains(active))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (active === last || !dialog.contains(active))) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      openModals.splice(openModals.indexOf(id), 1);
      if (opener?.isConnected) opener.focus();
    };
  }, []);

  if (typeof document === "undefined") return null;
  return createPortal(<div ref={containerRef}>{children}</div>, document.body);
}
