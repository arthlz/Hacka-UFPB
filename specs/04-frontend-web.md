# Spec 04 — Frontend Web (Interface do Professor)

> **Diretório:** `frontend/src/`
> **Stack:** Next.js (App Router) + React + TypeScript + Tailwind CSS + Lucide. Fontes via Fontsource (pacote npm), porque a demo roda sem rede.
> **Público:** professores e profissionais da educação (regência, AEE e apoio, coordenação, gestão). A tela fala a língua de quem dá a aula; as provas técnicas do pitch ficam um clique abaixo.
> **Objetivo de UX:** o professor descobre onde a aula trava e sai com o que fazer em cada página, só com o que a sala tem. Continuam visíveis: (1) a proteção de dados, (2) as lacunas extraídas da prova, (3) o teste em paralelo e (4) o contraste entre salas.
> **Revisão:** quatro telas na primeira jornada (início, entrar, cadastro, planejamento), com conta e senha no servidor e um atalho de demonstração sem cadastro, e uma segunda jornada de orquestração (`/orquestrar`), com o guia `/ajuda`. O planejamento é uma área de trabalho por turma, com o mapa da sala no centro; a frase de preparação da versão anterior saiu. Ver `DECISIONS.md`.

---

## 1. Princípios de interface

1. **Uma tarefa por tela.** Início explica, entrar identifica, cadastro completa o perfil, planejamento testa a aula no mock e orquestração testa a aula com modelo real.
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
/planejar    Área de trabalho por turma
  ├─ Barra lateral: suas turmas, turmas de exemplo, cadastrar nova turma
  ├─ 1. Contexto da sala: fotos da sala vazia, mobiliário, recursos e ambiente, mapa 2D
  ├─ 2. Alunos: ficha de quem é acompanhado de perto, com conferência de privacidade
  ├─ 3. Criar plano de aula: orquestração com modelo real a partir da sala e dos alunos já cadastrados
  └─ 4. Avaliação da aula: material, teste ao vivo no mapa e saída em quatro blocos
        (Plano de aula | Parecer da turma | Materiais | Pós-aula) + Bastidores
