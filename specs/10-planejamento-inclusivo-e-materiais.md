# Spec 10 — Planejamento inclusivo, mapa de sala e materiais por atividade

**Decisões de produto do quarteto em 28/11/2026.** Cada execução planeja **uma aula para uma turma**. O professor define o que quer ensinar, informa as condições daquele encontro e escolhe quais estudantes acompanhar. O objetivo final é sair com o plano comum e com materiais que possa entregar aos alunos.

A tela simula um PDF de aula e produz um plano docente por página, com roteiro e Plano Educacional Individualizado (PEI). A ampliação já funciona: a execução guarda intenção, encontro e materiais, as atividades têm folhas com aprovação do professor, e o registro pós-aula vira sugestões para o PEI. Folhas e registro pós-aula têm tela nos blocos **Materiais** e **Pós-aula** da saída; intenção e encontro entram só pela API. Os agentes que geram o conteúdo das folhas ainda são regras fixas. [Contratos canônicos da Spec 00](00-arquitetura-e-contratos.md) · [Modelos da ampliação](../backend/app/schemas/planning.py) · [Problema e indicadores de impacto](06-produto-pitch-e-impacto.md)

## O que identifica uma aula

| Conceito de produto | Correspondência no código | Decisão de persistência |
| --- | --- | --- |
| Turma (`turma_id`) | `classroom_id` identifica um `ClassroomContext`. | Uma execução usa uma turma. O contexto inclui as condições de sala usadas pelo Juiz. |
| Aluno (`aluno_id`) | Cada `StudentProfile.id` entra em `student_ids`. O pseudônimo identifica o estudante na tela. | O cadastro ao vivo pertence à turma de origem. Os três perfis fictícios compartilhados podem participar de ambas as salas. |
| Material (`material_id`) | O teste parte de **um** `lesson_id` de um `LessonDocument`. A prova entra pelo cadastro do aluno (`gap_map.source_exam_id`). Na ampliação, `MaterialUse.material_id` identifica documento, prova ou folha. | O vínculo registra papel (aula, referência ou evidência), origem, versão e localizadores de página, questão ou trecho. Uma folha gerada pode servir de referência para outra aula. |
| Execução (`execucao_id`) | `simulation_id` identifica a rodada e permite consultar seu resultado. | Uma nova geração cria outra execução, mesmo com a mesma turma, alunos e documento. Repetir a mesma requisição com a mesma `Idempotency-Key` recupera a execução já criada. |
| Atividade (`atividade_id`) | O Juiz organiza o plano por `page_index`. A ampliação define `Activity.id` (`act_…`) e `SheetVersion.activity_id`. Cada microadaptação mantém seu próprio `id`. | A atividade tem identidade e ordem dentro do plano e pode apontar para a página e suas microadaptações. Uma página pode comportar leitura em dupla e resolução individual, com folhas diferentes. |

Ao aceitar uma simulação, o SQLite guarda cópias da sala, dos perfis selecionados com seus mapas de lacunas e das páginas pseudonimizadas. Uma edição posterior da sala ou a inclusão de outro aluno preserva o resultado anterior. A mesma regra de histórico vale para a intenção pedagógica, o mapa do encontro e as versões dos materiais na ampliação. [Persistência e histórico](03-backend-api-e-persistencia.md)

## Entradas para planejar

**Intenção pedagógica.** No desenho da interface, o professor informa etapa ou modalidade, componente, tema, objetivo de aprendizagem, habilidade curricular quando disponível e como observará a aprendizagem. O modelo `PedagogicalIntent` define `learning_objective` como obrigatório na intenção e os demais campos como opcionais. O teste aceita a intenção no campo `intent` e a execução a guarda; a tela ainda não tem esse campo, e o plano ainda não a usa. Hoje, ano e componente vêm da sala e a execução requer um documento. Planejar diretamente a partir de um objetivo, mesmo sem PDF, é parte da ampliação.

**Perfil do estudante.** A prioridade é a participação de alunos neurodivergentes. O mesmo planejamento contempla necessidades relacionadas a deficiências e diferenças de domínio do conteúdo na turma. O professor registra tanto o apoio que favorece a participação **na atividade** quanto a aprendizagem já demonstrada **na habilidade**.

