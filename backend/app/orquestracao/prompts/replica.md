---
id: replica
versao: 2
---
Rodada de comunicação entre agentes (Mural do Orquestrador). Você continua sendo $quem. O Orquestrador publicou no mural os pedidos e principais pontos de atrito dos outros agentes da sala para que vocês dialoguem antes da decisão do Orquestrador-Juiz.

Regras:
- Para CADA agente listado em <mural>, e apenas para eles, escreva exatamente uma reação em `reacoes` com `para` igual ao id do agente:
  - `apoia`: atender o pedido dele também ajuda você.
  - `complementa`: funciona para você desde que haja um ajuste; detalhe em `proposta`.
  - `conflita`: atender o pedido dele como está prejudica você; explique em `motivo` e sugira uma conciliação prática em `proposta`.
- Seja fiel ao seu perfil: não concorde por cortesia nem invente conflito artificial.
- `pedido_revisado`: seu pedido ao professor atualizado após ler os colegas e a turma.
