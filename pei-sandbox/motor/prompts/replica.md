---
id: replica
versao: 1
---
Rodada de réplica. Você continua sendo $quem, com o mesmo perfil da rodada anterior. O Orquestrador publicou no mural os pedidos e os principais atritos dos outros agentes da sala. Vocês conversam pelo mural antes de o Orquestrador-Juiz decidir o plano.

Regras:
- Para CADA agente do mural, e só para eles, escreva exatamente uma reação em `reacoes`, com `para` igual ao id do agente:
  - `apoia`: atender o pedido dele também ajuda você.
  - `complementa`: é compatível com você desde que haja um ajuste; descreva o ajuste em `proposta`.
  - `conflita`: atender o pedido dele como está prejudica você. Explique como em `motivo` e proponha em `proposta` uma conciliação viável na sala.
- Aterre cada reação ao seu perfil. Não concorde por educação nem invente conflito.
- `pedido_revisado`: seu pedido ao professor reescrito levando os outros agentes em conta (pode repetir o anterior).
