# Oficina de equações: portal do aluno

Uma atribuição dá acesso a três questões de equações do 1º grau. O objetivo é o mesmo para todos. O apoio inicial vem da primeira barreira de prioridade alta no mapa de lacunas, não de um diagnóstico. O docente pode indicar outro apoio. Depois de um erro, o tutor oferece um exemplo com outros valores. Ele usa o provider **mock local**; não é um chat aberto, não recebe texto livre e não utiliza modelo externo. A trilha é de catálogo, não uma conversão automática das folhas do planejamento.

Sobre essa trilha há uma camada de **gamificação estilo Duolingo** (Spec 11): nível, XP, sequência de dias e conquistas, adaptada ao ritmo e à densidade visual que o mapa de lacunas e os gatilhos sensoriais de cada aluno pedem. Sem ranking, sem cronômetro e sem punição por errar.

## Experimentar na máquina local

1. Na raiz, execute `export PRACTICE_TEACHER_KEY="$(openssl rand -hex 32)"`. Inicie (ou reinicie) a API docente **nesse ambiente**: `.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000 --no-access-log`. Para usar o mesmo terminal no passo 3, coloque o processo em segundo plano.
2. Em outro terminal na raiz, execute `make aluno`. Os dois processos devem usar o mesmo `DATABASE_PATH`. O portal em `127.0.0.1:8010` não monta as rotas docentes.
3. No ambiente que contém a chave, emita um link:

```sh
curl -sS http://127.0.0.1:8000/api/practice-links \
  -H "Authorization: Bearer $PRACTICE_TEACHER_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"student_id":"stu_tea","hours":24}'
```

Abra a `url` devolvida. Guarde o `id` para consultar ou revogar a atribuição. `expires` é o instante de expiração em segundos Unix. `hours` aceita 1–168 e assume 24. O campo opcional `support` aceita `read` (leitura), `example` (exemplo guiado) ou `steps` (passos). Os campos opcionais `classroom_id` e `simulation_id` vinculam a atribuição à turma e ao plano de aula; quando informados, precisam existir no banco. Sem chave configurada, a emissão é bloqueada. Não coloque a chave em código de navegador.

| Quem | Método e rota | Resultado |
| --- | --- | --- |
| Docente | `GET /api/practice-links/{id}` | XP, nível, sequência, conquistas, conclusão, acertos e erros totais e por item tentado, além de `classroom_id` e `simulation_id`. Usa a mesma chave da emissão. |
| Docente | `GET /api/students/{id}/game` | Perfil de jogo do aluno e a adaptação aplicada. Sem chave: não exige a chave de prática, mas a rota fica só no processo docente. |
| Docente | `DELETE /api/practice-links/{id}` | Revoga o link e apaga suas tentativas. Requer a chave docente. |
| Aluno | `GET /practice` | Questão atual, opções, apoio, progresso e o resumo gamificado (nível, XP, sequência, conquistas, adaptação). |
| Aluno | `POST /practice/answer` | Enviar `{"item":0,"choice":1}` (índices a partir de zero). Receber `correct`, `progress`, o resumo e as conquistas recém-ganhas. |
| Aluno | `POST /practice/hint` | Sem corpo. Devolve `hint` para a questão atual. |

As rotas do aluno usam `Authorization: Bearer <token do fragmento>`. A página retira o fragmento da barra de endereço e mantém a credencial só em memória. Para retomar, reabra o link original. O aluno recebe 10 XP por questão resolvida, mesmo que tenha precisado de pistas; o XP é cumulativo entre atribuições e sobe o nível pela curva `40 × nível`. A sequência conta dias seguidos com pelo menos uma resposta correta. Concluir uma trilha sem erro e sem pista dá a conquista "Autonomia". O erro conta uma vez por alternativa incorreta; reenviar a mesma resposta não duplica o erro nem o XP. Não há ranking, exposição de notas ou punição por errar.

## Gamificação e perfil do aluno

A adaptação é decidida por código, sem modelo e sem ler o diagnóstico. A prioridade é a barreira de severidade alta no mapa de lacunas; ela define o apoio (`read`, `example` ou `steps`), o ritmo (uma questão por vez quando a barreira pede), a densidade visual, o movimento e o tom do retorno. Alunos com sobrecarga sensorial recebem densidade reduzida, movimento reduzido, tom calmo e a sugestão de pausa. O portal nunca mostra cronômetro nem bloqueia retentativa.

O perfil de jogo guarda apenas contadores (XP, nível, sequência e códigos de conquista) indexados pelo pseudônimo do aluno. O apelido que o aluno escolhe na tela fica só no `localStorage`; o servidor não o recebe. Nenhuma tela compara alunos: a progressão é sempre em relação a si mesmo.

## Privacidade e limites de uso

- O link é uma credencial de posse, não uma prova de identidade. Entregue-o por canal individual; se for compartilhado, revogue e emita outro. O banco guarda só o hash do token. Guarde a URL fora de logs, métricas e capturas. O portal não usa cookies nem rastreadores.
- O banco vincula o ID pseudônimo do aluno à atribuição e registra escolhas fechadas e os contadores do perfil de jogo. São dados pessoais pseudonimizados, **não anônimos**. O tutor recebe apenas o índice do item, a quantidade de erros nele e o código do apoio. Nem o perfil, nem as evidências da prova, nem o pseudônimo vão para o navegador do aluno. Excluir o aluno apaga também o perfil de jogo.
- O acesso expira na hora marcada. O portal limpa atribuições expiradas ao iniciar e a cada hora; a emissão também limpa as vencidas. Se os serviços estiverem desligados, a limpeza aguarda sua retomada. Revogar o link ou excluir o aluno apaga também as tentativas associadas no banco ativo. A escola deve definir retenção dos backups.
- Para outro dispositivo, configure `STUDENT_PORTAL_ORIGIN` na API docente com a **origem HTTPS do portal do aluno** e encaminhe apenas essa origem ao processo da porta 8010. Nunca encaminhe o aluno para a API docente de demonstração: rotas legadas não têm autenticação. O deploy padrão não publica o portal.
- Use dados fictícios na demo. Antes de uso escolar real, o controlador deve definir finalidade, base legal, melhor interesse de crianças e adolescentes quando aplicável, aviso acessível, atendimento aos direitos de acesso/exclusão, autenticação individual de docentes com autorização por turma e proteção do banco, backups e logs do proxy. Uma chave compartilhada de demonstração e esses controles técnicos, por si sós, não garantem conformidade com a LGPD.
