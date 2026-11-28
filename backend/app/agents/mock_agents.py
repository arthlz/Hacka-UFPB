"""Agentes de demonstração: heurísticas determinísticas sobre o material já sanitizado.

O Juiz propõe ideias de um catálogo, da mais equipada à que não depende de recurso,
e só publica as que o motor de constraints aceita. As recusadas viram registro de veto.
"""

import re
from dataclasses import dataclass

from app.agents.constraints import RESOURCE_RULES as RESOURCE_RULE, broken_rules, derive_rules, fold
from app.privacy_gate.untrusted import injection_signal
from app.schemas.classroom import ClassroomContext
from app.schemas.simulation import (
    ClassAgentFeedback,
    JudgeSynthesisOutput,
    MicroAdaptation,
    PageFrictionPoint,
    PageJudgeSummary,
    StudentSimulationFeedback,
)
from app.schemas.student import StudentProfile

STEP = re.compile(
    r"\b(?:identific\w+|discut\w+|registr\w+|compar\w+|justifi\w+|expli\w+|anot\w+"
    r"|copi\w+|respond\w+|pesquis\w+|escrev\w+|criem?|criar|verific\w+)\b"
)
NOISE = {"low": 1.0, "moderate": 1.05, "high": 1.1}
SIGNAL_ORDER = ("sequence", "dense", "statement", "fractions", "exercises", "pairs")
SIGNAL_LABEL = {
    "sequence": "instruções simultâneas sem ordem",
    "dense": "bloco de texto denso",
    "statement": "enunciado longo",
    "fractions": "pré-requisito de frações",
    "exercises": "muitos exercícios em letra pequena",
    "pairs": "ruído do trabalho em grupo",
}
SIGNAL_CATEGORIES = {
    "sequence": ("SENSORY_OVERLOAD", "WORKING_MEMORY"),
    "dense": ("TEXT_COMPREHENSION", "ATTENTION_REGULATION"),
    "statement": ("TEXT_COMPREHENSION",),
    "fractions": ("PREREQUISITE_GAP",),
    "exercises": ("SENSORY_OVERLOAD",),
    "pairs": ("SENSORY_OVERLOAD",),
}
RULE_REASON = {
    "NO_INTERNET_APPS": "a sala não tem internet",
    "NO_PROJECTOR_VISUAL": "a sala não tem projetor",
    "NO_INDIVIDUAL_DEVICES": "não há dispositivos individuais para os alunos",
    "NO_PRINT_WITHOUT_HANDOUTS": "não há material impresso disponível",
    "NO_AUDIO_WITHOUT_SYSTEM": "não há sistema de som",
    "NO_WHITEBOARD": "não há quadro disponível",
    "NO_LONG_1ON1": "turma grande sem assistente não comporta atendimento individual longo",
    "QUIET_ROOM_REQUIRED": "ruído alto e nenhuma sala de apoio declarada",
}
MATERIAL_RULES = (
    "NO_INDIVIDUAL_DEVICES",
    "NO_INTERNET_APPS",
    "NO_PROJECTOR_VISUAL",
    "NO_AUDIO_WITHOUT_SYSTEM",
)


def signals(page):
    """Armadilhas pedagógicas detectáveis no texto de uma página."""
    raw = page["sanitized_text"]
    text = fold(raw)
    numbered = len(re.findall(r"(?:^|\s)\d{1,2}\)", text))
    dense = page["has_dense_text"]
    double = bool(
        re.search(r"\bnao\b[^.?!]{0,40}\b(?:deixar de|nao|nenhum\w*|nunca|jamais)\b", text)
    )
    question = (
        "?" in raw
        and page["word_count"] >= 18
        and re.search(r"\b(?:problema|enunciado|quant[oa]s?|qual|quais)\b", text)
    )
    return {
        "numbered": numbered,
        "double_negation": double,
        "sequence": not dense and numbered < 2 and len(STEP.findall(text)) >= 3,
        "dense": dense,
        "statement": not dense and (double or bool(question)),
        "fractions": bool(re.search(r"\d\s*/\s*\d|[x)]\s*/\s*\d|\bfrac", text)),
        "exercises": numbered >= 5,
        "pairs": bool(re.search(r"\b(?:duplas?|trios?|grupos?)\b", text)),
        "challenge": "desafio" in text,
    }


