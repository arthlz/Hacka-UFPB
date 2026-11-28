# Roteiro de demo — 4 minutos

> Meta operacional: jornada de 2 minutos sem reload; pitch de 4 minutos. Tudo em `LLM_PROVIDER=mock`, sem rede.

## Antes de abrir a tela

```sh
make install
LLM_PROVIDER=mock make dev
```

- Abrir http://localhost:3000 em tela cheia, zoom confortável.
- Confirmar `/health` com `privacy_gate_ready=true` e `llm_provider=mock`.
- Rodar uma simulação de ensaio e deixar o banco sem simulações de teste.
- Deixar o vídeo de backup de 60 s aberto em outra janela.

## Roteiro cronometrado

| Tempo | Ato | Ação na tela | Frase de apoio |
| :--- | :--- | :--- | :--- |
| 0:00–0:45 | Problema | Mostrar o topo e o Cenário A | “38 alunos, 50 minutos, só quadro e impresso. O PEI existe, mas chega tarde e genérico.” |
| 0:45–1:30 | Diferencial | Apontar os três pilares: Privacy Gate, prova anterior e constraints | “Não é um chat: é um túnel de vento com privacidade local e regras determinísticas.” |
| 1:30–2:30 | Privacidade + lacunas | Bloco B → **Adicionar aluno** → **Usar exemplo fictício** → **Escolher prova** → **Usar prova de exemplo** → **Analisar privacidade** → marcar revisão → **Salvar aluno** | “O nome e o CPF viram máscara e token antes de qualquer IA. O mapa mostra Q3 e Q4, não um diagnóstico.” |
| 2:30–3:20 | Túnel de vento | Bloco C → **Carregar aula exemplo** → **Simular aula no gêmeo digital** | “Quatro estágios reais: Privacy Gate, roleplay paralelo, Juiz e constraints, plano pronto.” |
| 3:20–3:50 | Resultado + comparação | Aba **Mapa de bloqueios** → mostrar slide 3/5 → Bloco A → **Cenário B** → **Reavaliação rápida (judge_only)** | “A ideia de tablets foi vetada. A sala equipada muda o plano: agora há projetor.” |
| 3:50–4:00 | Impacto | Rodapé de telemetria | “Custo mock zero; no real, ~US$ 0,03 por aula. A decisão final continua do professor.” |

## Checklist T-30

- [ ] `docker compose up -d` ou `make dev` sem erro.
- [ ] `/health` verde e provider `mock`.
- [ ] Seed com 2 salas, 3 alunos e `les_demo_mat`.
- [ ] Banco limpo de simulações de teste.
- [ ] Uma simulação completa cronometrada em < 2 min.
- [ ] Comparação A → B ensaiada nos dois modos (`full` e `judge_only`).
- [ ] Teclado: percorrer Bloco A → B → C → D sem mouse.
- [ ] Leitor de tela: títulos, `aria-live` do progresso e abas.
- [ ] Contraste AA conferido nas telas do pitch.
- [ ] Vídeo de backup de 60 s acessível.
- [ ] Notebook na tomada, notificações desligadas.
- [ ] `outputs/eval_report.md` disponível como anexo.

## Plano B

1. Se o frontend falhar: abrir o vídeo de backup.
2. Se o backend falhar: `LLM_PROVIDER=mock make dev`, sem rede.
3. Se a simulação travar: **Cancelar** no Bloco C e usar a aula exemplo.
4. Se o SSE cair: o hook tenta reconectar; após 3 falhas, busca o resultado por `GET /api/simulations/{id}`.
5. Se o banco estiver poluído: restaurar `data/backup_pre_demo.db` e reiniciar.

## Perguntas prováveis

- **“É só um chat?”** Não: roleplay multi-agente, constraints em Python e plano slide a slide com evidência.
- **“Como garante LGPD?”** Pseudonimização local antes da nuvem, DPA/zero-retention no piloto, retenção curta e canários no CI.
- **“O modelo inventa?”** Schema Pydantic, evidência obrigatória, confidence e revisão humana.
- **“Sem internet?”** `mock` roda offline; o LLM é a única chamada externa.
- **“Qual o custo?”** Mock zero; estimativa real ~US$ 0,03/aula.
- **“Como mede impacto?”** Conclusão de atividade, reprovação e evasão no piloto; ver Spec 06.
