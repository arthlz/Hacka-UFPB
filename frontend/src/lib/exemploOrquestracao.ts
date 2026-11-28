import type { RecursoOrq, SalaConfirmada } from "./orquestracaoApi";

export const EXEMPLO_TURMA_FORM = {
  nome: "7º Ano B — Manhã",
  serie: "7º ano EF",
  total_alunos: 38,
  duracao_min: 50,
  mediador: false,
  recursos: ["quadro", "livro_didatico"] as RecursoOrq[],
  nivel_ruido_base: "medio" as const,
  descricao_turma:
    "Turma do 7º ano começando equações do primeiro grau. Já viu expressões algébricas e a ideia de igualdade, mas muitos ainda erram operações com negativos e frações. Cerca de 8 alunos avançam rápido e pedem desafios; cerca de 10 carregam defasagem de tabuada e divisão.",
  dinamica_sala:
    "Turma participativa e bastante falante. Engaja em metas curtas, mas dispersa em explicações longas no quadro. Copiar do quadro demora e o fundo conversa muito. Não há mediador em sala, não há projetor nem internet funcionando, e a escola não libera cópias impressas para exercícios do dia a dia (apenas quadro e livro didático). Celular é proibido.",
  sala: {
    total_cadeiras: 30,
    grade: { cols: 6, filas: 5 },
    estruturas: [
      { tipo: "quadro", parede: "frente", trecho: "inteiro", descricao: "Quadro branco frontal" },
      {
        tipo: "janela",
        parede: "esquerda",
        trecho: "inteiro",
        ruido: "alto",
        descricao: "Janelas voltadas para o pátio externo",
      },
      {
        tipo: "porta",
        parede: "fundo",
        trecho: "fim",
        ruido: "medio",
        descricao: "Porta do corredor com entra-e-sai",
      },
    ],
    celulas_bloqueadas: [],
    carteiras_moveis: true,
    ancora: { col: 1, fila: 1 },
    origem_layout: "manual",
  } satisfies SalaConfirmada,
  alunos: [
    {
      nomeLocal: "Lucas",
      posicao: { col: 0, fila: 3 },
      descricao:
        "TDAH com perfil impulsivo e raciocínio lógico-oral rápido para situações do cotidiano. Em enunciados acima de 3 linhas lê apenas o começo, extrai os primeiros números e ignora a pergunta final. No caderno pula etapas intermediárias e erra a troca de sinal ao isolar a incógnita (escreveu 2x + 5 = 11 -> 2x = 11 + 5). Precisa de atividades quebradas em blocos curtos com checklist visual (passo 1, passo 2), feedback rápido, redirecionamento discreto sem chamar atenção em voz alta e carteira longe da janela e perto do quadro.",
    },
    {
      nomeLocal: "Helena",
      posicao: { col: 5, fila: 4 },
      descricao:
        "TEA nível 1 com hipersensibilidade auditiva e excelente precisão algébrica quando a regra está explícita. Trava em enunciados com metáforas ou ambiguidade e quando a aula mistura formatos sem aviso ou fica barulhenta perto da porta. Precisa de agenda da aula com tempos apresentada no início, linguagem literal e direta, ausência de chamada oral de surpresa ou grupos improvisados, opção de aprofundamento e carteira interna longe da porta e da janela.",
    },
    {
      nomeLocal: "Pedro",
      posicao: { col: 3, fila: 4 },
      descricao:
        "Dislexia associada a defasagem de tabuada e divisão básica. Compreende muito bem esquemas visuais (balança, cores, diagramas), mas perde-se copiando de longe, confunde sinais parecidos (+ e x, 6 e 9) sob pressão e desiste na conta final (monta 4x = 28 e trava na divisão). Precisa da primeira fileira de frente para o quadro, ao lado de colega-âncora acolhedor, menos volume de cópia, consulta à tabuada liberada, nenhuma leitura em voz alta e valorização do raciocínio correto mesmo com erro aritmético.",
    },
  ],
};

export const EXEMPLO_AULA_FORM = {
  disciplina: "Matemática",
  assunto: "Equações do primeiro grau",
  titulo_conteudo_base: "Capítulo 4 — Equilíbrio, igualdade e equações ax + b = c",
  conteudo_base: `Capítulo 4 — Equações do 1º grau com uma incógnita

1. A ideia de equilíbrio
Uma equação representa uma igualdade entre dois membros em que há ao menos um valor desconhecido (incógnita). Assim como numa balança de dois pratos em equilíbrio, toda operação feita em um membro deve ser feita exatamente igual no outro membro.

2. Exemplos guiados do capítulo
Exemplo A: Em uma balança equilibrada, o prato esquerdo tem 2 caixas iguais de massa x e um peso de 4 kg; o prato direito tem 12 kg. Quanto pesa cada caixa x?
Equação: 2x + 4 = 12
Subtraindo 4 dos dois membros: 2x + 4 - 4 = 12 - 4 -> 2x = 8
Dividindo os dois membros por 2: x = 4.
Verificação: 2(4) + 4 = 8 + 4 = 12.

Exemplo B: Resolva 3x - 6 = 9 e verifique a raiz encontrada.

3. Atividades do capítulo
1) Resolva as equações registrando as operações inversas:
   a) x + 7 = 15    b) 4x = 28    c) 2x + 5 = 11    d) 5x - 10 = 20
2) Problema: Na cantina, 3 salgados de mesmo preço mais um suco de R$ 4,00 custaram R$ 19,00 no total. Qual é o preço de cada salgado?`,
};
