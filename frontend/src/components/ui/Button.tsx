import React, { forwardRef, type ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";
import { Spinner } from "./Spinner";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "danger-outline";
export type ButtonSize = "sm" | "md" | "lg" | "icon" | "icon-sm";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-full font-medium whitespace-nowrap select-none " +
  "transition-[background-color,box-shadow,opacity,transform] duration-150 " +
  "active:scale-[0.98] disabled:pointer-events-none disabled:opacity-45";

const VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-ink text-white hover:bg-ink/85",
  secondary: "bg-white text-ink shadow-hairline hover:bg-surface hover:shadow-hairline-hover",
  ghost: "bg-transparent text-ink-soft hover:bg-black/5 hover:text-ink",
  danger: "bg-danger text-white hover:bg-danger/90",
  "danger-outline": "bg-white text-danger-ink shadow-hairline hover:bg-danger-soft",
};

const SIZES: Record<ButtonSize, string> = {
  sm: "h-8 px-3.5 text-[13px]",
  md: "h-9 px-4 text-sm",
  lg: "h-11 px-6 text-sm",
  icon: "h-9 w-9 text-sm",
  "icon-sm": "h-8 w-8 text-sm",
};

interface ButtonStyleOptions {
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
}

/**
 * Class list of a button, shared by real buttons and links that look like buttons.
 *
 * @param options - Visual variant, size and extra classes.
 * @returns The merged class string.
 */
export function buttonStyles({
  variant = "secondary",
  size = "md",
  className,
}: ButtonStyleOptions = {}): string {
  return cn(BASE, VARIANTS[variant], SIZES[size], className);
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement>, ButtonStyleOptions {
  loading?: boolean;
}

/**
 * Pill-shaped button.
 *
 * ``loading`` disables the button and shows a spinner before the label; the caller still
 * decides the label so the busy wording stays in the feature that owns it.
 *
 * @param props - Native button props plus ``variant``, ``size`` and ``loading``.
 * @returns The button element.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant, size, className, loading = false, disabled, type = "button", children, ...rest },
  ref
) {
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || loading}
      className={buttonStyles({ variant, size, className })}
      {...rest}
    >
      {loading && <Spinner />}
      {children}
    </button>
  );
});