def frictions(student, page, ctx):
    """Pares (sinal, ponto de atrito) que este perfil vive nesta página, do mais grave ao menos."""
    sig = signals(page)
    patterns = student.gap_map.error_patterns
    words = fold(
        " ".join(
            [student.cognitive_profile, student.teacher_observations, *student.sensory_triggers]
        )
    )
    found = []

    def cue(*values):
        return any(value in words for value in values)

    def topic(kinds, *values):
        return next(
            (
                p
                for p in patterns
                if p.barrier_type in kinds and any(v in fold(p.topic) for v in values)
            ),
            None,
        )

    def add(signal, category, severity, why, quote, pattern=None):
        # Evidência ou silêncio: sem padrão da prova, a confiança fica abaixo de 0,6.
        evidence, confidence = None, 0.55
        if pattern:
            evidence = next(
                (e for e in pattern.evidence if e.source == "exam"), pattern.evidence[0]
            )
            confidence = pattern.confidence
        found.append(
            (
                signal,
                PageFrictionPoint(
                    page_index=page["page_index"],
                    severity=severity,
                    barrier_category=category,
                    why_it_breaks=why,
                    linked_exam_evidence=evidence,
                    internal_monologue_quote=quote,
                    confidence=confidence,
                ),
            )
        )

    def level(pattern, blocker=True):
        return "BLOCKER" if blocker and pattern and pattern.severity == "HIGH" else "FRICTION"

    if sig["sequence"]:
        pattern = topic(("SENSORY_OVERLOAD", "WORKING_MEMORY"), "instruc", "etapas", "sequenc")
        if pattern or cue("instruc", "previsib", "implicit", "mudanca brusca"):
            add(
                "sequence",
                pattern.barrier_type if pattern else "WORKING_MEMORY",
                level(pattern),
                "Várias instruções na mesma frase, sem ordem numerada.",
                "São muitas instruções de uma vez e eu não sei qual vem primeiro.",
                pattern,
            )
    if sig["dense"]:
        pattern = topic(
            ("TEXT_COMPREHENSION", "ATTENTION_REGULATION", "WORKING_MEMORY"),
            "dens", "bloco", "texto longo", "leitura",
        )
        if pattern or cue("dens", "bloco", "texto longo", "excesso de texto", "sem pausa"):
            attention = cue("tdah", "atencao", "foco")
            add(
                "dense",
                pattern.barrier_type if pattern else
                "ATTENTION_REGULATION" if attention else "TEXT_COMPREHENSION",
                level(pattern),
                f"Bloco de {page['word_count']} palavras sem quebra visual nem destaque.",
                "Depois de umas quatro linhas eu já perdi o fio da explicação."
                if attention
                else "O texto é um bloco só; eu me perco antes de chegar ao fim.",
                pattern,
            )
    if sig["statement"]:
        kinds = ("TEXT_COMPREHENSION",)
        pattern = topic(kinds, "enunciad", "negac", "problema", "interpret") or next(
            (p for p in patterns if p.barrier_type in kinds), None
        )
        if pattern:
            double = sig["double_negation"]
            literal = double and (cue("literal") or "negac" in fold(pattern.topic))
            add(
                "statement",
                "TEXT_COMPREHENSION",
                level(pattern),
                "Enunciado longo com dupla negação, sem tradução para a conta."
                if double
                else "Enunciado longo, sem tradução para a conta.",
                "Quando a frase tem dois “não”, eu leio ao pé da letra e não sei o que vale."
                if literal
                else "Eu sei fazer a conta, mas não entendi o que o problema está pedindo.",
                pattern,
            )
    if sig["fractions"]:
        kinds = ("PREREQUISITE_GAP",)
        pattern = topic(kinds, "frac") or next(
            (p for p in patterns if p.barrier_type in kinds), None
        )
        if pattern or cue("frac"):
            partial = sig["exercises"]
            add(
                "fractions",
                "PREREQUISITE_GAP",
                level(pattern, blocker=not partial),
                "Parte dos exercícios traz fração sem revisão do pré-requisito."
                if partial
                else "Fração dentro da equação, sem revisão do pré-requisito.",
                "Os itens com fração eu pulo; os outros eu consigo fazer."
                if partial
                else "Apareceu fração dentro da equação e eu não sei qual conta fazer primeiro.",
                pattern,
            )
    if sig["exercises"]:
        pattern = topic(("SENSORY_OVERLOAD", "TEXT_COMPREHENSION"), "fonte", "letra", "visual")
        if pattern or cue("fonte pequena", "letra pequena", "poluicao visual"):
            add(
                "exercises",
                pattern.barrier_type if pattern else "SENSORY_OVERLOAD",
                "FRICTION",
                f"{sig['numbered']} exercícios juntos em letra pequena.",
                "São muitos itens juntos em letra pequena; as linhas se misturam para mim.",
                pattern,
            )
    if sig["pairs"] and ctx.noise_level != "low" and cue("ruido", "barulho"):
        high = ctx.noise_level == "high"
        add(
            "pairs",
            "SENSORY_OVERLOAD",
            "BLOCKER" if high and cue("hipersensib", "ruido alto") else "FRICTION",
            f"Trabalho em grupo em sala de {ctx.student_count} alunos com ruído "
            f"{'alto' if high else 'moderado'}.",
            "Com todo mundo falando ao mesmo tempo, o barulho não me deixa pensar.",
            topic(("SENSORY_OVERLOAD",), "ruido", "barulho", "sensorial"),
        )
    found.sort(key=lambda item: item[1].severity != "BLOCKER")
    return found[:2]


