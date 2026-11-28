"use client";

import { useMemo } from "react";

import type { SamplePage } from "../../lib/sample";
import type { RoomFeatures } from "../../types/domain";
import { RoomScene } from "../room/RoomScene";
import { sampleScene } from "./roomSample";

// Aparência fixa dos três alunos acompanhados, para a cena não mudar de rosto.
const AVATARS: Record<string, number> = {
  "amostra-a": 2,
  "amostra-b": 6,
  "amostra-c": 9,
};

/** A sala desenhada como no mapa de /planejar, reagindo à página escolhida. */
export function ClassroomSample({
  features,
  count,
  page,
}: {
  features: RoomFeatures;
  count: number;
  page: SamplePage;
}) {
  const scene = useMemo(() => sampleScene(features, count, page), [features, count, page]);

  return (
    <RoomScene
      features={features}
      seats={scene.seats}
      avatar={(id) => AVATARS[id] ?? 1}
      label={(student) => student.display_label.replace(/^Aluno /, "")}
      teacher={scene.teacher}
      bubbles={scene.bubbles}
      boardText={scene.boardText}
      description={scene.caption}
    />
  );
}
