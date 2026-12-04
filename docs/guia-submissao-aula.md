# Guia de submissão de aula

Como testar uma aula antes de entrar em sala: descrever a sala, cadastrar os alunos acompanhados, gerar o plano com os agentes (opcional) ou enviar um PDF, e rodar o teste. Tudo acontece em **/planejar** (área de trabalho por turma).

> Resumo em 2 minutos: abra a turma → salve a sala → confira os alunos → **Criar plano de aula** (ou envie o PDF) → **Usar este plano na avaliação** → **Testar aula** → leia o plano página a página.

## Como entrar

- **Com conta:** na página inicial, **Entrar** leva a `/entrar` (e-mail e senha). **Criar cadastro** abre `/cadastro`, que pede como chamar, e-mail, senha de ao menos 8 caracteres e função.
- **Sem conta:** **Entrar sem cadastro**, na página inicial, em `/entrar` ou no cabeçalho, abre `/planejar` na demonstração. O link `/planejar?demo=1` faz o mesmo.
- Sem conta e sem esse atalho, `/planejar` leva a `/entrar`.

A conta identifica o professor, mas as turmas ainda não são separadas por conta: quem usa o mesmo servidor vê as mesmas turmas.

## O que é preciso antes de começar

As etapas **Criar plano de aula** e **Avaliação da aula** ficam bloqueadas na barra lateral até a turma ter:

1. **Sala** revisada e salva.
2. Ao menos **um aluno** acompanhado.

Na **Avaliação da aula**, o botão **Testar aula** espera o terceiro item:

3. **Material** da aula: o gerado em **Criar plano de aula**, um PDF seu ou a aula de exemplo.

Enquanto faltar algo, a barra lateral e o texto ao lado do botão dizem o que falta.

---

## 1. Criar a turma (só na primeira vez)

Sem nenhuma turma cadastrada, a tela mostra o cadastro da primeira turma. Depois, **Cadastrar nova turma** fica na barra lateral.

- **Nome ou código da turma** — como você a chama no dia a dia (ex.: 9º B).
- **Série ou ano** e **Disciplina**.
- **Duração da aula, em minutos** (15 a 180).
- **Alunos na turma** (1 a 60) — define quantas carteiras aparecem no mapa.

A turma guarda a própria sala e os próprios alunos. As turmas de exemplo já vêm liberadas e usam perfis de demonstração: não aceitam cadastro de aluno.

## 2. Contexto da sala

Na etapa **Contexto da sala**, descreva o que o plano pode ou não usar. O mapa 2D da sala acompanha cada campo.

**Começar por fotos (opcional).** Clique em **Escolher fotos** e envie até 6 fotos da sala vazia (JPG, PNG ou WebP). Marque *"Conferi: as fotos mostram a sala vazia, sem pessoas."* e clique em **Ler as fotos**. A foto não sai do navegador: só medidas de claridade e cor são enviadas. Foto com rosto é recusada. A leitura preenche os campos abaixo como proposta; nada é salvo até você salvar.

Depois, revise os três grupos:

- **Mobiliário e layout** — quadro, mesa do professor, porta, janelas, fileiras, carteiras por fileira e chão.
- **Recursos disponíveis** — Material impresso, Projetor, Internet, Caixa de som, Tablets individuais, **Tomadas ao alcance** e **Professor de apoio em sala**. O plano só usa o que estiver marcado.
- **Condições do ambiente** — iluminação, reflexos, **Barulho durante a aula** (Baixo, Moderado ou Alto), **Alunos na turma** e **Duração da aula, em minutos**.

Clique em **Salvar sala**. Sem isso, as etapas seguintes não liberam.

## 3. Alunos acompanhados

Na etapa **Alunos**, clique em **Cadastrar aluno** e preencha a ficha como falaria com um colega:

- **Nome** — fica só no seu navegador, para você reconhecer o aluno. O sistema guarda e mostra à IA um apelido neutro (Aluno A, Aluno B…).
- **Já faz bem** — o que o aluno resolve sem ajuda.
- **Barreiras** — onde costuma travar.
- **Apoios que funcionam** — o que já ajudou, até quatro.
- Em **Adicionais**: **Observações**, **Gatilhos sensoriais**, **Perfil ou laudo, se houver** e **Prova corrigida em PDF, se tiver**. Das questões erradas da prova sai um mapa de lacunas com a evidência ao lado.
- **Como aparece no mapa** — a figura do aluno na sala.

É preciso escrever ao menos uma barreira, um apoio ou uma observação.

Clique em **Conferir antes de salvar**. A tela mostra, lado a lado, o que você escreveu e o que fica guardado e vai para a IA, com nomes e documentos trocados por marcadores. Marque *"Li a coluna da direita e não há nome nem documento de aluno nela."* e clique em **Salvar aluno**. **Voltar e corrigir** reabre a ficha sem salvar.

