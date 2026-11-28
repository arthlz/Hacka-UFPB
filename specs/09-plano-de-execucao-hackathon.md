# Spec 09 — Plano de Execução do Hackathon

> O quarteto dispõe de seis horas de construção para integrar a demonstração. O plano original de 12 horas, com preparação e ensaio, está preservado abaixo como referência de montagem do simulador. O caminho executável do repositório usa agentes mockados.

---

## 1. Trabalho do quarteto na janela de seis horas

| Frente | O que entrega à próxima frente |
| --- | --- |
| Ingestão e privacidade | Observações e páginas pseudonimizadas com referência à origem. O professor confere os dados antes de enviá-los à simulação. |
| Motor de IA | Mapa de lacunas, pareceres por aluno e por turma, plano e ações compatíveis com o contexto. Na ampliação, produz o conteúdo da folha-base e da versão personalizada. |
| Persistência | Sala, participantes, material e resultado identificados por execução. Na ampliação, vincula a atividade às versões, aos destinatários e à aprovação docente. Essa frente também auxilia no desenho da interface. |
| Interface docente | Cadastro e revisão, condições da sala, acompanhamento e resultado. Na ampliação, mapa com ficha lateral, comparação das folhas e impressão para o estudante. |

A sequência abaixo orienta a integração a partir da base já existente. O recorte proposto para as seis horas é uma atividade com uma folha-base e uma versão personalizada. O desenho do mapa pode avançar em paralelo usando a sala já cadastrada. [Critério de aceite do material](10-planejamento-inclusivo-e-materiais.md)

| Janela | Ponto de integração sugerido |
| --- | --- |
| 0h00–0h30 | Conferir os quatro IDs atuais e combinar como a atividade relaciona a evidência anterior, o trecho da aula e a adaptação. |
| 0h30–1h30 | Usar as salas e os três perfis fictícios do seed. Exercitar o cadastro do quarto aluno pela conferência de privacidade. |
| 1h30–2h30 | Percorrer uma execução com documento e perfis. Escolher a atividade e a evidência pedagógica usadas como referência para as folhas. |
| 2h30–4h00 | Integrar plano, atividade, folha-base e versão personalizada. A interface reúne as duas versões para o professor comparar. |
| 4h00–5h00 | Ligar a aprovação ao conteúdo escolhido, imprimir a cópia do estudante e recuperar a versão pela execução. |
| 5h00–6h00 | Ensaiar com o quarteto. Abrir o resultado após reiniciar a API com o mesmo banco e confirmar que uma nova simulação preserva a anterior. |

**Situação na `main`.** A persistência da ampliação, o registro pós-aula, o portal de prática do aluno e a área de trabalho por turma com o mapa da sala já estão integrados — incluindo as telas de **Materiais** (folhas, aprovação e cópia do aluno) e **Pós-aula**. Os agentes do simulador seguem como regras fixas; a orquestração com modelo real (DeepSeek via OpenRouter) também está integrada: na etapa **Criar plano de aula** de `/planejar`, que leva o plano para a **Avaliação da aula**, e na tela isolada `/orquestrar`. A entrada por conta com senha (`/entrar` e `/cadastro`) também está na `main`; a demonstração segue abrindo sem cadastro.

### Papéis do plano original de 12 horas

| Papel | Dono | Escopo | Entrega crítica |
| :--- | :--- | :--- | :--- |
| **Backend A — Privacidade & API** | 1 pessoa | `privacy_gate/`, `api/`, `db/` | Preview de PII + upload + SSE |
| **Backend B / IA** | 1 pessoa | `agents/`, `constraints.py`, `router.py` | Roleplay + Juiz + constraints |
| **Frontend** | 1 pessoa | `frontend/src/` | Jornada em 4 blocos + resultado |
| **QA / Pitch** | 1 pessoa | `fixtures/`, `tests/`, narrativa | Fixtures + eval + roteiro |
| **Floating / Integração** | 1 pessoa (se houver) | contratos, glue, demo | Desbloqueia gargalos |

