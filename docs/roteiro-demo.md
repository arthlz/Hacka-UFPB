# Roteiro de demo — 4 minutos

> Meta operacional: jornada de 2 minutos sem reload; pitch de 4 minutos. Tudo em `LLM_PROVIDER=mock`, sem rede.

## Antes de abrir a tela

```sh
make install
LLM_PROVIDER=mock make dev
```

- Abrir http://localhost:3000/planejar?bastidores=1 em tela cheia, zoom confortável. O parâmetro deixa aberto o painel de tempo e custo e libera a demonstração sem conta; se a tela de entrar aparecer, use **Entrar sem cadastro**. A página inicial (http://localhost:3000) serve para abrir o pitch.
- Confirmar `/health` com `privacy_gate_ready=true` e `llm_provider=mock`.
- Rodar uma simulação de ensaio e deixar o banco sem simulações de teste.
- Deixar o vídeo de backup de 60 s aberto em outra janela.

## Roteiro cronometrado

| Tempo | Ato | Ação na tela | Frase de apoio |
| :--- | :--- | :--- | :--- |
| 0:00–0:45 | Problema | Mostrar a frase de preparação com a sala Escola Estadual, 8º Ano B | “38 alunos, 50 minutos, só quadro e impresso. O PEI existe, mas chega tarde e genérico.” |
| 0:45–1:30 | Diferencial | Abrir o trecho da sala e mostrar **O que esta sala não permite**; apontar a linha de proteção de dados | “Não é um chat: é um túnel de vento com privacidade local e regras determinísticas.” |
| 1:30–2:30 | Privacidade + lacunas | Trecho **Alunos A, B e C** → **Adicionar aluno** → **Usar exemplo fictício** → **Escolher prova** → **Usar prova de exemplo** → **Conferir privacidade** → marcar a conferência → **Salvar aluno** | “O nome e o CPF viram máscara e token antes de qualquer IA. O mapa mostra Q3 e Q4, não um diagnóstico.” |
| 2:30–3:20 | Túnel de vento | Trecho do material → **Usar a aula de exemplo** → **Testar aula** | “Quatro estágios reais: Privacy Gate, roleplay paralelo, Juiz e constraints, plano pronto.” |
| 3:20–3:50 | Resultado + comparação | Aba **Onde trava** → tocar nas páginas 3 e 5 da régua → **Ideias descartadas** → trecho da sala → **Escola Equipada** → **Ajustar o plano à nova sala** | “A ideia de tablets foi vetada. A sala equipada muda o plano: agora há projetor.” |
| 3:50–4:00 | Impacto | Painel **Bastidores do teste** | “Custo mock zero; no real, ~US$ 0,03 por aula. A decisão final continua do professor.” |

## Checklist T-30

- [ ] `docker compose up -d` ou `make dev` sem erro.
- [ ] `/health` verde e provider `mock`.
- [ ] Seed com 2 salas, 3 alunos e `les_demo_mat`.
- [ ] Banco limpo de simulações de teste.
- [ ] Uma simulação completa cronometrada em < 2 min.
- [ ] Comparação A → B ensaiada nos dois modos (`full` e `judge_only`).
- [ ] Teclado: percorrer sala → alunos → material → **Testar aula** → abas do plano sem mouse.
- [ ] Leitor de tela: títulos, `aria-live` do progresso e abas.
- [ ] Contraste AA conferido nas telas do pitch.
- [ ] Vídeo de backup de 60 s acessível.
- [ ] Notebook na tomada, notificações desligadas.
- [ ] `outputs/eval_report.md` disponível como anexo.

## Plano B

1. Se o frontend falhar: abrir o vídeo de backup.
2. Se o backend falhar: `LLM_PROVIDER=mock make dev`, sem rede.
3. Se o teste travar: **Cancelar teste** e usar a aula de exemplo.
4. Se o SSE cair: o hook tenta reconectar; após 3 falhas, busca o resultado por `GET /api/simulations/{id}`.
5. Se o banco estiver poluído: restaurar `data/backup_pre_demo.db` e reiniciar.

## Perguntas prováveis

- **“É só um chat?”** Não: roleplay multi-agente, constraints em Python e plano slide a slide com evidência.
- **“Como garante LGPD?”** Pseudonimização local antes da nuvem, DPA/zero-retention no piloto, retenção curta e canários no CI.
- **“O modelo inventa?”** Schema Pydantic, evidência obrigatória, confidence e revisão humana.
- **“Sem internet?”** `mock` roda offline; o LLM é a única chamada externa.
- **“Qual o custo?”** Mock zero; estimativa real ~US$ 0,03/aula.
- **“Como mede impacto?”** Conclusão de atividade, reprovação e evasão no piloto; ver Spec 06.