Cada aluno ganha uma carteira no mapa. Toque nele para ver o perfil ao lado, com **Editar**, **Remover** e **Mudar de lugar**.

Para só ver como funciona, abra uma turma de exemplo: os perfis de demonstração já estão lá. Numa turma sua, a prova fictícia `frontend/public/prova-exemplo.pdf` serve de teste.

Com a sala e ao menos um aluno, os botões **Criar plano de aula** e **Ir para a avaliação** aparecem no fim da lista. As duas etapas são independentes: dá para ir direto à avaliação com um PDF seu.

## 4. Criar plano de aula (opcional)

A etapa **Criar plano de aula** usa os agentes para montar o plano, o mapa de assentos e o documento base de slides. Não é preciso cadastrar a turma de novo: série, duração, recursos, barulho, mapa da sala e as fichas dos alunos já vêm de **Contexto da sala** e **Alunos**.

1. Informe a **disciplina** (já vem da sala), o **assunto** e a **habilidade da BNCC** sugerida. Se quiser, cole ou importe o capítulo/texto base. Para experimentar, clique em **Preencher exemplo (Equações + Capítulo)**.
2. Clique em **Executar orquestração multiagente (DeepSeek)** e acompanhe as etapas e a conversa dos agentes.
3. Quando o plano ficar pronto, use **Usar este plano na avaliação**: o material é criado a partir do documento de slides, o mapa de assentos do plano é aplicado à sala e a tela muda para a **Avaliação da aula**. Não é preciso exportar e subir PDF.
4. Dá para **Baixar PDF do plano**, **Validar plano** e **Pedir ajustes ao plano** (gera uma nova versão a partir do plano entregue).

A geração usa o DeepSeek pelo OpenRouter e precisa de `LLM_API_KEY` no backend. Sem a chave, a etapa avisa e você pode seguir com um PDF na **Avaliação da aula**.

## 5. Material da aula

Na etapa **Avaliação da aula**, em **Material da aula**:

- Arraste o PDF ou clique em **Escolher PDF**. Deve ser slides ou apostila em PDF **com texto selecionável, até 15 MB e 25 páginas**.
- Ou clique em **Usar a aula de exemplo** (Matemática do 8º ano: equações do primeiro grau, 6 páginas).

Material enviado por você pede a conferência antes do primeiro teste: abra **Ver o texto que a IA vai ler** e marque *"Li o texto abaixo e não há nome nem documento de aluno nele."*

## 6. Testar aula

Clique em **Testar aula**. O mapa da sala reage enquanto o teste roda, e o progresso mostra quatro etapas:

1. Nomes e documentos retirados.
2. Alunos e turma leem a aula.
3. Plano conferido com a sala.
4. Plano pronto.

Dá para **Cancelar teste** a qualquer momento. Depois do primeiro resultado, o botão vira **Testar de novo**.

## 7. Ler o resultado

O resultado aparece em quatro blocos, cada um com **Imprimir este bloco**:

- **Plano de aula** (padrão) — cronograma e nota de BNCC, com **Copiar roteiro** e **Baixar roteiro**.
- **Parecer da turma** — o ritmo previsto, onde cada aluno acompanhado encontra atrito e a régua da aula com o tempo de cada página; cada página anotada traz **Para, Usa, Deu certo se** e **Se não der**, e o bloco fecha com **Ideias descartadas para esta sala**.
- **Materiais** — o que a aula usou e as atividades com suas folhas: compare a folha-base com a versão personalizada, aprove e imprima a cópia do aluno.
- **Pós-aula** — depois da aula, conte como foi (por texto ou fala), marque o que aplicou e decida as sugestões para o PEI.

Ao fim da saída, **Bastidores do teste** abre os tempos, o custo e as regras aplicadas. **Passar a aula no mapa** percorre a aula página a página na sala.

## 8. Mudou a sala? (opcional)

Se você alterar a sala em **Contexto da sala** e salvar depois de um teste, o app oferece duas saídas:

- **Ajustar o plano à nova sala** — reaproveita o parecer dos alunos e só reavalia o que a sala nova muda.
- **Testar do zero na nova sala** — refaz o teste completo.

## Privacidade

- Nomes e documentos são retirados **antes de qualquer IA ler** o texto.
- O nome do aluno fica só no seu navegador; o sistema usa um pseudônimo (Aluno A, Aluno B…).
- Salvar aluno só libera depois da conferência do texto que fica guardado.
- Nada do seu cadastro é enviado a uma IA. A senha fica guardada só como hash.

## Limites desta versão

- PDF precisa ter texto selecionável; manuscrito escaneado não é lido.
- A demo usa dados fictícios. A **Avaliação da aula** roda em modo demonstração (respostas de exemplo, sem IA externa); só **Criar plano de aula** usa um modelo externo, e precisa da chave no servidor.
- As turmas não são separadas por conta, e não há recuperação de senha.
- A decisão final é sempre do professor: o teste sugere, não decide.
