"""Motor espacial determinístico (sem LLM): grade, contagem real de cadeiras e índice de atrito."""

import math
from collections import deque
from dataclasses import dataclass

from .schemas import (
    ANCORA,
    Estrutura,
    Faixa,
    Grade,
    MapaEspacialSala,
    Movimento,
    MovimentoDescartado,
    MovimentoLLM,
    Nivel,
    PerfilAluno,
    Pesos,
    Pos,
    SalaConfirmada,
    VetorPercepcao,
)

INTENSIDADE_RUIDO = {"baixo": 0.35, "medio": 0.65, "alto": 0.95}
DECAIMENTO_RUIDO = 0.4
RUIDO_BASE = {"baixo": 0.0, "medio": 0.05, "alto": 0.10}
PESO_QUADRO = 55
PESO_RUIDO = 55
BONUS_ANCORA = 20
LIMITE_VIAVEL = 30
LIMITE_ATENCAO = 60
FORMULA = (
    "atrito = clamp(0, 100, dist_quadro × visao × 55 + exposicao_ruido × sens_ruido × 55 "
    "− 20 se o colega-âncora está numa das 8 carteiras vizinhas); "
    "faixas: viável 0–30, atenção 31–60, crítico > 60"
)
ABREV = {
    "quadro": "QDR",
    "janela": "JAN",
    "porta": "POR",
    "ventilador": "VEN",
    "ar_condicionado": "ARC",
    "mesa_professor": "MES",
    "projetor": "PRJ",
    "outro": "OUT",
}

Layout = dict[str, Pos]


def celulas(grade: Grade) -> list[Pos]:
    return [Pos(col=c, fila=f) for f in range(grade.filas) for c in range(grade.cols)]


def reconciliar_cadeiras_grade(
    total_cadeiras: int,
    grade: Grade,
    celulas_sem_carteira: list[Pos],
    ocupadas: set[Pos] | None = None,
) -> tuple[Grade, list[Pos], int]:
    """Garante coerência entre `total_cadeiras`, `grade` e posições sem carteira."""
    ocupadas = ocupadas or set()
    cols, filas = grade.cols, grade.filas
    if cols * filas < total_cadeiras:
        filas_nec = math.ceil(total_cadeiras / cols)
        if filas_nec <= 12:
            filas = max(2, filas_nec)
        else:
            filas = 12
            cols = min(12, max(2, math.ceil(total_cadeiras / filas)))
    nova_grade = Grade(cols=cols, filas=filas)
    bloqueadas = [
        p
        for p in dict.fromkeys(celulas_sem_carteira)
        if nova_grade.contem(p) and p not in ocupadas
    ]
    excesso = (nova_grade.cols * nova_grade.filas - len(bloqueadas)) - total_cadeiras
    if excesso > 0:
        ja = set(bloqueadas) | ocupadas
        # Marca as últimas carteiras da última fileira como vazias quando sobram slots na grade.
        for f in range(nova_grade.filas - 1, -1, -1):
            for c in range(nova_grade.cols - 1, -1, -1):
                if excesso <= 0:
                    break
                candidato = Pos(col=c, fila=f)
                if candidato not in ja:
                    bloqueadas.append(candidato)
                    ja.add(candidato)
                    excesso -= 1
    elif excesso < 0:
        # Remove bloqueios do início até atingir o número de cadeiras confirmado.
        bloqueadas = bloqueadas[: max(0, len(bloqueadas) + excesso)]
    disponiveis = nova_grade.cols * nova_grade.filas - len(bloqueadas)
    return nova_grade, bloqueadas, disponiveis


