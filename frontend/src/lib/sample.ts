// Recorte fiel do que o teste devolve para a aula de exemplo (les_demo_mat) nas
// duas salas do seed, com o provedor mock. Regerar se o catálogo do mock mudar.
export interface SamplePage {
  page: number;
  title: string;
  start: number;
  end: number;
  stuck: string[];
  excerpt: string;
  quotes: Array<{ who: string; text: string; evidence: string | null }>;
  action: {
    title: string;
    instruction: string;
    targets: string[];
    uses: string[];
    success: string;
  };
  equipped: { title: string; uses: string[]; start: number; end: number };
}

export const SAMPLE_LESSON = {
  title: "Equações do primeiro grau",
  minutes: 50,
  room: "8º ano B, 38 alunos, quadro branco e material impresso",
};

export const SAMPLE_PAGES: SamplePage[] = [
  {
    "page": 1,
    "title": "Equações do primeiro grau",
    "start": 0,
    "end": 5,
    "stuck": [
      "Aluno A",
      "Aluno B"
    ],
    "excerpt": "Vamos identificar a incógnita, discutir com um colega e registrar a resposta antes de comparar as estratégias da t…",
    "quotes": [
      {
        "who": "Aluno A",
        "text": "São muitas instruções de uma vez e eu não sei qual vem primeiro.",
        "evidence": null
      },
      {
        "who": "Aluno B",
        "text": "São muitas instruções de uma vez e eu não sei qual vem primeiro.",
        "evidence": null
      }
    ],
    "action": {
      "title": "Roteiro numerado no quadro",
      "instruction": "Antes de mostrar a página, escreva no canto do quadro os passos numerados (1, 2, 3). Marque cada passo concluído e avise antes de trocar de etapa.",
      "targets": [
        "Aluno A",
        "Aluno B"
      ],
      "uses": [
        "quadro branco"
      ],
      "success": "O aluno diz qual é o próximo passo sem perguntar de novo."
    },
    "equipped": {
      "title": "Roteiro da atividade no projetor",
      "uses": [
        "projetor"
      ],
      "start": 0,
      "end": 4
    }
  },
  {
    "page": 2,
    "title": "O que é uma equação?",
    "start": 5,
    "end": 15,
    "stuck": [
      "Aluno A",
      "Aluno B"
    ],
    "excerpt": "Uma equação representa uma igualdade entre duas expressões em que pelo menos um valor é desconhecido. Para descobrir es…",
    "quotes": [
      {
        "who": "Aluno A",
        "text": "O texto é um bloco só; eu me perco antes de chegar ao fim.",
        "evidence": null
      },
      {
        "who": "Aluno B",
        "text": "O texto é um bloco só; eu me perco antes de chegar ao fim.",
        "evidence": "Q3"
      }
    ],
    "action": {
      "title": "Folha-resumo em 3 tópicos",
      "instruction": "Entregue uma folha impressa com o bloco reescrito em 3 tópicos curtos e palavras-chave em negrito. A turma lê um tópico por vez.",
      "targets": [
        "Aluno A",
        "Aluno B"
      ],
      "uses": [
        "material impresso"
      ],
      "success": "O aluno reconta a ideia central com as próprias palavras."
    },
    "equipped": {
      "title": "Vídeo curto no lugar do bloco de texto",
      "uses": [
        "projetor",
        "internet"
      ],
      "start": 4,
      "end": 11
    }
  },
  {
    "page": 3,
    "title": "Traduza o problema",
    "start": 15,
    "end": 23,
    "stuck": [
      "Aluno A",
      "Aluno B",
      "Aluno C"
    ],
    "excerpt": "Um número somado ao seu dobro, diminuído de 6, vale 18. Qual número não poderia deixar de satisfazer a igualdade? Justifi…",
    "quotes": [
      {
        "who": "Aluno A",
        "text": "Quando a frase tem dois “não”, eu leio ao pé da letra e não sei o que vale.",
        "evidence": "Q3"
      },
      {
        "who": "Aluno B",
        "text": "Eu sei fazer a conta, mas não entendi o que o problema está pedindo.",
        "evidence": "Q3"
      }
    ],
    "action": {
      "title": "Tradução do enunciado no quadro",
      "instruction": "Reescreva o enunciado no quadro em frases curtas, uma por linha, trocando a negação por uma pergunta direta. Monte a expressão com a turma, parte por parte.",
      "targets": [
        "Aluno A",
        "Aluno B",
        "Aluno C"
      ],
      "uses": [
        "quadro branco"
      ],
      "success": "O aluno escreve a expressão antes de tentar calcular."
    },
    "equipped": {
      "title": "Enunciado reescrito no projetor",
      "uses": [
        "projetor"
      ],
      "start": 11,
      "end": 18
    }
  },
  {
    "page": 4,
    "title": "Exemplo com frações",
    "start": 23,
    "end": 32,
    "stuck": [
      "Aluno C"
    ],
    "excerpt": "Resolva 2(x - 3)/4 + 1/2 = 5. Confira o resultado.",
    "quotes": [
      {
        "who": "Aluno C",
        "text": "Apareceu fração dentro da equação e eu não sei qual conta fazer primeiro.",
        "evidence": "Q4"
      }
    ],
    "action": {
      "title": "Exemplo-espelho no quadro",
      "instruction": "Antes do exemplo da página, resolva no quadro uma equação mais simples com fração (como x/2 = 5), nomeando cada passo. Só então apresente o exemplo completo.",
      "targets": [
        "Aluno C"
      ],
      "uses": [
        "quadro branco"
      ],
      "success": "O aluno resolve sozinho uma equação simples com fração."
    },
    "equipped": {
      "title": "Exemplo-espelho no quadro",
      "uses": [
        "quadro branco"
      ],
      "start": 18,
      "end": 25
    }
  },
  {
    "page": 5,
    "title": "Prática em duplas",
    "start": 32,
    "end": 45,
    "stuck": [
      "Aluno A",
      "Aluno B",
      "Aluno C"
    ],
    "excerpt": "1) x+2=4 2) 2x=10 3) x-3=1 4) x/2=5 5) x+7=8 6) 3x=9 7) x-6=0 8) x/4=3. Façam em duplas e pesquisem exemplos no celular.",
    "quotes": [
      {
        "who": "Aluno A",
        "text": "Com todo mundo falando ao mesmo tempo, o barulho não me deixa pensar.",
        "evidence": null
      },
      {
        "who": "Aluno B",
        "text": "São muitos itens juntos em letra pequena; as linhas se misturam para mim.",
        "evidence": null
      }
    ],
    "action": {
      "title": "Banco de exemplos impresso",
      "instruction": "Troque a etapa que depende do recurso ausente por uma folha impressa com 6 exemplos prontos. Cada dupla escolhe 2 e explica à turma.",
      "targets": [
        "Turma toda"
      ],
      "uses": [
        "material impresso"
      ],
      "success": "Cada dupla explica um exemplo sem depender do recurso ausente."
    },
    "equipped": {
      "title": "Pesquisa guiada com a turma",
      "uses": [
        "projetor",
        "internet"
      ],
      "start": 25,
      "end": 42
    }
  },
  {
    "page": 6,
    "title": "Desafio final",
    "start": 45,
    "end": 50,
    "stuck": [
      "Aluno A",
      "Aluno B"
    ],
    "excerpt": "Crie um problema que possa ser representado por uma equação. Compare sua solução com a de um colega e explique como verificou …",
    "quotes": [
      {
        "who": "Aluno A",
        "text": "São muitas instruções de uma vez e eu não sei qual vem primeiro.",
        "evidence": null
      },
      {
        "who": "Aluno B",
        "text": "São muitas instruções de uma vez e eu não sei qual vem primeiro.",
        "evidence": null
      }
    ],
    "action": {
      "title": "Roteiro numerado no quadro",
      "instruction": "Antes de mostrar a página, escreva no canto do quadro os passos numerados (1, 2, 3). Marque cada passo concluído e avise antes de trocar de etapa.",
      "targets": [
        "Aluno A",
        "Aluno B"
      ],
      "uses": [
        "quadro branco"
      ],
      "success": "O aluno diz qual é o próximo passo sem perguntar de novo."
    },
    "equipped": {
      "title": "Roteiro da atividade no projetor",
      "uses": [
        "projetor"
      ],
      "start": 42,
      "end": 50
    }
  }
];

export const SAMPLE_REJECTED: Array<{
  where: string;
  idea: string;
  reason: string;
  instead: string;
}> = [
  {
    "where": "Páginas 1, 6",
    "idea": "Agenda visual em tablet para cada aluno",
    "reason": "não há dispositivos individuais para os alunos",
    "instead": "Roteiro numerado no quadro"
  },
  {
    "where": "Página 2",
    "idea": "Leitor digital com áudio individual",
    "reason": "não há dispositivos individuais para os alunos",
    "instead": "Folha-resumo em 3 tópicos"
  },
  {
    "where": "Página 3",
    "idea": "Quiz online de interpretação",
    "reason": "a sala não tem internet",
    "instead": "Tradução do enunciado no quadro"
  },
  {
    "where": "Páginas 4, 5",
    "idea": "Atendimento individual de 10 min para revisar frações",
    "reason": "turma grande sem assistente não comporta atendimento individual longo",
    "instead": "Exemplo-espelho no quadro"
  }
];
