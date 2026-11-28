# Simulador Agêntico de Sala de Aula

Marco das fases 0–2. Um professor importa uma aula, revisa a pseudonimização local de uma prova, cria um aluno com lacunas ancoradas nas questões e acompanha uma simulação por SSE. O resultado contém adaptações por página, duração, recursos, PEI por pseudônimo e telemetria. O modo mock executa inteiramente na máquina.

## Rodar

Requer Python 3.11+, venv, Node 20.9+ e npm, Bash e Make. Na raiz do checkout:

~~~sh
make install
LLM_PROVIDER=mock make dev
~~~

A instalação inicial baixa dependências. As execuções seguintes usam as dependências locais. O frontend básico com as duas salas fica em http://localhost:3000 e o backend em http://localhost:8000. O serviço de saúde fica em http://localhost:8000/health. A API interativa do FastAPI usa os assets padrão do Swagger UI. Para a jornada offline completa, use outro terminal na mesma pasta:

~~~sh
make demo
~~~

A demo usa exclusivamente dados fictícios. Ela gera PDFs temporários, envia a aula e a prova, imprime o preview sanitizado e as lacunas, confirma a revisão para essas fixtures e cria o quarto perfil. Consome cada frame SSE por HTTP, imprime os seis slides com tempo e custo e repete a análise na sala equipada. Cada execução cria registros no banco local. Use Ctrl+C no terminal de desenvolvimento para encerrar os servidores.

~~~sh
make test       # pytest + compilação TypeScript
make fixtures   # grava os dois PDFs reproduzíveis em fixtures/
~~~

A configuração opcional fica em backend/.env (modelo em backend/.env.example). DATABASE_PATH controla a localização do SQLite. O padrão é data/simulador.sqlite. Use um processo de API por banco.

## Jornada pela API

| Etapa | Requisição | Resultado |
| --- | --- | --- |
| Importar | POST /api/lessons/upload, multipart com file | Aula sanitizada, nome opaco e auditoria |
| Revisar | POST /api/students/preview-privacy com teacher_observations e exam_file | Spans mascarados, tokens e qualidade da prova |
| Salvar aluno | POST /api/students com os mesmos campos, classroom_id, cognitive_profile, sensory_triggers e reviewed | Perfil e lacunas com evidência Q3/Q4 para a prova de demo |
| Simular | POST /api/simulations/run com classroom_id, lesson_id, student_ids e reviewed após revisão da aula | HTTP 202, events_url e result_url |
| Acompanhar | GET events_url | Frames com id, event e data, replay por Last-Event-ID e fechamento no estado terminal |
| Consultar | GET result_url | Feedback dos agentes, plano por página, PEI e telemetria |
| Cancelar | POST /api/simulations/{id}/cancel | Estado CANCELLED persistido |
| Comparar | POST /api/simulations/switch-context com base_simulation_id, target_classroom_id e mode | Novo job com plano revalidado |

O seed traz cls_restrita, cls_completa, três alunos globais e les_demo_mat. O modo full repete os agentes e o juiz. O modo judge_only reutiliza os feedbacks dos participantes elegíveis. O aluno criado ao vivo pertence à sala original. POST de aluno e de simulação aceitam Idempotency-Key.

## Limites deste marco

O mock usa padrões pedagógicos determinísticos e valida as respostas com Pydantic. O custo de inferência é zero e a latência é medida. A interface inicial lista as salas. Integração com IA real, jornada web em quatro blocos e roteiro de palco pertencem às fases seguintes.

O Privacy Gate usa regex e regras contextuais em português. A revisão humana é obrigatória para material importado. Imagens da prova são descartadas e lacunas sem evidência ficam sem classificação. Para aproveitar uma correção, envie PDF nativo com texto selecionável. Use dados fictícios na demo. Jobs ativos no reinício ficam FAILED e podem ser reenviados. As decisões de compatibilidade estão em DECISIONS.md.
