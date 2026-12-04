"use client";

import { Pause, Play } from "lucide-react";

import { SAMPLE_LESSON, SAMPLE_PAGES } from "../../lib/sample";
import { TimeRuler } from "../plan/TimeRuler";
import { ClassroomSample } from "./ClassroomSample";
import { useDemoPage } from "./DemoContext";
import { PageBrief } from "./PageBrief";
import { ROOM_A } from "./roomSample";

/**
 * A janela do produto com a aula de exemplo: a sala, a régua dos 50 minutos e o
 * que o professor recebe para a página escolhida. Tudo responde à régua.
 */
export function HeroStage() {
  const { page, setPage, playing, togglePlay } = useDemoPage();
  const current = SAMPLE_PAGES.find((item) => item.page === page) ?? SAMPLE_PAGES[0];

  return (
    <div className="overflow-hidden rounded-frame bg-sheet shadow-frame">
      <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-2 sm:px-6">
        <p className="min-w-0 truncate text-sm text-ink-soft">
          <span className="font-semibold text-ink">{SAMPLE_LESSON.title}</span>
          <span className="hidden sm:inline">, {SAMPLE_LESSON.room}</span>
        </p>
        <button
          type="button"
          onClick={togglePlay}
          aria-pressed={playing}
          className="btn inline-flex min-h-9 shrink-0 items-center gap-1.5 rounded-control px-2.5 text-sm font-medium text-ink-soft hover:bg-paper-dim hover:text-ink"
        >
          {playing ? (
            <Pause aria-hidden="true" className="h-4 w-4" />
          ) : (
            <Play aria-hidden="true" className="h-4 w-4" />
          )}
          <span className="sr-only sm:not-sr-only">
            {playing ? "Pausar a aula" : "Passar a aula"}
          </span>
        </button>
      </div>

      <div className="border-b border-line px-5 pb-2.5 pt-1.5 sm:px-6">
        <TimeRuler
          label="Linha do tempo da aula de exemplo"
          slots={SAMPLE_PAGES.map((item) => ({
            page: item.page,
            start: item.start,
            end: item.end,
            stuck: item.stuck.length,
            title: item.title,
          }))}
          selected={page}
          onSelect={setPage}
          tone="plain"
        />
      </div>

      <div className="grid lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1fr)]">
        <div className="p-4 sm:p-5">
          <ClassroomSample features={ROOM_A} count={38} page={current} />
        </div>
        <div className="border-t border-line p-5 sm:p-6 lg:border-l lg:border-t-0 lg:px-8">
          <PageBrief />
        </div>
      </div>
    </div>
  );
}
