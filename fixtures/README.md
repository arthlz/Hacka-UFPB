# Fixtures

> Dados de demonstração versionados. **Nenhum dado de pessoa real.** Os CPFs são fictícios e usam dígitos verificadores válidos apenas para exercitar o validador.

## Arquivos

| Arquivo | Conteúdo | Usado por |
| :--- | :--- | :--- |
| `presets.json` | 2 salas, 3 alunos preset e o texto da demo ao vivo | seed, testes, frontend |
| `lesson_pages.json` | texto das 6 páginas da aula de exemplo (`les_demo_mat`) | seed, geração do PDF |
| `pii_canaries.json` | strings sentinela que nunca podem vazar | testes de privacidade |
| `seat_grid.json` | fileiras e colunas de carteiras para turmas de 1 a 60 alunos | testes do backend e do frontend, que fazem a mesma conta |
| `injection_fixtures.json` | trechos hostis para testar prompt injection | testes de segurança |
| `aula_matematica_6slides.pdf` | aula com armadilhas (gerar) | demo, testes |
| `prova_corrigida_com_pii.pdf` | prova diagnóstica com PII fictícia (gerar) | demo, testes |
| `planos_sinteticos.json` | 3 pares de planos comentados: leitura, escrita e números racionais | referência de implementação e revisão pedagógica; não integra o seed |

## Como usar os pares sintéticos

Dois planos de aula escritos por professores (Português na EJA e Matemática no 9º ano), que não fazem parte do repositório, inspiraram a sequência didática. A crônica, o problema, as observações e os seis planos são novos. Os rótulos `ruim` e `bom` comparam apenas as alternativas sintéticas para as condições daquele encontro; não avaliam o trabalho dos autores dos planos originais.

Para revisar uma implementação, selecione um caso e o texto em `materiais[material_id]`. Use turma, objetivo, duração e condições como entrada. Reserve as versões e o `criterio_de_revisao` para depois da geração: verifique o que os estudantes de fato fazem e qual evidência o professor consegue recolher, sem exigir que a saída copie a versão boa. Na EJA, são dois encontros sobre a mesma crônica: a explicação oral pode demonstrar interpretação no primeiro, mas não substitui a produção escrita no segundo.

Em cada versão, os minutos das etapas somam a duração do encontro. `test_synthetic_plans.py` cobra essa soma, a ausência de dado pessoal e que cada caso consiga iniciar uma execução.

## Tabela de carteiras

`seat_grid.json` guarda o resultado de `seat_grid` (em `backend/app/agents/room_reader.py`) para turmas de 1 a 60 alunos. O frontend repete essa conta em `seatGrid` (`frontend/src/lib/room.ts`); `test_shared_rules.py` e `room.test.ts` conferem os dois lados contra a mesma tabela. Mudou a conta, mude os dois e regere:

```sh
PYTHONPATH=backend .venv/bin/python -c "import json; from app.agents.room_reader import seat_grid; print(json.dumps({str(n): list(seat_grid(n)) for n in range(1, 61)}))" > fixtures/seat_grid.json
```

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