/orquestrar  Orquestração agêntica com modelo real: turma e sala, aula, acompanhamento ao vivo
/ajuda       Guia de uso do professor
```

A URL guarda a turma, a aula e a etapa (`/planejar?classroom=cls_restrita&lesson=les_demo_mat&aba=avaliar`; links antigos com `aba=simular` continuam abrindo a avaliação); a última turma aberta fica no `localStorage`. "Testar a aula de exemplo", no início, usa esse link. Ao abrir uma turma sem teste em andamento, a tela traz de volta o último teste concluído dela.

A conta fica no servidor (`users`/`auth_sessions`, Spec 03 §3.11), com senha guardada só como hash. O navegador guarda o token da sessão e uma cópia do perfil (`lib/teacher.ts`) para a tela abrir sem esperar a rede. A sessão dura 30 dias.

Entrar não é exigido para a demonstração: a home e `/entrar` têm **Entrar sem cadastro**, que grava `simulador.demo.v1` e abre `/planejar`. Links de demonstração (`?classroom=`, `?bastidores=1`, `?demo=1`) também liberam a entrada. Sem conta e sem esse atalho, `/planejar` redireciona para `/entrar`.

---

## 3. Telas

### Início (`app/page.tsx`)

O produto se chama **Isaila** na interface.

- Título `Teste a aula antes de dar a aula.`, com o texto e dois botões ao lado: `Testar a aula de exemplo` (primário) e `Entrar` (secundário). O fechamento repete os botões e traz, para quem avalia o projeto, os links `Entre sem cadastro` e `montarem um plano ao vivo`, que leva a `/orquestrar`.
- **Janela do produto** (`landing/HeroStage.tsx`): uma moldura só com a régua dos 50 minutos, a sala do 8º ano B (`landing/ClassroomSample.tsx`, sobre o `RoomScene` do planejamento) e o resumo da página escolhida (`landing/PageBrief.tsx`): trecho, fala do aluno e ação, com o resultado real do mock (`lib/sample.ts`). `landing/DemoContext.tsx` guarda a página, anda sozinho da 1 à 3 na abertura e passa as seis páginas no botão `Passar a aula`.
- **Três passos** (`landing/Steps.tsx`): cada passo mostra um fragmento estático da tela em que acontece.
- **Duas salas** (`landing/TwoRooms.tsx`): a mesma página nas duas salas do seed, com seletor de página próprio e a ação que cabe em cada uma.
- **O plano em uma folha** (`landing/PlanSheet.tsx`): o roteiro da aula de exemplo como folha impressa, ao lado de para quem ele serve.
- **Privacidade** (`landing/PrivacyDemo.tsx`): o texto que o professor escreve e o que a IA recebe.
- Rodapé comum às páginas públicas (`SiteFooter.tsx`).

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

> **Guia de uso do professor:** passo a passo de submissão de aula em `docs/guia-submissao-aula.md` (e, no app, em `/ajuda`).

**Barra lateral (`workspace/WorkspaceSidebar.tsx`).** Lista "Suas turmas" e "Turmas de exemplo" e, na turma aberta, as quatro etapas com o que falta em cada uma. A conta não separa as turmas: as do professor são as salas não-preset do banco. Sem turma cadastrada, a tela mostra só o cadastro da primeira turma (`workspace/NewClassForm.tsx`).

**1. Contexto da sala (`workspace/RoomTab.tsx`).** O professor pode começar por fotos da sala vazia: o navegador mede claridade e cor (`lib/photo.ts`), envia só esses números e recebe uma proposta de preenchimento. A foto não sai do navegador, e foto com pessoas é recusada. Depois ele revisa iluminação, janelas, quadro, reflexos, piso, barulho, porta, mesa, tomadas, recursos, lotação e carteiras. O mapa 2D (`room/RoomScene.tsx`) acompanha cada campo. `Salvar sala` grava o contexto e o mapa habitual.

**2. Alunos (`workspace/StudentsTab.tsx`, `workspace/StudentForm.tsx`).** Ficha de quem é acompanhado de perto: nome, o que já faz bem, barreiras, apoios que funcionam e, se houver, observações, gatilhos sensoriais, perfil ou laudo e prova corrigida em PDF. O nome fica só no navegador (`lib/studentNames.ts`); o servidor e a IA veem o pseudônimo. `Conferir antes de salvar` mostra lado a lado o que foi escrito e o que fica guardado. Cada aluno ganha uma carteira no mapa e pode mudar de lugar. Não há rótulo de risco por aluno (Spec 06, §12). As turmas de exemplo usam perfis de demonstração e não aceitam cadastro.

**Regra de UX:** salvar aluno fica bloqueado até o professor marcar que leu a coluna da direita e não há nome nem documento nela.

**3. Criar plano de aula (`workspace/PlanTab.tsx`).** A orquestração multiagente dentro da área de trabalho. O `PlanTab` monta o `TurmaFormularioInput` a partir do contexto da sala, do mapa, das carteiras e das fichas dos alunos (`lib/orquestracaoDeTurma.ts`): série, duração, recursos, barulho, grade, estruturas e a descrição pedagógica de cada aluno. A professora só informa o que muda na aula (disciplina, assunto, habilidade da BNCC e, se quiser, capítulo/texto base). O formulário é o mesmo `orquestracao/FormularioNovaAula.tsx` da jornada isolada, com a disciplina já preenchida pela sala.

A turma orquestrada é criada uma vez por turma+fingerprint e guardada em `simulador.orquestracao.v1`; mudar de carteira não invalida o plano, mas mudar sala, alunos ou recursos invalida. Acompanhamento e entrega usam `orquestracao/PainelOrquestracaoAoVivo.tsx`. Com o plano concluído, a tela mostra `Usar este plano na avaliação`: cria o material de avaliação (`POST /api/orquestracao/aulas/{id}/material-avaliacao`), aplica o mapa de assentos ao mapa habitual da sala e leva o material e o mapa para a etapa 4, sem exportar PDF. Também oferece `Baixar PDF do plano`, `Validar plano` e `Pedir ajustes` (nova versão).

Sem `LLM_API_KEY`, a etapa explica que a geração está indisponível e aponta para a Avaliação da aula com um PDF.

**4. Avaliação da aula (`workspace/SimulateTab.tsx`).** Fica bloqueada até a sala estar salva e haver ao menos um aluno; a tela diz o que falta. O material é um PDF de até 15 MB e 25 páginas, ou a aula de exemplo (`simulation/LessonUploader.tsx`). Material enviado exige a conferência do texto que a IA vai ler.

**Botão principal:** `Testar aula` (depois: `Testar de novo`), com `Cancelar teste` durante a execução. A avaliação é independente do plano: aceita um PDF próprio ou a aula de exemplo, além do material gerado na etapa 3.

**Andamento.** O mapa da sala reage aos eventos SSE reais (`lib/sceneState.ts`): durante o teste aparecem só os apelidos, como a IA os vê. `SimulationProgressBar` mostra as quatro etapas: nomes e documentos retirados; alunos e turma leem a aula; plano conferido com a sala; plano pronto. Com o plano pronto, a régua (`plan/TimeRuler.tsx`) deixa passar a aula página a página no mapa.

**Saída (`workspace/OutputPanel.tsx`).** Quatro blocos, com `Imprimir este bloco`:

- **Plano de aula** (`ConsolidatedPlanTab.tsx`): roteiro cronometrado e nota de BNCC, com `Copiar roteiro` e `Baixar roteiro`.
- **Parecer da turma** (`SlideComparisonView.tsx`): ritmo previsto, onde cada aluno acompanhado encontra atrito, a régua da aula, cada página anotada com o que fazer (Para, Usa, Deu certo se, Se não der) e as ideias descartadas para esta sala.
- **Materiais** (`workspace/MaterialsPanel.tsx`): o que a execução usou e as atividades com suas folhas. O professor cria a atividade e a folha, compara a folha-base com a versão personalizada, confere o apoio e a evidência, aprova e imprime a cópia do aluno.
- **Pós-aula** (`workspace/PostLessonPanel.tsx`): relato por texto ou fala com a conferência de privacidade antes de salvar, o que foi aplicado, a participação de cada estudante e as sugestões para o PEI, que o professor aprova ou rejeita.
- **Sala alterada** (`RevalidationBanner.tsx`): `Ajustar o plano à nova sala` (`judge_only`) ou `Testar do zero na nova sala` (`full`).
- **Bastidores** (`Bastidores.tsx`): tempos por etapa, custo, modo, regras aplicadas e assinatura da sala.

**Ainda sem tela.** A emissão do link de prática e a consulta do PEI aprovado por estudante seguem só pela API. A intenção da aula e os ajustes do encontro também não têm campo: a tela envia sala, aula e alunos. O PEI de cada aluno (`LivePeiDrawer.tsx`) saiu da área de trabalho junto com a jornada anterior; ele continua no arquivo de `Baixar roteiro`. [Rotas](03-backend-api-e-persistencia.md) · [Decisões de produto](10-planejamento-inclusivo-e-materiais.md)

### Orquestração (`app/orquestrar/page.tsx`)

Jornada isolada de orquestração, com modelo real (exige `LLM_API_KEY` no backend). Chega-se a ela pelo cabeçalho do site, pela página inicial e pela barra superior de `/planejar`. Usa as rotas de `/api/orquestracao` (Spec 03, §3.10) por `lib/orquestracaoApi.ts`. A tela isolada não compartilha turmas nem alunos com `/planejar`; a etapa **Criar plano de aula** da área de trabalho reaproveita sala e alunos e usa o mesmo motor.

- **O que o professor fornece** (`orquestracao/ChecklistEntradas.tsx`): a lista do que a tela pede, na ordem.
- **Turma e sala** (`orquestracao/ConfiguradorTurmaSala.tsx`): série, total de alunos, duração, mediador, recursos e ruído; descrição e dinâmica da turma; cada aluno com especificidade (descrição livre e posição atual); imagens da sala. Antes de enviar as imagens, a tela procura rostos quando o navegador permite, bloqueia o envio se achar algum e pede a confirmação de que a sala está vazia. O que o modelo leu é proposta: o professor confirma ou corrige cadeiras, grade e estruturas (`orquestracao/MapaSalaViva.tsx`). O nome do aluno fica só no navegador (`lib/cofreNomes.ts`).
- **Aula** (`orquestracao/FormularioNovaAula.tsx`): disciplina, assunto, capítulo ou texto base opcional, as habilidades da BNCC sugeridas em linguagem de professor (até 3) e quanto os agentes conversam entre si.
- **Ao vivo** (`orquestracao/PainelOrquestracaoAoVivo.tsx`): etapas por SSE, mural da conversa entre os agentes, mapa da sala com os assentos propostos, plano e documento de slides, com as exportações em Markdown.

Os rótulos falam em conversa, não em mecanismo: "rodadas", "pareceres" e "réplica" ficam no backend.

---

## 4. Componentes da jornada

```text
app/page.tsx                      Início
├── SiteHeader (Wordmark, ReadingToggle)
├── landing/HeroStage ── landing/ClassroomSample (room/RoomScene), landing/PageBrief
├── landing/Steps
├── landing/TwoRooms
├── landing/PlanSheet
├── landing/PrivacyDemo
└── SiteFooter

