# Spec 01 — Privacy Gate Local e Conformidade LGPD

> **Diretório:** `backend/app/privacy_gate/`
> **Princípio:** **minimização e pseudonimização antes da nuvem**. Nenhum texto com PII detectada, metadado identificável ou imagem não redigida é enviado ao provedor de LLM.
> **Aviso:** esta spec descreve controles técnicos. Não substitui parecer jurídico, DPIA ou avaliação do encarregado (DPO) da rede. Antes de piloto com dados reais de menores, revise base legal, contratos e retenção.

---

## 1. Correção conceitual: pseudonimização ≠ anonimização

A versão anterior afirmava "zero vazamento de PII" e tratava tokens como anonimização. Isso é incorreto:

- **Anonimização** (LGPD, Art. 5, III) é irreversível e remove a possibilidade de reidentificação. Não é o que fazemos: mantemos um mapa de aliases em memória para consistência.
- **Pseudonimização** (Art. 13, §4º) reduz a associação direta, mas o dado **continua sendo dado pessoal**. Portanto, tokens como `[ALUNO_A]` são tratados como **dado pessoal de escopo restrito**, com finalidade, retenção e segurança.

Consequências práticas:

1. O produto não promete "anonimização total"; promete **minimização verificável e pseudonimização local**, com risco residual documentado.
2. O mapa de aliases **nunca** é persistido em claro nem enviado ao provedor.
3. Dados de saúde (TEA, TDAH, dislexia) e dados de menores exigem cuidado reforçado: base legal específica, finalidade educacional, melhor interesse e transparência.

---

## 2. Enquadramento LGPD (referência, não parecer)

| Tema | Dispositivo | Implicação para o produto |
| :--- | :--- | :--- |
| Dados pessoais e pseudonimização | Art. 5, I e III; Art. 13, §4º | Tokens continuam sendo dado pessoal; exigem controle de acesso e retenção. |
| Dados sensíveis (saúde) | Art. 11 | Perfis como TEA/TDAH/dislexia são dados de saúde; base legal específica necessária. |
| Crianças e adolescentes | Art. 14 | Melhor interesse, consentimento parental quando aplicável, minimização e transparência. |
| Princípios | Art. 6 | Finalidade, adequação, necessidade, transparência, segurança, prevenção, não discriminação. |
| Direitos do titular | Art. 18 | Acesso, correção, eliminação, portabilidade (quando aplicável). |
| Segurança | Art. 46 | Medidas técnicas e administrativas proporcionais. |
| Incidente | Art. 48 | Plano de comunicação à ANPD e titulares. |

**Hipóteses prováveis de base legal** (a confirmar com DPO): tutela da saúde por profissionais de saúde/serviços de saúde (Art. 11, II, "f") quando houver laudo, e cumprimento de obrigação legal/regulatória educacional (Art. 11, II, "a"), combinado com o melhor interesse (Art. 14). O hackathon usa **dados fictícios**; o piloto real exige decisão formal.

---

## 3. Modelo de ameaça (STRIDE-lite)

| Ameaça | Vetor concreto | Impacto | Controle |
| :--- | :--- | :--- | :--- |
| PII em texto livre | Observação do professor: "João, CPF 123..." | Vazamento ao LLM | Regex + NER + revisão humana |
| PII em PDF nativo | Cabeçalho de prova com nome/matrícula | Vazamento ao LLM | Extração + scrub por span |
| PII em imagem escaneada | Nome manuscrito no topo da prova | Vazamento multimodal | Tarja de cabeçalho + OCR + aviso de risco residual |
| PII em metadados | `author`, `title`, `creator` do PDF | Vazamento silencioso | Nunca propagar `doc.metadata`; strip de EXIF |
| PII em nome de arquivo | `prova_joao_silva.pdf` | Vazamento em logs/prompts | Renomear para `les_<hash>.pdf` antes de qualquer log |
| PII na fala do professor | Relato pós-aula gravado cita o aluno pelo nome | Vazamento em disco ou ao LLM | Transcrição no próprio servidor, áudio só em memória, scrub antes de devolver ou gravar, conferência do professor |
| Reidentificação por quasi-identificadores | Combinação de escola + turma + data + diagnóstico | Reidentificação | Generalizar instituição; não enviar combinação exata; k-anonimato mínimo no relato |
| Retenção indevida | Uploads antigos no disco | Exposição | TTL e purge; armazenamento mínimo |
| Prompt injection em documento | Texto no PDF tenta alterar instruções | Saída manipulada | Spec 07 |
| Log de corpo bruto | Middleware loga multipart | Vazamento em log | Nunca logar corpo antes do scrub; redaction no logger |
| Provedor retém dados | LLM treina ou armazena | Uso secundário | DPA, zero-retention, no-training, região |

