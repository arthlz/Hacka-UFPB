# Oficina de equações: portal do aluno

Uma atribuição dá acesso a três questões de equações do 1º grau. O objetivo é o mesmo para todos. O apoio inicial vem da primeira barreira de prioridade alta no mapa de lacunas, não de um diagnóstico. O docente pode indicar outro apoio. Depois de um erro, o tutor oferece um exemplo com outros valores. Ele usa o provider **mock local**; não é um chat aberto, não recebe texto livre e não utiliza modelo externo. A trilha é de catálogo, não uma conversão automática das folhas do planejamento.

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

Abra a `url` devolvida. Guarde o `id` para consultar ou revogar a atribuição. `expires` é o instante de expiração em segundos Unix. `hours` aceita 1–168 e assume 24. O campo opcional `support` aceita `read` (leitura), `example` (exemplo guiado) ou `steps` (passos). Sem chave configurada, a emissão é bloqueada. Não coloque a chave em código de navegador.

| Quem | Método e rota | Resultado |
| --- | --- | --- |
| Docente | `GET /api/practice-links/{id}` | XP, conclusão, acertos e erros totais e por item tentado. Usa a mesma chave da emissão. |
| Docente | `DELETE /api/practice-links/{id}` | Revoga o link e apaga suas tentativas. Requer a chave docente. |
| Aluno | `GET /practice` | Questão atual, opções, apoio e progresso desta atribuição. |
| Aluno | `POST /practice/answer` | Enviar `{"item":0,"choice":1}` (índices a partir de zero). Receber `correct` e `progress`. |
| Aluno | `POST /practice/hint` | Sem corpo. Devolve `hint` para a questão atual. |

As rotas do aluno usam `Authorization: Bearer <token do fragmento>`. A página retira o fragmento da barra de endereço e mantém a credencial só em memória. Para retomar, reabra o link original. O aluno recebe 10 XP por questão resolvida, mesmo que tenha precisado de pistas. O erro conta uma vez por alternativa incorreta; reenviar a mesma resposta não duplica o erro nem o XP. Não há ranking, exposição de notas ou punição por errar.

## Privacidade e limites de uso

- O link é uma credencial de posse, não uma prova de identidade. Entregue-o por canal individual; se for compartilhado, revogue e emita outro. O banco guarda só o hash do token. Guarde a URL fora de logs, métricas e capturas. O portal não usa cookies nem rastreadores.
- O banco vincula o ID pseudônimo do aluno à atribuição e registra escolhas fechadas. São dados pessoais pseudonimizados, **não anônimos**. O tutor recebe apenas o índice do item, a quantidade de erros nele e o código do apoio. Nem o perfil nem evidências da prova vão para o navegador do aluno.
- O acesso expira na hora marcada. O portal limpa atribuições expiradas ao iniciar e a cada hora; a emissão também limpa as vencidas. Se os serviços estiverem desligados, a limpeza aguarda sua retomada. Revogar o link ou excluir o aluno apaga também as tentativas associadas no banco ativo. A escola deve definir retenção dos backups.
- Para outro dispositivo, configure `STUDENT_PORTAL_ORIGIN` na API docente com a **origem HTTPS do portal do aluno** e encaminhe apenas essa origem ao processo da porta 8010. Nunca encaminhe o aluno para a API docente de demonstração: rotas legadas não têm autenticação. O deploy padrão não publica o portal.
- Use dados fictícios na demo. Antes de uso escolar real, o controlador deve definir finalidade, base legal, melhor interesse de crianças e adolescentes quando aplicável, aviso acessível, atendimento aos direitos de acesso/exclusão, autenticação individual de docentes com autorização por turma e proteção do banco, backups e logs do proxy. Uma chave compartilhada de demonstração e esses controles técnicos, por si sós, não garantem conformidade com a LGPD.
