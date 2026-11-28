# Spec 04 — Frontend Web (Interface do Professor)

> **Diretório:** `frontend/src/`
> **Stack:** Next.js (App Router) + React + TypeScript + Tailwind CSS + shadcn/ui + Lucide.
> **Objetivo de UX:** contar a história do pitch em **uma única jornada**, tornando visíveis, em tempo real: (1) a proteção de dados, (2) as lacunas extraídas da prova, (3) o túnel de vento paralelo e (4) o contraste entre plano genérico e plano ancorado na sala real.

---

## 1. Princípios de interface

1. **Uma tela, quatro atos.** Sem labirinto de menus; o professor avança de cima para baixo.
2. **Prova, não promessa.** Latência, custo, PII removida e constraints vetadas aparecem na tela.
3. **O plano é o herói.** O resultado não é um chat; é um painel slide a slide com ações executáveis.
4. **Acessibilidade é produto.** WCAG 2.2 AA, teclado, leitor de tela e modo de leitura confortável.
5. **Demo à prova de erro.** Nenhum clique deve levar a tela morta; todo erro tem saída.

---

## 2. Arquitetura de informação

```text
/                         Workspace da Turma (jornada única)
  ├─ A. Contexto da sala
  ├─ B. Gêmeo digital + Privacy Gate
  ├─ C. Aula + execução do túnel de vento
  └─ D. Resultado (abas: Bloqueios | Plano | PEI)
```

Sem login no MVP. Sem rotas profundas obrigatórias; o estado da jornada vive em query params + store local para permitir recarregar sem perder o essencial (`?classroom=cls_restrita&lesson=les_demo_mat`).

---

## 3. Fluxo em 4 blocos

### Bloco A — Contexto físico (`components/classroom/`)

**`ContextConfigurator.tsx`**

- Header com identidade do projeto + badge `Privacy Gate Local: Ativo` (vem do `/health`).
- **Dois botões-pilha** para a demo:
  - `Cenário A — Escola Sem Recursos`: 50 min, 38 alunos, só quadro branco + impresso, sem internet, ruído alto.
  - `Cenário B — Escola Equipada`: 50 min, 28 alunos, projetor + internet + impresso, ruído moderado.
- Controles compactos: duração (15–180), lotação (1–60), ruído (baixo/moderado/alto), chips de recursos, toggle de assistente.
- **`ConstraintsBadges.tsx`**: mostra as regras ativas derivadas em tempo real (`🚫 Sem apps online`, `🚫 Sem projeção`, `🚫 Sem 1-a-1 > 2 min`).

**Estado:** alterar qualquer campo atualiza o `constraint_fingerprint` e, se já houver resultado, exibe o banner de reavaliação (Bloco D).

### Bloco B — Gêmeo digital e Privacy Gate (`components/students/`)

**`StudentRoster.tsx`**

- Grid de cards: `[ALUNO_A] TEA Nível 1`, `[ALUNO_B] Dislexia`, `[ALUNO_C] Defasagem`.
- Cada card mostra: perfil, 1–2 lacunas extraídas, risco estimado e checkbox de participação.
- Botão **`+ Adicionar aluno (demo ao vivo)`**.

**`StudentWizardModal.tsx`**

- Passo 1: perfil cognitivo (select + campo livre) e observações do professor.
- Passo 2: upload da prova anterior (PDF/PNG/JPG) **ou** "usar prova de exemplo".
- Passo 3: **`PrivacyDiffViewer.tsx`** — preview ao vivo chamando `/api/students/preview-privacy`:
  - esquerda: original com spans mascarados;
  - direita: payload sanitizado com badges;
  - rodapé: contadores + latência + aviso de revisão.
- Passo 4: salvar → `GapMapCard.tsx` com habilidades dominadas (verde) vs. padrões de erro (âmbar/vermelho) e evidência da questão.

**Regra de UX:** o botão "Enviar para IA" fica desabilitado enquanto `requires_human_review=true` e o professor não marcar "Revisei".

### Bloco C — Aula e execução (`components/simulation/`)

**`LessonUploader.tsx`**

- Dropzone (PDF ≤ 15 MB, ≤ 25 páginas) + atalho **"Carregar aula exemplo (Matemática — 6 slides)"**.
- Após upload: lista de páginas com `word_count`, `has_dense_text`, `has_exercises` e alerta de texto pobre.

**CTA:** `Simular aula no gêmeo digital` (desabilitado até ter sala + ≥ 1 aluno + aula).

**`SimulationProgressBar.tsx`**

- Consome SSE via `useSimulationStream(simulationId)`.
- Quatro etapas animadas:
  1. `Privacy Gate Local` (mostra ms);
  2. `Roleplay paralelo` (micro-cards pulsando por agente; check verde ao concluir; mostra `latency_ms`);
  3. `Juiz & Hard Constraints`;
  4. `Plano acionável pronto`.
- Falha parcial: card do agente que falhou fica âmbar com "não participou desta simulação".
- Botão `Cancelar` durante a execução.

### Bloco D — Resultado (`components/simulation/`)

Três abas limpas:

**Aba 1 — Mapa de bloqueios slide a slide** (padrão)

