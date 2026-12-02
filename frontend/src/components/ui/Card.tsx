import React, { type HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  padded?: boolean;
}

/**
 * White surface with the hairline ring used for every panel.
 *
 * @param props - Native div props; ``padded`` (default) adds the standard inner padding.
 * @returns The card container.
 */
export function Card({ padded = true, className, ...rest }: CardProps) {
  return (
    <div
      className={cn("rounded-2xl bg-white shadow-hairline", padded && "p-5", className)}
      {...rest}
    />
  );
}

interface InsetProps extends HTMLAttributes<HTMLElement> {
  as?: "div" | "li";
}

/**
 * Muted rounded block for nested content (a quote, a value, a row inside a card).
 *
 * @param props - Native element props; ``as`` renders a list item when placed in a list.
 * @returns The inset container.
 */
export function Inset({ as: Tag = "div", className, ...rest }: InsetProps) {
  return <Tag className={cn("rounded-xl bg-surface px-3.5 py-3", className)} {...rest} />;
}