---

## 4. Classificação de dados

| Classe | Exemplos | Onde pode estar | Retenção |
| :--- | :--- | :--- | :--- |
| **Público** | Nome do projeto, BNCC | Qualquer lugar | Indefinida |
| **Interno** | Configurações, prompts, telemetria agregada | Backend/logs | 30 dias |
| **Pessoal** | Pseudônimo, perfil cognitivo, observações sanitizadas | SQLite | 30 dias (MVP) |
| **Pessoal sensível** | Diagnóstico (TEA/TDAH/dislexia), lacunas | SQLite, payload ao LLM | 30 dias; nunca em log |
| **Dado de menor** | Qualquer dado acima vinculado a < 18 anos | SQLite, payload ao LLM | 30 dias; acesso restrito |
| **PII crua** | Nome, CPF, matrícula, escola, data de nascimento | **Apenas memória durante o processamento** | **0 — descartada após scrub** |

**Regra de ouro:** PII crua nunca toca o disco. O upload é lido em memória, processado e descartado; apenas o resultado sanitizado é persistido.

---

## 5. Pipeline do Privacy Gate

```text
bytes do upload
   │
   ├─► 1. Validação de arquivo (magic bytes, tamanho, páginas, PDF sem JS)
   │
   ├─► 2. Extração por página (PyMuPDF → pdfplumber → rasterização)
   │       ├─ texto nativo  ──────────────┐
   │       └─ página escaneada → PNG 150dpi│
   │                                       ▼
   ├─► 3. Detecção de PII (regex → contexto → NER)
   │
   ├─► 4. Pseudonimização com alias registry (consistente por sessão)
   │
   ├─► 5. Redação de imagem (tarja de cabeçalho + strip EXIF)
   │
   ├─► 6. Auditoria (AnonymizationResult) + decisão de revisão humana
   │
   └─► 7. Liberação para inferência (somente texto sanitizado / imagem tarjada)
```

### 5.1 `pdf_extractor.py`

```python
def extract_lesson_pages(file_bytes: bytes, filename: str) -> list[RawLessonPage]: ...
def extract_exam_content(file_bytes: bytes, filename: str) -> RawExamExtraction: ...
```

Regras:

- `fitz` primário (`page.get_text("text")`); se `len(text.strip()) < 30`, tentar `pdfplumber`.
- Se ainda vazio, marcar `is_scanned_image=True` e rasterizar a 150 DPI.
- **Nunca** propagar `doc.metadata`. O nome do arquivo é substituído por `les_<sha8>.pdf` antes de qualquer log.
- Heurísticas por página: `word_count`, `has_dense_text = word_count > 90`, `has_exercises = regex(...)`, `has_images`, `text_quality`.
- Rejeitar PDFs com JavaScript embutido, formulários acionáveis ou mais de 25 páginas (MVP).

### 5.2 `anonymizer.py` — detecção híbrida

**Inicialização:** singleton no `lifespan`. Carregar spaCy (`pt_core_news_sm` por padrão; `lg` se memória permitir) + `AnalyzerEngine` do Presidio **uma vez**. Warm-up com texto sintético para evitar cold start na demo.

