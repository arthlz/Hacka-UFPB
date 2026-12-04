import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "../../lib/cn";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

const VARIANTS: Record<Variant, string> = {
  primary:
    "bg-board text-white hover:bg-board-deep disabled:bg-line disabled:text-ink-faint",
  secondary:
    "border border-line-strong bg-sheet text-ink hover:border-ink disabled:border-line disabled:text-ink-faint",
  ghost: "text-ink-soft hover:bg-paper-dim hover:text-ink disabled:text-ink-faint",
  danger:
    "border border-mark-line bg-sheet text-mark-deep hover:bg-mark-tint disabled:text-mark-line",
};

const SIZES: Record<Size, string> = {
  sm: "min-h-10 px-3.5 py-1.5 text-sm",
  md: "min-h-11 px-4 py-2 text-base",
  lg: "min-h-[3.25rem] px-6 py-3 text-base",
};

/** Mesma aparência para `<button>` e para `<Link>`. */
export function buttonClass({
  variant = "primary",
  size = "md",
  className,
}: { variant?: Variant; size?: Size; className?: string } = {}) {
  return cn(
    "btn inline-flex cursor-pointer select-none items-center justify-center gap-2 whitespace-nowrap rounded-control font-semibold no-underline disabled:cursor-not-allowed",
    VARIANTS[variant],
    SIZES[size],
    className,
  );
}

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  isLoading?: boolean;
  icon?: ReactNode;
}

export function Button({
  variant = "primary",
  size = "md",
  isLoading = false,
  icon,
  className,
  children,
  disabled,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={buttonClass({ variant, size, className })}
      disabled={disabled || isLoading}
      aria-busy={isLoading || undefined}
      {...props}
    >
      {isLoading ? (
        <span
          aria-hidden="true"
          className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent"
        />
      ) : (
        icon
      )}
      {children}
    </button>
  );
}