app/entrar/page.tsx               Entrar
└── auth/EntrarForm ── auth/GuestLink

app/cadastro/page.tsx             Cadastro (criar conta ou editar perfil)
└── cadastro/CadastroForm ── auth/GuestLink

app/planejar/page.tsx             Área de trabalho por turma
├── workspace/WorkspaceSidebar · ServiceStatus · ReadingToggle
├── workspace/NewClassForm
├── workspace/RoomTab ── room/RoomScene
├── workspace/StudentsTab ── room/RoomScene, workspace/StudentForm
├── workspace/PlanTab ── orquestracao/FormularioNovaAula, orquestracao/PainelOrquestracaoAoVivo
└── workspace/SimulateTab
    ├── room/RoomScene · plan/TimeRuler
    ├── simulation/LessonUploader · LessonPageList · RunSimulationCTA · SimulationProgressBar
    └── workspace/OutputPanel
        ├── simulation/RevalidationBanner
        ├── simulation/SlideComparisonView ── plan/TimeRuler, plan/AnnotatedPage, RejectedIdeasBox
        ├── simulation/ConsolidatedPlanTab
        ├── workspace/MaterialsPanel
        ├── workspace/PostLessonPanel
        └── simulation/Bastidores

app/orquestrar/page.tsx           Orquestração agêntica
├── SiteHeader
├── orquestracao/ChecklistEntradas
├── orquestracao/ConfiguradorTurmaSala ── orquestracao/MapaSalaViva
├── orquestracao/FormularioNovaAula
└── orquestracao/PainelOrquestracaoAoVivo ── orquestracao/MapaSalaViva
```

Lógica: `lib/workspace.ts` (estado e URL), `lib/useTurma.ts` (turma aberta: sala, mapa e alunos), `lib/useLessonRun.ts` (material e disparo do teste), `lib/useSimulationStream.ts` (SSE), `lib/room.ts` (mapa da sala), `lib/sceneState.ts` (o que a cena mostra em cada momento), `lib/photo.ts` (medidas da foto), `lib/plan.ts` (cronograma e ideias descartadas), `lib/labels.ts` (vocabulário), `lib/studentNames.ts` (nomes dos alunos, só no navegador), `lib/teacher.ts` (sessão, conta e atalho de demonstração) e `lib/orquestracaoDeTurma.ts` (liga a turma da área de trabalho ao formulário da orquestração e aplica o remanejamento).

Os componentes da jornada anterior (`plan/PrepSentence`, `classroom/ContextConfigurator`, `classroom/RoomPicker`, `students/StudentRoster`, `students/StudentWizardModal`, `simulation/ResultSection`) continuam no repositório, mas nenhuma tela os usa.

---

## 5. Estado e dados

| Tipo de estado | Onde | Ferramenta |
| :--- | :--- | :--- |
| Estado do servidor | classrooms e layouts, students, lessons, simulations | Requisições tipadas com `fetch` em `lib/api.ts` |
| Stream SSE | progresso e eventos | `useSimulationStream` (EventSource + cleanup) |
| Estado da jornada | turma aberta, aula, etapa | `useReducer` + query params; última turma no `localStorage` |
| Só no navegador | token da sessão e cópia do perfil, atalho da demonstração, nomes dos alunos, letra maior e o vínculo turma↔orquestração (`simulador.orquestracao.v1`) | `localStorage` |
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

- O cliente fecha o `EventSource` em `COMPLETED`, `FAILED`, `CANCELLED` ou ao desmontar o componente.
- `onerror` → tentar reconectar com `Last-Event-ID`; após 3 falhas, mostrar fallback e oferecer `GET /{id}`.
- Nunca duplicar eventos (`event_id` como chave).
- Reconexão não reinicia a simulação.

**`lib/api.ts`**: funções tipadas para turmas (`fetchClassrooms`, `createClassroom`, `updateClassroom`), mapa da sala (`fetchLayout`, `saveLayout`, `readRoomPhotos`), alunos (`previewPrivacy`, `createStudent`, `updateStudent`, `deleteStudent`), aulas (`uploadLesson`) e simulações (`runSimulation`, `getSimulation`, `listSimulations`, `switchContext`, `cancelSimulation`, `exportMarkdown`). As funções devolvem o tipo da resposta e usam `ApiRequestError` para erros da API.

---

## 6. Estados obrigatórios por tela

| Tela | Loading | Empty | Error | Success |
| :--- | :--- | :--- | :--- | :--- |
| Turmas | "Abrindo a turma…" | cadastro da primeira turma + turma de exemplo | aviso com "Tentar de novo" | barra lateral com as etapas |
| Alunos | — | "Nenhum aluno cadastrado nesta turma" + cadastrar | toast + retry | cards com já faz bem, barreiras e apoios |
| Preview privacidade | spinner no diff | — | "não foi possível analisar" + retry | diff lado a lado |
| Upload aula | barra de progresso | "Nenhuma aula" + exemplo | erro específico (tipo/tamanho/páginas) | lista de páginas |
| Simulação | progresso ao vivo no mapa | bloqueada, dizendo o que falta | `FAILED` amigável + "tentar de novo" + "usar exemplo" | quatro blocos de saída |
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
| `paper` (a mesa) | `#F3F5F1` | fundo |
| `sheet` | `#FFFFFF` | folhas: material, painéis, campos |
| `ink` (lousa apagada) | `#0F1A16` | texto |
| `board` (verde-quadro) | `#0E4D3C` | ações e "o que fazer"; `board-night` `#0A2A21` nas faixas escuras e na barra lateral |
| `pen` (tinta sépia) | `#7A3B10` | fala dos alunos |
| `mark` (vermelho-caneta) | `#C8372D` | só onde a aula trava, erros e limites da sala |
| `hi` (marca-texto) | `#FFDF5E` | trecho do material, o que falta, risco médio |

