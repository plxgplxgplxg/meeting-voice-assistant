"use client";

import React, { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { Sparkles } from "lucide-react";
import { WorkspaceAssistant } from "@/components/assistant/WorkspaceAssistant";
import { ResizeHandle } from "@/components/ui/ResizeHandle";
import { useResizableSize } from "@/hooks/useResizableSize";
import { showsFloatingAssistant } from "@/lib/floating-assistant";
import { cn } from "@/lib/utils";

const OPEN_KEY = "workspace_assistant_open";
const WIDTH_KEY = "workspace_assistant_width";
const LIMITS = { min: 320, max: 640 };

/**
 * Right-hand sidebar with the workspace assistant, resizable by dragging its left edge.
 *
 * It sits beside the page and pushes it aside on wide screens, and overlays it on narrow ones. A
 * round button reopens it after it was closed. On the page of one recording it is hidden, because
 * that page has its own assistant tab. The chat mounts on first open and then stays mounted, so an
 * answer keeps streaming while the user follows a card to a recording.
 *
 * @returns The sidebar and the reopen button.
 */
export function AssistantSidebar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [everOpened, setEverOpened] = useState(false);
  const { size, setSize, reset } = useResizableSize({ storageKey: WIDTH_KEY, defaultSize: 400, limits: LIMITS });
  const visible = showsFloatingAssistant(pathname);

  useEffect(() => {
    const stored = localStorage.getItem(OPEN_KEY) === "1";
    // Hydrating from localStorage after mount keeps server and client markup identical.
    /* eslint-disable react-hooks/set-state-in-effect */
    if (stored) {
      setOpen(true);
      setEverOpened(true);
    }
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);

  const change = (next: boolean): void => {
    localStorage.setItem(OPEN_KEY, next ? "1" : "0");
    if (next) setEverOpened(true);
    setOpen(next);
  };

  return (
    <>
      {everOpened && (
        <aside
          aria-label="Trợ lý"
          data-testid="assistant-sidebar"
          style={{ width: size }}
          className={cn(
            "fixed inset-y-0 right-0 z-40 max-w-full border-l border-line bg-white shadow-float",
            "lg:sticky lg:top-0 lg:h-screen lg:shrink-0 lg:shadow-none",
            (!open || !visible) && "hidden"
          )}
        >
          <ResizeHandle
            orientation="vertical"
            value={size}
            limits={LIMITS}
            onChange={setSize}
            onReset={reset}
            label="Đổi chiều rộng trợ lý"
            className="absolute inset-y-0 -left-1.5 z-10 hidden lg:block"
          />
          <div className="h-full p-2">
            <WorkspaceAssistant onClose={() => change(false)} />
          </div>
        </aside>
      )}
      {visible && !open && (
        <button
          type="button"
          aria-label="Mở trợ lý"
          onClick={() => change(true)}
          className="fixed bottom-4 right-4 z-40 flex h-12 w-12 items-center justify-center rounded-full bg-ink text-white shadow-float transition-transform hover:scale-105 focus-visible:outline focus-visible:outline-2 sm:bottom-6 sm:right-6"
        >
          <Sparkles aria-hidden="true" className="h-5 w-5" />
        </button>
      )}
    </>
  );
}
