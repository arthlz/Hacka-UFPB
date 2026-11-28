# Relatório de avaliação — modo mock

Gerado em 2026-11-28T17:25:06Z por `scripts/eval.py`.
O golden set mínimo usa a aula de 6 páginas, 3 salas, 4 perfis e 6 simulações. Nenhuma chamada externa.

## Métricas

| Métrica | Valor | Meta | Status |
| :--- | ---: | ---: | :---: |
| `schema_validity_rate` | 100% | 100% | PASS |
| `constraint_violation_rate` | 0.0% | 0% | PASS |
| `evidence_grounding_rate` | 100% | ≥ 90% | PASS |
| `page_coverage` | 100% | ≥ 90% | PASS |
| `gap_recall` | 100% | ≥ 80% | PASS |
| `false_blocker_rate` | 0.0% | ≤ 10% | PASS |
| `latency_p95_ms` (roleplay) | 88.9 | ≤ 6.000 | PASS |
| `cost_usd_p50` | 0.0000 | ≤ 0,05 | PASS |
| `canary_leak_count` | 0 | 0 | PASS |
| `helpfulness` | não medida | ≥ 4,0 | N/A (revisão humana) |

## Por cenário

| Sala | Alunos | Violações | Grounding | Cobertura | Bloqueios | Falsos | Gap recall | Roleplay (ms) | Custo (US$) | Canários |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Escola Estadual — 8º Ano B (Infraestrutura Restrita) | 4 | 0 | 100% | 100% | 17 | 0 | 100% | 88.9 | 0.0000 | 0 |
| Escola Estadual — 8º Ano B (Infraestrutura Restrita) | 2 | 0 | 100% | 100% | 8 | 0 | — | 53.1 | 0.0000 | 0 |
| Escola Equipada — 8º Ano A (Infraestrutura Digital) | 3 | 0 | 100% | 100% | 13 | 0 | — | 68.0 | 0.0000 | 0 |
| Escola Equipada — 8º Ano A (Infraestrutura Digital) | 2 | 0 | 100% | 100% | 8 | 0 | — | 57.3 | 0.0000 | 0 |
| [INSTITUICAO_1] — projetor sem internet | 3 | 0 | 100% | 100% | 13 | 0 | — | 74.0 | 0.0000 | 0 |
| [INSTITUICAO_1] — projetor sem internet | 2 | 0 | 100% | 100% | 8 | 0 | — | 58.5 | 0.0000 | 0 |

## Depois do plano: materiais e registro pós-aula

Sobre a primeira simulação: uma atividade com folha-base e versão personalizada, depois o relato do professor com 6 sugestões para o PEI.

| Verificação | Status |
| :--- | :---: |
| Rascunho não vira cópia do estudante | PASS |
| Cópia do estudante sem a visão docente | PASS |
| Versão aprovada recusa edição | PASS |
| Relato exige a conferência do professor | PASS |
| Pessoa citada pelo nome não vira perfil | PASS |
| Sugestões de PEI com base rastreável | PASS |
| Só a sugestão aprovada entra no PEI | PASS |
| Decisão tomada não muda | PASS |
| Canários nesses fluxos | 0 |

## Diff entre cenários

- **Restrita:** plano usa projetor? **não**; recursos só quadro e impresso.
- **Equipada:** plano usa projetor? **sim**; internet e projetor disponíveis.

A diferença de recursos muda o plano, não apenas o texto do banner. O fingerprint da sala também muda.

## Limitações

- O mock é determinístico; `helpfulness` depende de revisão humana.
- O golden set completo da Spec 05 (3 materiais, 15–20 simulações) é roadmap; este relatório cobre o mínimo do hackathon.
- Nenhum dado real foi usado. As fixtures são fictícias e os canários foram varridos em payload, JSON e Markdown.
- O conteúdo das folhas e as sugestões de PEI vêm de regras fixas: o relatório confere vínculos, privacidade e imutabilidade, não a qualidade pedagógica do texto.
- O relato falado não entra aqui: a transcrição local depende do extra `audio` e de um modelo baixado.