| Entidade | Estratégia | Exemplo | Token |
| :--- | :--- | :--- | :--- |
| `CPF` | Regex + validação módulo 11 | `123.456.789-00` | `[CPF_REMOVIDO]` |
| `SCHOOL_ID` | Regex contextual (`matrícula`, `RA`, `RM`) | `Matrícula: 2026-441` | `[MATRICULA_REMOVIDA]` |
| `EMAIL` / `PHONE` | Regex + Presidio | `(81) 99999-0000` | `[CONTATO_REMOVIDO]` |
| `PERSON` | Presidio NER + prefixos (`Aluno:`, `Nome:`, `Prof.:`) | `Lucas Gabriel Almeida` | `[ALUNO_A]` / `[DOCENTE]` |
| `ORG` / `SCHOOL` | NER + heurística (`Escola`, `Colégio`, `E.E.`) | `E.E. Dom Bosco` | `[INSTITUICAO_1]` |
| `ADDRESS` | Regex de logradouro + NER | `Rua das Flores, 120` | `[ENDERECO_REMOVIDO]` |
| `DATE_OF_BIRTH` | Contexto (`Nasc:`, `DN:`) | `14/05/2012` | `[DATA_NASCIMENTO]` |

**Ordem de precedência:** regex determinístico → regra contextual → NER. Um match de regex de CPF nunca é sobrescrito por NER.

**Allowlist pedagógica** (não sanitizar): `Pitágoras`, `Bhaskara`, `Newton`, `Tales`, `Darwin`, `Mendel`, `Freire`, `Brasil`, `São Paulo`, `Bahia`, nomes de países e unidades federativas. A allowlist é case-insensitive e aplicada **antes** do NER para evitar falsos positivos.

**Denylist contextual:** termos que sempre indicam PII quando próximos de dois-pontos (`Nome:`, `Aluno:`, `Responsável:`, `Mãe:`, `Pai:`), mesmo que o NER falhe.

**Confiança:** cada match carrega `confidence`. Match de NER com `confidence < 0.6` em `PERSON` **não** é silenciosamente ignorado: entra em `residual_risk_notes` e pode exigir revisão.

### 5.3 `alias_registry.py` — consistência de pseudônimos

```python
class SessionAliasRegistry:
    """Mapa efêmero nome→token, com salt de sessão. Nunca persiste o nome."""
    def assign(self, raw_name: str, kind: Literal["student", "teacher", "org"]) -> str: ...
    def lookup(self, raw_name: str) -> str | None: ...
    def hash_map(self) -> str: ...   # SHA-256 com salt; usado em auditoria
```

Regras:

- Escopo: `(classroom_id, session_id)`. O mesmo aluno em observação e prova recebe o **mesmo** token.
- Variações do primeiro nome são mapeadas ao mesmo token dentro do contexto do aluno (`Gabriel` → `[ALUNO_A]`).
- Tokens são atribuídos em ordem estável (`[ALUNO_A]`, `[ALUNO_B]`, ...), sem relação com ordem alfabética de nomes reais.
- O scrub não altera os tokens que ele mesmo emite. Texto já pseudonimizado pode ser conferido, corrigido pelo professor e reenviado sem mudar de novo.
- O mapa vive **somente em memória** e é descartado ao fim da sessão. `hash_map()` permite auditoria sem reidentificação.
- Colisão de nomes iguais: desambiguar por contexto (matrícula/turma) e registrar em `extraction_notes`.

### 5.4 `audio.py` — relato falado do professor

O registro pós-aula aceita a fala do professor. O áudio descreve a aula e pode citar estudantes pelo nome, então segue a regra de ouro da seção 4.

- Formatos aceitos por assinatura do arquivo: WebM, Ogg, MP3, M4A e WAV. Limites: 15 MB e 5 minutos. A decodificação acontece na memória e para ao passar do limite de duração.
- A transcrição usa Whisper local (`faster-whisper`, extra `audio`). Nada é enviado a serviço externo. Sem o extra instalado, a API responde `503 TRANSCRIBER_UNAVAILABLE` e o relato segue por texto.
- O áudio e a transcrição crua vivem só na requisição. A resposta e o banco recebem apenas o texto que passou pelo scrub.
- O relato é tratado como material do aluno: toda sequência com cara de nome é mascarada. Como o sistema não guarda nomes civis, a pessoa citada vira `[PESSOA_n]` e não é ligada a nenhum perfil. O professor faz o vínculo pelo pseudônimo ("aluno C") ou pela lista de participação.
- Registro com texto livre só é gravado depois da conferência do professor (`reviewed=true`).

### 5.5 `image_redactor.py`

