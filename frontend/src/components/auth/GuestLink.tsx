"use client";

import { useRouter } from "next/navigation";
import type { MouseEvent, ReactNode } from "react";

import { enterDemo } from "../../lib/teacher";

/** Link que liga a demonstração sem conta antes de abrir o planejamento. */
export function GuestLink({
  href = "/planejar",
  className,
  children,
}: {
  href?: string;
  className?: string;
  children: ReactNode;
}) {
  const router = useRouter();

  const open = (event: MouseEvent<HTMLAnchorElement>) => {
    enterDemo();
    if (
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey ||
      event.button !== 0
    ) {
      return;
    }
    event.preventDefault();
    router.push(href);
  };

  return (
    <a href={href} className={className} onClick={open}>
      {children}
    </a>
  );
}
