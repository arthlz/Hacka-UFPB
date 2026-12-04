"use client";

import { cn } from "../../lib/cn";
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
    facts: "28 alunos, barulho moderado, projetor, internet e material impresso",
    action: (page: (typeof SAMPLE_PAGES)[number]) => ({
      title: page.equipped.title,
      uses: page.equipped.uses,
    }),
  },
];

/** A mesma página nas duas salas do seed, lado a lado, com a ação que cabe em cada uma. */
export function TwoRooms() {
  const { page, setPage } = useDemoPage();
  const current = SAMPLE_PAGES.find((item) => item.page === page) ?? SAMPLE_PAGES[0];

  return (
    <div className="mt-10">
      <div
        role="group"
        aria-label="Página da aula"
        className="inline-flex items-center gap-1 rounded-control bg-white/10 p-1"
      >
        <span className="px-2.5 text-sm text-white/70">Página</span>
        {SAMPLE_PAGES.map((item) => (
          <button
            key={item.page}
            type="button"
            aria-pressed={item.page === page}
            aria-label={`Página ${item.page}, ${item.title}`}
            onClick={() => setPage(item.page)}
            className={cn(
              "btn flex h-10 w-10 items-center justify-center rounded-[7px] text-sm font-semibold tabular-nums",
              item.page === page
                ? "bg-white text-board-night"
                : "text-white/80 hover:bg-white/10 hover:text-white",
            )}
          >
            {item.page}
          </button>
        ))}
      </div>

      <div className="mt-8 grid gap-x-8 gap-y-12 md:grid-cols-2 lg:gap-x-12">
        {ROOMS.map((room) => {
          const action = room.action(current);
          return (
            <article key={room.id}>
              <div className="rounded-frame bg-white/[0.06] p-2.5 ring-1 ring-inset ring-white/10 sm:p-3">
                <ClassroomSample features={room.features} count={room.count} page={current} />
              </div>
              <h3 className="mt-6 text-lg text-white">{room.name}</h3>
              <p className="mt-1 text-sm text-white/70">{room.facts}</p>
              <p key={current.page} className="swap-in mt-5 border-t border-white/15 pt-5 text-lg">
                <span className="text-white/70">Na página {current.page}: </span>
                <span className="font-semibold text-hi">{action.title.toLowerCase()}</span>
                <span className="text-white/70">
                  , com {joinList(action.uses) || "o que já está na sala"}.
                </span>
              </p>
            </article>
          );
        })}
      </div>
    </div>
  );
}