def student_feedback(payload):
    student = StudentProfile.model_validate(payload["student"])
    ctx = ClassroomContext.model_validate(payload["classroom"])
    points = [
        point for page in payload["pages"] for _, point in frictions(student, page, ctx)
    ]
    severities = {p.severity for p in points}
    return StudentSimulationFeedback(
        student_id=student.id,
        pseudonym=student.pseudonym,
        cognitive_profile=student.cognitive_profile,
        overall_risk="HIGH"
        if "BLOCKER" in severities
        else "MEDIUM"
        if severities
        else "LOW",
        friction_points=points,
        latency_ms=0,
    )


def page_load(page):
    """Minutos de aula que a página consome antes dos fatores da sala."""
    sig = signals(page)
    return (
        3
        + page["word_count"] / 40
        + 0.9 * sig["numbered"]
        + 2 * sig["fractions"]
        + 2 * sig["statement"]
        + 3 * sig["challenge"]
        + 1.5 * sig["pairs"]
    )


def class_feedback(payload):
    ctx = ClassroomContext.model_validate(payload["classroom"])
    pages = payload["pages"]
    # Chamada, cópia e transições pesam mais em turma cheia, barulhenta e sem projeção.
    factor = (1 + max(0, ctx.student_count - 25) / 100) * NOISE[ctx.noise_level.value]
    if "projector" not in ctx.available_resources:
        factor *= 1.05
    loads = [page_load(p) * factor for p in pages]
    pace = round(sum(loads))
    risks, bottlenecks, elapsed = [], [], 0.0
    for page, load in zip(pages, loads):
        sig, idx = signals(page), page["page_index"]
        elapsed += load
        if sig["dense"]:
            risks.append(idx)
            bottlenecks.append(
                f"Página {idx}: bloco de {page['word_count']} palavras sem pausa tende a dispersar a turma."
            )
        if sig["exercises"]:
            risks.append(idx)
            bottlenecks.append(
                f"Página {idx}: {sig['numbered']} exercícios seguidos concentram o tempo de "
                f"prática de {ctx.student_count} alunos."
            )
        if elapsed > ctx.duration_minutes and idx not in risks:
            risks.append(idx)
    if pace > ctx.duration_minutes:
        bottlenecks.append(
            f"Ritmo estimado de {pace} min para {ctx.duration_minutes} min de aula: "
            "o fechamento fica sem tempo."
        )
    text = fold(" ".join(p["sanitized_text"] for p in pages))
    if re.search(r"equac\w+", text):
        bncc = (
            "Álgebra, equações do 1º grau: habilidades de referência EF07MA18 e EF08MA07 "
            "da BNCC. Confira o código no plano de curso."
        )
    else:
        bncc = "O texto não permite inferir a habilidade da BNCC. Informe o código no planejamento."
    return ClassAgentFeedback(
        bncc_alignment_notes=bncc,
        estimated_pace_minutes=pace,
        collective_bottlenecks=bottlenecks,
        pages_at_risk=sorted(set(risks)),
        latency_ms=0,
    )


