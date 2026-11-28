# Guia de submissão de aula

Como testar uma aula antes de entrar em sala: descrever a sala, cadastrar os alunos acompanhados, gerar o plano com os agentes (opcional) ou enviar um PDF, e rodar o teste. Tudo acontece em **/planejar** (área de trabalho por turma).

> Resumo em 2 minutos: escolha a sala → confira os alunos → **Criar plano de aula** (ou envie o PDF) → **Usar este plano na avaliação** → **Testar aula** → leia o plano página a página.

## O que é preciso antes de começar

O botão **Testar aula** só libera quando a turma tem os três itens da frase de preparação:

1. **Sala** descrita e salva.
2. Ao menos **um aluno** acompanhado.
3. **Material** da aula: o gerado em **Criar plano de aula**, um PDF seu ou a aula de exemplo.

Se faltar algo, o botão fica desabilitado e o texto ao lado diz o que falta.

---

## 1. Criar a turma (só na primeira vez)

Sem nenhuma turma cadastrada, a tela mostra o cadastro da primeira turma:

- **Nome ou código da turma** — como você a chama no dia a dia (ex.: 9º B).
- **Série ou ano** e **Disciplina**.
- **Duração da aula, em minutos** (15 a 180).
- **Alunos na turma** (1 a 60) — define quantas carteiras aparecem no mapa.

A turma guarda a própria sala e os próprios alunos. As turmas de exemplo já vêm liberadas.

## 2. Contexto da sala

No painel **A sala**, revise e ajuste o que o plano pode ou não usar:

- **Duração da aula (min)** e **Alunos na sala**.
- **Barulho** — Baixo, Moderado ou Alto.
- **O que a sala tem** — Quadro branco, Material impresso, Projetor, Internet, Tablets individuais, Caixa de som e **Assistente ou professor de apoio**.
- Ao lado, **O que esta sala não permite** mostra as regras que o plano é obrigado a respeitar (ex.: sem projetor, nada que dependa de internet).

O mapa 2D da sala acompanha cada campo. Depois de alterar, clique em **Salvar ajustes da sala**.

## 3. Alunos acompanhados

No painel **Alunos**, clique em **Adicionar aluno**. O assistente tem quatro passos:

1. **Perfil** — escolha o perfil (TEA Nível 1, Dislexia, TDAH combinado, Defasagem em pré-requisitos básicos ou Outro), escreva **O que você observa em sala** e os **Gatilhos sensoriais** (separados por vírgula). Pode escrever o nome do aluno: ele é retirado antes de qualquer IA ler o texto.
2. **Prova** — envie a prova corrigida (PDF, PNG ou JPG, até 15 MB). É opcional: sem prova, vale só a observação.
3. **Privacidade** — clique em **Conferir privacidade** e veja o texto que a IA vai ler, lado a lado com o que foi retirado. Se o sistema encontrou algo que identifica o aluno, marque a caixa *"Li o texto que a IA vai ler e não encontrei nenhum dado que identifique o aluno."*
4. **Salvar** — **Salvar aluno** guarda o perfil e mostra o mapa de lacunas (ex.: Q3 e Q4 da prova).

Para só ver como funciona, use **Usar exemplo fictício** no perfil e **Usar prova de exemplo (dados fictícios)** na prova. O nome real nunca é enviado à IA nem gravado no banco.

Com a sala e ao menos um aluno, os botões **Criar plano de aula** e **Ir para a avaliação** aparecem no fim da lista. As duas etapas são independentes: dá para ir direto à avaliação com um PDF seu.

## 4. Criar plano de aula (opcional)

A etapa **Criar plano de aula** usa os agentes para montar o plano, o mapa de assentos e o documento base de slides. Não é preciso cadastrar a turma de novo: série, duração, recursos, barulho, mapa da sala e as fichas dos alunos já vêm de **Contexto da sala** e **Alunos**.

1. Informe a **disciplina** (já vem da sala), o **assunto** e a **habilidade da BNCC** sugerida. Se quiser, cole ou importe o capítulo/texto base. Para experimentar, clique em **Preencher exemplo (Equações + Capítulo)**.
2. Clique em **Executar orquestração multiagente (DeepSeek)** e acompanhe as etapas e a conversa dos agentes.
3. Quando o plano ficar pronto, use **Usar este plano na avaliação**: o material é criado a partir do documento de slides, o mapa de assentos do plano é aplicado à sala e a tela muda para a **Avaliação da aula**. Não é preciso exportar e subir PDF.
4. Dá para **Baixar PDF do plano**, **Validar plano** e **Pedir ajustes** (gera uma nova versão a partir do plano entregue).

A geração usa o DeepSeek pelo OpenRouter e precisa de `LLM_API_KEY` no backend. Sem a chave, a etapa avisa e você pode seguir com um PDF na **Avaliação da aula**.

## 5. Material da aula

No painel **Material**:

- Arraste o PDF ou clique em **Escolher PDF**. Deve ser slides ou apostila em PDF **com texto selecionável, até 15 MB e 25 páginas**.
- Ou clique em **Usar a aula de exemplo** (Matemática do 8º ano: equações do primeiro grau, 6 páginas).

Material enviado ao vivo pede a conferência do texto que a IA vai ler antes do primeiro teste.

## 6. Testar aula

Clique em **Testar aula**. O teste roda quatro etapas, mostradas no progresso:

1. Nomes e documentos retirados.
2. Alunos e turma leem a aula.
3. Plano conferido com a sala.
4. Plano pronto.

Dá para **Cancelar teste** a qualquer momento.

## 7. Ler o resultado

O resultado aparece em quatro blocos:

- **Plano de aula** (padrão) — cronograma e nota de BNCC, com **Copiar roteiro** e **Baixar roteiro**.
- **Parecer da turma** — o ritmo previsto, onde cada aluno acompanhado encontra atrito e a régua da aula com o tempo de cada página; cada página anotada traz **Para, Usa, Deu certo se** e **Se não der**, e o bloco fecha com **Ideias descartadas para esta sala**.
- **Materiais** — o que a aula usou e as atividades com suas folhas: compare a folha-base com a versão personalizada, aprove e imprima a cópia do aluno.
- **Pós-aula** — depois da aula, conte como foi (por texto ou fala), marque o que aplicou e decida as sugestões para o PEI.

O painel **Bastidores do teste** mostra tempos, custo e regras aplicadas.

## 8. Mudou a sala? (opcional)

Se você alterar a sala depois de um teste, o app oferece duas saídas:

- **Ajustar o plano à nova sala** — reaproveita o parecer dos alunos e só reavalia o que a sala nova muda.
- **Testar do zero na nova sala** — refaz o teste completo.

## Privacidade

- Nomes e documentos são retirados **antes de qualquer IA ler** o texto.
- O nome do aluno fica só no seu navegador; o sistema usa um pseudônimo (Aluno A, Aluno B…).
- A conferência de privacidade fica registrada quando o sistema pede revisão.

## Limites desta versão

- PDF precisa ter texto selecionável; manuscrito escaneado não é lido.
- A demo usa dados fictícios e o modo demonstração (respostas de exemplo, sem IA externa).
- A decisão final é sempre do professor: o teste sugere, não decide.