"use client";

import { SAMPLE_LESSON, SAMPLE_PAGES } from "../../lib/sample";
import { TimeRuler } from "../plan/TimeRuler";
import { ClassroomSample } from "./ClassroomSample";
import { useDemoPage } from "./DemoContext";
import { ROOM_A } from "./roomSample";

/**
 * A sala e a régua da aula. Escolher uma faixa muda a cena: quem trava levanta
 * a mão de dúvida, o professor se posiciona e o quadro mostra a próxima conta.
 */
export function HeroStage() {
  const { page, setPage } = useDemoPage();
  const current = SAMPLE_PAGES.find((item) => item.page === page) ?? SAMPLE_PAGES[0];

  return (
    <div>
      <ClassroomSample features={ROOM_A} count={38} page={current} />
      <div className="mt-5">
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
      <p className="mt-2 text-sm text-ink-soft">
        Cada faixa é uma página, na largura do tempo que ela ocupa. Cada risco
        vermelho é um aluno que trava ali. Escolha uma página: a sala acima muda.
      </p>
      <p className="mt-1 text-sm text-ink-soft">
        Aula de exemplo: {SAMPLE_LESSON.title}, {SAMPLE_LESSON.minutes} min,{" "}
        {SAMPLE_LESSON.room}.
      </p>
    </div>
  );
}
