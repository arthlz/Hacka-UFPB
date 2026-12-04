# Glossário do Domínio

> Vocabulário compartilhado entre produto, pedagogia, engenharia e pitch. Se um termo não está aqui, defina antes de usar.

---

## Educação

| Termo | Definição |
| :--- | :--- |
| **PEI** | Plano Educacional Individualizado. Documento que descreve objetivos, adaptações e apoios para um estudante com necessidade específica. No produto, deixa de ser formulário estático e vira registro vivo e rastreável. |
| **AEE** | Atendimento Educacional Especializado. Serviço de apoio complementar/suplementar, geralmente em sala de recursos, no contraturno. |
| **BNCC** | Base Nacional Comum Curricular. Define aprendizagens essenciais; códigos como `EF08MA07` (Ensino Fundamental, 8º ano, Matemática, habilidade 07). |
| **Defasagem** | Distância entre o que o estudante domina e o pré-requisito esperado para a série. Não é diagnóstico; é lacuna observável. |
| **Neurodivergente** | Pessoa cujo funcionamento neurológico diverge do padrão típico (ex.: TEA, TDAH, dislexia). Termo de identidade, não patologizante. |
| **TEA** | Transtorno do Espectro Autista. Condição do neurodesenvolvimento; no produto, tratada como perfil de necessidades, nunca como rótulo de capacidade. |
| **TDAH** | Transtorno do Déficit de Atenção com Hiperatividade. Pode envolver desatenção, impulsividade e hiperatividade. |
| **Dislexia** | Dificuldade específica de leitura/decodificação, não relacionada à inteligência. |
| **Scaffolding** | Andaime pedagógico: apoio temporário que permite ao aluno realizar uma tarefa antes de autonomia. |
| **Micro-adaptação** | Ajuste pequeno, concreto e executável em uma página/slide específico (ex.: quebrar enunciado em 3 passos no quadro). |
| **Ritmo coletivo** | Velocidade média de progresso da turma, considerando cópia, transições e ruído. |
| **Sala de recursos** | Espaço do AEE, com materiais e apoio especializado. |

## Planejamento e materiais

| Termo | Definição |
| :--- | :--- |
| **Execução** | Uma rodada de planejamento: uma aula para uma turma, com suas entradas copiadas e seu resultado. É o `simulation_id`. |
| **Intenção pedagógica** | O que o professor quer ensinar naquela aula: objetivo, habilidade curricular e como vai observar a aprendizagem. |
| **Encontro** | A aula daquele dia, com suas condições próprias (presentes, tempo, ruído, apoio, recursos). Os ajustes do encontro não alteram a sala habitual. |
| **Atividade** | Parte do plano com identidade própria, ligada a uma página. Uma página pode ter mais de uma atividade. |
| **Folha-base** | Folha de exercício da turma toda para uma atividade. |
| **Versão personalizada** | Folha que parte da folha-base e aplica um apoio para um ou mais estudantes. |
| **Cópia do estudante** | O que é impresso e entregue: só o conteúdo da atividade de uma versão aprovada, sem evidências nem justificativa. |
| **Registro pós-aula** | O que o professor conta depois da aula, por texto ou fala: relato, adaptações aplicadas, participação, tempo e imprevistos. |
| **Sugestão de PEI** | Proposta de atualização do PEI gerada a partir do registro pós-aula. Só vale depois de aprovada pelo professor. |

## Produto e IA

| Termo | Definição |
| :--- | :--- |
| **Isaila** | Nome do produto na interface (antes "Simulador de Sala de Aula"). O serviço da API no Render e as chaves do `localStorage` mantêm o prefixo `simulador`. |
| **Gêmeo digital da turma** | Representação simulada de alunos e do coletivo, calibrada por evidências, usada para testar o material. |
| **Túnel de vento pedagógico** | Metáfora do produto: testar a aula em condições controladas antes de "voar" (entrar em sala). |
| **Agente Aluno** | Persona simulada que lê a aula sob a perspectiva de um perfil cognitivo e relata atritos. |
| **Agente Turma** | Persona que representa o coletivo e o ritmo/BNCC. |
| **Juiz Pedagógico** | Agente que concilia feedbacks, aplica constraints e produz o plano final. |
| **Roleplay** | Simulação de perspectiva: o modelo assume o ponto de vista do aluno. |
| **Grounding** | Ancoragem: toda afirmação deve referenciar evidência concreta (página, questão, trecho). |
| **Hard Constraint** | Restrição física/temporal validada por código, não apenas por prompt. |
| **Micro-adaptação cirúrgica** | Ação pequena, localizada e executável, com alvo e critério de sucesso. |
| **Confidence** | Grau de confiança da IA em uma afirmação; baixo confidence exige explicação, não invenção. |
| **Fallback** | Resposta pré-validada usada quando o provedor falha; marcada como tal. |
| **Mock** | Provedor simulado, sem rede, usado em testes e na demo offline. |
| **Structured output** | Saída do LLM validada por JSON Schema/Pydantic. |
| **Prompt injection** | Tentativa de fazer o modelo obedecer instruções embutidas em conteúdo não confiável. |
| **Over-defense** | Falso positivo de guardrail: bloquear texto benigno por conter palavras-gatilho. |
| **Guardrail** | Camada de proteção que classifica/filtra entradas ou saídas. |

## Privacidade e segurança

| Termo | Definição |
| :--- | :--- |
| **PII** | Personally Identifiable Information: dado que identifica ou permite identificar uma pessoa. |
| **Anonimização** | Processo irreversível que impede reidentificação (LGPD, Art. 5, III). |
| **Pseudonimização** | Substituição de identificadores por tokens, reversível com o mapa; o dado **continua pessoal** (LGPD, Art. 13, §4º). |
| **Alias registry** | Mapa efêmero nome→token, mantido em memória, nunca persistido em claro. |
| **Token** | Pseudônimo como `[ALUNO_A]`, `[CPF_REMOVIDO]`. |
| **Canário** | String sentinela usada em testes para detectar vazamento. |
| **DPIA** | Avaliação de impacto à proteção de dados; necessária no piloto com dados reais. |
| **DPO** | Encarregado de proteção de dados. |
| **DPA** | Data Processing Agreement: contrato com o provedor de LLM. |
| **Zero retention** | Configuração do provedor para não armazenar prompts/respostas. |
| **Quasi-identificador** | Combinação de dados que pode reidentificar alguém (escola + turma + data + diagnóstico). |

## Engenharia

| Termo | Definição |
| :--- | :--- |
| **SSE** | Server-Sent Events: streaming unidirecional servidor→cliente sobre HTTP. |
| **Event envelope** | Estrutura padrão de um evento (`event_id`, `type`, `status`, `payload`). |
| **Idempotência** | Repetir a mesma requisição produz o mesmo efeito. |
| **Constraint fingerprint** | Hash das restrições que afetam o Juiz; usado em cache e comparação. |
| **Circuit breaker** | Mecanismo que interrompe chamadas a um serviço instável. |
| **Budget guard** | Teto de custo por simulação. |
| **Golden set** | Conjunto de casos de referência para avaliar qualidade da IA. |
| **LLM-as-judge** | Uso de um modelo para avaliar saídas de outro, com rubrica. |
| **WCAG 2.2 AA** | Diretrizes de acessibilidade web; nível AA é o mínimo do produto. |
