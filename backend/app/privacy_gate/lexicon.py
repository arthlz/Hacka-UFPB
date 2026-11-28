"""Léxico local do Privacy Gate. Substitui o NER no modo regex e nunca sai da máquina."""

import unicodedata
from functools import lru_cache


@lru_cache(maxsize=8192)
def fold(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", value.casefold())
        if not unicodedata.combining(c)
    )


def _words(block):
    return frozenset(fold(word) for word in block.split())


# Prenomes frequentes no Brasil. Uma sequência só vira nome pelo léxico se começar por um deles.
GIVEN = _words("""
    ana maria joao jose antonio francisco carlos paulo pedro lucas luiz luis marcos
    gabriel rafael daniel marcelo bruno eduardo felipe raimundo rodrigo manoel manuel
    mateus matheus andre fernando fabio leonardo gustavo guilherme leandro tiago thiago
    anderson ricardo marcio jorge sebastiao alexandre roberto edson diego vitor victor
    sergio claudio joaquim samuel benjamin henrique heitor arthur artur davi david
    miguel bernardo enzo lorenzo theo nicolas caio vinicius murilo igor otavio augusto
    cesar renato renan ruan ryan kaua kaue kauan wesley wellington washington wallace
    wagner william willian jonathan jonatas jefferson emerson everton ezequiel elias
    eliseu emanuel emanuelle erick eric erik fabricio flavio geraldo gilberto gilson
    hugo isaac israel ivan jaime jair juliano julio kleber leonel luciano mauricio
    mauro moises natan nathan nelson noah osvaldo oscar pablo patrick raul reginaldo
    rogerio romulo ronaldo rubens saulo silvio thales tomas tomaz valdir valter walter
    vagner vicente yuri yago iago breno brayan bryan calebe cristiano cristian
    christian danilo denis dennis douglas edgar eder edilson elton gael ravi anthony
    adriano alan alex alisson allan amauri ademir adilson aldo alberto alfredo
    francisca antonia adriana juliana marcia fernanda patricia aline sandra camila
    amanda bruna jessica leticia julia luciana vanessa mariana gabriela vera larissa
    claudia beatriz luana rita sonia renata eliane josefa simone natalia cristiane
    carla debora rosangela jaqueline daniela marlene terezinha raimunda andreia andrea
    priscila tatiane tatiana paula bianca isabela isabella isabel isadora helena
    heloisa alice laura sophia sofia valentina manuela giovanna giovana lara livia
    lorena luiza luisa cecilia eloa melissa yasmin rebeca sara sarah lais thais tais
    stefany stephanie emilly emily nicole marina mirela mirella eduarda rafaela
    agatha lavinia antonella elisa esther ester catarina olivia maite ayla alana
    alessandra angela angelica brenda carolina caroline cintia clarice daiane denise
    edna elaine eliana elisangela erica erika fabiana flavia gisele graziela ingrid
    iara ivone janaina joana jordana joyce karen karina karla kelly keila lidia
    lilian luciene lucia lurdes madalena magda maiara marcela marta michele milena
    miriam monica nathalia nayara nubia paloma pamela poliana raquel regina rosana
    roseli rosimeire sabrina samara silvia solange suelen sueli talita tamires tania
    thaina valeria veronica viviane yara zelia isis liz maya malu kemilly ketlin
    rosa vitoria clara barbara margarida aparecida conceicao socorro gloria graca
    aurora iris dalia violeta jasmim perola estela linda pietra levi max junior
    bento candido benedito salvador
""")

# Prenomes que também são palavras comuns: valem em sequência, nunca sozinhos.
AMBIGUOUS = _words("""
    rosa vitoria clara barbara margarida aparecida conceicao socorro gloria graca
    aurora iris dalia violeta jasmim perola estela linda pietra levi max junior
    bento candido benedito salvador vera sara caio rita marta lia
""")

SURNAMES = _words("""
    silva santos oliveira souza sousa rodrigues ferreira alves pereira lima gomes
    costa ribeiro martins carvalho almeida lopes soares fernandes vieira barbosa
    rocha dias nascimento andrade moreira nunes marques machado mendes freitas
    cardoso ramos goncalves santana teixeira araujo melo cavalcanti cavalcante
    albuquerque barros pinto correia correa moura campos cunha monteiro castro
    batista borges duarte medeiros miranda nogueira azevedo tavares coelho xavier
    bezerra farias brito lacerda leite macedo maia marinho menezes paiva peixoto
    pinheiro queiroz reis rezende sales sampaio siqueira torres vasconcelos viana
    aguiar amaral assis bastos braga camargo figueiredo fonseca guimaraes lira
    matos mota motta neves pacheco prado rangel simoes toledo trindade vargas
    ventura vidal cruz luz
""")

