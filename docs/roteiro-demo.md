# Roteiro de demo — 4 minutos

> Meta operacional: jornada de 2 minutos sem reload; pitch de 4 minutos. Tudo em `LLM_PROVIDER=mock`, sem rede.

## Antes de abrir a tela

```sh
make install
LLM_PROVIDER=mock make dev
```

- Abrir http://localhost:3000/planejar?bastidores=1 em tela cheia, zoom confortável. O parâmetro deixa aberto o painel de tempo e custo e libera a demonstração sem conta; se a tela de entrar aparecer, use **Entrar sem cadastro**. A página inicial (http://localhost:3000) serve para abrir o pitch.
- Confirmar em `/health` os valores `checks.privacy_gate_ready=true` e `checks.llm_provider=mock`.
- Cadastrar antes uma turma de ensaio (**Cadastrar nova turma**, na barra lateral) e salvar a sala dela. As turmas de exemplo não aceitam cadastro de aluno, e a simulação só libera com a sala salva e ao menos um aluno.
- Deixar à mão a prova fictícia `frontend/public/prova-exemplo.pdf` e uma foto de sala vazia.
- Rodar uma simulação de ensaio e deixar o banco sem simulações de teste.
- Com a API parada, guardar o banco preparado: `cp data/simulador.sqlite data/backup_pre_demo.db`. É esse arquivo que o Plano B restaura.
- Deixar o vídeo de backup de 60 s aberto em outra janela.

## Roteiro cronometrado

| Tempo | Ato | Ação na tela | Frase de apoio |
| :--- | :--- | :--- | :--- |
| 0:00–0:45 | Problema | Em **Turmas de exemplo**, abrir a Escola Estadual, 8º Ano B e mostrar **Contexto da sala**: o mapa e os recursos | “38 alunos, 50 minutos, só quadro e impresso. O PEI existe, mas chega tarde e genérico.” |
| 0:45–1:30 | Diferencial | Abrir a turma de ensaio → **Contexto da sala** → **Escolher fotos** → **Ler as fotos** → conferir o que foi proposto → **Salvar sala** | “Não é um chat: é um túnel de vento com privacidade local e regras determinísticas. A foto nem sai do navegador.” |
| 1:30–2:30 | Privacidade + lacunas | **Alunos** → **Cadastrar aluno** → preencher o que já faz bem, barreiras e apoios, anexar a prova de exemplo → **Conferir antes de salvar** → marcar a conferência → **Salvar aluno** | “O nome fica só neste navegador; a IA vê um apelido neutro. As lacunas vêm das questões erradas, não de um diagnóstico.” |
| 2:30–3:20 | Túnel de vento | **Avaliação da aula** → **Usar a aula de exemplo** → **Testar aula**; acompanhar o mapa da sala reagindo | “Quatro estágios reais: retirada de nomes, leitura em paralelo, conferência com a sala, plano pronto.” |
| 3:20–3:50 | Resultado + comparação | Bloco **Parecer da turma** → tocar nas páginas 3 e 5 da régua → **Ideias descartadas para esta sala** → voltar a **Contexto da sala**, marcar o projetor, **Salvar sala** → **Ajustar o plano à nova sala** | “A ideia de tablets foi vetada. Com projetor, o plano muda.” |
| 3:50–4:00 | Impacto | Blocos **Materiais** e **Pós-aula**; painel **Bastidores do teste** | “Custo mock zero; no real, ~US$ 0,03 por aula. A decisão final continua do professor.” |

Folhas por atividade e registro pós-aula ficam nos blocos **Materiais** e **Pós-aula** da saída. Para percorrê-los sem clicar, rode `make demo` em outro terminal: o roteiro cria a atividade, a folha-base e a versão personalizada, aprova, imprime a cópia do estudante e registra o relato do professor.

## Checklist T-30

- [ ] `docker compose up -d` ou `make dev` sem erro.
- [ ] `/health` verde e provider `mock`.
- [ ] Seed com 2 salas, 3 alunos e `les_demo_mat`.
- [ ] Banco limpo de simulações de teste.
- [ ] Uma simulação completa cronometrada em < 2 min.
- [ ] Mudança de sala ensaiada nos dois modos (`full` e `judge_only`).
- [ ] `make demo` rodando até o fim, como reserva para folhas e pós-aula.
- [ ] Teclado: percorrer **Contexto da sala** → **Alunos** → **Avaliação da aula** → **Testar aula** → blocos da saída sem mouse.
- [ ] Turma de ensaio com a sala salva e sem alunos.
- [ ] `data/backup_pre_demo.db` copiado depois de preparar a turma de ensaio.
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
5. Se o banco estiver poluído: parar a API, copiar `data/backup_pre_demo.db` sobre `data/simulador.sqlite` e subir de novo.

## Perguntas prováveis

- **“É só um chat?”** Não: roleplay multi-agente, constraints em Python e plano slide a slide com evidência.
- **“Como garante LGPD?”** Pseudonimização local antes da nuvem, DPA/zero-retention no piloto, retenção curta e canários no CI.
- **“O modelo inventa?”** Schema Pydantic, evidência obrigatória, confidence e revisão humana.
- **“Sem internet?”** `mock` roda offline; o LLM é a única chamada externa.
- **“Qual o custo?”** Mock zero; estimativa real ~US$ 0,03/aula.
- **“Como mede impacto?”** Conclusão de atividade, reprovação e evasão no piloto; ver Spec 06.
