"use client";

import React, { useEffect } from "react";
import { Undo2 } from "lucide-react";
import { Button } from "./Button";

const AUTO_DISMISS_MS = 15_000;

interface UndoToastProps {
  message: string;
  isUndoing: boolean;
  onUndo?: () => void;
  onDismiss: () => void;
}

/**
 * Bottom toast confirming an applied change, with a one-click undo.
 *
 * @param props - Message, whether the undo is running, and the callbacks.
 * @returns The toast, which dismisses itself after 15 seconds.
 */
export function UndoToast({ message, isUndoing, onUndo, onDismiss }: UndoToastProps) {
  useEffect(() => {
    const timer = setTimeout(onDismiss, AUTO_DISMISS_MS);
    return () => clearTimeout(timer);
  }, [onDismiss]);

  return (
    <div
      role="status"
      className="fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 animate-pop-in items-center gap-3 rounded-full bg-ink py-1.5 pl-5 pr-1.5 text-sm text-white shadow-float"
    >
      <span>{message}</span>
      {onUndo && <Button
        onClick={onUndo}
        loading={isUndoing}
        variant="secondary"
        size="sm"
        className="shadow-none"
      >
        {!isUndoing && <Undo2 aria-hidden="true" className="h-3.5 w-3.5" />}
        <span>Hoàn tác</span>
      </Button>}
    </div>
  );
}
