"use client";

import { Camera, Minus, Plus, Save, ScanSearch, X } from "lucide-react";
import { useId, useMemo, useRef, useState, type ReactNode } from "react";

import {
  ApiRequestError,
  readRoomPhotos,
  saveLayout,
  updateClassroom,
  type ClassroomConstraintsResponse,
} from "../../lib/api";
import { cn } from "../../lib/cn";
import { NOISE_LABELS, RESOURCE_LABELS, roomShortName } from "../../lib/labels";
import { MAX_PHOTOS, measurePhoto, photoProblem, type MeasuredPhoto } from "../../lib/photo";
import {
  FLOOR_LABELS,
  GLARE_LABELS,
  LIGHTING_LABELS,
  SIDE_LABELS,
  avatarOf,
  buildSeats,
  toRoomMap,
  withSeats,
  type RoomCanvas,
} from "../../lib/room";
import type {
  ClassroomContext,
  ClassroomLayout,
  ClassroomResource,
  NoiseLevel,
  Placement,
  RoomFeatures,
  RoomReading,
  StudentProfile,
} from "../../types/domain";
import { RoomScene } from "../room/RoomScene";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";

const FINDING_LABELS: Record<string, string> = {
  lighting: "Iluminação",
  windows: "Janelas",
  board: "Quadro",
  glare: "Reflexos",
  floor: "Piso",
  noise_level: "Barulho",
  door: "Porta",
  teacher_desk: "Mesa do professor",
  outlets: "Tomadas",
  resources: "Recursos",
  student_count: "Lotação e carteiras",
};

// O quadro entra pelo mobiliário: marcar "Quadro" liga o recurso.
const EXTRA_RESOURCES: ClassroomResource[] = [
  "printed_handouts",
  "projector",
  "internet",
  "audio_system",
  "individual_tablets",
];

function Group({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <fieldset className="min-w-0 border-t-2 border-ink pt-3">
      <legend className="float-left w-full font-display text-xl font-bold">{title}</legend>
      {hint ? <p className="clear-both pt-1 text-sm text-ink-soft">{hint}</p> : null}
      <div className="clear-both space-y-4 pt-4">{children}</div>
    </fieldset>
  );
}

function Choices<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: Array<[T, string]>;
  onChange: (value: T) => void;
}) {
  const name = useId();
  return (
    <div role="radiogroup" aria-label={label}>
      <p className="field-label">{label}</p>
      <div className="mt-1 flex flex-wrap gap-2">
        {options.map(([option, text]) => (
          <label
            key={option}
            className={cn(
              "flex min-h-11 cursor-pointer items-center gap-2 rounded-control border px-3 py-1.5",
              value === option
                ? "border-board bg-board-tint font-bold"
                : "border-line-strong bg-sheet hover:border-board",
            )}
          >
            <input
              type="radio"
              name={name}
              className="h-4 w-4"
              checked={value === option}
              onChange={() => onChange(option)}
            />
            {text}
          </label>
        ))}
      </div>
    </div>
  );
}

function Toggle({
  checked,
  onChange,
  children,
}: {
  checked: boolean;
  onChange: (checked: boolean) => void;
  children: ReactNode;
}) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-3">
      <input
        type="checkbox"
        className="h-5 w-5 shrink-0"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>{children}</span>
    </label>
  );
}

