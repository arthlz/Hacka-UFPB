import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Planejar aula" };

export default function PlanejarLayout({ children }: { children: ReactNode }) {
  return children;
}