def _tercos(n: int, trecho: str) -> range:
    if trecho == "inteiro":
        return range(n)
    a, b = int(n / 3 + 0.5), int(2 * n / 3 + 0.5)
    faixa_idx = {"inicio": range(a), "meio": range(a, b), "fim": range(b, n)}[trecho]
    return faixa_idx or range(n // 2, n // 2 + 1)


def celulas_da_estrutura(grade: Grade, e: Estrutura) -> list[Pos]:
    if e.parede in ("frente", "fundo"):
        fila = 0 if e.parede == "frente" else grade.filas - 1
        return [Pos(col=c, fila=fila) for c in _tercos(grade.cols, e.trecho)]
    col = 0 if e.parede == "esquerda" else grade.cols - 1
    return [Pos(col=col, fila=f) for f in _tercos(grade.filas, e.trecho)]


def distancia(a: Pos, b: Pos) -> int:
    return max(abs(a.col - b.col), abs(a.fila - b.fila))


def rotulo_estrutura(e: Estrutura) -> str:
    return f"{e.tipo} ({e.descricao})" if e.descricao else e.tipo


def rotulo_curto(agente_id: str) -> str:
    if agente_id == ANCORA:
        return "AN"
    digitos = "".join(ch for ch in agente_id if ch.isdigit())
    return f"A{int(digitos)}" if digitos else agente_id[:3]


@dataclass(frozen=True)
class Campos:
    dist_quadro: dict[Pos, float]
    exposicao_ruido: dict[Pos, float]
    fonte_ruido: dict[Pos, str]
    dist_porta: dict[Pos, float]
    acessivel: dict[Pos, bool]


def _dist_normalizada(grade: Grade, alvos: list[Pos]) -> dict[Pos, float]:
    todas = celulas(grade)
    if not alvos:
        return {p: 1.0 for p in todas}
    d = {p: min(distancia(p, a) for a in alvos) for p in todas}
    maior = max(d.values()) or 1
    return {p: round(v / maior, 2) for p, v in d.items()}


def _alcancaveis(grade: Grade, inicio: list[Pos], bloqueadas: set[Pos]) -> set[Pos]:
    fila = deque(p for p in inicio if p not in bloqueadas)
    vistos = set(fila)
    while fila:
        p = fila.popleft()
        for dc, df in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c, f = p.col + dc, p.fila + df
            if 0 <= c < grade.cols and 0 <= f < grade.filas:
                q = Pos(col=c, fila=f)
                if q not in vistos and q not in bloqueadas:
                    vistos.add(q)
                    fila.append(q)
    return vistos


def calcular_campos(sala: SalaConfirmada, nivel_ruido_base: Nivel = "baixo") -> Campos:
    g = sala.grade
    todas = celulas(g)
    quadro = [
        c
        for e in sala.estruturas
        if e.tipo == "quadro"
        for c in celulas_da_estrutura(g, e)
    ] or [Pos(col=c, fila=0) for c in range(g.cols)]
    portas = [
        c
        for e in sala.estruturas
        if e.tipo == "porta"
        for c in celulas_da_estrutura(g, e)
    ]
    fontes = [(e, celulas_da_estrutura(g, e)) for e in sala.estruturas if e.ruido]
    base = RUIDO_BASE[nivel_ruido_base]
    ruido, fonte = {}, {}
    for p in todas:
        maior, nome = 0.0, ""
        for e, cs in fontes:
            if e.ruido is None:
                continue
            v = INTENSIDADE_RUIDO[e.ruido] - DECAIMENTO_RUIDO * min(
                distancia(p, c) for c in cs
            )
            if v > maior:
                maior, nome = v, rotulo_estrutura(e)
        ruido[p], fonte[p] = round(min(1.0, base + maior), 2), nome
    bloqueadas = set(sala.celulas_bloqueadas)
    alcance = _alcancaveis(g, portas, bloqueadas) if portas else set(todas) - bloqueadas
    acessivel = {
        p: p in alcance and (p.col in (0, g.cols - 1) or p.fila in (0, g.filas - 1))
        for p in todas
    }
    return Campos(
        _dist_normalizada(g, quadro),
        ruido,
        fonte,
        _dist_normalizada(g, portas),
        acessivel,
    )


def exportar_mapa(sala: SalaConfirmada, campos: Campos) -> MapaEspacialSala:
    g = sala.grade
    return MapaEspacialSala(
        dist_quadro=[
            [campos.dist_quadro[Pos(col=c, fila=f)] for c in range(g.cols)]
            for f in range(g.filas)
        ],
        exposicao_ruido=[
            [campos.exposicao_ruido[Pos(col=c, fila=f)] for c in range(g.cols)]
            for f in range(g.filas)
        ],
        acessivel=[
            [campos.acessivel[Pos(col=c, fila=f)] for c in range(g.cols)]
            for f in range(g.filas)
        ],
        cadeiras_disponiveis=g.cols * g.filas - len(sala.celulas_bloqueadas),
        formula_atrito=FORMULA,
    )


def faixa(valor: int) -> Faixa:
    return (
        "viavel"
        if valor <= LIMITE_VIAVEL
        else "atencao"
        if valor <= LIMITE_ATENCAO
        else "critico"
    )


def atrito(
    campos: Campos, p: Pos, pesos: Pesos, ancora: Pos | None
) -> tuple[int, bool]:
    adjacente = ancora is not None and distancia(p, ancora) == 1
    bruto = (
        campos.dist_quadro[p] * pesos.visao * PESO_QUADRO
        + campos.exposicao_ruido[p] * pesos.sens_ruido * PESO_RUIDO
        - (BONUS_ANCORA if adjacente else 0)
    )
    return int(min(100.0, max(0.0, bruto)) + 0.5), adjacente


def vetor(
    perfil: PerfilAluno, p: Pos, campos: Campos, ancora: Pos | None
) -> VetorPercepcao:
    valor, adjacente = atrito(campos, p, perfil.pesos_espaciais, ancora)
    fatores = []
    if campos.exposicao_ruido[p] >= 0.5:
        fatores.append(f"exposto ao ruído: {campos.fonte_ruido[p]}")
    if campos.dist_quadro[p] >= 0.5:
        fatores.append(f"{p.fila + 1}ª fileira, longe do quadro")
    elif p.fila == 0:
        fatores.append("primeira fileira")
    fatores.append(
        "colega-âncora ao lado" if adjacente else "sem colega-âncora ao lado"
    )
    if perfil.requisitos_espaciais.cadeira_rodas and not campos.acessivel[p]:
        fatores.append("carteira sem acesso para cadeira de rodas")
    return VetorPercepcao(
        agente_id=perfil.agente_id,
        posicao=p,
        dist_quadro=campos.dist_quadro[p],
        exposicao_ruido=campos.exposicao_ruido[p],
        dist_porta=campos.dist_porta[p],
        acessivel=campos.acessivel[p],
        ancora_adjacente=adjacente,
        atrito=valor,
        faixa=faixa(valor),
        fatores=fatores,
    )


def vetores(
    perfis: list[PerfilAluno], layout: Layout, campos: Campos
) -> list[VetorPercepcao]:
    return [
        vetor(p, layout[p.agente_id], campos, layout.get(ANCORA))
        for p in perfis
        if p.agente_id in layout
    ]


def resumo_atrito(vs: list[VetorPercepcao]) -> tuple[float, int]:
    if not vs:
        return 0.0, 0
    return round(sum(v.atrito for v in vs) / len(vs), 1), sum(
        v.faixa == "critico" for v in vs
    )


def render_texto(sala: SalaConfirmada, layout: Layout) -> str:
    g = sala.grade
    ocupantes = {p: rotulo_curto(i) for i, p in layout.items()}
    bloqueadas = set(sala.celulas_bloqueadas)

    def parede(nome: str, idx: int) -> str:
        n = g.filas if nome in ("esquerda", "direita") else g.cols
        return "/".join(
            ABREV[e.tipo]
            for e in sala.estruturas
            if e.parede == nome and idx in _tercos(n, e.trecho)
        )

    margem = " " * 9
    linhas = [
        margem
        + "".join(f"{parede('frente', c):^5}" for c in range(g.cols))
        + "  (frente)",
        margem + "".join(f"{'c' + str(c):^5}" for c in range(g.cols)),
    ]
    for f in range(g.filas):
        meio = "".join(
            f"{('#' if Pos(col=c, fila=f) in bloqueadas else ocupantes.get(Pos(col=c, fila=f), '.')):^5}"
            for c in range(g.cols)
        )
        linhas.append(
            f"{parede('esquerda', f):>4} f{f:<2} {meio} {parede('direita', f)}".rstrip()
        )
    linhas.append(
        margem
        + "".join(f"{parede('fundo', c):^5}" for c in range(g.cols))
        + "  (fundo)"
    )
    nomes = [f"{rotulo_curto(i)}={i}" for i in layout if i != ANCORA]
    cadeiras = g.cols * g.filas - len(bloqueadas)
    linhas.append(
        f"Legenda ({cadeiras} cadeiras disponíveis): "
        + ", ".join(
            [*nomes, "AN=colega-âncora", ".=cadeira livre", "#=sem cadeira/bloqueada"]
        )
    )
    for e in sala.estruturas:
        ruido = f", ruído {e.ruido}" if e.ruido else ""
        desc = f" — {e.descricao}" if e.descricao else ""
        linhas.append(
            f"{ABREV[e.tipo]}: {e.tipo} na parede {e.parede} (trecho {e.trecho}{ruido}){desc}"
        )
    return "\n".join(linhas)


def livres(
    sala: SalaConfirmada, layout: Layout, ignorar: set[str] = frozenset()
) -> list[Pos]:
    ocupadas = {p for i, p in layout.items() if i not in ignorar} | set(
        sala.celulas_bloqueadas
    )
    return [p for p in celulas(sala.grade) if p not in ocupadas]


def candidatos(
    perfil: PerfilAluno,
    sala: SalaConfirmada,
    campos: Campos,
    layout: Layout,
    k: int = 3,
) -> list[tuple[Pos, int]]:
    atual = layout.get(perfil.agente_id)
    opcoes = livres(sala, layout, ignorar={perfil.agente_id})
    if perfil.requisitos_espaciais.cadeira_rodas:
        opcoes = [p for p in opcoes if campos.acessivel[p]]
    ancora = layout.get(ANCORA)
    pontuados = sorted(
        (
            atrito(campos, p, perfil.pesos_espaciais, ancora)[0],
            distancia(p, atual) if atual else 0,
            p.fila,
            p.col,
            p,
        )
        for p in opcoes
    )
    return [(t[4], t[0]) for t in pontuados[:k]]


def erro_movimento(
    mv: MovimentoLLM,
    sala: SalaConfirmada,
    campos: Campos,
    perfis: dict[str, PerfilAluno],
) -> str | None:
    if mv.id != ANCORA and mv.id not in perfis:
        return f"id desconhecido: {mv.id}"
    if not sala.grade.contem(mv.para):
        return f"{mv.para} está fora da grade {sala.grade.cols}x{sala.grade.filas}"
    if mv.para in set(sala.celulas_bloqueadas):
        return f"{mv.para} não possui cadeira disponível"
    perfil = perfis.get(mv.id)
    if (
        perfil
        and perfil.requisitos_espaciais.cadeira_rodas
        and not campos.acessivel[mv.para]
    ):
        return f"{mv.para} não tem acesso para cadeira de rodas"
    return None


def _colisao(layout: Layout) -> set[str]:
    por_celula: dict[Pos, list[str]] = {}
    for i, p in layout.items():
        por_celula.setdefault(p, []).append(i)
    return next((set(ids) for ids in por_celula.values() if len(ids) > 1), set())


def aplicar_remanejamento(
    sala: SalaConfirmada,
    campos: Campos,
    layout: Layout,
    movimentos: list[MovimentoLLM],
    perfis: list[PerfilAluno],
) -> tuple[Layout, list[Movimento], list[MovimentoDescartado]]:
    por_id = {p.agente_id: p for p in perfis}
    validos: dict[str, MovimentoLLM] = {}
    descartados = []
    for mv in movimentos:
        erro = erro_movimento(mv, sala, campos, por_id) or (
            "id repetido no remanejamento" if mv.id in validos else None
        )
        if erro:
            descartados.append(MovimentoDescartado(movimento=mv, erro=erro))
        else:
            validos[mv.id] = mv
    ordem = list(validos)
    while True:
        novo = {**layout, **{i: validos[i].para for i in ordem}}
        envolvidos = _colisao(novo)
        culpado = max(
            (i for i in envolvidos if i in ordem), key=ordem.index, default=None
        )
        if culpado is None:
            break
        ordem.remove(culpado)
        outros = ", ".join(sorted(envolvidos - {culpado}))
        descartados.append(
            MovimentoDescartado(
                movimento=validos[culpado],
                erro=f"{validos[culpado].para} ficaria ocupada por {outros}",
            )
        )
    aceitos = [
        Movimento(
            id=i,
            de=layout.get(i),
            para=validos[i].para,
            motivo=validos[i].motivo,
            fala_apos=validos[i].fala_apos,
        )
        for i in ordem
        if layout.get(i) != validos[i].para
    ]
    return novo, aceitos, descartados


def reparar_criticos(
    sala: SalaConfirmada, campos: Campos, perfis: list[PerfilAluno], layout: Layout
) -> Layout:
    novo = dict(layout)
    for perfil in perfis:
        if perfil.agente_id not in novo:
            continue
        valor, _ = atrito(
            campos, novo[perfil.agente_id], perfil.pesos_espaciais, novo.get(ANCORA)
        )
        melhor = candidatos(perfil, sala, campos, novo, k=1)
        if faixa(valor) == "critico" and melhor and melhor[0][1] < valor:
            novo[perfil.agente_id] = melhor[0][0]
    return novo


def otimizar(
    sala: SalaConfirmada, campos: Campos, perfis: list[PerfilAluno], layout: Layout
) -> Layout:
    if not perfis:
        return dict(layout)
    bloqueadas = set(sala.celulas_bloqueadas)
    todas = [p for p in celulas(sala.grade) if p not in bloqueadas]
    ancora_atual = layout.get(ANCORA)
    opcoes_ancora = [ancora_atual] + (
        [p for p in todas if p != ancora_atual] if ancora_atual else []
    )
    ordem = sorted(
        perfis,
        key=lambda p: (
            -(p.pesos_espaciais.visao + p.pesos_espaciais.sens_ruido),
            p.agente_id,
        ),
    )

    def custo(perfil: PerfilAluno, p: Pos, a: Pos | None) -> int:
        return atrito(campos, p, perfil.pesos_espaciais, a)[0]

    def pode(perfil: PerfilAluno, p: Pos) -> bool:
        return campos.acessivel[p] or not perfil.requisitos_espaciais.cadeira_rodas

    melhor, melhor_nota = dict(layout), None
    for a in opcoes_ancora:
        ocupadas = {a} if a else set()
        lay: Layout = {}
        for perfil in ordem:
            atual = layout.get(perfil.agente_id)
            opcoes = [p for p in todas if p not in ocupadas and pode(perfil, p)]
            if not opcoes:
                continue
            escolha = min(
                opcoes,
                key=lambda p, pf=perfil, at=atual, anc=a: (
                    custo(pf, p, anc),
                    distancia(p, at) if at else 0,
                    p.fila,
                    p.col,
                ),
            )
            lay[perfil.agente_id] = escolha
            ocupadas.add(escolha)
        melhorou = True
        while melhorou:
            melhorou = False
            for i, x in enumerate(ordem):
                for y in ordem[i + 1 :]:
                    px, py = lay.get(x.agente_id), lay.get(y.agente_id)
                    troca = px and py and pode(x, py) and pode(y, px)
                    if troca and custo(x, py, a) + custo(y, px, a) < custo(
                        x, px, a
                    ) + custo(y, py, a):
                        lay[x.agente_id], lay[y.agente_id] = py, px
                        melhorou = True
        valores = [custo(p, lay[p.agente_id], a) for p in perfis if p.agente_id in lay]
        if not valores:
            continue
        movidos = sum(
            lay.get(p.agente_id) != layout.get(p.agente_id) for p in perfis
        ) + (a != ancora_atual)
        nota = (round(sum(valores) / len(valores), 1), max(valores), movidos)
        if melhor_nota is None or nota < melhor_nota:
            melhor, melhor_nota = {**lay, **({ANCORA: a} if a else {})}, nota
    return melhor