@dataclass(frozen=True)
class Idea:
    title: str
    instruction: str
    summary: str
    success: str
    fallback: str
    resources: tuple[str, ...] = ()
    prep: int = 0
    veto_only: bool = False


def ideas(success, fallback, *rows):
    return tuple(
        Idea(title, instruction, summary, success, fallback, tuple(resources), prep, veto)
        for title, instruction, summary, resources, prep, veto in rows
    )


# Cada lista vai da ideia mais equipada à que não exige recurso algum da sala.
CATALOG = {
    "sequence": ideas(
        "O aluno diz qual é o próximo passo sem perguntar de novo.",
        "Dite os passos numerados e peça que anotem no caderno.",
        (
            "Agenda visual em tablet para cada aluno",
            "Envie a sequência da atividade para o tablet de cada aluno e peça que marquem "
            "cada etapa concluída.",
            "use a agenda visual nos tablets",
            ["individual_tablets"], 5, False,
        ),
        (
            "Roteiro da atividade no projetor",
            "Projete um único slide com os passos numerados (1, 2, 3) e deixe-o visível "
            "enquanto a turma trabalha. Aponte o passo atual a cada transição.",
            "deixe o roteiro numerado visível no projetor",
            ["projector"], 5, False,
        ),
        (
            "Roteiro numerado no quadro",
            "Antes de mostrar a página, escreva no canto do quadro os passos numerados "
            "(1, 2, 3). Marque cada passo concluído e avise antes de trocar de etapa.",
            "comece pelo roteiro numerado no quadro",
            ["whiteboard"], 0, False,
        ),
        (
            "Roteiro numerado em voz alta",
            "Diga os passos um a um, contando nos dedos (1, 2, 3), e peça que todos anotem "
            "a sequência no caderno antes de começar. Avise antes de trocar de etapa.",
            "dite o roteiro numerado antes de começar",
            [], 0, False,
        ),
    ),
    "dense": ideas(
        "O aluno reconta a ideia central com as próprias palavras.",
        "Leia em 3 partes, com pausa para uma frase-síntese falada.",
        (
            "Leitor digital com áudio individual",
            "Disponibilize o texto em leitor digital com áudio individual para quem "
            "precisa ouvir no próprio ritmo.",
            "ofereça o texto em leitor digital",
            ["individual_tablets"], 10, False,
        ),
        (
            "Vídeo curto no lugar do bloco de texto",
            "Troque a leitura por um vídeo de 2 minutos da internet, exibido no projetor, "
            "e retome com 3 perguntas para a turma.",
            "troque a leitura por um vídeo curto no projetor",
            ["projector", "internet"], 10, False,
        ),
        (
            "Texto em tópicos no projetor",
            "Projete o bloco reescrito em 3 tópicos curtos, com as palavras-chave "
            "destacadas, e revele um tópico por vez.",
            "mostre o texto em 3 tópicos no projetor",
            ["projector"], 10, False,
        ),
        (
            "Folha-resumo em 3 tópicos",
            "Entregue uma folha impressa com o bloco reescrito em 3 tópicos curtos e "
            "palavras-chave em negrito. A turma lê um tópico por vez.",
            "entregue a folha-resumo impressa em 3 tópicos",
            ["printed_handouts"], 10, False,
        ),
        (
            "Leitura fatiada com esquema no quadro",
            "Leia o bloco em 3 partes. A cada parte, escreva no quadro uma frase-síntese "
            "e uma palavra-chave antes de seguir.",
            "leia em 3 partes com frase-síntese no quadro",
            ["whiteboard"], 0, False,
        ),
        (
            "Leitura fatiada em voz alta",
            "Leia o bloco em 3 partes. A cada parte, peça a um aluno que diga a ideia "
            "principal em uma frase antes de seguir.",
            "leia em 3 partes com frase-síntese falada",
            [], 0, False,
        ),
    ),
    "statement": ideas(
        "O aluno escreve a expressão antes de tentar calcular.",
        "Leia frase a frase e pergunte o que cada uma vira na conta.",
        (
            "Quiz online de interpretação",
            "Aplique um quiz online de interpretação para cada aluno responder no celular.",
            "aplique um quiz online de interpretação",
            ["internet", "individual_tablets"], 15, False,
        ),
        (
            "Enunciado reescrito no projetor",
            "Projete o enunciado em frases curtas, uma por linha, trocando a negação por "
            "uma pergunta direta. Monte a expressão com a turma, parte por parte.",
            "reescreva o enunciado em frases curtas no projetor",
            ["projector"], 5, False,
        ),
        (
            "Tradução do enunciado no quadro",
            "Reescreva o enunciado no quadro em frases curtas, uma por linha, trocando a "
            "negação por uma pergunta direta. Monte a expressão com a turma, parte por parte.",
            "traduza o enunciado em frases curtas no quadro",
            ["whiteboard"], 0, False,
        ),
        (
            "Tradução do enunciado em voz alta",
            "Leia o enunciado frase a frase. Depois de cada frase, pergunte o que ela vira "
            "na conta e só então siga para a próxima.",
            "traduza o enunciado frase a frase em voz alta",
            [], 0, False,
        ),
    ),
    "fractions": ideas(
        "O aluno resolve sozinho uma equação simples com fração.",
        "Resolva em voz alta um exemplo mais simples antes do exemplo da página.",
        (
            "Atendimento individual de 10 min para revisar frações",
            "Enquanto a turma resolve o exemplo, faça um atendimento individual de 10 min "
            "revisando frações com o aluno.",
            "faça um atendimento individual de 10 min sobre frações",
            [], 0, False,
        ),
        (
            "Exemplo-espelho no quadro",
            "Antes do exemplo da página, resolva no quadro uma equação mais simples com "
            "fração (como x/2 = 5), nomeando cada passo. Só então apresente o exemplo completo.",
            "resolva antes um exemplo-espelho no quadro",
            ["whiteboard"], 0, False,
        ),
        (
            "Ficha de revisão de frações",
            "Entregue uma ficha impressa com 3 frações resolvidas passo a passo e 1 para "
            "completar antes do exemplo da página.",
            "entregue a ficha impressa de revisão de frações",
            ["printed_handouts"], 10, False,
        ),
        (
            "Exemplo-espelho ditado",
            "Antes do exemplo da página, dite uma equação mais simples com fração "
            "(como x/2 = 5) e resolva em voz alta, nomeando cada passo.",
            "resolva antes um exemplo-espelho em voz alta",
            [], 0, False,
        ),
    ),
    "exercises": ideas(
        "O aluno conclui o primeiro bloco sem pular itens.",
        "Dite os exercícios em dois blocos, um item por vez.",
        (
            "Lista adaptativa em aplicativo",
            "Use um aplicativo de exercícios adaptativos para cada aluno praticar no "
            "próprio ritmo.",
            "use um aplicativo de exercícios adaptativos",
            ["internet", "individual_tablets"], 15, False,
        ),
        (
            "Lista em fonte ampliada",
            "Entregue a lista impressa em fonte ampliada, com metade dos exercícios por "
            "folha e espaço para o cálculo.",
            "entregue a lista impressa em fonte ampliada",
            ["printed_handouts"], 10, False,
        ),
        (
            "Exercícios em dois blocos no quadro",
            "Copie no quadro só a primeira metade dos exercícios, em letra grande. Libere "
            "a segunda metade quando a maioria terminar.",
            "divida os exercícios em dois blocos no quadro",
            ["whiteboard"], 0, False,
        ),
        (
            "Exercícios ditados em dois blocos",
            "Dite a primeira metade dos exercícios, um por vez. Libere a segunda metade "
            "quando a maioria terminar.",
            "dite os exercícios em dois blocos",
            [], 0, False,
        ),
    ),
    "pairs": ideas(
        "O aluno permanece na dupla e registra pelo menos uma resposta.",
        "Permita que o aluno faça a etapa sozinho na carteira e compare a resposta ao final.",
        (
            "Retirar o aluno para uma sala silenciosa",
            "Leve o aluno para uma sala silenciosa durante o trabalho em grupo.",
            "retire o aluno para uma sala silenciosa",
            [], 0, True,
        ),
        (
            "Duplas fixas com papéis e sinal de volume",
            "Defina as duplas antes da atividade e dê papéis (quem lê, quem registra). "
            "Combine um sinal de mão para baixar o volume e posicione o aluno com um "
            "colega de fala calma, longe da porta.",
            "forme duplas fixas com papéis e sinal de volume",
            [], 0, False,
        ),
    ),
    "device": ideas(
        "Cada dupla explica um exemplo sem depender do recurso ausente.",
        "Dite 3 exemplos prontos e peça que cada dupla explique um.",
        (
            "Pesquisa guiada com a turma",
            "Faça a pesquisa junto com a turma, exibindo a busca na internet pelo projetor. "
            "Os alunos ditam os termos e escolhem 2 exemplos para registrar.",
            "faça a pesquisa com a turma pelo projetor",
            ["projector", "internet"], 5, False,
        ),
        (
            "Banco de exemplos impresso",
            "Troque a etapa que depende do recurso ausente por uma folha impressa com 6 "
            "exemplos prontos. Cada dupla escolhe 2 e explica à turma.",
            "troque a pesquisa por um banco de exemplos impresso",
            ["printed_handouts"], 10, False,
        ),
        (
            "Banco de exemplos no quadro",
            "Troque a etapa que depende do recurso ausente por 4 exemplos prontos escritos "
            "no quadro. Cada dupla escolhe 1 e explica à turma.",
            "troque a pesquisa por exemplos prontos no quadro",
            ["whiteboard"], 0, False,
        ),
        (
            "Banco de exemplos ditado",
            "Troque a etapa que depende do recurso ausente por exemplos prontos ditados "
            "por você. Cada dupla escolhe 1 e explica à turma.",
            "troque a pesquisa por exemplos ditados",
            [], 0, False,
        ),
    ),
    "practice": ideas(
        "A turma conclui a primeira metade antes do fechamento.",
        "Escolha os 3 exercícios mais representativos e deixe os demais como tarefa.",
        (
            "Prática essencial em sala",
            "Resolva em sala só a primeira metade dos exercícios. A segunda metade vira "
            "tarefa de casa, corrigida na abertura da próxima aula.",
            "faça em sala só a primeira metade dos exercícios",
            [], 0, False,
        ),
    ),
    "closing": ideas(
        "A aula termina no horário com a atividade final registrada por todos.",
        "Leia a atividade final em voz alta e combine a entrega para a próxima aula.",
        (
            "Fechamento flexível",
            "Se o relógio apertar, apresente a atividade final em 2 minutos, registre-a "
            "como tarefa e retome na abertura da próxima aula.",
            "se faltar tempo, leve a atividade final para a próxima aula",
            [], 0, False,
        ),
    ),
    "check": ideas(
        "Dois alunos explicam a ideia sem reler o material.",
        "Faça uma pergunta de sim ou não e peça que justifiquem.",
        (
            "Checagem rápida de compreensão",
            "Antes de avançar, peça a dois alunos que expliquem a ideia da página com as "
            "próprias palavras.",
            "confira a compreensão com dois alunos antes de avançar",
            [], 0, False,
        ),
    ),
}


