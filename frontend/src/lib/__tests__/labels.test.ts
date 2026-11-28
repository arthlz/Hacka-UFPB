import { describe, expect, it } from "vitest";

import {
  joinList,
  resourceList,
  roomShortName,
  studentName,
  studentNames,
} from "../labels";
import { friendlyName, shortName } from "../studentNames";

describe("vocabulário do professor", () => {
  it("troca o token do aluno por um nome legível", () => {
    expect(studentName("[ALUNO_A]")).toBe("Aluno A");
    expect(studentName("aluno_ab")).toBe("Aluno AB");
    expect(studentName("TURMA")).toBe("Turma toda");
    // O que não é pseudônimo de aluno passa como veio.
    expect(studentName("[PESSOA_1]")).toBe("[PESSOA_1]");
  });

  it("junta listas como se fala", () => {
    expect(joinList([])).toBe("");
    expect(joinList(["quadro"])).toBe("quadro");
    expect(joinList(["quadro", "projetor"])).toBe("quadro e projetor");
    expect(joinList(["A", "B", "C"])).toBe("A, B e C");
  });

  it("resume vários alunos em ordem de letra", () => {
    expect(studentNames(["[ALUNO_C]", "[ALUNO_A]", "[ALUNO_B]"])).toBe("Alunos A, B e C");
    expect(studentNames(["[ALUNO_A]"])).toBe("Aluno A");
    expect(studentNames(["[ALUNO_A]", "TURMA"])).toBe("Aluno A e Turma toda");
  });

  it("encurta o nome da sala e lista os recursos", () => {
    expect(roomShortName("Escola Estadual — 8º Ano B (Infraestrutura Restrita)")).toBe(
      "Escola Estadual — 8º Ano B",
    );
    expect(resourceList([])).toBe("nenhum recurso");
    expect(resourceList(["whiteboard", "printed_handouts"])).toBe(
      "quadro branco e material impresso",
    );
  });
});

describe("nome guardado no navegador", () => {
  const student = { id: "stu_1", pseudonym: "[ALUNO_D]" };

  it("usa só o primeiro nome e mantém o apelido neutro ao lado", () => {
    const names = { stu_1: "  Lucas  Prado " };
    expect(friendlyName(student, names)).toBe("Lucas (Aluno D)");
    expect(shortName(student, names)).toBe("Lucas");
  });

  it("sem nome guardado, mostra o apelido", () => {
    expect(friendlyName(student, {})).toBe("Aluno D");
    expect(shortName(student, {})).toBe("D");
  });
});