| Pergunta da ficha docente | Registro disponível hoje | Decisão para o desenho |
| --- | --- | --- |
| O que o aluno já faz bem e como costuma participar? | A ficha da tela tem o campo "Já faz bem", gravado em `gap_map.mastered_skills`, além de `teacher_observations`. | Registrar potencialidades, interesses, repertório e formas de comunicação. Distinguir a observação do professor da conclusão do extrator. |
| Em que situação aparece uma barreira? | O campo "Barreiras" da ficha vira padrões de erro com evidência em `gap_map.error_patterns`; há também observações e `sensory_triggers`. | Descrever a tarefa, a condição e o que foi observado. Uma condição ou neurodivergência informada é opcional. O cadastro atual exige `cognitive_profile`, que admite descrição livre e dispensa laudo. |
| Qual apoio já funcionou? | O campo "Apoios que funcionam" da ficha, gravado em `recommended_scaffolding`, ao lado das estratégias sugeridas pelo extrator. | Distinguir apoio necessário, preferência e sugestão ainda a experimentar. Associar o apoio à atividade em que será usado. |
| O que demonstrou sobre esta habilidade? | A prova corrigida é opcional. Cada padrão de erro traz `EvidenceRef` com origem, trecho sanitizado e, quando disponíveis, questão e página. | As opções propostas para a ficha são *a verificar*, *realiza com apoio* e *realiza com autonomia*. Sem evidência, a habilidade fica *a verificar*. Esses três rótulos já aparecem nas sugestões de PEI do registro pós-aula; a ficha ainda não os tem. |

A questão de uma prova descreve a tarefa. A resposta do aluno, sua produção ou uma observação docente é que sustenta uma conclusão sobre ele. Guardar **a questão anterior que sustenta a evidência** e **a página ou atividade da aula nova que receberá o apoio** permite ao professor conferir o motivo da adaptação. Os pareceres dos agentes são previsões pedagógicas. O professor decide como usá-los.

**Ambiente.** O contrato atual já representa duração (15 a 180 minutos), lotação (1 a 60), ruído (baixo, moderado ou alto), presença de assistente e disponibilidade de quadro, impressos, projetor, internet, tablets individuais e som. O total de presentes e os 1 a 10 perfis escolhidos para a simulação são contagens distintas.

| Ação prevista no mapa interativo | Informação que interessa ao planejamento |
| --- | --- |
| Posicionar quadro, mesas e zonas | Disposição da sala, circulação, acesso ao quadro e condições explicitamente marcadas, como ruído perto da porta. |
| Selecionar um avatar e abrir a ficha lateral | Pseudônimo, posição, grupo e apoios pertinentes. Atribuir lugar ou dupla por arraste ou pela lista operável por teclado. |
| Informar recursos e quantidades | Quantas cópias existem e quem usa cada equipamento. Um celular do professor e uma folha por dupla permitem atividades diferentes das que exigem um aparelho ou uma folha por aluno. |
| Ajustar o encontro | Reutilizar a disposição habitual e registrar presentes, tempo, grupos, ruído e apoio docente daquele dia. A execução preserva a configuração que efetivamente usou. |

O mapa tem uma representação pedagógica, como *dupla 3, próxima ao quadro*. O modelo `RoomMap` define zonas, posições dos alunos, grupos e recursos com quantidade e usuário. `canvas` é reservado à interface para a representação visual. `ClassroomLayout` representa a disposição habitual, `EncounterSetup` os ajustes do encontro e `EncounterSnapshot` a configuração usada. Na tela, **Contexto da sala** mostra o mapa 2D, propõe o preenchimento a partir de fotos da sala vazia e grava a disposição habitual; em **Alunos**, cada perfil ganha uma carteira e pode mudar de lugar. Zonas, grupos, quantidades por recurso e ajustes exclusivos do encontro ainda não têm tela: entram pela API, no campo `encounter` do teste. [Interface atual](04-frontend-web.md)

## Saídas e revisão

| Entrega | Comportamento |
| --- | --- |
| **Pareceres e plano docente · disponível** | O progresso de cada agente chega por SSE. Ao concluir, a API entrega os pareceres da turma e dos estudantes participantes, o roteiro cronometrado e as adaptações por página com alvo, ação, recurso, critério de sucesso e alternativa. O professor também pode consultar o PEI por pseudônimo, baixar o roteiro ou imprimir a aba. |
| **Folha-base e versões personalizadas · disponível** | O bloco **Materiais** mostra as duas prévias de uma atividade lado a lado. `SheetVersion` distingue `BASE` e `ADAPTED` e vincula conteúdo, execução, atividade, origem, folha-base, destinatários e apoios. Destinatários vazios representam a turma. Vários alunos podem compartilhar uma versão. |
| **Revisão e entrega ao estudante · disponível** | A folha nasce em `DRAFT`. A aprovação docente identifica a versão `APPROVED`, que o SQLite protege contra alteração de conteúdo. Uma revisão pode apontar para a anterior em `derived_from`. `StudentSheetCopy` traz título, conteúdo da atividade e identificação da cópia aprovada, e só existe depois da aprovação. Evidências, observações e justificativa ficam em `teacher_view`, na visão docente. |
| **Registro pós-aula e PEI · disponível** | No bloco **Pós-aula**, o professor conta como foi, por texto ou fala, e marca o que aplicou e como cada estudante participou. O registro gera sugestões para o PEI, que só valem depois da decisão dele. Ver a seção seguinte. |

