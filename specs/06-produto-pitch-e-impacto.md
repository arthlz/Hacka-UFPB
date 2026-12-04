# Spec 06 — Produto, Pitch e Impacto

> **Nome do produto:** **Isaila** (antes "Simulador de Sala de Aula"; ver `DECISIONS.md`).
> **Fonte:** `Resumo_Hack_IA_Brasil_Simulador_PEI.docx`, refinado e conectado às specs técnicas.
> **Tese:** o problema não é "gerar PEI"; é **evitar que o aluno trave nos primeiros minutos** de uma aula que não foi desenhada para ele.

---

## 1. Narrativa canônica

### 1.1 Problema

Na educação básica, estudantes neurodivergentes (TEA, TDAH, dislexia) e alunos que avançam de ciclo sem dominar pré-requisitos chegam a turmas regulares de **35–40 alunos** e travam logo no início da aula. O professor, diante de dezenas de estudantes simultâneos, **não sabe quem travou, em que ponto do material, nem como ajustar** à infraestrutura da escola. Aplica uma aula única.

**Dano:** reprovação evitável, exclusão silenciosa, evasão escolar e exaustão docente.

**Teste "E daí?":** o professor entra sem saber onde cada aluno trava → parte da turma bloqueia nos primeiros slides → acumula nota vermelha, perde vínculo → reprova ou abandona. Enquanto isso, o PEI vira papel na gaveta.

### 1.2 Causa-raiz

O planejamento pedagógico é feito **às cegas**, sem simulação prévia. As ferramentas atuais partem de laudos clínicos e relatos subjetivos e ignoram três variáveis decisivas:

1. **Lacunas técnicas reais** — padrões de erro visíveis em provas anteriores (ex.: domina cálculo direto, trava em enunciado longo).
2. **Dinâmica coletiva** — ritmo da turma e BNCC sem paralisar os demais.
3. **Restrições físicas** — 50 min, 38 alunos, sem projetor/internet, ruído alto, só quadro branco.

**Por que é atacável em 1 dia:** não exige reformar escolas, distribuir hardware nem mudar política pública. Com pseudonimização local + leitura multimodal de provas + roleplay multi-agente em paralelo, dá para validar o material antes do sinal bater.

### 1.3 Solução

Um **Túnel de Vento Pedagógico**: o professor submete a aula; réplicas digitais da turma **estressam o material em paralelo**; o sistema devolve **micro-adaptações cirúrgicas, ancoradas slide a slide**, executáveis na sala real.

Não é um chatbot que escreve PEI genérico. É um **gêmeo digital multi-agente** com quatro etapas:

1. **Privacy Gate local** — pseudonimiza nomes, matrículas, CPFs e instituições antes da nuvem.
2. **Extrator de lacunas** — lê provas corrigidas e converte erros em perfil técnico-cognitivo com evidência.
3. **Grounding físico** — tempo, lotação, recursos e ruído vetam sugestões impraticáveis.
4. **Roleplay paralelo + Juiz** — alunos e agente-turma avaliam cada página; o Juiz concilia e produz plano + PEI vivo.

A demonstração roda no **mock determinístico** (offline). A orquestração (`/orquestrar`) usa **DeepSeek V4.1 Flash via OpenRouter** em todos os papéis: visão da sala, estruturação, planejador, agentes-aluno, agente-turma e Juiz.

### 1.4 Impacto

Medido **no problema**, não na causa:

| Indicador | Direção | Como medir no piloto |
| :--- | :--- | :--- |
| Taxa de conclusão de atividade em sala | ↑ | Observação estruturada + registro do professor, pré/pós |
| Reprovação/retenção | ↓ | Dados da secretaria, comparativo anual |
| Evasão | ↓ | Frequência e matrícula ativa ao fim do período |
| Alunos que "travam nos primeiros 10 min" | ↓ | Protocolo rápido de observação em sala |
| Tempo docente gasto adaptando material | ↓ | Auto-registro semanal (min) |
| PEIs com adaptação executável | ↑ | Auditoria de PEI: % com ação concreta e recurso disponível |

**North star de produto:** *% de aulas simuladas em que o professor executa ao menos 1 micro-adaptação sugerida.* É leading indicator de adoção e utilidade.

**Impacto de vaidade a evitar:** "quantos PEIs a plataforma gerou". Não mede nada.

---

## 2. Personas e Jobs-to-be-Done