1. **Tarja de cabeçalho:** primeiros **18%** verticais da página 1. Usar coordenadas de `page.get_text("words")` para tarjar linhas com `Nome:`, `Aluno:`, `Matrícula:`, `CPF:`, `DN:`, `Escola:`. Se não houver camada de texto, OCR leve (`pytesseract`) apenas nessa faixa.
2. **Tarja de rodapé** quando contiver assinatura, matrícula ou nome do professor.
3. **Strip de EXIF** e re-encode em memória (`PIL`), sem metadados.
4. **Preferência por texto:** se o PDF nativo tem boa cobertura e não há marcações manuscritas indispensáveis, enviar **apenas texto sanitizado**. Imagem só quando a correção manuscrita é a evidência.
5. **Aviso explícito:** se houver manuscrito fora da faixa tarjada, `requires_human_review=True` e a UI mostra "revise a imagem antes de enviar".

---

## 6. Saída e experiência de auditoria na UI

O endpoint de preview retorna `AnonymizationResult` (Spec 00) e a UI renderiza:

- **Coluna esquerda:** texto original com spans mascarados (`Ma*** Si***`), nunca o valor cru.
- **Coluna direita:** texto sanitizado com badges (`[ALUNO_A]`, `[CPF_REMOVIDO]`, `[INSTITUICAO_1]`).
- **Contadores:** `2 nomes`, `1 CPF`, `1 matrícula`, `1 instituição`.
- **Latência:** `latency_breakdown` visível (`regex 1,2 ms · NER 41 ms`).
- **Aviso de revisão:** se `requires_human_review`, o botão "Enviar para IA" fica bloqueado até o professor marcar "Revisei".

Isso transforma conformidade em **prova visual de pitch**, não em letra miúda.

---

## 7. Salvaguardas com o provedor de LLM

| Controle | Implementação |
| :--- | :--- |
| Contrato | DPA/termos com o provedor; uso apenas para a finalidade educacional. |
| Não treinamento | Flag explícita de "não usar para treinar" no provedor. |
| Retenção zero | Endpoint/flag de zero data retention quando disponível. |
| Região | Preferir região com garantia contratual; registrar no README. |
| Logs do provedor | Desabilitar retenção de prompts quando possível. |
| Conteúdo enviado | Somente `sanitized_text` e imagens tarjadas; nunca PII crua, nunca `token_map`. |
| Segredos | Chaves apenas em env; nunca no frontend nem em logs. |
| Fallback local | `LLM_PROVIDER=mock` não envia nada. |

> No hackathon, use dados fictícios. No piloto, formalize DPA e DPIA antes de qualquer dado real.

---

## 8. Retenção, exclusão e direitos

| Artefato | Local | TTL padrão | Exclusão |
| :--- | :--- | :--- | :--- |
| Upload cru | memória | fim da requisição | automática |
| Texto sanitizado / páginas | SQLite | 30 dias (`DATA_TTL_DAYS`) | purge job diário |
| Perfil de aluno | SQLite | 30 dias | `DELETE /api/students/{id}` |
| Simulações | SQLite | 30 dias | `DELETE /api/simulations/{id}` |
| Auditoria de privacidade | SQLite | 90 dias | purge; contém apenas hashes e contagens |
| Logs | stdout/arquivo | 7 dias | rotação; sem PII |
| Alias registry | memória | fim da sessão | descarte |
| Áudio e transcrição crua do relato | memória | fim da requisição | automática |
| Folhas, atividades e registro pós-aula | SQLite | sem expiração automática | `DELETE` da folha, da atividade, do registro ou da simulação |
| Link de prática do aluno | SQLite | 1 a 168 horas, definido na emissão | expira sozinho; `DELETE /api/practice-links/{id}` |
| Conta do professor (nome, e-mail, função e hash da senha) | SQLite | sem expiração automática | `DELETE /api/auth/me` apaga a conta e as sessões |
| Sessão da conta (hash do token) | SQLite | 30 dias (`SESSION_TTL_DAYS`) | `POST /api/auth/logout`; a sessão vencida é recusada e apagada quando o token é apresentado de novo |

**Estado atual:** a expiração por `DATA_TTL_DAYS` e o purge diário ainda não existem. Só os links de prática e as sessões de conta têm validade; os demais registros ficam até serem removidos pelas rotas de exclusão. Não há limpeza periódica das sessões vencidas.