| Item | Valor |
| :--- | :--- |
| Tipografia | Schibsted Grotesk em tudo, peso 600 nos títulos, com o espaço entre letras fechando conforme o corpo cresce. Atkinson Hyperlegible Next entra no modo "Letra maior" (`--font-text`) |
| Escala | 13 / 15 / 17 / 20 / 24 / 32 / 44 / 60 / 76 px, em `rem`, para "Letra maior" ampliar tudo |
| Raio | 20 px (molduras), 14 px (folhas e avisos), 10 px (botões e campos), 999 px (etiquetas) |
| Sombra | `sheet` (folha pousada), `frame` (janela do produto e folha impressa) e `overlay` (modal) |
| Ícones | Lucide, 16/20 px |
| Movimento | curvas `--ease-out` e `--ease-in-out`. Sem ação do usuário movem só a entrada da página inicial (título, texto, janela e a régua até a página 3) e as tarjas da seção de privacidade, uma vez. O resto responde a uma ação: botões encolhem ao toque, o resumo da página troca com desfoque curto. Nada surge ao rolar |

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
| Conferência do aluno | `Li a coluna da direita e não há nome nem documento de aluno nela.` |
| Conferência da aula | `Li o texto abaixo e não há nome nem documento de aluno nele.` |
| Ideias vetadas | `Ideias descartadas para esta sala` |
| Sala alterada | `Ajustar o plano à nova sala` / `Testar do zero na nova sala` |
| Prioridade | `Essencial`, `Recomendado`, `Se der tempo` |
| Aluno | `Aluno A` (o token `[ALUNO_A]` segue nos dados e na conferência de privacidade) |
| Demonstração | `Modo demonstração: respostas de exemplo, sem IA externa.` |
| Plano | `Criar plano de aula` / `Usar este plano na avaliação` / `Pedir ajustes ao plano` |
| Avaliação | `Avaliação da aula` (o antigo `Simular aula` some da interface) |
| Disclaimer | `Sugestões pedagógicas geradas por IA. A decisão final é do professor.` |

