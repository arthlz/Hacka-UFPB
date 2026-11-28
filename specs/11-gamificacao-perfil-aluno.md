# Spec 11 — Gamificação e Perfil do Aluno (estilo Duolingo, adaptado à neurodivergência)

> **Branch:** `feat/gamificacao-perfil-aluno`. Isolada do pipeline principal para possível integração futura.
> **Status:** proposta de design. Não altera os contratos congelados da Spec 00.
> **Público:** o aluno, no portal separado (`app.student_portal`), e o professor, pela API docente.

---

## 1. O que é

Uma camada de gamificação sobre a trilha de prática já existente (`backend/app/agents/practice.py` + portal do aluno). Cada aluno acompanhado tem um **perfil de jogo** persistente, no estilo Duolingo, com três restrições inegociáveis:

1. **Adaptado à neurodivergência** — o ritmo, a densidade visual, o movimento, o tom do retorno e o tipo de apoio vêm do mapa de lacunas e dos gatilhos sensoriais, por código determinístico, nunca por diagnóstico nem por modelo.
2. **Ligado à turma e ao plano de aula** — uma atribuição de prática aponta para a turma (`classroom_id`) e para a execução do plano (`simulation_id`).
3. **Conforme a LGPD** — nenhum dado novo de identificação; sem ranking entre pares; sem punição por erro; o navegador do aluno continua recebendo só o essencial.

A gamificação **não** altera a trilha pedagógica: o conteúdo continua sendo o catálogo fixo `TRACK`/`ITEMS`, e o tutor continua sendo o provider **mock local**, sem chat aberto e sem modelo externo.

---

## 2. Decisões de design

| Decisão | Alternativa descartada | Motivo |
| :--- | :--- | :--- |
| Perfil de jogo por `student_id` (pseudônimo) | Perfil por token de link | O progresso atravessa atribuições; o pseudônimo já é o identificador persistente usado no banco. |
| XP, nível e sequência persistentes | XP só por atribuição | Permite progressão contínua, sem reidentificar o aluno. |
| Conquistas determinísticas por código | Conquistas geradas por LLM | Zero custo, sem rede, testável, e sem texto que possa vazar diagnóstico. |
| Sem ranking nem tabela de líderes | Ranking por XP da turma | Ranking expõe comparação entre menores e pode ser nocivo a alunos neurodivergentes; a Spec 10 e o guia do portal já vetam ranking. |
| Sem punição (sem "vidas", sem cronômetro, sem erro terminal) | Mecânicas de punição do Duolingo | Errar não perde nada; retentar é sempre permitido. Cronômetro e pressão de tempo são gatilhos comuns de sobrecarga sensorial e ansiedade. |
| Adaptação por código (`adapt(profile)`) | Adaptação pelo modelo | Determinismo, teste unitário e coerência com a regra do repositório ("geometria e regras são código, nunca saída de modelo"). |
| Apelido/avatar do aluno só em `localStorage` | Conta ou nome no servidor | O portal continua sem cadastro; o servidor nunca recebe um nome novo do aluno. |
| Vínculo turma/plano como colunas opcionais em `practice_links` | Tabela nova de vínculo | Menos superfície, migração aditiva simples, e reusa o fluxo de emissão existente. |

---

## 3. Perfil de jogo

### 3.1 Identidade e privacidade

O perfil vive em uma tabela nova, `student_gamification`, indexada por `student_id` (o mesmo `stu_…` dos perfis). O corpo é JSON e guarda **apenas** contadores: XP, nível, sequência, contagens de sessões e códigos de conquista. Não guarda nome, diagnóstico, gatilhos nem evidências.

- Excluir o aluno (soft delete) apaga o perfil de jogo e os links de prática dele — mesmo gatilho e mesma regra de cascata já usados para `practice_links` e `practice_attempts`.
- O navegador do aluno recebe um **resumo** (`GameSummary`) com nível, XP, sequência e conquistas — nunca o pseudônimo, o `cognitive_profile`, o mapa de lacunas nem as observações do professor.
- O apelido que o aluno escolhe (ex.: "Sol") fica só no `localStorage` do navegador. O servidor não o recebe nem o grava.
- Nenhuma rota nova expõe o perfil de um aluno a outro aluno: o único identificador de sessão é o token de posse da atribuição.

### 3.2 Contadores (campos do corpo)