def idea_rules(idea, ctx, rules):
    text = " ".join((idea.title, idea.instruction, idea.summary, idea.success, idea.fallback))
    broken = broken_rules(text, rules)
    for resource in idea.resources:
        if resource not in ctx.available_resources:
            broken.append(RESOURCE_RULE[resource][0])
    return broken


def choose(signal, ctx, rules):
    """Primeira ideia que a sala comporta e a ideia preferida que foi vetada, se houver."""
    vetoed = None
    for idea in CATALOG[signal]:
        broken = idea_rules(idea, ctx, rules)
        if broken:
            vetoed = vetoed or (idea, broken[0])
        elif not idea.veto_only:
            return idea, vetoed
    raise ValueError(f"catálogo sem ideia universal para {signal}")


def allocate(weights, total):
    """Minutos inteiros proporcionais aos pesos, somando exatamente o total."""
    scale = total / sum(weights)
    shares = [w * scale for w in weights]
    minutes = [int(s) for s in shares]
    order = sorted(range(len(shares)), key=lambda i: shares[i] - minutes[i], reverse=True)
    for i in order[: total - sum(minutes)]:
        minutes[i] += 1
    return minutes


def excerpt(page):
    text = " ".join(page["sanitized_text"].split())
    if injection_signal(text):
        # Instruções do documento não são propagadas para os campos de decisão.
        return None
    return text[:140] + ("…" if len(text) > 140 else "")