**Regra:** cada pessoa é dona de um diretório. Conflito de merge é sintoma de contrato mal definido.

---

## 2. Cronograma original de montagem (12 h)

### Fase 0 — Fundação (0:00–1:00)

| Tempo | Atividade | Saída |
| :--- | :--- | :--- |
| 0:00–0:20 | Kickoff: ler Spec 00, congelar schemas | `schemas/*.py` + `types/domain.ts` |
| 0:20–0:40 | Criar esqueleto do monorepo, `.env.example`, health | `docker compose up` funciona |
| 0:40–1:00 | Fixtures mínimas + provider `mock` | simulação fake ponta a ponta |

**Gate 0:** frontend renderiza dados mockados; backend responde `/health`; `mock` retorna JSON válido.

### Fase 1 — Caminho crítico (1:00–4:00)

| Tempo | Backend A | Backend B / IA | Frontend | QA/Pitch |
| :--- | :--- | :--- | :--- | :--- |
| 1:00–2:30 | Extração + regex + CPF | Router + schema + gap extractor mock | Bloco A + B (estático) | Fixtures de aula/prova |
| 2:30–4:00 | NER + preview endpoint | Student/class/judge mockados | Bloco B com preview real | Canários + primeiros testes |

**Gate 1 (4:00):** `POST /students/preview-privacy` real; diff na tela; gap map mockado.

### Fase 2 — Inteligência e resultado (4:00–7:30)

| Tempo | Backend A | Backend B / IA | Frontend | QA/Pitch |
| :--- | :--- | :--- | :--- | :--- |
| 4:00–5:30 | Upload de aula + SSE broker | Agentes reais (fast) | Bloco C + progresso | Teste de injection |
| 5:30–7:00 | Persistência + `GET /{id}` | Juiz + constraints + reparo | Bloco D (slide a slide) | Teste de constraints |
| 7:00–7:30 | Integração E2E | Telemetria/custo | Ajustes de layout | Roteiro de demo v1 |

**Gate 2 (7:30):** simulação completa real; resultado na tela; constraints validadas.

### Fase 3 — Comparação e polimento (7:30–10:00)

| Tempo | Atividade | Saída |
| :--- | :--- | :--- |
| 7:30–8:30 | `switch-context` (`full` e `judge_only`) | Banner + comparação |
| 8:30–9:15 | PEI vivo + export Markdown | Aba 3 funcional |
| 9:15–9:45 | Acessibilidade + estados de erro | Teclado + `aria-live` |
| 9:45–10:00 | Fallback `mock` + vídeo backup | Demo offline |

**Gate 3 (10:00):** jornada de 2 min completa, incluindo comparação de cenários.

### Fase 4 — Ensaio e entrega (10:00–12:00)

| Tempo | Atividade | Saída |
| :--- | :--- | :--- |
| 10:00–10:45 | Ensaio cronometrado #1 | Lista de atritos |
| 10:45–11:15 | Correções de demo (copy, ordem, zoom) | Roteiro final |
| 11:15–11:45 | Ensaio #2 com pessoa externa | Aprovação |
| 11:45–12:00 | Checklist T-30, backup, submissão | Entrega |

**Gate 4 (12:00):** demo aprovada por alguém que não programou.

---

## 3. Estratégia de paralelização

```text
0:00  Contratos congelados
        │
        ├── Backend A: privacidade ──► API ──► SSE
        ├── Backend B: router ──► agentes ──► constraints
        ├── Frontend: layout ──► componentes ──► integração
        └── QA: fixtures ──► testes ──► eval
        │
        └── Mock provider disponível desde 1:00 para todos
```

**Regras:**

- Ninguém espera ninguém: se a dependência não está pronta, usa fixture/mock.
- Integração a cada gate, não no fim.
- PR pequeno e frequente; `main` sempre verde.
- Contrato mudou? Avisar no chat e atualizar os dois lados na hora.