| Campo | Tipo | Significado |
| :--- | :--- | :--- |
| `xp` | `int ≥ 0` | XP total acumulado. +10 por questão resolvida (mesma regra atual), idempotente por item. |
| `level` | `int ≥ 1` | Derivado do XP, nunca gravado à parte; recalculado ao exibir. |
| `streak_days` | `int ≥ 0` | Dias seguidos com atividade (uma resposta correta já conta). |
| `best_streak_days` | `int ≥ 0` | Melhor sequência já atingida. |
| `last_active_day` | `YYYY-MM-DD` (UTC) | Última data com atividade; controla a sequência. |
| `sessions_completed` | `int ≥ 0` | Trilhas concluídas. |
| `perfect_sessions` | `int ≥ 0` | Trilhas concluídas sem erro e sem pista. |
| `badges` | `list[str]` | Códigos de conquista já ganhos, em ordem de conquista. |
| `created_at` / `updated_at` | ISO-8601 UTC | Auditoria simples. |

### 3.3 Níveis

Curva de XP propositalmente curta, para que a primeira sessão já mostre progressão:

```
xp_para_o_proximo(level) = 40 * level
```

- Nível 1 → 2: 40 XP (4 questões). Nível 2 → 3: 80 XP. Nível 3 → 4: 120 XP.
- `level_from_xp(xp)` percorre os degraus acumulados; `xp_in_level` é o saldo dentro do nível; `xp_to_next` é o que falta.
- O resumo devolve os três (nível, saldo, falta) para a barra de progresso.

---

## 4. Adaptação à neurodivergência

`adapt(profile)` mapeia o perfil do aluno para um `GameAdaptation`, sem usar o `cognitive_profile` como entrada (diagnóstico não decide regra; o mapa de lacunas e os gatilhos decidem). A prioridade é a barreira de severidade `HIGH` no `gap_map.error_patterns`, na ordem em que aparece.

| Barreira prioritária (`HIGH`) | Apoio (`support`) | Ritmo (`pace`) | Densidade visual | Movimento | Tom |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PREREQUISITE_GAP` | `example` | normal (3) | padrão | padrão | `warm` |
| `TEXT_COMPREHENSION` | `read` | normal (3) | reduzido | padrão | `warm` |
| `WORKING_MEMORY` | `steps` | curto (2) | reduzido | padrão | `warm` |
| `SENSORY_OVERLOAD` | `steps` | curto (2) | reduzido | reduzido | `calm` |
| `ATTENTION_REGULATION` | `steps` | curto (2) | reduzido | padrão | `warm` |

Regras transversais:

- **Sem cronômetro** (`timer: false`) sempre. Pressão de tempo é gatilho, não estímulo.
- **Retentativa ilimitada** (`retry_unlimited: true`) sempre. Errar nunca bloqueia nem descuenta.
- **Pausas** (`encourage_breaks: true`) quando há `SENSORY_OVERLOAD` ou `ATTENTION_REGULATION`.
- **Movimento reduzido** (`motion: reduced`) quando há `SENSORY_OVERLOAD`; a UI respeita também `prefers-reduced-motion` do sistema.
- **Densidade visual reduzida** (`visual_density: reduced`) quando há `TEXT_COMPREHENSION`, `WORKING_MEMORY`, `SENSORY_OVERLOAD` ou `ATTENTION_REGULATION`; a UI encurta o texto da tela e aumenta o espaçamento.
- `support` também é a referência do tutor existente (`agents/practice.py`); o campo de emissão do docente (`support`) continua podendo sobrescrever o padrão.

O `rationale` devolvido ao aluno é neutro e fala da barreira, nunca do diagnóstico: ex. *"O apoio começa pela barreira de prioridade alta do seu mapa de lacunas."*

---

## 5. Conquistas (badges)

Catálogo fixo e determinístico, avaliado sobre os contadores do perfil (seção 3.2). Ganhou a conquista, entra em `badges` uma vez e não sai.

| Código | Título | Quando |
| :--- | :--- | :--- |
| `primeiro-passo` | Primeiro passo | `xp >= 10` (primeira questão resolvida). |
| `trilha-completa` | Trilha completa | `sessions_completed >= 1`. |
| `sem-pistas` | Autonomia | `perfect_sessions >= 1` (trilha sem erro e sem pista). |
| `sequencia-3` | Três dias seguidos | `streak_days >= 3`. |
| `sequencia-7` | Uma semana de prática | `streak_days >= 7` (ou `best_streak_days >= 7`). |
| `constancia-30` | Um mês de prática | `best_streak_days >= 30`. |
| `mestre-da-equacao` | Mestre da equação | `sessions_completed >= 3`. |

Cada conquista tem `id`, `title` e `description` em pt-BR, sem emoji (regra do repositório). A UI mostra o selo ganho e a lista de "próximas" ainda por alcançar.

---

## 6. Vínculo com turma e plano de aula

`POST /api/practice-links` passa a aceitar, além dos campos atuais:

| Campo | Tipo | Regra |
| :--- | :--- | :--- |
| `classroom_id` | `str \| None` | Turma de origem; se informado, precisa existir (`cls_…`). |
| `simulation_id` | `str \| None` | Execução do plano de aula (`sim_…`) de onde nasce a prática; se informado, precisa existir e estar ativa. |

Os dois são gravados como colunas em `practice_links` (nulos quando ausentes) e devolvidos no relatório docente (`GET /api/practice-links/{id}`). O portal do aluno **não** recebe o nome da turma nem detalhes do plano — apenas o assunto da trilha (ex.: "Equações do 1º grau"), que já é público e estável.

A API docente também ganha `GET /api/students/{id}/game`, que devolve o perfil de jogo completo e a adaptação, para o professor acompanhar o progresso de um aluno. É o gancho de integração futura com a área de trabalho por turma (`/planejar`).

---

## 7. Fluxo no portal do aluno

```
abre /aluno#<token>  ──►  GET /practice
   │  devolve: progresso da atribuição + GameSummary + GameAdaptation
   ▼