- Lista por `page_index`.
- **Coluna esquerda (material):** trecho sanitizado, badge de risco (`ALTO`/`MÉDIO`/`BAIXO`), balões de fala dos alunos que travaram (`internal_monologue_quote`).
- **Coluna direita (plano):** ação consolidada + cards de micro-adaptação com:
  - alvo (`[ALUNO_A]`, `[ALUNO_C]`, `TURMA`);
  - recursos usados (ícones dos **únicos** recursos permitidos);
  - `success_criterion` ("o aluno consegue resolver sem pedir ajuda?");
  - `fallback_if_unavailable`.
- **Box de transparência:** "Sugestões utópicas vetadas pelo Juiz" com o motivo físico.
- Se `reused_parallel_feedback=true`, banner: *"Reavaliação rápida: feedback dos alunos reaproveitado; plano revalidado para a nova sala."*

**Aba 2 — Plano consolidado (50 min)**

- Roteiro cronometrado (`0–10`, `10–25`, `25–40`, `40–50`) alinhado à BNCC.
- Botões `Copiar` e `Exportar Markdown`.
- Alerta se `plan_total_minutes > duration_minutes`.

**Aba 3 — PEI vivo**

- Agrupado por `[ALUNO_X]`: lacuna comprovada + pontos de travamento nesta aula + adaptações registradas + `Exportar/Imprimir`.

**`CostTelemetryBadge.tsx`**

- Rodapé: `Tempo total: 4,2 s · Roleplay: 2,1 s · Custo: US$ 0,03 (~R$ 0,17) · Modo: real|fallback`.

---

## 4. Árvore de componentes

```text
app/page.tsx
├── AppHeader (status do backend, modo de demo)
├── ClassroomSection
│   ├── ContextConfigurator
│   ├── ClassroomPresetToggle
│   └── ConstraintsBadges
├── StudentsSection
│   ├── StudentRoster
│   │   └── StudentCard
│   ├── StudentWizardModal
│   │   ├── PrivacyDiffViewer
│   │   └── GapMapCard
│   └── PrivacyReviewGate
├── SimulationSection
│   ├── LessonUploader
│   ├── LessonPageList
│   ├── RunSimulationCTA
│   └── SimulationProgressBar
│       └── AgentPulseCard
└── ResultsSection
    ├── RevalidationBanner
    ├── SlideComparisonView
    │   ├── SlideRiskColumn
    │   ├── AdaptationCard
    │   └── RejectedIdeasBox
    ├── ConsolidatedPlanTab
    ├── LivePeiDrawer
    └── CostTelemetryBadge
```

---

## 5. Estado e dados

| Tipo de estado | Onde | Ferramenta |
| :--- | :--- | :--- |
| Estado do servidor | classrooms, students, lessons, simulations | TanStack Query (ou `fetch` + cache simples) |
| Stream SSE | progresso e eventos | `useSimulationStream` (EventSource + cleanup) |
| Estado da jornada | sala selecionada, alunos marcados, aba ativa | `useReducer` + query params |
| Estado efêmero | modal, hover, toasts | local |

**`useSimulationStream(simulationId)`**

```ts
type StreamState = {
  status: SimulationStatus | null;
  progress: number;
  agents: Record<string, { status: "running" | "done" | "failed"; latencyMs?: number }>;
  events: SimulationEvent[];
  error: ApiError | null;
  isConnected: boolean;
};
```

Regras:

- `EventSource` criado ao iniciar; fechado em `COMPLETED`/`FAILED`/unmount.
- `onerror` → tentar reconectar com `Last-Event-ID`; após 3 falhas, mostrar fallback e oferecer `GET /{id}`.
- Nunca duplicar eventos (`event_id` como chave).
- Reconexão não reinicia a simulação.

**`lib/api.ts`**: funções tipadas `fetchClassrooms`, `previewPrivacy`, `createStudent`, `uploadLesson`, `runSimulation`, `getSimulation`, `switchContext`, `cancelSimulation`, `exportMarkdown`. Todas retornam `Result<T, ApiError>` ou lançam erro tipado.

---

## 6. Estados obrigatórios por tela

| Tela | Loading | Empty | Error | Success |
| :--- | :--- | :--- | :--- | :--- |
| Salas | skeleton de chips | "Nenhuma sala" + criar | banner com retry | chips + badges |
| Alunos | skeleton de cards | "Adicione um aluno" | toast + retry | cards + lacunas |
| Preview privacidade | spinner no diff | — | "não foi possível analisar" + retry | diff lado a lado |
| Upload aula | barra de progresso | "Nenhuma aula" + exemplo | erro específico (tipo/tamanho/páginas) | lista de páginas |
| Simulação | progresso ao vivo | — | `FAILED` amigável + "tentar de novo" + "usar exemplo" | abas de resultado |
| Resultado | — | "sem bloqueios" (raro) | banner de dados parciais | plano completo |

**Regra:** nenhum estado de erro termina em tela branca. Sempre há ação primária.

---

## 7. Acessibilidade (WCAG 2.2 AA)

