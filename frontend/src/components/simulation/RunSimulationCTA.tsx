"use client";

import { Play, Square } from "lucide-react";

import { joinList } from "../../lib/labels";
import { Button } from "../ui/Button";

/** O botão principal do planejamento e, quando ele está travado, o que falta. */
export function RunSimulationCTA({
  missing,
  running,
  hasResult,
  onRun,
  onCancel,
}: {
  missing: string[];
  running: boolean;
  hasResult: boolean;
  onRun: () => void;
  onCancel: () => void;
}) {
  const canRun = missing.length === 0;
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <Button
        size="lg"
        onClick={onRun}
        disabled={!canRun || running}
        aria-describedby={canRun ? undefined : "testar-aula-falta"}
        icon={<Play aria-hidden="true" className="h-5 w-5" />}
      >
        {running ? "Testando a aula…" : hasResult ? "Testar de novo" : "Testar aula"}
      </Button>
      {running ? (
        <Button
          variant="danger"
          size="lg"
          onClick={onCancel}
          icon={<Square aria-hidden="true" className="h-4 w-4" />}
        >
          Cancelar teste
        </Button>
      ) : null}
      {!canRun ? (
        <p id="testar-aula-falta" className="text-sm text-ink-soft">
          Para testar, falta escolher {joinList(missing)}.
        </p>
      ) : null}
    </div>
  );
}