| Persona | Contexto | Job | Dor | Ganho |
| :--- | :--- | :--- | :--- | :--- |
| **Professora regente** (principal) | 5 turmas, 38 alunos, 20 aulas/semana | "Quero entrar em sala sabendo onde a turma vai travar e o que fazer." | Sem tempo, sem apoio, cobrada por inclusão | Plano pronto, executável, em 2 min |
| **Aluno neurodivergente** | Turma regular, precisa de previsibilidade | "Quero acompanhar sem me perder no meio." | Sobrecarga, instruções implícitas | Material mais claro e sequenciado |
| **Aluno com defasagem** | Pré-requisito ausente | "Quero entender o que a questão pede." | Trava em enunciado/fração | Andaime no ponto exato |
| **Coordenador/AEE** | Acompanha PEIs | "Quero evidência de que a adaptação funciona." | PEI burocrático | Registro rastreável e exportável |
| **Gestor de rede (B2G)** | Orçamento e indicadores | "Quero reduzir reprovação sem comprar hardware." | Custo por aluno | Software leve, custo marginal baixo |

**JTBD central:** *"Quando vou preparar minha aula de 50 minutos para uma turma heterogênea, quero testar o material contra os erros reais dos meus alunos e a infraestrutura da escola, para entrar em sala com adaptações que eu consiga executar."*

---

## 3. Proposta de valor por stakeholder

| Stakeholder | Promessa | Prova |
| :--- | :--- | :--- |
| Professor | "Teste a aula antes de dar aula." | Simulação em ~3 s + plano slide a slide |
| Aluno | "O material fala a sua língua." | Micro-adaptações no ponto de bloqueio |
| Escola | "Inclusão sem comprar equipamento." | Hard constraints usam só o que existe |
| Rede pública | "Custo por aula de centavos." | ~US$ 0,03/aula; ~R$ 4/mês/professor |
| DPO/jurídico | "Dados de menores protegidos por design." | Pseudonimização local + retenção curta + DPA |

---

## 4. Escopo: MVP vs. ambição

**Decisão do quarteto em 28/11/2026.** A unidade de planejamento é uma aula para uma turma. O público prioritário inclui estudantes neurodivergentes. Para cada atividade, o plano considera tanto os apoios à participação quanto a aprendizagem demonstrada em cada habilidade. A demonstração atual chega ao plano por página e ao PEI. A próxima entrega de produto leva esse resultado à mão do estudante por meio de uma folha que o professor compara, aprova e imprime. A API dessa entrega já existe, assim como o registro do professor depois da aula; faltam as telas. [Escopo e exemplos da ampliação](10-planejamento-inclusivo-e-materiais.md)

| MVP (hackathon) | Ambição (12 meses) |
| :--- | :--- |
| 1 PDF de aula (6–8 págs.) + 1 prova | Biblioteca de materiais e provas por turma |
| 1 agente-turma + 3 alunos + 1 criado ao vivo | Perfis persistentes e evolução longitudinal |
| 2 cenários de escola | Catálogo de restrições por rede/escola |
| Plano slide a slide + PEI vivo exportável | PEI integrado ao diário e ao AEE |
| Telemetria de custo | Dashboard de impacto por turma/rede |
| Modo mock para demo | SLA, multi-tenant, SSO, auditoria |

**Fora de escopo (dizer no pitch):** diagnóstico clínico, substituição do professor, integração com secretaria, hardware.

---

## 5. Diferenciação competitiva

| Alternativa | O que faz | O que falta | Nosso diferencial |
| :--- | :--- | :--- | :--- |
| ChatGPT/Claude genérico | Texto de PEI sob demanda | Ignora prova, turma e recursos; risco de PII | Evidência + constraints + privacidade local |
| Plataformas de PEI | Formulário e repositório | Estático, pós-fato, burocrático | Simulação pré-aula e adaptação acionável |
| Assistentes de planejamento | Sugerem atividades | Não testam contra perfis reais | Gêmeo digital com roleplay paralelo |
| Consultoria pedagógica | Humana e cara | Não escala | Custo marginal de centavos |

**Fosso defensável:** o **motor de constraints + biblioteca de evidências pedagógicas** (o que funciona para qual barreira, com qual recurso). O LLM é commodity; o conhecimento estruturado e a validação não são.

---

## 6. Unit economics

Premissas:

- 1 simulação = 4 alunos + 1 turma + 1 juiz, aula de 6–8 páginas.
- Tokens: ~18k input / ~4k output por simulação (com cache, menos).
- Custo-alvo: **US$ 0,01–0,05** por simulação.

| Item | Valor |
| :--- | :--- |
| Custo por aula (LLM) | ~US$ 0,03 |
| Aulas por professor/mês | 20 |
| Custo mensal por professor | ~US$ 0,60 ≈ **R$ 3,36** |
| Infra marginal (SQLite/1 processo) | desprezível no piloto |
| Preço B2G sugerido (piloto) | R$ 9–15/professor/mês |
| Margem bruta estimada | > 60% |

**Sensibilidade:** se o custo dobrar, ainda cabe em R$ 7/mês. O risco não é custo; é adoção e confiança.

**Escala:** o mesmo motor serve nivelamento (6º ano/1º EM), olimpíadas (OBMEP/OBI) e formação de professores.

---

