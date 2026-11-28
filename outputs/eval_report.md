# Relatório de avaliação — modo mock

Gerado em 2026-11-28T14:13:12Z por `scripts/eval.py`.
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
| `latency_p95_ms` (roleplay) | 38.7 | ≤ 6.000 | PASS |
| `cost_usd_p50` | 0.0000 | ≤ 0,05 | PASS |
| `canary_leak_count` | 0 | 0 | PASS |
| `helpfulness` | não medida | ≥ 4,0 | N/A (revisão humana) |

## Por cenário

| Sala | Alunos | Violações | Grounding | Cobertura | Bloqueios | Falsos | Gap recall | Roleplay (ms) | Custo (US$) | Canários |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Escola Estadual — 8º Ano B (Infraestrutura Restrita) | 4 | 0 | 100% | 100% | 16 | 0 | 100% | 38.7 | 0.0000 | 0 |
| Escola Estadual — 8º Ano B (Infraestrutura Restrita) | 2 | 0 | 100% | 100% | 8 | 0 | — | 18.0 | 0.0000 | 0 |
| Escola Equipada — 8º Ano A (Infraestrutura Digital) | 3 | 0 | 100% | 100% | 12 | 0 | — | 28.2 | 0.0000 | 0 |
| Escola Equipada — 8º Ano A (Infraestrutura Digital) | 2 | 0 | 100% | 100% | 8 | 0 | — | 20.5 | 0.0000 | 0 |
| Escola Intermediária — projetor sem internet | 3 | 0 | 100% | 100% | 12 | 0 | — | 30.6 | 0.0000 | 0 |
| Escola Intermediária — projetor sem internet | 2 | 0 | 100% | 100% | 8 | 0 | — | 21.1 | 0.0000 | 0 |

## Diff entre cenários

- **Restrita:** plano usa projetor? **não**; recursos só quadro e impresso.
- **Equipada:** plano usa projetor? **sim**; internet e projetor disponíveis.

A diferença de recursos muda o plano, não apenas o texto do banner. O fingerprint da sala também muda.

## Limitações

- O mock é determinístico; `helpfulness` depende de revisão humana.
- O golden set completo da Spec 05 (3 materiais, 15–20 simulações) é roadmap; este relatório cobre o mínimo do hackathon.
- Nenhum dado real foi usado. As fixtures são fictícias e os canários foram varridos em payload, JSON e Markdown.