**Direito de eliminação:** o endpoint de delete remove o registro e seus artefatos; a auditoria mantém apenas `audit_id` + hash, sem conteúdo. **Exportação:** `GET /api/students/{id}/export` devolve JSON sanitizado (não reconstrói PII).

---

## 9. Risco residual e revisão humana

O sistema **não** afirma risco zero. `residual_risk_notes` deve listar, no mínimo:

- manuscrito não coberto pela tarja;
- NER com baixa confiança;
- texto em imagem sem OCR confiável;
- combinação de quasi-identificadores que pode reidentificar;
- limitação de idioma/variação regional.

`requires_human_review=True` quando: (a) PII de alta severidade em imagem, (b) `PERSON` com confiança < 0.6, (c) OCR com `text_quality=POOR`, (d) falha de extração. Nesses casos, a UI bloqueia o envio até confirmação explícita.

---

## 10. Orçamento de desempenho (corrigido)

A meta original de `< 50 ms` para o pipeline inteiro não é realista com Presidio + spaCy em 1.500 caracteres. Orçamento honesto em 4 vCPU, após warm-up:

| Etapa | p50 | p95 | Observação |
| :--- | :--- | :--- | :--- |
| Extração de texto (PDF nativo) | 20 ms | 80 ms | por documento de 6 páginas |
| Camada determinística (regex + contexto) | 2 ms | **30 ms** | inclui CPF/telefone/email/matrícula |
| NER (spaCy `sm`) | 35 ms | 120 ms | 1.500 caracteres |
| NER (spaCy `lg`) | 90 ms | 250 ms | usar só se memória permitir |
| **Pipeline completo (`sm`)** | **60 ms** | **250 ms** | meta de aceite |
| Rasterização de 1 página | 120 ms | 400 ms | 150 DPI |

**Degradação graciosa:** se o NER exceder 400 ms, abortar NER, usar apenas regex + regras contextuais, marcar `mode="fast_regex"` e `requires_human_review=True`. A demo nunca trava por causa do modelo de NLP.

**Warm-up:** executar 3 inferências sintéticas no startup e registrar `privacy_gate_ready=true` no `/health`.

---

## 11. Critérios de aceite e testes (`tests/test_privacy_gate.py`)

1. **Zero vazamento canário:** dado `"Aluno: João Pedro de Souza, CPF 123.456.789-00, Matrícula 2026-441, E.E. Dom Bosco, João errou frações"`, o `sanitized_text` não contém `João`, `Souza`, `123.456.789-00`, `2026-441` nem `Dom Bosco`; contém `[ALUNO_A]` nas duas menções.
2. **Consistência:** o mesmo nome em observação e prova gera o mesmo token; primeiro nome isolado também.
3. **Allowlist:** `"Teorema de Pitágoras e Fórmula de Bhaskara"` permanece intacto.
4. **CPF inválido:** `111.111.111-11` não é tratado como CPF válido (módulo 11), mas é mascarado se estiver em contexto `CPF:`.
5. **Metadados:** PDF com `author="Secretaria Escola XYZ"` não expõe o valor em nenhum campo retornado nem em log.
6. **Nome de arquivo:** `prova_joao_silva.pdf` não aparece em logs; é substituído por hash.
7. **Imagem:** prova escaneada com `Nome:` no topo tem a faixa tarjada; EXIF ausente na saída.
8. **Fuzz de PII:** 50 variações de CPF/telefone/email/matrícula não vazam (property-based).
9. **Latência:** pipeline `sm` p95 < 250 ms para 1.500 caracteres após warm-up.
10. **Sem PII em log:** capturar logs da execução e afirmar que nenhum canário aparece.
11. **Sem PII no payload do provedor:** com provider `mock`, inspecionar o payload e afirmar ausência de canários.
12. **Revisão humana:** imagem com manuscrito fora da tarja retorna `requires_human_review=True`.

---

## 12. Fora de escopo (MVP)

- Reconhecimento de manuscrito completo (HTR) — apenas tarja preventiva.
- Anonimização de voz e de vídeo. O relato falado do professor é transcrito no servidor e tratado como texto (seção 5.4); o áudio não é guardado.
- Reidentificação criptográfica com chave gerenciada (KMS).
- DPIA automatizado e gestão de consentimento dos responsáveis (necessários no piloto).
- Integração com DPO/ANPD.
