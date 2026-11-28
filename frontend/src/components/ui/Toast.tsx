"use client";

import {
  createContext,
  useCallback,
  useContext,
  useId,
  useState,
  type ReactNode,
} from "react";

import { cn } from "../../lib/cn";

type Tone = "info" | "success" | "warning" | "danger";

interface ToastItem {
  id: string;
  message: string;
  tone: Tone;
}

interface ToastContextValue {
  push: (message: string, tone?: Tone) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

const TONES: Record<Tone, string> = {
  info: "border-indigo-300 bg-indigo-50 text-indigo-950",
  success: "border-emerald-300 bg-emerald-50 text-emerald-950",
  warning: "border-amber-300 bg-amber-50 text-amber-950",
  danger: "border-red-300 bg-red-50 text-red-950",
};

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const base = useId();

  const push = useCallback(
    (message: string, tone: Tone = "info") => {
      const id = `${base}-${Date.now()}-${Math.random().toString(36).slice(2)}`;
      setItems((previous) => [...previous, { id, message, tone }]);
      window.setTimeout(() => {
        setItems((previous) => previous.filter((item) => item.id !== id));
      }, 6000);
    },
    [base],
  );

  return (
    <ToastContext.Provider value={{ push }}>
      {children}
      <div
        className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2 p-2"
        aria-live="polite"
        aria-atomic="false"
      >
        {items.map((item) => (
          <div
            key={item.id}
            role="status"
            className={cn(
              "pointer-events-auto rounded-card border px-4 py-3 text-sm font-medium shadow-overlay",
              TONES[item.tone],
            )}
          >
            <div className="flex items-start justify-between gap-3">
              <span>{item.message}</span>
              <button
                type="button"
                onClick={() =>
                  setItems((previous) =>
                    previous.filter((entry) => entry.id !== item.id),
                  )
                }
                className="rounded px-1 text-lg leading-none opacity-70 hover:opacity-100"
                aria-label="Dispensar aviso"
              >
                ×
              </button>
            </div>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast precisa estar dentro de ToastProvider.");
  }
  return context;
}
