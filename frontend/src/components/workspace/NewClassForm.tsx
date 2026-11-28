"use client";

import { useId, useState, type FormEvent } from "react";

import {
  ApiRequestError,
  createClassroom,
  type ClassroomConstraintsResponse,
} from "../../lib/api";
import { Button } from "../ui/Button";

const GRADES = [
  "6º ano EF",
  "7º ano EF",
  "8º ano EF",
  "9º ano EF",
  "1ª série EM",
  "2ª série EM",
  "3ª série EM",
  "EJA",
];
const SUBJECTS = [
  "Matemática",
  "Língua Portuguesa",
  "Ciências",
  "História",
  "Geografia",
  "Inglês",
  "Arte",
  "Educação Física",
];

/** Cadastro de uma turma: o mínimo para abrir a sala e os alunos. */
export function NewClassForm({
  first,
  onCreated,
  onCancel,
}: {
  /** O professor ainda não tem nenhuma turma. */
  first: boolean;
  onCreated: (created: ClassroomConstraintsResponse) => void;
  onCancel?: () => void;
}) {
  const base = useId();
  const [name, setName] = useState("");
  const [grade, setGrade] = useState("");
  const [subject, setSubject] = useState("");
  const [duration, setDuration] = useState("50");
  const [count, setCount] = useState("30");
  const [tried, setTried] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const minutes = Number(duration);
  const people = Number(count);
  const problems = {
    name: name.trim() ? null : "Dê um nome ou código para a turma, como 9º B.",
    grade: grade.trim() ? null : "Informe a série ou o ano.",
    subject: subject.trim() ? null : "Informe a disciplina.",
    duration:
      Number.isInteger(minutes) && minutes >= 15 && minutes <= 180
        ? null
        : "A aula precisa ter entre 15 e 180 minutos.",
    count:
      Number.isInteger(people) && people >= 1 && people <= 60
        ? null
        : "A turma precisa ter entre 1 e 60 alunos.",
  };
  const invalid = Object.values(problems).some(Boolean);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setTried(true);
    if (invalid) return;
    setSaving(true);
    setError(null);
    try {
      onCreated(
        await createClassroom({
          name: name.trim(),
          grade_level: grade.trim(),
          subject: subject.trim(),
          duration_minutes: minutes,
          student_count: people,
          noise_level: "moderate",
          available_resources: ["whiteboard"],
          teaching_assistant_present: false,
        }),
      );
    } catch (cause) {
      setError(
        cause instanceof ApiRequestError
          ? cause.message
          : "Não foi possível cadastrar a turma. Confira a conexão e tente de novo.",
      );
    } finally {
      setSaving(false);
    }
  };

  const field = (
    key: keyof typeof problems,
    label: string,
    control: (props: {
      id: string;
      "aria-invalid": boolean;
      "aria-describedby": string | undefined;
    }) => React.ReactNode,
    hint?: string,
  ) => {
    const problem = tried ? problems[key] : null;
    const id = `${base}-${key}`;
    return (
      <div>
        <label htmlFor={id} className="field-label">
          {label}
        </label>
        {control({
          id,
          "aria-invalid": Boolean(problem),
          "aria-describedby": problem ? `${id}-erro` : hint ? `${id}-dica` : undefined,
        })}
        {problem ? (
          <p id={`${id}-erro`} className="mt-1 text-sm font-bold text-mark-deep">
            {problem}
          </p>
        ) : hint ? (
          <p id={`${id}-dica`} className="mt-1 text-sm text-ink-soft">
            {hint}
          </p>
        ) : null}
      </div>
    );
  };

  return (
    <section aria-labelledby={`${base}-titulo`} className="max-w-2xl">
      <h1 id={`${base}-titulo`} className="text-2xl sm:text-3xl">
        {first ? "Cadastre sua primeira turma" : "Cadastrar nova turma"}
      </h1>
      <p className="mt-3 max-w-measure text-ink-soft">
        {first
          ? "A turma guarda a sala e os alunos que você acompanha de perto. Depois dela, você descreve a sala, cadastra os alunos e testa a aula."
          : "Cada turma guarda a própria sala e os próprios alunos."}
      </p>

      <form noValidate onSubmit={(event) => void submit(event)} className="mt-8 space-y-5">
        {field(
          "name",
          "Nome ou código da turma",
          (props) => (
            <input
              {...props}
              className="field"
              value={name}
              maxLength={80}
              autoComplete="off"
              onChange={(event) => setName(event.target.value)}
            />
          ),
          "Como você chama a turma no dia a dia: 9º B, 2ª série A.",
        )}
        <div className="grid gap-5 sm:grid-cols-2">
          {field("grade", "Série ou ano", (props) => (
            <>
              <input
                {...props}
                className="field"
                list={`${base}-series`}
                value={grade}
                maxLength={60}
                onChange={(event) => setGrade(event.target.value)}
              />
              <datalist id={`${base}-series`}>
                {GRADES.map((item) => (
                  <option key={item} value={item} />
                ))}
              </datalist>
            </>
          ))}
          {field("subject", "Disciplina", (props) => (
            <>
              <input
                {...props}
                className="field"
                list={`${base}-disciplinas`}
                value={subject}
                maxLength={60}
                onChange={(event) => setSubject(event.target.value)}
              />
              <datalist id={`${base}-disciplinas`}>
                {SUBJECTS.map((item) => (
                  <option key={item} value={item} />
                ))}
              </datalist>
            </>
          ))}
          {field("duration", "Duração da aula, em minutos", (props) => (
            <input
              {...props}
              className="field"
              type="number"
              inputMode="numeric"
              min={15}
              max={180}
              value={duration}
              onChange={(event) => setDuration(event.target.value)}
            />
          ))}
          {field(
            "count",
            "Alunos na turma",
            (props) => (
              <input
                {...props}
                className="field"
                type="number"
                inputMode="numeric"
                min={1}
                max={60}
                value={count}
                onChange={(event) => setCount(event.target.value)}
              />
            ),
            "Define quantas carteiras aparecem no mapa da sala.",
          )}
        </div>

        {error ? (
          <p role="alert" className="notice notice-error">
            {error}
          </p>
        ) : null}

        <div className="flex flex-wrap gap-3 pt-2">
          <Button type="submit" size="lg" isLoading={saving}>
            Cadastrar turma
          </Button>
          {onCancel ? (
            <Button variant="ghost" size="lg" onClick={onCancel}>
              Voltar sem cadastrar
            </Button>
          ) : null}
        </div>
      </form>
    </section>
  );
}