Tom: direto, respeitoso, sem jargão de IA nem de engenharia. Uma ação mantém o mesmo nome do botão ao aviso (`Baixar roteiro` → `Roteiro baixado.`). Erro diz o que houve e o que fazer, sem pedir desculpas.

---

## 12. Critérios de aceite

1. **Jornada < 2 min:** em `/planejar`, com a turma cadastrada: salvar a sala → cadastrar 1 aluno com dados fictícios → enviar PDF ou usar a aula de exemplo → testar → mudar um recurso da sala → ajustar o plano. Sem reload.
2. **Privacidade visível:** o diff aparece antes de qualquer chamada de IA; o botão de envio respeita `requires_human_review`.
3. **Progresso real:** os 4 estágios refletem eventos SSE reais; nenhum é animação fake.
4. **Resultado acionável:** toda micro-adaptação mostra alvo, recurso e critério de sucesso.
5. **Constraints visíveis:** o box de ideias vetadas aparece quando houver veto.
6. **Comparação:** mudar a sala depois do teste exibe o aviso com as duas opções (`judge_only` e `full`) e o plano muda.
7. **Acessibilidade:** fluxo completo por teclado; `aria-live` no progresso; contraste AA.
8. **Resiliência:** com `LLM_PROVIDER=mock`, a jornada completa funciona offline.
9. **Erros:** todo erro tem mensagem em pt-BR e ação de recuperação.
10. **Performance:** LCP < 2,5 s; sem layout shift visível no painel de resultados.
11. **Plano → avaliação:** a turma já cadastrada preenche o plano sem retrabalho; o plano concluído leva material e mapa de assentos para a avaliação sem exportar PDF; sem chave do modelo, a etapa explica e oferece a avaliação com PDF.

---

## 13. Fora de escopo (MVP)

- Recuperação de senha, troca de e-mail, colaboração em tempo real e dados separados por conta. As turmas continuam compartilhadas na demo.
- Sessões em vários dispositivos com revogação individual e RBAC.
- Tema escuro completo (apenas tokens preparados).
- Internacionalização (pt-BR apenas).
- Editor de slides embutido.
- Aplicativo mobile nativo.
- Gráficos históricos de evolução do aluno (roadmap).