---

## 4. Cut lines (o que cortar se atrasar)

Ordem de corte, do menos ao mais doloroso:

1. **Animação do progresso** → barras estáticas.
2. **Redação de imagem** → apenas texto; aviso "envie prova em PDF nativo".
3. **NER `lg`** → `sm`; se necessário, regex-only com revisão.
4. **PEI export** → apenas tela.
5. **`judge_only`** → somente `full`.
6. **Aluno criado ao vivo** → usar 3 presets.
7. **Segundo cenário** → manter só o restrito (perde a comparação).
8. **Agente Turma** → 3 alunos + Juiz.

**Nunca cortar:**

- Privacy Gate visível antes da IA.
- Hard Constraints determinísticas.
- SSE real (nem que seja com 3 eventos).
- Painel slide a slide.
- Modo `mock`.

Se for cortar algo que compromete a narrativa, mude a narrativa — não finja que existe.

---

## 5. Riscos de execução

| Risco | Sinal | Mitigação |
| :--- | :--- | :--- |
| Contrato divergente | frontend e backend com campos diferentes | Gate 0 + teste de contrato |
| LLM lento/instável | timeouts no gate 2 | `mock` + cache + timeout menor |
| Privacidade atrasa | NER não carrega | regex-only + revisão humana |
| Frontend atrasa | sem bloco D | priorizar slide a slide sobre abas |
| Merge conflicts | dois donos no mesmo arquivo | ownership por diretório |
| Escopo infla | novas ideias no meio | cut lines + "backlog do depois" |
| Demo falha | erro ao vivo | vídeo backup + modo mock |
| Time cansado | erros bobos | pausa de 15 min a cada 3 h |

---

## 6. Definition of Done por entrega

### Privacidade

- [ ] Preview retorna diff antes/depois sem PII crua.
- [ ] Canários não aparecem em payload/log.
- [ ] Latência exibida.
- [ ] Revisão humana bloqueia envio quando necessário.

### IA

- [ ] 4 agentes retornam schema válido.
- [ ] Constraints bloqueiam recursos inexistentes.
- [ ] Evidência citada quando há lacuna.
- [ ] Fallback por agente.

### API

- [ ] SSE entrega estágios e terminal.
- [ ] `GET /{id}` retorna payload completo.
- [ ] Erros no envelope `ApiError`.
- [ ] Upload rejeita arquivo inválido.

### Frontend

- [ ] Jornada < 2 min sem reload.
- [ ] Estados de loading/empty/error.
- [ ] Resultado acionável com recursos e critério de sucesso.
- [ ] Teclado + contraste AA.

### Pitch

- [ ] Roteiro de 4 min ensaiado.
- [ ] Números de custo/latência reais.
- [ ] Plano B demonstrado.
- [ ] Perguntas da banca respondidas.

---

## 7. Checklist de submissão

- [ ] Repositório com README atualizado e instruções de execução.
- [ ] `docker compose up` reproduz a demo.
- [ ] `LLM_PROVIDER=mock` documentado.
- [ ] Fixtures versionadas.
- [ ] `eval_report.md` com métricas.
- [ ] Vídeo de backup (60–90 s).
- [ ] Deck de 10 slides.
- [ ] Roteiro de 4 min impresso.
- [ ] Nomes/contatos do time no README.

---

## 8. Backlog do "depois" (não fazer no hack)

- Dados separados por conta e multi-tenant. A conta com senha já identifica o professor; as rotas de turmas, alunos, aulas e simulações ainda não exigem sessão.
- Integração com diário/secretaria.
- Histórico longitudinal do aluno.
- Editor de slides.
- Guardrail treinado.
- Painel de impacto para a rede.
- App mobile.
- Suporte a vídeo e a áudio de estudantes. O relato falado do professor já entra, transcrito no próprio servidor.
