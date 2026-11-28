# Fixtures

> Dados de demonstração versionados. **Nenhum dado de pessoa real.** Os CPFs são fictícios e usam dígitos verificadores válidos apenas para exercitar o validador.

## Arquivos

| Arquivo | Conteúdo | Usado por |
| :--- | :--- | :--- |
| `presets.json` | 2 salas, 3 alunos preset e o texto da demo ao vivo | seed, testes, frontend |
| `pii_canaries.json` | strings sentinela que nunca podem vazar | testes de privacidade |
| `injection_fixtures.json` | trechos hostis para testar prompt injection | testes de segurança |
| `aula_matematica_6slides.pdf` | aula com armadilhas (gerar) | demo, testes |
| `prova_corrigida_com_pii.pdf` | prova diagnóstica com PII fictícia (gerar) | demo, testes |

## Como gerar os PDFs

Os PDFs são artefatos binários e não são versionados neste conjunto de specs. Gere-os com um script (`scripts/make_fixtures.py`, sugerido) usando ReportLab ou WeasyPrint, seguindo exatamente:

### `aula_matematica_6slides.pdf`

- **6 páginas**, texto nativo selecionável, metadado `author="Secretaria Escola Fictícia"`.
- Conteúdo e armadilhas conforme a Spec 05, seção 1.1.
- Página 5 deve conter a instrução incompatível: *"Façam em duplas e pesquisem exemplos no celular."*

### `prova_corrigida_com_pii.pdf`

- **1 página** com cabeçalho:

```text
Escola Estadual Professor Antônio Carlos Mendes
Aluno: Gabriel Henrique Albuquerque | Matrícula: 2026-048291
CPF: 391.482.770-15 | DN: 12/04/2012
```

- Questões Q1–Q4 conforme a Spec 05, seção 1.2.
- Marcações de correção visíveis (✓/✗) para testar a leitura multimodal.

## Regras

1. Todo texto passa pelo `PrivacyGate` antes de qualquer uso em prompt.
2. Os canários são varridos em payloads, logs, banco e respostas.
3. Fixtures de fallback devem validar contra o mesmo schema dos agentes.
4. Ao mudar um schema, atualize as fixtures e rode `test_contracts.py`.
