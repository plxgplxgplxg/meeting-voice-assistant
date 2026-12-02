"use client";

import React, { useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

interface ModalPortalProps {
  children: ReactNode;
  onClose: () => void;
}

/** Open modals, innermost last, so Escape closes only the topmost one. */
const openModals: symbol[] = [];

/**
 * Render a modal at the end of `document.body` and close it with Escape.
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

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    const id = Symbol("modal");
    openModals.push(id);
    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.key === "Escape" && openModals[openModals.length - 1] === id) {
        onCloseRef.current();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      openModals.splice(openModals.indexOf(id), 1);
    };
  }, []);

  if (typeof document === "undefined") return null;
  return createPortal(children, document.body);
}