function Stepper({
  label,
  value,
  min,
  max,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (value: number) => void;
}) {
  return (
    <div>
      <p className="field-label">{label}</p>
      <div className="mt-1 inline-flex items-center rounded-control border border-line-strong bg-sheet">
        <button
          type="button"
          aria-label={`${label}: diminuir`}
          disabled={value <= min}
          onClick={() => onChange(value - 1)}
          className="flex h-11 w-11 items-center justify-center disabled:text-ink-faint"
        >
          <Minus aria-hidden="true" className="h-4 w-4" />
        </button>
        <output aria-live="polite" className="w-9 text-center font-bold tabular-nums">
          {value}
        </output>
        <button
          type="button"
          aria-label={`${label}: aumentar`}
          disabled={value >= max}
          onClick={() => onChange(value + 1)}
          className="flex h-11 w-11 items-center justify-center disabled:text-ink-faint"
        >
          <Plus aria-hidden="true" className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}

/** Etapa 1: fotos da sala vazia propõem o preenchimento; o professor revisa e salva. */
export function RoomTab({
  classroom,
  canvas,
  layout,
  placements,
  students,
  seatLabel,
  onSaved,
  onGoStudents,
}: {
  classroom: ClassroomContext;
  canvas: RoomCanvas;
  layout: ClassroomLayout | null;
  placements: Placement[];
  students: StudentProfile[];
  seatLabel: (student: StudentProfile) => string;
  onSaved: (room: ClassroomConstraintsResponse, layout: ClassroomLayout) => void;
  onGoStudents: () => void;
}) {
  const { push } = useToast();
  const fileInput = useRef<HTMLInputElement>(null);
  const [features, setFeatures] = useState<RoomFeatures>(canvas.features);
  const [duration, setDuration] = useState(classroom.duration_minutes);
  const [count, setCount] = useState(classroom.student_count);
  const [noise, setNoise] = useState<NoiseLevel>(classroom.noise_level);
  const [assistant, setAssistant] = useState(classroom.teaching_assistant_present);
  const [resources, setResources] = useState<ClassroomResource[]>(
    classroom.available_resources.filter((item) => item !== "whiteboard"),
  );
  const [photos, setPhotos] = useState<MeasuredPhoto[]>([]);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [measuring, setMeasuring] = useState(false);
  const [attested, setAttested] = useState(false);
  const [reading, setReading] = useState<RoomReading | null>(null);
  const [readingBusy, setReadingBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const patch = (changes: Partial<RoomFeatures>) => {
    setFeatures((current) => ({ ...current, ...changes }));
    setDirty(true);
  };
  const touch = <T,>(setter: (value: T) => void) => (value: T) => {
    setter(value);
    setDirty(true);
  };

  const seats = useMemo(
    () => buildSeats(features, count, withSeats(features, placements, students), students),
    [features, count, placements, students],
  );
  const capacity = features.rows * features.cols;
  const faces = photos.reduce((total, photo) => total + photo.signals.faces_found, 0);
  const unchecked = photos.some((photo) => !photo.signals.faces_checked);
  const countValid = Number.isInteger(count) && count >= 1 && count <= 60;
  const durationValid = Number.isInteger(duration) && duration >= 15 && duration <= 180;

  const addPhotos = async (files: FileList | null) => {
    if (!files?.length) return;
    setPhotoError(null);
    setMeasuring(true);
    const added: MeasuredPhoto[] = [];
    for (const file of Array.from(files).slice(0, MAX_PHOTOS - photos.length)) {
      const problem = photoProblem(file);
      if (problem) {
        setPhotoError(problem);
        continue;
      }
      try {
        added.push(await measurePhoto(file));
      } catch {
        setPhotoError(`Não foi possível abrir ${file.name}. Tente outra foto.`);
      }
    }
    if (files.length > MAX_PHOTOS - photos.length) {
      setPhotoError(`A leitura usa até ${MAX_PHOTOS} fotos. As demais ficaram de fora.`);
    }
    setPhotos((current) => [
      ...current,
      ...added.filter((item) => !current.some((photo) => photo.id === item.id)),
    ]);
    setAttested(false);
    setMeasuring(false);
    if (fileInput.current) fileInput.current.value = "";
  };

  const read = async () => {
    setReadingBusy(true);
    setPhotoError(null);
    try {
      const result = await readRoomPhotos(
        classroom.id,
        photos.map((photo) => photo.signals),
        attested,
      );
      setReading(result);
      // Fileiras e lotação continuam as que estão na tela: a foto não muda quantos alunos há.
      setFeatures((current) => ({ ...result.features, rows: current.rows, cols: current.cols }));
      setNoise(result.noise_level);
      setResources(result.available_resources.filter((item) => item !== "whiteboard"));
      setDirty(true);
      push("Leitura pronta. Confira os campos antes de salvar.", "success");
    } catch (cause) {
      setPhotoError(
        cause instanceof ApiRequestError
          ? cause.message
          : "Não foi possível ler as fotos. Preencha os campos à mão ou tente de novo.",
      );
    } finally {
      setReadingBusy(false);
    }
  };

  const save = async () => {
    if (!countValid || !durationValid) {
      setError("Confira a lotação (1 a 60 alunos) e a duração da aula (15 a 180 minutos).");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const room = await updateClassroom(classroom.id, {
        duration_minutes: duration,
        student_count: count,
        noise_level: noise,
        teaching_assistant_present: assistant,
        available_resources: [
          ...(features.board ? (["whiteboard"] as ClassroomResource[]) : []),
          ...resources,
        ],
      });
      const next: RoomCanvas = {
        ...canvas,
        features,
        confirmed: true,
        reading: reading
          ? {
              photo_count: reading.photo_count,
              findings: reading.findings.map(({ field, basis, confidence }) => ({
                field,
                basis,
                confidence,
              })),
            }
          : canvas.reading,
      };
      const saved = await saveLayout(
        classroom.id,
        toRoomMap(next, withSeats(features, placements, students), layout?.room_map ?? null),
      );
      setDirty(false);
      onSaved(room, saved);
      push("Sala salva.", "success");
    } catch (cause) {
      setError(
        cause instanceof ApiRequestError
          ? cause.message
          : "Não foi possível salvar a sala. Confira a conexão e tente de novo.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid gap-8 xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
      <div className="xl:sticky xl:top-6 xl:self-start">
        <RoomScene
          features={features}
          seats={seats}
          avatar={(id) => avatarOf(id, canvas)}
          label={seatLabel}
          boardText={roomShortName(classroom.name)}
          description={`Sala com ${features.rows} fileiras de ${features.cols} carteiras para ${count} alunos. ${
            features.board ? "Quadro na parede do fundo." : "Sem quadro."
          } ${features.windows === "none" ? "Sem janelas nesta parede." : `${features.window_count} janelas à ${features.windows === "left" ? "esquerda" : "direita"} do quadro.`}`}
        />
        <p className="mt-2 text-sm text-ink-soft">
          O mapa acompanha o que você marca ao lado. Cadeira vermelha é aluno
          acompanhado; azul, colega da turma.
          {capacity < count
            ? ` Há ${capacity} carteiras para ${count} alunos: aumente as fileiras.`
            : ""}
        </p>
      </div>

      <div className="space-y-8">
        <section aria-labelledby="fotos-titulo" className="rounded-card border border-line bg-sheet p-5">
          <h2 id="fotos-titulo" className="text-xl">
            Comece por fotos da sala vazia
          </h2>
          <p className="mt-2 text-ink-soft">
            Tire de uma a {MAX_PHOTOS} fotos do fundo da sala, sem ninguém. A foto
            não sai deste navegador: só uma grade de claridade e cor é enviada
            para a leitura.
          </p>
          <input
            ref={fileInput}
            id="fotos-sala"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            multiple
            className="sr-only"
            onChange={(event) => void addPhotos(event.target.files)}
          />
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <label
              htmlFor="fotos-sala"
              className={cn(
                "inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-control border border-line-strong bg-sheet px-4 font-bold hover:border-board hover:text-board focus-within:outline focus-within:outline-[3px] focus-within:outline-pen",
                photos.length >= MAX_PHOTOS && "pointer-events-none text-ink-faint",
              )}
            >
              <Camera aria-hidden="true" className="h-5 w-5" />
              {photos.length ? "Adicionar outra foto" : "Escolher fotos"}
            </label>
            {measuring ? <span className="text-sm text-ink-soft">Medindo as fotos…</span> : null}
          </div>

          {photos.length ? (
            <ul className="mt-4 flex flex-wrap gap-3" aria-label="Fotos escolhidas">
              {photos.map((photo) => (
                <li key={photo.id} className="relative">
                  <img
                    src={photo.preview}
                    alt={`Foto ${photo.name}`}
                    className={cn(
                      "h-20 w-28 rounded-card border-2 object-cover",
                      photo.signals.faces_found ? "border-mark" : "border-line-strong",
                    )}
                  />
                  <button
                    type="button"
                    aria-label={`Tirar a foto ${photo.name}`}
                    onClick={() => {
                      setPhotos((current) => current.filter((item) => item.id !== photo.id));
                      setAttested(false);
                    }}
                    className="absolute -right-2 -top-2 flex h-7 w-7 items-center justify-center rounded-full border border-ink bg-sheet"
                  >
                    <X aria-hidden="true" className="h-4 w-4" />
                  </button>
                  {photo.signals.faces_found ? (
                    <span className="mt-1 block text-xs font-bold text-mark-deep">Tem gente na foto</span>
                  ) : null}
                </li>
              ))}
            </ul>
          ) : null}

          {faces > 0 ? (
            <p role="alert" className="notice notice-error mt-4">
              <strong>Há {faces === 1 ? "um rosto" : `${faces} rostos`} nas fotos.</strong>{" "}
              Tire a foto marcada e fotografe a sala vazia. Fotos com pessoas não
              são lidas.
            </p>
          ) : photos.length ? (
            <div className="mt-4 space-y-3">
              {unchecked ? (
                <p className="notice notice-warn">
                  Este navegador não procura rostos sozinho. Olhe cada foto antes
                  de confirmar.
                </p>
              ) : null}
              <Toggle checked={attested} onChange={setAttested}>
                Conferi: as fotos mostram a sala vazia, sem pessoas.
              </Toggle>
              <Button
                onClick={() => void read()}
                disabled={!attested}
                isLoading={readingBusy}
                icon={<ScanSearch aria-hidden="true" className="h-5 w-5" />}
              >
                Ler as fotos
              </Button>
            </div>
          ) : null}

          {photoError ? (
            <p role="alert" className="notice notice-error mt-4">
              {photoError}
            </p>
          ) : null}

          {reading ? (
            <div className="mt-5 border-t border-line pt-4" aria-live="polite">
              <h3 className="text-base">O que a leitura encontrou</h3>
              <p className="mt-1 text-sm text-ink-soft">
                Os campos abaixo já foram preenchidos. Nada foi salvo: ajuste o
                que estiver diferente da sala.
              </p>
              <ul className="mt-3 space-y-2 text-sm">
                {reading.findings.map((finding) => (
                  <li key={finding.field} className="grid grid-cols-[9.5rem_1fr] gap-x-3">
                    <span className="font-bold">
                      {FINDING_LABELS[finding.field] ?? finding.field}
                      <span className="block font-normal text-ink-soft">
                        {finding.basis === "PHOTO" ? "medido na foto" : "não aparece em foto"}
                      </span>
                    </span>
                    <span>{finding.note}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>

        <Group title="Mobiliário e layout">
          <div className="grid gap-x-6 gap-y-1 sm:grid-cols-2">
            <Toggle checked={features.board} onChange={(board) => patch({ board })}>
              Quadro na parede do fundo
            </Toggle>
            <Toggle
              checked={features.teacher_desk}
              onChange={(teacher_desk) => patch({ teacher_desk })}
            >
              Mesa do professor
            </Toggle>
          </div>
          <Choices
            label="Porta"
            value={features.door}
            onChange={(door) => patch({ door })}
            options={[
              ["left", SIDE_LABELS.left],
              ["right", SIDE_LABELS.right],
              ["none", "No fundo da sala"],
            ]}
          />
          <Choices
            label="Janelas"
            value={features.windows}
            onChange={(windows) =>
              patch({ windows, window_count: windows === "none" ? 0 : features.window_count || 2 })
            }
            options={[
              ["left", SIDE_LABELS.left],
              ["right", SIDE_LABELS.right],
              ["none", "Sem janelas"],
            ]}
          />
          <div className="flex flex-wrap gap-x-8 gap-y-4">
            {features.windows !== "none" ? (
              <Stepper
                label="Quantas janelas"
                value={features.window_count}
                min={1}
                max={4}
                onChange={(window_count) => patch({ window_count })}
              />
            ) : null}
            <Stepper
              label="Fileiras"
              value={features.rows}
              min={1}
              max={8}
              onChange={(rows) => patch({ rows })}
            />
            <Stepper
              label="Carteiras por fileira"
              value={features.cols}
              min={1}
              max={8}
              onChange={(cols) => patch({ cols })}
            />
          </div>
          <Choices
            label="Chão"
            value={features.floor}
            onChange={(floor) => patch({ floor })}
            options={[
              ["wood", FLOOR_LABELS.wood],
              ["tile", FLOOR_LABELS.tile],
            ]}
          />
        </Group>

        <Group
          title="Recursos disponíveis"
          hint="O plano só usa o que estiver marcado aqui."
        >
          <div className="grid gap-x-6 gap-y-1 sm:grid-cols-2">
            {EXTRA_RESOURCES.map((resource) => (
              <Toggle
                key={resource}
                checked={resources.includes(resource)}
                onChange={(checked) => {
                  setResources((current) =>
                    checked
                      ? [...current, resource]
                      : current.filter((item) => item !== resource),
                  );
                  setDirty(true);
                }}
              >
                {RESOURCE_LABELS[resource]}
              </Toggle>
            ))}
            <Toggle checked={features.outlets} onChange={(outlets) => patch({ outlets })}>
              Tomadas ao alcance
            </Toggle>
            <Toggle checked={assistant} onChange={touch(setAssistant)}>
              Professor de apoio em sala
            </Toggle>
          </div>
        </Group>

        <Group title="Condições do ambiente">
          <Choices
            label="Iluminação"
            value={features.lighting}
            onChange={(lighting) => patch({ lighting })}
            options={[
              ["dim", LIGHTING_LABELS.dim],
              ["even", LIGHTING_LABELS.even],
              ["bright", LIGHTING_LABELS.bright],
            ]}
          />
          <Choices
            label="Reflexos"
            value={features.glare}
            onChange={(glare) => patch({ glare })}
            options={[
              ["none", GLARE_LABELS.none],
              ["board", GLARE_LABELS.board],
              ["windows", GLARE_LABELS.windows],
            ]}
          />
          <Choices
            label="Barulho durante a aula"
            value={noise}
            onChange={touch(setNoise)}
            options={[
              ["low", NOISE_LABELS.low],
              ["moderate", NOISE_LABELS.moderate],
              ["high", NOISE_LABELS.high],
            ]}
          />
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="sala-lotacao" className="field-label">
                Alunos na turma
              </label>
              <input
                id="sala-lotacao"
                className="field"
                type="number"
                inputMode="numeric"
                min={1}
                max={60}
                aria-invalid={!countValid}
                value={Number.isNaN(count) ? "" : count}
                onChange={(event) => touch(setCount)(event.target.valueAsNumber)}
              />
            </div>
            <div>
              <label htmlFor="sala-duracao" className="field-label">
                Duração da aula, em minutos
              </label>
              <input
                id="sala-duracao"
                className="field"
                type="number"
                inputMode="numeric"
                min={15}
                max={180}
                aria-invalid={!durationValid}
                value={Number.isNaN(duration) ? "" : duration}
                onChange={(event) => touch(setDuration)(event.target.valueAsNumber)}
              />
            </div>
          </div>
        </Group>

        {error ? (
          <p role="alert" className="notice notice-error">
            {error}
          </p>
        ) : null}

        <div className="sticky bottom-0 -mx-1 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line bg-paper px-1 py-3">
          <Button
            size="lg"
            onClick={() => void save()}
            isLoading={saving}
            icon={<Save aria-hidden="true" className="h-5 w-5" />}
          >
            Salvar sala
          </Button>
          <p className="text-sm text-ink-soft" aria-live="polite">
            {dirty
              ? "Há alterações que ainda não foram salvas."
              : canvas.confirmed
                ? "Sala salva."
                : "Revise os campos e salve para liberar a simulação."}
          </p>
          {canvas.confirmed && !dirty && students.length === 0 ? (
            <Button variant="secondary" onClick={onGoStudents}>
              Cadastrar alunos
            </Button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
