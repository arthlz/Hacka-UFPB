# Spec 04 — Frontend Web (Interface do Professor)

> **Diretório:** `frontend/src/`
> **Stack:** Next.js (App Router) + React + TypeScript + Tailwind CSS + Lucide. Fontes via Fontsource (pacote npm), porque a demo roda sem rede.
> **Público:** professores e profissionais da educação (regência, AEE e apoio, coordenação, gestão). A tela fala a língua de quem dá a aula; as provas técnicas do pitch ficam um clique abaixo.
> **Objetivo de UX:** o professor descobre onde a aula trava e sai com o que fazer em cada página, só com o que a sala tem. Continuam visíveis: (1) a proteção de dados, (2) as lacunas extraídas da prova, (3) o teste em paralelo e (4) o contraste entre salas.
> **Revisão:** esta versão troca a jornada única em quatro blocos por início, entrar/cadastro e planejamento, com conta e senha no servidor e um atalho de demonstração sem cadastro. Ver `DECISIONS.md`.

---

## 1. Princípios de interface

1. **Quatro telas, uma tarefa cada.** Início explica, entrar identifica, cadastro completa o perfil, planejamento testa a aula.
2. **O plano é o herói.** O resultado é o material da aula anotado página a página, não um painel nem um chat.
3. **Vocabulário de sala de aula.** Nenhum enum, código de regra, id ou termo de engenharia aparece na superfície. Todo rótulo passa por `lib/labels.ts`.
4. **Prova, não promessa, um clique abaixo.** Tempo, custo, regras aplicadas e assinatura da sala ficam no painel "Bastidores do teste"; `?bastidores=1` abre o painel na chegada (uso no pitch).
5. **Acessibilidade é produto.** WCAG 2.2 AA, teclado, leitor de tela, "Letra maior" e impressão em A4.
6. **Demo à prova de erro.** Nenhum clique leva a tela morta; todo erro diz o que houve e oferece a saída.

---

## 2. Arquitetura de informação

```text
/            Início (landing): o que é, a aula de exemplo navegável, como funciona
/entrar      Entrar na conta ou criar cadastro
/cadastro    Criar cadastro (sem conta) ou editar o cadastro (logado)
/planejar    Planejamento da aula
  ├─ Frase de preparação: sala, alunos acompanhados e material (cada trecho abre o editor)
  ├─ Testar aula → andamento do teste
  └─ Plano (abas: Onde trava | Roteiro da aula | PEI de cada aluno) + Bastidores
```

O estado do planejamento vive em query params + store local (`/planejar?classroom=cls_restrita&lesson=les_demo_mat`). "Testar a aula de exemplo", no início, usa esse link.

A conta fica no servidor (`users`/`auth_sessions`, Spec 03 §3.2), com senha guardada só como hash. O navegador guarda o token da sessão e uma cópia do perfil (`lib/teacher.ts`) para a tela abrir sem esperar a rede. A sessão dura 30 dias.

Entrar não é exigido para a demonstração: a home e `/entrar` têm **Entrar sem cadastro**, que grava `simulador.demo.v1` e abre `/planejar`. Links de demonstração (`?classroom=`, `?bastidores=1`, `?demo=1`) também liberam a entrada. Sem conta e sem esse atalho, `/planejar` redireciona para `/entrar`.

---

## 3. Telas

### Início (`app/page.tsx`)

O produto se chama **Isaila** na interface.

- Título `Teste a aula antes de dar a aula.` e dois botões: `Entrar` (primário) e `Testar a aula de exemplo` (secundário). Abaixo, o link `Entrar sem cadastro` para quem vai avaliar a demonstração.
- **Aula de exemplo viva** (`landing/HeroStage.tsx`): a sala do 8º ano B desenhada com o `RoomScene` do planejamento e ligada à régua dos 50 minutos (`landing/DemoContext.tsx`). Escolher uma página muda quem trava (`landing/ClassroomSample.tsx`), a pose do professor e o texto do quadro. Ao lado, `landing/PageBrief.tsx` mostra trecho, fala do aluno e ação da página escolhida, com o resultado real do mock (`lib/sample.ts`).
- **Duas salas** (`landing/TwoRooms.tsx`): a mesma página nas duas salas do seed, com a ação que cabe em cada uma e as ideias descartadas.
- Três passos com as poses do professor, para quem é e privacidade.

### Entrar (`app/entrar/`, `components/auth/EntrarForm.tsx`)

- Login por e-mail e senha; erro em bloco `aria-live` com a mensagem da API.
- Link para `Criar cadastro` (`/cadastro`) e botão `Entrar sem cadastro` (`GuestLink`).
- Com sessão ativa, mostra o nome, o e-mail, `Ir para o planejamento` e `Entrar com outra conta` (encerra a sessão).
- Se veio da demonstração, avisa que criar conta guarda o cadastro para as próximas visitas.

### Cadastro (`app/cadastro/`, `components/cadastro/CadastroForm.tsx`)

