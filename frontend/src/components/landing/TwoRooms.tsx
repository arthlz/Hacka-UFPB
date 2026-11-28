"use client";

import { joinList } from "../../lib/labels";
import { SAMPLE_PAGES } from "../../lib/sample";
import { ClassroomSample } from "./ClassroomSample";
import { useDemoPage } from "./DemoContext";
import { ROOM_A, ROOM_B } from "./roomSample";

const ROOMS = [
  {
    id: "a",
    features: ROOM_A,
    count: 38,
    name: "Escola Estadual, 8º ano B",
    facts: "38 alunos, barulho alto, quadro branco e material impresso",
    action: (page: (typeof SAMPLE_PAGES)[number]) => ({
      title: page.action.title,
      uses: page.action.uses,
    }),
  },
  {
    id: "b",
    features: ROOM_B,
    count: 28,
    name: "Escola Equipada, 8º ano A",
    facts: "28 alunos, barulho moderado, projetor, internet e impresso",
    action: (page: (typeof SAMPLE_PAGES)[number]) => ({
      title: page.equipped.title,
      uses: page.equipped.uses,
    }),
  },
];

/** A mesma página nas duas salas do seed, lado a lado, com a ação que cabe em cada uma. */
export function TwoRooms() {
  const { page } = useDemoPage();
  const current = SAMPLE_PAGES.find((item) => item.page === page) ?? SAMPLE_PAGES[0];

  return (
    <div className="mt-10 grid gap-8 md:grid-cols-2 md:gap-10">
      {ROOMS.map((room) => {
        const action = room.action(current);
        return (
          <article
            key={room.id}
            className="rounded-card bg-sheet p-4 text-ink sm:p-5"
          >
            <ClassroomSample features={room.features} count={room.count} page={current} />
            <h3 className="mt-4 text-lg">{room.name}</h3>
            <p className="text-sm text-ink-soft">{room.facts}</p>
            <p className="mt-4 border-t border-line pt-3">
              <span className="font-bold text-board">Página {current.page}: </span>
              {action.title.toLowerCase()}.
            </p>
            <p className="mt-1 text-sm text-ink-soft">
              Usa {joinList(action.uses) || "nenhum recurso extra"}.{" "}
              {room.id === "a"
                ? "Sem projetor e sem internet, a ação fica no quadro."
                : "Com projetor e internet, a mesma página vira projeção."}
            </p>
          </article>
        );
      })}
    </div>
  );
}
