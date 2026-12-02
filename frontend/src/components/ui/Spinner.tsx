import React from "react";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface SpinnerProps {
  className?: string;
}

/**
 * Indeterminate loading indicator that inherits the surrounding text colour.
 *
 * @param props - Optional class names, typically a size such as ``w-5 h-5``.
 * @returns The spinning icon.
 */
export function Spinner({ className }: SpinnerProps) {
  return <Loader2 aria-hidden="true" className={cn("w-4 h-4 animate-spin shrink-0", className)} />;
}

/**
 * Centered spinner used while a page or a panel loads its first data.
 *
 * @param props - ``className`` adjusts the vertical padding of the container.
 * @returns The loading placeholder.
 */
export function PageSpinner({ className }: SpinnerProps) {
  return (
    <div className={cn("flex justify-center py-20 text-ink-muted", className)}>
      <Spinner className="w-6 h-6" />
    </div>
  );
}