responde /practice/answer
   │  certo?  →  +10 XP (idempotente), atualiza sequência, reavalia conquistas
   ▼
conclui a trilha  ──►  sessions_completed+1; perfect_sessions+1 se sem erro e sem pista
   │  devolve o estado novo + conquistas recém-ganhas
   ▼
GET /practice  (a qualquer momento)  ──►  estado atual + perfil
```

A atualização do perfil acontece **na mesma transação** da gravação da resposta (`BEGIN IMMEDIATE`), para não dividir progresso de acerto.

---

## 8. LGPD e invariantes

- **Minimização:** o perfil guarda contadores; a adaptação é calculada a partir do que já existe e não é persistida como novo dado sensível (o `rationale` é uma frase fixa por barreira).
- **Não discriminação (Art. 6, IX):** a adaptação reduz barreiras e nunca reduz conteúdo por causa do diagnóstico; nenhuma tela rotula risco ou limita o que o aluno pode alcançar.
- **Direito de eliminação:** soft delete do aluno apaga `practice_links`, `practice_attempts` e `student_gamification`. Revogar o link apaga as tentativas dele (o perfil de jogo permanece, pois é do aluno, não do link).
- **Sem ranking:** não há rota nem tela que compare alunos; só auto-comparação ("você em relação a si mesmo").
- **Sem PII nova:** o aluno só consegue abrir o portal com o token de posse; nenhum campo de texto livre é enviado ao servidor pelo aluno (as respostas são índices fechados).
- **Testes canário:** as fixtures `pii_canaries.json` continuam valendo; nenhum nome protegido pode aparecer em resposta, log ou banco.

---

## 9. Arquivos

| Arquivo | Papel |
| :--- | :--- |
| `backend/app/schemas/gamification.py` | Contratos: `GameAdaptation`, `Badge`, `GameProfile`, `GameSummary`. |
| `backend/app/agents/gamification.py` | Lógica pura: `adapt`, níveis, conquistas e aplicação de eventos. |
| `backend/app/db/gamification.py` | Leitura/gravação de `student_gamification`. |
| `backend/app/db/database.py` | Tabela nova + colunas de vínculo em `practice_links` + gatilho de exclusão. |
| `backend/app/api/practice.py` | Emissão com turma/plano; relatório com perfil. |
| `backend/app/api/students.py` | `GET /api/students/{id}/game`. |
| `backend/app/student_portal.py` | Estado gamificado e atualização do perfil. |
| `backend/app/portal/` | UI Duolingo adaptada (HTML/CSS/JS, sem dependências). |
| `backend/tests/test_gamification.py` | Adaptação, níveis, conquistas, vínculo e LGPD. |

---

## 10. Critérios de aceite

1. `adapt` é determinístico e responde as cinco barreiras de `HIGH` sem ler `cognitive_profile`.
2. `level_from_xp` segue a curva `40 * level`; o saldo e o que falta fecham a barra.
3. Conquistas são concedidas uma única vez e avaliadas por código; catálogo sem emoji.
4. `POST /api/practice-links` aceita `classroom_id` e `simulation_id`, valida existência e devolve o vínculo no relatório.
5. `GET /api/students/{id}/game` devolve perfil + adaptação sem expor diagnóstico.
6. O portal devolve `GameSummary` e `GameAdaptation`; o aluno não recebe pseudônimo, perfil nem evidências.
7. Resposta correta soma XP uma vez, atualiza sequência e reavalia conquistas na mesma transação.
8. Soft delete do aluno apaga perfil de jogo, links e tentativas.
9. `test_student_portal.py` e os demais testes continuam passando (sem regressão nos contratos congelados).
10. Sem ranking, sem cronômetro, sem punição; `prefers-reduced-motion` e densidade reduzida respeitados na UI.