- Sem sessão, cria a conta: obrigatórios como chamar, e-mail, senha (mínimo 8), função (regente, AEE ou apoio, coordenação, gestão, outra).
- Opcionais: escola, rede, etapas, componentes curriculares.
- Erro junto do campo (`aria-describedby`), validação ao sair do campo e ao enviar, foco no primeiro campo inválido.
- Com sessão ativa, a tela vira edição do perfil (o e-mail não muda por aqui), oferece `Sair da conta` e `Apagar conta`.
- Depois de apagar, mostra a confirmação e o caminho de volta para `/entrar`.

### Planejamento (`app/planejar/page.tsx`)

**Frase de preparação (`plan/PrepSentence.tsx`).** "Uma aula de [50 min para …, com 38 alunos, quadro branco e material impresso], acompanhando de perto [Alunos A, B e C]. O material é [arquivo, com 6 páginas]." Cada trecho abre o painel correspondente; o que falta aparece grifado de marca-texto.

- **A sala (`components/classroom/`).** `RoomPicker` lista todas as salas da API; `ContextConfigurator` ajusta duração, lotação, barulho, recursos e apoio; `RoomLimits` mostra "O que esta sala não permite". Alterar um campo muda o `constraint_fingerprint` e, se já houver plano, exibe o aviso de sala alterada.
- **Alunos acompanhados (`components/students/`).** `StudentRoster` e `StudentCard` mostram onde cada aluno costuma travar, com a intensidade de cada lacuna. Não há rótulo de risco por aluno (Spec 06, §12). `StudentWizardModal` mantém os quatro passos, com `PrivacyDiffViewer` antes de qualquer IA e `GapMapCard` ao salvar.
- **Material da aula (`components/simulation/LessonUploader.tsx`).** PDF até 15 MB e 25 páginas, ou a aula de exemplo. Material enviado exige a conferência do texto que a IA vai ler.

**Regra de UX:** salvar aluno fica bloqueado enquanto `requires_human_review=true` e o professor não marcar a conferência.

**Botão principal:** `Testar aula` (desabilitado até ter sala + ≥ 1 aluno + material; o texto ao lado diz o que falta).

**Andamento (`SimulationProgressBar.tsx`).** Consome o SSE via `useSimulationStream`. Quatro etapas: nomes e documentos retirados; alunos e turma leem a aula; plano conferido com a sala; plano pronto. Lista "Quem está lendo" com o estado real de cada agente. Falha parcial: "não conseguiu participar deste teste". Botão `Cancelar teste`.

**Plano (`ResultSection.tsx`).**

- **Onde trava** (padrão, `SlideComparisonView.tsx`): a régua da aula (`plan/TimeRuler.tsx`), em que cada faixa é uma página na largura do tempo que ocupa e cada risco vermelho é um aluno que trava ali; depois cada página anotada (`plan/AnnotatedPage.tsx`): à esquerda o trecho do material grifado e as falas dos alunos, à direita "O que fazer" com Para, Usa, Deu certo se e Se não der. Fecha com "Ideias descartadas para esta sala".
- **Roteiro da aula** (`ConsolidatedPlanTab.tsx`): cronograma lido de `consolidated_lesson_plan`, nota de BNCC, `Copiar roteiro` e `Baixar roteiro`. Alerta se `plan_total_minutes > duration_minutes`.
- **PEI de cada aluno** (`LivePeiDrawer.tsx`): lacunas vistas na prova, onde travou nesta aula, adaptações combinadas e o que registrar no PEI; `Baixar PEI` e impressão.
- **Sala alterada** (`RevalidationBanner.tsx`): `Ajustar o plano à nova sala` (`judge_only`) ou `Testar do zero na nova sala` (`full`).
- **Bastidores** (`Bastidores.tsx`): tempos por etapa, custo, modo, regras aplicadas e assinatura da sala.

---

## 4. Árvore de componentes

```text
app/page.tsx                      Início
├── SiteHeader (Wordmark, ReadingToggle)
└── landing/HeroDemo ── plan/TimeRuler + plan/AnnotatedPage

app/entrar/page.tsx               Entrar
└── auth/EntrarForm ── auth/GuestLink

app/cadastro/page.tsx             Cadastro (criar conta ou editar perfil)
└── cadastro/CadastroForm ── auth/GuestLink

app/planejar/page.tsx             Planejamento
├── SiteHeader · ServiceStatus
├── plan/PrepSentence (PrepChunk × 3)
├── simulation/RunSimulationCTA
├── painel "A sala":        classroom/ContextConfigurator ── RoomPicker, RoomLimits
├── painel "Alunos":        students/StudentRoster ── StudentCard, StudentWizardModal
│                                                      └── PrivacyDiffViewer, GapMapCard
├── painel "Material":      simulation/LessonUploader
├── simulation/LessonPageList | SimulationProgressBar ── AgentPulseCard
└── simulation/ResultSection
    ├── RevalidationBanner
    ├── SlideComparisonView ── plan/TimeRuler, plan/AnnotatedPage, RejectedIdeasBox
    ├── ConsolidatedPlanTab
    ├── LivePeiDrawer
    └── Bastidores
```