## 7. Roteiro de pitch (4 minutos)

| Tempo | Slide | Mensagem |
| :--- | :--- | :--- |
| 0:00–0:30 | Capa + problema | "38 alunos, 50 minutos, um professor. Quem travou e onde?" |
| 0:30–1:00 | Causa | Planejamento às cegas: sem prova, sem ritmo, sem infraestrutura. |
| 1:00–1:30 | Solução | Túnel de vento pedagógico: testar a aula antes de entrar. |
| 1:30–2:30 | Demo | Privacidade → lacunas → simulação paralela → slide 3/5. |
| 2:30–3:10 | Diferencial técnico | Hard constraints determinísticas + evidência + LGPD. |
| 3:10–3:40 | Impacto | Métricas do piloto e custo por aula. |
| 3:40–4:00 | Roadmap + ask | Piloto em 2 escolas; parceria com rede; próximo passo. |

**Frase de efeito:** *"A IA não decide pelo professor. Ela mostra onde a aula vai quebrar — antes de quebrar."*

---

## 8. Estrutura do deck (10 slides)

1. Capa + one-liner.
2. Problema (com dado e cena concreta).
3. Causa-raiz (3 variáveis ignoradas).
4. Solução (diagrama dos 4 estágios).
5. Demo (screenshot/GIF do slide 3 e 5).
6. Diferencial técnico (constraints + privacidade + evidência).
7. Impacto (métricas e como medir).
8. Unit economics e modelo B2G.
9. Roadmap e riscos.
10. Time + ask.

---

## 9. Mapeamento para critérios de avaliação

| Critério típico | Onde está a evidência |
| :--- | :--- |
| Problema relevante | Seção 1 + dados do docx + cena de sala |
| Originalidade | Gêmeo digital + túnel de vento + constraints |
| Uso de IA | Multi-agente, multimodal, structured outputs, eval harness + DeepSeek V4.1 Flash (OpenRouter) na orquestração real |
| Viabilidade técnica | Specs 00–05 + demo funcionando + modo mock |
| Impacto | Seção 1.4 + plano de medição |
| Viabilidade econômica | Seção 6 |
| Apresentação | Roteiro de 4 min + demo ensaiada |
| Ética/privacidade | Spec 01 + disclaimer + decisão humana |

---

## 10. Riscos e mitigações

| Risco | Probabilidade | Impacto | Mitigação |
| :--- | :--- | :--- | :--- |
| LLM indisponível na demo | Média | Alto | Modo `mock` + fixtures + vídeo backup |
| Saída genérica/"utópica" | Média | Alto | Constraints determinísticas + eval |
| Vazamento de PII | Baixa | Crítico | Canários no CI + revisão humana + retenção |
| Professor não confia | Alta | Alto | Transparência (evidência, confidence, disclaimer) |
| Adoção baixa | Alta | Alto | Piloto com 20 professores; medir tempo economizado |
| Custo escala | Baixa | Médio | Cache, roteamento por tier, budget guard |
| Questão jurídica no piloto | Média | Alto | DPO desde o dia 1; dados fictícios no hack |
| Escopo estourar | Alta | Médio | Cut lines da Spec 09 |

---

## 11. Roadmap

### Hackathon (1 dia)

MVP demonstrável, fixtures, pitch de 4 min, relatório de avaliação.

### Ampliação definida pelo quarteto

Uma atividade do plano recebe uma folha-base e uma versão com o apoio escolhido. O professor consulta a origem da adaptação e recupera a versão aprovada. O mapa interativo acrescenta posições, agrupamentos e disponibilidade de recursos por encontro. O primeiro caso de desenho é a questão da receita no plano de números racionais. O roteiro de demonstração executável usa a aula de equações do seed.

### Piloto (0–3 meses)

- 2 escolas, 20 professores, ~600 alunos.
- DPA + DPIA + base legal formalizada.
- Medição pré/pós com grupo de comparação.
- Ajuste de prompts e constraints com feedback docente.
- Exportação de PEI para o fluxo da escola.

### Escala (3–12 meses)

- Multi-tenant, SSO, auditoria.
- Integração com diário/secretaria.
- Biblioteca de adaptações validada por evidência.
- Nivelamento, olimpíadas, formação continuada.
- Modelo B2G por rede.

---

## 12. Ética e limites

- **Não é diagnóstico.** O sistema descreve barreiras pedagógicas observáveis, não condições clínicas.
- **Humano no loop.** O professor revisa e decide; a IA sugere.
- **Transparência.** Toda sugestão mostra evidência, recurso e critério de sucesso.
- **Não discriminação.** Perfis são usados para adaptar o material, nunca para rotular ou limitar o aluno.
- **Privacidade.** Minimização, pseudonimização, retenção curta e direito de exclusão.
- **Honestidade.** Se não há evidência, o sistema diz que não sabe.
