import React, {
  forwardRef,
  useId,
  type InputHTMLAttributes,
  type ReactNode,
  type TextareaHTMLAttributes,
} from "react";
import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

const CONTROL_BASE =
  "w-full rounded-xl border border-black/10 bg-white text-sm text-ink placeholder:text-ink-faint " +
  "transition-[border-color,box-shadow] duration-150 outline-none hover:border-black/20 " +
  "focus:border-ink/60 focus:ring-4 focus:ring-black/5 disabled:cursor-not-allowed disabled:bg-surface disabled:text-ink-muted";

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  leadingIcon?: LucideIcon;
}

/**
 * Single-line text input with an optional icon inside the left edge.
 *
 * @param props - Native input props plus ``leadingIcon``.
 * @returns The input element, wrapped when an icon is present.
 */
export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { leadingIcon: Icon, className, ...rest },
  ref
) {
  const control = (
    <input
      ref={ref}
      className={cn(CONTROL_BASE, "h-10 px-3.5", Icon && "pl-10", className)}
      {...rest}
    />
  );
  if (!Icon) return control;
  return (
    <div className="relative">
      <Icon
        aria-hidden="true"
        className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-faint"
      />
      {control}
    </div>
  );
});

/**
 * Multi-line text input styled like {@link Input}.
 *
 * @param props - Native textarea props.
 * @returns The textarea element.
 */
export const TextArea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(
  function TextArea({ className, ...rest }, ref) {
    return (
      <textarea ref={ref} className={cn(CONTROL_BASE, "px-3.5 py-2.5 leading-relaxed", className)} {...rest} />
    );
  }
);

interface FieldLabelProps {
  htmlFor: string;
  children: ReactNode;
}

function FieldLabel({ htmlFor, children }: FieldLabelProps) {
  return (
    <label htmlFor={htmlFor} className="mb-1.5 block text-[13px] font-medium text-ink-soft">
      {children}
    </label>
  );
}

interface TextFieldProps extends InputProps {
  label: string;
}

/**
 * Labelled input whose label is bound to the control, so clicking the label focuses it and
 * assistive technology reads it.
 *
 * @param props - The visible ``label`` plus any {@link Input} props.
 * @returns The field block.
 */
export function TextField({ label, id, ...rest }: TextFieldProps) {
  const generated = useId();
  const inputId = id ?? generated;
  return (
    <div>
      <FieldLabel htmlFor={inputId}>{label}</FieldLabel>
      <Input id={inputId} {...rest} />
    </div>
  );
}

interface TextAreaFieldProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
}

/**
 * Labelled textarea, the multi-line counterpart of {@link TextField}.
 *
 * @param props - The visible ``label`` plus any textarea props.
 * @returns The field block.
 */
export function TextAreaField({ label, id, ...rest }: TextAreaFieldProps) {
  const generated = useId();
  const inputId = id ?? generated;
  return (
    <div>
      <FieldLabel htmlFor={inputId}>{label}</FieldLabel>
      <TextArea id={inputId} {...rest} />
    </div>
  );
}