Lógica: `lib/workspace.ts` (estado), `lib/useLessonRun.ts` (material e disparo do teste), `lib/useSimulationStream.ts` (SSE), `lib/plan.ts` (cronograma e ideias descartadas), `lib/labels.ts` (vocabulário), `lib/teacher.ts` (sessão, conta e atalho de demonstração).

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

Cada cor vem de um material da sala e tem um significado só. Os tokens estão em `frontend/tailwind.config.ts`; componentes não usam cor crua.

| Token | Valor | Uso |
| :--- | :--- | :--- |
| `paper` (sulfite) | `#F7F9F6` | fundo |
| `sheet` | `#FFFFFF` | folhas: material, painéis, campos |
| `ink` (grafite) | `#262B33` | texto |
| `board` (verde-quadro) | `#1F5A49` | ações e "o que fazer" |
| `pen` (azul-caneta) | `#2B4C9B` | fala dos alunos, links, foco |
| `mark` (vermelho-caneta) | `#C2362F` | só onde a aula trava, erros e limites da sala |
| `hi` (marca-texto) | `#FFE270` | trecho do material, o que falta, risco médio |

| Item | Valor |
| :--- | :--- |
| Tipografia | Besley (títulos `h1`/`h2` e numerais da régua) + Atkinson Hyperlegible Next (texto e controles) |
| Escala | 13 / 15 / 17 / 20 / 24 / 32 / 44 / 60 px, em `rem`, para "Letra maior" ampliar tudo |
| Raio | 4 px (folhas e avisos), 6 px (botões e campos), 999 px (etiquetas) |
| Sombra | apenas em modal e aviso flutuante |
| Ícones | Lucide, 16/20 px |
| Movimento | só as marcas da régua caem em sequência; o resto responde a uma ação |

**Semântica de risco:** alto em vermelho-caneta, médio em marca-texto, baixo sem cor. Sempre com ícone e texto ("Risco alto").

**Sem:** rótulos em caixa alta, metadados unidos por ponto médio, cartão dentro de cartão, etiqueta para o que não é estado.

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
| Botão principal | `Testar aula` (depois: `Testar de novo`) |
| Privacidade | `Nomes e documentos são retirados antes de qualquer IA ler` (sem prometer "neste computador": no site publicado a retirada acontece no servidor da API) |
| Conferência | `Li o texto que a IA vai ler e não encontrei nenhum dado que identifique o aluno.` |
| Limites da sala | `O que esta sala não permite` |
| Ideias vetadas | `Ideias descartadas para esta sala` |
| Sala alterada | `Ajustar o plano à nova sala` / `Testar do zero na nova sala` |
| Prioridade | `Essencial`, `Recomendado`, `Se der tempo` |
| Aluno | `Aluno A` (o token `[ALUNO_A]` segue nos dados e na conferência de privacidade) |
| Demonstração | `Modo demonstração: respostas de exemplo, sem IA externa.` |
| Disclaimer | `Sugestões pedagógicas geradas por IA. A decisão final é do professor.` |

Tom: direto, respeitoso, sem jargão de IA nem de engenharia. Uma ação mantém o mesmo nome do botão ao aviso (`Baixar roteiro` → `Roteiro baixado.`). Erro diz o que houve e o que fazer, sem pedir desculpas.

---

## 12. Critérios de aceite

1. **Jornada < 2 min:** em `/planejar`, sala restrita → conferir alunos → adicionar 1 aluno com dados fictícios → enviar PDF → testar → trocar para a sala equipada → ajustar o plano. Sem reload.
2. **Privacidade visível:** o diff aparece antes de qualquer chamada de IA; o botão de envio respeita `requires_human_review`.
3. **Progresso real:** os 4 estágios refletem eventos SSE reais; nenhum é animação fake.
4. **Resultado acionável:** toda micro-adaptação mostra alvo, recurso e critério de sucesso.
5. **Constraints visíveis:** o box de ideias vetadas aparece quando houver veto.
6. **Comparação:** trocar de sala exibe o aviso com as duas opções (`judge_only` e `full`) e o plano muda.
7. **Acessibilidade:** fluxo completo por teclado; `aria-live` no progresso; contraste AA.
8. **Resiliência:** com `LLM_PROVIDER=mock`, a jornada completa funciona offline.
9. **Erros:** todo erro tem mensagem em pt-BR e ação de recuperação.
10. **Performance:** LCP < 2,5 s; sem layout shift visível no painel de resultados.

---

## 13. Fora de escopo (MVP)

- Recuperação de senha, troca de e-mail, colaboração em tempo real e dados separados por conta. As turmas continuam compartilhadas na demo.
- Sessões em vários dispositivos com revogação individual e RBAC.
- Tema escuro completo (apenas tokens preparados).
- Internacionalização (pt-BR apenas).
- Editor de slides embutido.
- Aplicativo mobile nativo.
- Gráficos históricos de evolução do aluno (roadmap).