PARTICLES = frozenset({"de", "da", "do", "dos", "das"})

# Vocabulário escolar que aparece capitalizado sem identificar ninguém.
COMMON = _words("""
    a o as os um uma e ou de da do das dos em no na nos nas com sem para por que se
    ao aos pela pelo como mais menos muito pouco nao sim ja ainda tambem quando onde
    ele ela eles elas seu sua seus suas este esta esse essa isso aquele aquela
    avaliacao diagnostica prova teste atividade atividades exercicio exercicios
    questao questoes lista tarefa trabalho simulado gabarito resposta respostas
    correto correta incorreto incorreta correcao certo errado branco nota notas
    matematica portugues lingua portuguesa ciencias historia geografia educacao
    fisica quimica biologia artes arte ingles espanhol redacao literatura filosofia
    sociologia ensino fundamental medio infantil ano anos serie turma turmas turno
    manha tarde noite bimestre trimestre semestre unidade capitulo aula aulas
    pagina slide slides data nome aluno aluna alunos alunas estudante estudantes
    professor professora docente escola colegio sala recursos multifuncionais
    plano planos educacional individualizado especializado atendimento apoio
    transtorno espectro autista autismo deficit atencao hiperatividade nivel
    suporte dislexia discalculia disgrafia defasagem sindrome deficiencia
    intelectual laudo relatorio pedagogico pedagogica observacao observacoes
    opositor desafiador combinado predominante leve moderado moderada severo
    teorema formula equacao equacoes grau primeiro primeira segundo segunda
    terceiro terceira problema problemas contextualizados contextualizado base
    nacional comum curricular cartesiano maximo minimo divisor multiplo fracao
    fracoes numero numeros inteiros naturais racionais expressao expressoes
    algebrica algebricas regra regras convivencia invertida objetivo objetivos
    conteudo conteudos habilidade habilidades competencia competencias tema
    titulo introducao definicao exemplo exemplos pratica desafio final revisao
    resumo conclusao duplas dupla grupo grupos individual coletivo coletiva
    leia resolva calcule responda observe compare explique justifique complete
    determine encontre escreva copie faca facam veja pense confira traduza crie
    hoje amanha ontem segunda-feira domingo sabado janeiro fevereiro marco abril
    maio junho julho agosto setembro outubro novembro dezembro tdah tea pei aee
    bncc cpf rg matricula telefone contato endereco bairro cidade estado pais
    revolucao guerra mundial imperio republica independencia idade media moderna
    sistema solar corpo humano meio ambiente agua terra energia celula
    down asperger tourette dona sr sra senhor senhora dr dra prof mae pai tia tio
""")

# Referências pedagógicas e geográficas preservadas quando não há rótulo de pessoa.
ALLOW = tuple(
    fold(term)
    for term in """
    pitágoras|bhaskara|newton|tales|darwin|mendel|freire|einstein|euclides|descartes
    |galileu|arquimedes|pascal|gauss|euler|fibonacci|piaget|vygotsky|montessori
    |machado de assis|monteiro lobato|santos dumont|tiradentes|pedro álvares cabral
    |dom pedro|getúlio vargas|brasil|portugal|estados unidos|reino unido|argentina
    |américa latina|américa do sul|américa do norte|europa|áfrica|ásia
    |acre|alagoas|amapá|amazonas|bahia|ceará|distrito federal|espírito santo|goiás
    |maranhão|mato grosso|minas gerais|pará|paraíba|paraná|pernambuco|piauí
    |rio de janeiro|rio grande do norte|rio grande do sul|rondônia|roraima
    |santa catarina|são paulo|sergipe|tocantins|joão pessoa|campina grande
    |porto alegre|belo horizonte|são luís|são francisco|porto velho|boa vista
    """.replace("\n", "").split("|")
    if term.strip()
)
ALLOW = tuple(" ".join(term.split()) for term in ALLOW)