def judge(payload):
    ctx = ClassroomContext.model_validate(payload["classroom"])
    rules = derive_rules(ctx)
    pages = payload["lesson"]["pages"]
    feedback = payload["parallel_feedback"]
    profiles = {s["id"]: StudentProfile.model_validate(s) for s in payload["students"]}
    klass = feedback.get("class") or {}
    pace = klass.get("estimated_pace_minutes")
    overflow = pace is not None and pace > ctx.duration_minutes
    class_risk = set(klass.get("pages_at_risk", []))
    resource_rules = {k: v for k, v in rules.items() if k in MATERIAL_RULES}

    weights = []
    for n, page in enumerate(pages):
        weight = page_load(page)
        if overflow and signals(page)["exercises"]:
            weight *= 0.6
        if overflow and n == len(pages) - 1 and len(pages) > 1:
            weight *= 0.5
        weights.append(weight)
    minutes = allocate(weights, ctx.duration_minutes)

    summaries, timeline, updates, vetoes, clock = [], [], {}, {}, 0
    for student in feedback["students"]:
        updates[student["pseudonym"]] = []

    def veto(title, rule, idx, instead):
        entry = vetoes.setdefault(title, {"rule": rule, "pages": [], "instead": instead})
        if idx not in entry["pages"]:
            entry["pages"].append(idx)

    for n, page in enumerate(pages):
        idx, sig = page["page_index"], signals(page)
        affected, severity = {}, {}
        for student in feedback["students"]:
            points = [p for p in student["friction_points"] if p["page_index"] == idx]
            if not points:
                continue
            name = student["pseudonym"]
            severity[name] = (
                "BLOCKER" if any(p["severity"] == "BLOCKER" for p in points) else "FRICTION"
            )
            profile = profiles.get(student["student_id"])
            own = [s for s, _ in frictions(profile, page, ctx)] if profile else []
            for point in points:
                # Na reavaliação rápida a sala mudou: recai na categoria relatada.
                matches = [
                    s for s in own if point["barrier_category"] in SIGNAL_CATEGORIES[s]
                ] or [
                    s
                    for s in SIGNAL_ORDER
                    if sig[s] and point["barrier_category"] in SIGNAL_CATEGORIES[s]
                ]
                for signal in matches[:1]:
                    affected.setdefault(signal, []).append((name, point))

        def blocks(signal):
            return any(p["severity"] == "BLOCKER" for _, p in affected[signal])

        demands = broken_rules(page["sanitized_text"], resource_rules)
        wanted = ["device"] if demands else []
        wanted += sorted(
            (s for s in SIGNAL_ORDER if s in affected), key=lambda s: not blocks(s)
        )
        if overflow and sig["exercises"]:
            wanted.append("practice")
        if overflow and n == len(pages) - 1 and len(pages) > 1:
            wanted.append("closing")
        if idx in class_risk:
            wanted += [s for s in ("dense", "exercises") if sig[s] and s not in wanted]
        if not wanted:
            wanted = ["check"]
        wanted = wanted[:5]

        actions, phrases, titles = [], [], []
        for signal in wanted:
            idea, vetoed = choose(signal, ctx, rules)
            # No pedido do próprio material, o veto registrado é o do pedido.
            if vetoed and signal != "device":
                veto(vetoed[0].title, vetoed[1], idx, idea.title)
            targets = sorted({name for name, _ in affected.get(signal, [])})
            blocking = any(severity[name] == "BLOCKER" for name in targets)
            actions.append(
                MicroAdaptation(
                    id=f"ma_{idx}_{len(actions) + 1}",
                    page_index=idx,
                    target_pseudonyms=targets or ["TURMA"],
                    action_title=idea.title,
                    concrete_instruction=idea.instruction,
                    uses_only_allowed_resources=True,
                    required_resources=list(idea.resources),
                    estimated_extra_prep_minutes=idea.prep,
                    priority="MUST"
                    if blocking or signal == "device"
                    else "NICE"
                    if signal == "check"
                    else "SHOULD",
                    success_criterion=idea.success,
                    fallback_if_unavailable=idea.fallback,
                )
            )
            phrases.append(idea.summary)
            titles.append(idea.title)
            for name, point in affected.get(signal, []):
                evidence = point.get("linked_exam_evidence") or {}
                proof = (
                    f" Evidência: {evidence['question_id']} da prova."
                    if evidence.get("source") == "exam" and evidence.get("question_id")
                    else ""
                )
                kind = "bloqueio" if point["severity"] == "BLOCKER" else "atrito"
                updates[name].append(
                    f"Página {idx} · {SIGNAL_LABEL[signal]} ({kind}). "
                    f"Nesta sala: {idea.title}.{proof}"
                )
        for rule in demands:
            veto(
                "Pedido do material por recurso ausente",
                rule,
                idx,
                next(a.action_title for a, s in zip(actions, wanted) if s == "device"),
            )

        quote = excerpt(page)
        assumptions = []
        if quote is None:
            quote = "Trecho omitido: o material traz texto com formato de instrução."
            assumptions.append(
                "O texto desta página tem formato de instrução e foi tratado apenas como dado."
            )
        if demands:
            assumptions.append(
                "A etapa do material que depende de recurso ausente foi substituída, não ignorada."
            )
        if not severity:
            assumptions.append(
                "Nenhum aluno simulado relatou atrito aqui; a adaptação é preventiva para a turma."
            )
        blocked = sorted(severity, key=lambda name: (severity[name] != "BLOCKER", name))
        risk = (
            "HIGH"
            if "BLOCKER" in severity.values()
            else "MEDIUM"
            if severity or demands or idx in class_risk
            else "LOW"
        )
        plan = "; ".join(phrases)
        summaries.append(
            PageJudgeSummary(
                page_index=idx,
                original_excerpt=quote,
                risk_level=risk,
                blocked_students=blocked,
                adapted_plan_for_page=(
                    f"Reserve {minutes[n]} min. "
                    if minutes[n]
                    else "Não cabe nesta aula: leve esta página para a próxima. "
                )
                + f"{plan[0].upper()}{plan[1:]}.",
                micro_adaptations=actions,
                assumptions=assumptions,
            )
        )
        timeline.append(
            f"{clock:02d}–{clock + minutes[n]:02d} min · Página {idx}: {'; '.join(titles)}."
        )
        clock += minutes[n]

    if pace is not None:
        timeline.append(
            f"Ritmo estimado pelo Agente Turma: {pace} min para {ctx.duration_minutes} min de aula."
            + (" Prática enxugada e fechamento flexível para caber no tempo." * overflow)
        )
    rejected = []
    for title, entry in vetoes.items():
        where = "Páginas " if len(entry["pages"]) > 1 else "Página "
        where += ", ".join(map(str, entry["pages"]))
        reason = RULE_REASON.get(entry["rule"], "incompatível com esta sala")
        rejected.append(
            f"{where} · {title}: vetado por {entry['rule']} ({reason}). "
            f"No lugar: {entry['instead']}."
        )
    for name, lines in updates.items():
        if not lines:
            lines.append("Nenhum atrito previsto nesta aula. Manter a observação em sala.")
    return JudgeSynthesisOutput(
        simulation_id=payload["id"],
        classroom_context_id=ctx.id,
        context_fingerprint=ctx.constraint_fingerprint(),
        hard_constraints_applied=list(rules),
        rejected_utopian_ideas=rejected[:10],
        consolidated_lesson_plan="\n".join(timeline),
        plan_total_minutes=sum(minutes),
        page_by_page_plan=summaries,
        living_pei_updates=updates,
        reused_parallel_feedback=payload["reused_parallel_feedback"],
        telemetry=payload["telemetry"],
    )