Há duas revisões com finalidades próprias. A confirmação `reviewed` libera o uso do texto pseudonimizado após conferência de privacidade. A aprovação da folha é uma decisão pedagógica vinculada àquela versão. No plano do Juiz, a citação do documento de origem fica em `original_excerpt`. A folha possui conteúdo próprio em `content` e pode remeter à fonte em `origin`.

## Depois da aula

O registro pós-aula fecha o ciclo de uma execução. Ele pertence a uma aula planejada e só cita adaptações, estudantes e páginas daquela execução.

| O que o professor informa | Como fica guardado |
| --- | --- |
| Relato livre, digitado ou falado | Texto pseudonimizado, depois da conferência do professor. A fala é transcrita no próprio servidor; o áudio não é guardado. |
| Quais adaptações do plano aplicou e se funcionaram | Uma linha por microadaptação: aplicada ou não e resultado (*sim*, *em parte*, *não*). Alimenta o indicador de aulas em que ao menos uma adaptação foi executada (Spec 06). |
| Como cada estudante participou | Presença, participação, conclusão da atividade e se precisou de apoio. |
| Tempo e imprevistos | Duração real, páginas que não couberam e o que mudou em relação ao planejado. |

O sistema não guarda nomes civis. Quem o relato cita pelo nome aparece como pessoa sem vínculo com perfil; o professor faz a ligação pelo pseudônimo ("aluno C") ou pela lista de participação. Essa escolha evita atribuir uma observação ao estudante errado.

Do registro nascem sugestões de atualização do PEI, cada uma com a base que a sustenta: a participação informada, o resultado de uma adaptação ou um trecho do relato. Concluir a atividade com apoio sugere *realiza com apoio*; concluir sem apoio, *realiza com autonomia*; sem evidência, *a verificar*. A sugestão começa pendente. O professor aprova ou rejeita, e a decisão não muda depois. O PEI de cada estudante reúne só o que foi aprovado, e ainda não volta como entrada para a próxima simulação.

## Dois casos para desenhar e verificar a interface

| Referência pedagógica na raiz do projeto | O que o professor deve conseguir fazer |
| --- | --- |
| **Português, EJA · gênero crônica** | Usar a mesma crônica em duas aulas de 50 minutos. A primeira trabalha interpretação e admite discussão oral como evidência. A segunda pede uma crônica de 8 a 12 linhas. Nela, conversar em dupla pode apoiar a preparação da escrita. Os objetivos diferentes justificam duas execuções com resultados próprios. |
| **Matemática, 9º ano · números racionais (EF09MA04)** | Na questão 2 da receita, manter o objetivo matemático. Para quem calcula com autonomia e perde a sequência do enunciado, oferecer uma tabela de ingredientes, quantidades e preços. Para quem identifica os dados e precisa retomar fração de uma quantidade, oferecer um exemplo guiado com outros valores. Na sala com quadro e impressos, a correção pode usar cartões no lugar da etapa com Plickers. |

Os dois PDFs orientam o desenho pedagógico e não fazem parte do repositório. Os perfis e apoios desses exemplos são fictícios. `fixtures/planos_sinteticos.json` traz três pares de planos sintéticos (ruim e bom) inspirados nesses casos, para revisar o que for gerado. O seed executável continua sendo a aula de seis páginas sobre equações do 1º grau (`les_demo_mat`). No PDF de números racionais, as páginas 6 e 8 não apresentam texto extraível na leitura local. O upload de aula exige texto em todas as páginas.

**Aceite da ampliação.** Com uma turma, uma atividade e uma folha imprimível, o professor deve conseguir comparar a base e uma versão personalizada, conferir o apoio e a evidência, aprovar, imprimir a cópia destinada ao estudante e reabrir a versão aprovada após reiniciar o backend no mesmo banco. A API já atende esse percurso inteiro, e `test_persistence.py` o cobre, inclusive o reinício no mesmo banco. Falta a tela. O formato interno de `content` e a navegação do professor pelo histórico são decisões de interface em aberto; hoje a tela traz de volta só o último teste da turma. [Plano de execução](09-plano-de-execucao-hackathon.md)
