import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "../../lib/cn";

type Tone = "neutral" | "info" | "success" | "warning" | "danger";

const TONES: Record<Tone, string> = {
  neutral: "border-line bg-paper-dim text-ink",
  info: "border-pen-line bg-pen-tint text-pen",
  success: "border-board-line bg-board-tint text-board",
  warning: "border-hi-line bg-hi-tint text-hi-deep",
  danger: "border-mark-line bg-mark-tint text-mark-deep",
};

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: Tone;
  icon?: ReactNode;
}

export function Badge({
  tone = "neutral",
  icon,
  className,
  children,
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-badge border px-2.5 py-0.5 text-xs font-bold",
        TONES[tone],
        className,
      )}
      {...props}
    >
      {icon}
      {children}
    </span>
  );
}