| Requisito | Implementação |
| :--- | :--- |
| Contraste | ≥ 4,5:1 para texto; ≥ 3:1 para UI; validar com ferramenta. |
| Teclado | toda a jornada sem mouse; foco visível; ordem lógica. |
| Leitor de tela | labels em inputs, `aria-live` no progresso e nos toasts, `role="status"` no SSE. |
| Movimento | respeitar `prefers-reduced-motion`; pulsos viram estados estáticos. |
| Fonte | tamanho base 16 px; opção "leitura confortável" (18 px, espaçamento ampliado). |
| Dislexia | opção de fonte e espaçamento (coerência com o produto). |
| Cor | risco nunca só por cor; sempre ícone + texto. |
| Formulários | erros associados ao campo (`aria-describedby`). |
| Modal | foco preso, `Esc` fecha, retorno de foco. |

**Critério de aceite:** percorrer o fluxo completo só com teclado, com leitor de tela, sem perder contexto.

---

## 8. Design system

| Token | Valor |
| :--- | :--- |
| Paleta | Slate (neutro) + Indigo (primário) + Verde/Âmbar/Vermelho (risco) |
| Tipografia | Inter; escala 12/14/16/20/24/32 |
| Espaçamento | múltiplos de 4 px |
| Raio | 8 px (cards), 999 px (badges) |
| Sombra | sutil, apenas em elevação de modal |
| Ícones | Lucide, 16/20 px |

**Semântica de risco:** `BAIXO` verde, `MÉDIO` âmbar, `ALTO` vermelho — sempre com rótulo textual.

**Densidade:** o painel comparativo pode ser denso, mas cada slide é um bloco respirável; nada de tabela de 12 colunas.

---

## 9. Performance e responsividade

- LCP < 2,5 s em rede de evento; bundle inicial < 250 KB gzip (sem libs pesadas).
- Virtualizar listas se > 30 slides (não esperado no MVP).
- Layout: desktop-first (projetor), mas funcional em tablet (≥ 768 px); mobile apenas leitura.
- Imagens de prova renderizadas sob demanda, com placeholder.

---

## 10. Resiliência de demonstração

| Cenário | Comportamento |
| :--- | :--- |
| Backend lento | skeleton + timeout de 10 s com retry |
| LLM indisponível | backend responde fallback; UI mostra badge `Modo demonstração` |
| SSE cai | reconecta; após 3 falhas, busca resultado via `GET /{id}` |
| Sem internet | `LLM_PROVIDER=mock` + fixtures locais; jornada completa |
| Clique duplo em Simular | botão desabilita; idempotência no backend |
| Sala alterada após resultado | banner de reavaliação (`full`/`judge_only`) |
| Erro inesperado | error boundary com "recarregar" e "usar exemplo" |

**Modo apresentação:** atalho que esconde controles avançados, aumenta fonte e fixa o cenário A. Útil no palco.

---

## 11. Microcopy (pt-BR)

| Contexto | Texto |
| :--- | :--- |
| CTA principal | `Simular aula no gêmeo digital` |
| Privacidade | `Dados sensíveis removidos localmente antes de qualquer IA.` |
| Revisão | `Revise a imagem: há risco de dado manuscrito visível.` |
| Constraints | `Vetado nesta sala: tablets, vídeos, atendimento 1-a-1 longo.` |
| Fallback | `Modo demonstração: respostas pré-validadas, sem chamada externa.` |
| Custo | `Custo desta aula: US$ 0,03 (~R$ 0,17)` |
| Disclaimer | `Sugestões pedagógicas geradas por IA. A decisão final é do professor.` |

Tom: direto, respeitoso, sem jargão de IA. O professor é o protagonista; a IA é ferramenta.

---

## 12. Critérios de aceite

1. **Jornada < 2 min:** sala restrita → inspecionar alunos → adicionar 1 aluno com PII fictícia → subir PDF → simular → alternar para sala equipada → comparar. Sem reload.
2. **Privacidade visível:** o diff aparece antes de qualquer chamada de IA; o botão de envio respeita `requires_human_review`.
3. **Progresso real:** os 4 estágios refletem eventos SSE reais; nenhum é animação fake.
4. **Resultado acionável:** toda micro-adaptação mostra alvo, recurso e critério de sucesso.
5. **Constraints visíveis:** o box de ideias vetadas aparece quando houver veto.
6. **Comparação:** alternar cenário muda o plano e exibe banner de modo (`full` vs. `judge_only`).
7. **Acessibilidade:** fluxo completo por teclado; `aria-live` no progresso; contraste AA.
8. **Resiliência:** com `LLM_PROVIDER=mock`, a jornada completa funciona offline.
9. **Erros:** todo erro tem mensagem em pt-BR e ação de recuperação.
10. **Performance:** LCP < 2,5 s; sem layout shift visível no painel de resultados.

---

## 13. Fora de escopo (MVP)

- Login, perfis de usuário, colaboração em tempo real.
- Tema escuro completo (apenas tokens preparados).
- Internacionalização (pt-BR apenas).
- Editor de slides embutido.
- Aplicativo mobile nativo.
- Gráficos históricos de evolução do aluno (roadmap).
