from motor import classroom as cl
from motor.schemas import ANCORA, Estrutura, Grade, MovimentoLLM, Pos, SalaConfig

from .conftest import perfil


def test_formula_reproduz_o_prototipo(sala_prototipo):
    """Números da tela do protótipo: ALUNO_01 em (0,3) = 77 crítico; em (2,0) com âncora ao lado = 0."""
    campos = cl.calcular_campos(sala_prototipo)
    aluno = perfil("ALUNO_01", 0.6, 1.0)
    antes = cl.vetor(aluno, Pos(col=0, fila=3), campos, Pos(col=1, fila=1))
    assert (antes.dist_quadro, antes.exposicao_ruido, antes.ancora_adjacente) == (0.75, 0.95, False)
    assert (antes.atrito, antes.faixa) == (77, "critico")
    depois = cl.vetor(aluno, Pos(col=2, fila=0), campos, Pos(col=3, fila=0))
    assert (depois.dist_quadro, depois.exposicao_ruido, depois.ancora_adjacente) == (0.0, 0.15, True)
    assert (depois.atrito, depois.faixa) == (0, "viavel")


def test_ruido_decai_por_carteira_e_soma_ruido_base(sala_prototipo):
    campos = cl.calcular_campos(sala_prototipo)
    assert [campos.exposicao_ruido[Pos(col=c, fila=0)] for c in range(6)] == [0.95, 0.55, 0.15, 0.0, 0.0, 0.0]
    assert campos.exposicao_ruido[Pos(col=5, fila=4)] == 0.65
    assert campos.fonte_ruido[Pos(col=5, fila=4)] == "porta (corredor)"
    alto = cl.calcular_campos(sala_prototipo, "alto")
    assert alto.exposicao_ruido[Pos(col=4, fila=0)] == 0.1


def test_trechos_de_parede_em_grades_diferentes():
    g6, g5, g8 = Grade(cols=6, filas=5), Grade(cols=5, filas=4), Grade(cols=8, filas=6)
    cols = lambda g, t: [p.col for p in cl.celulas_da_estrutura(g, Estrutura(tipo="porta", parede="fundo", trecho=t))]
    assert (cols(g6, "inicio"), cols(g6, "meio"), cols(g6, "fim")) == ([0, 1], [2, 3], [4, 5])
    assert (cols(g5, "inicio"), cols(g5, "meio"), cols(g5, "fim")) == ([0, 1], [2], [3, 4])
    lateral = cl.celulas_da_estrutura(g8, Estrutura(tipo="janela", parede="direita", trecho="inicio"))
    assert {p.col for p in lateral} == {7} and [p.fila for p in lateral] == [0, 1]
    campos = cl.calcular_campos(SalaConfig(grade=g8, estruturas=[]))
    assert campos.dist_quadro[Pos(col=3, fila=0)] == 0.0 and campos.dist_quadro[Pos(col=3, fila=5)] == 1.0


def test_render_texto_mostra_ocupantes_paredes_e_legenda(sala_prototipo, layout_prototipo):
    texto = cl.render_texto(sala_prototipo, layout_prototipo)
    linha_f3 = next(linha for linha in texto.splitlines() if " f3 " in linha)
    assert linha_f3.split()[:3] == ["JAN", "f3", "A1"]
    assert "A2=ALUNO_02" in texto and "AN=colega-âncora" in texto
    assert "POR: porta na parede fundo (trecho fim, ruído medio) — corredor" in texto


def test_candidatos_ignoram_ocupadas_e_incluem_a_atual(sala_prototipo, layout_prototipo):
    campos = cl.calcular_campos(sala_prototipo)
    aluno = perfil("ALUNO_03", 1.0, 0.4)
    cands = cl.candidatos(aluno, sala_prototipo, campos, layout_prototipo, k=30)
    posicoes = [p for p, _ in cands]
    assert Pos(col=1, fila=1) not in posicoes and Pos(col=0, fila=3) not in posicoes
    assert Pos(col=3, fila=4) in posicoes
    # Empate em atrito 0 (âncora ao lado): vence a carteira mais perto da atual, a menor mudança.
    assert cands[0] == (Pos(col=2, fila=1), 0)


def test_remanejamento_aceita_troca_e_descarta_invalidos_um_a_um(sala_prototipo, layout_prototipo, personas):
    sala = sala_prototipo.model_copy(update={"celulas_bloqueadas": [Pos(col=5, fila=0)]})
    campos = cl.calcular_campos(sala)
    movimentos = [
        MovimentoLLM(id="ALUNO_01", para=Pos(col=5, fila=4), motivo="troca"),
        MovimentoLLM(id="ALUNO_02", para=Pos(col=0, fila=3), motivo="troca"),
        MovimentoLLM(id="ALUNO_03", para=Pos(col=9, fila=0), motivo="fora da grade"),
        MovimentoLLM(id=ANCORA, para=Pos(col=5, fila=0), motivo="bloqueada"),
        MovimentoLLM(id="ALUNO_99", para=Pos(col=2, fila=2), motivo="não existe"),
    ]
    novo, aceitos, descartados = cl.aplicar_remanejamento(sala, campos, layout_prototipo, movimentos, personas)
    assert novo["ALUNO_01"] == Pos(col=5, fila=4) and novo["ALUNO_02"] == Pos(col=0, fila=3)
    assert {m.id for m in aceitos} == {"ALUNO_01", "ALUNO_02"}
    assert sorted(d.movimento.id for d in descartados) == ["ALUNO_03", "ALUNO_99", ANCORA]


def test_colisao_descarta_o_movimento_mais_tardio(sala_prototipo, layout_prototipo, personas):
    campos = cl.calcular_campos(sala_prototipo)
    movimentos = [
        MovimentoLLM(id="ALUNO_01", para=Pos(col=2, fila=0), motivo="frente"),
        MovimentoLLM(id="ALUNO_03", para=Pos(col=2, fila=0), motivo="mesma carteira"),
        MovimentoLLM(id="ALUNO_02", para=Pos(col=1, fila=1), motivo="em cima da âncora"),
    ]
    novo, aceitos, descartados = cl.aplicar_remanejamento(sala_prototipo, campos, layout_prototipo, movimentos, personas)
    assert [m.id for m in aceitos] == ["ALUNO_01"]
    assert novo["ALUNO_03"] == Pos(col=3, fila=4) and novo["ALUNO_02"] == Pos(col=5, fila=4)
    assert len(set(novo.values())) == len(novo)
    assert {d.movimento.id for d in descartados} == {"ALUNO_03", "ALUNO_02"}


def test_cadeira_de_rodas_so_em_carteira_acessivel(sala_prototipo, layout_prototipo):
    sala = sala_prototipo.model_copy(update={"celulas_bloqueadas": [Pos(col=4, fila=3), Pos(col=3, fila=4)]})
    campos = cl.calcular_campos(sala)
    assert campos.acessivel[Pos(col=0, fila=0)] and not campos.acessivel[Pos(col=2, fila=2)]
    cadeirante = [perfil("ALUNO_01", 0.5, 0.5, cadeira_rodas=True)]
    mv = [MovimentoLLM(id="ALUNO_01", para=Pos(col=2, fila=2), motivo="meio da sala")]
    _, aceitos, descartados = cl.aplicar_remanejamento(sala, campos, {"ALUNO_01": Pos(col=0, fila=0)}, mv, cadeirante)
    assert not aceitos and "cadeira de rodas" in descartados[0].erro


def test_otimizador_zera_barreiras_criticas_do_prototipo(sala_prototipo, layout_prototipo, personas):
    campos = cl.calcular_campos(sala_prototipo)
    media_antes, criticos_antes = cl.resumo_atrito(cl.vetores(personas, layout_prototipo, campos))
    novo = cl.otimizar(sala_prototipo, campos, personas, layout_prototipo)
    media_depois, criticos_depois = cl.resumo_atrito(cl.vetores(personas, novo, campos))
    assert criticos_antes >= 1 and criticos_depois == 0 and media_depois < media_antes <= 100
    assert len(set(novo.values())) == len(novo)
    assert cl.distancia(novo["ALUNO_03"], novo[ANCORA]) == 1


def test_reparo_move_so_quem_esta_critico(sala_prototipo, layout_prototipo, personas):
    campos = cl.calcular_campos(sala_prototipo)
    novo = cl.reparar_criticos(sala_prototipo, campos, personas, layout_prototipo)
    assert novo[ANCORA] == layout_prototipo[ANCORA]
    assert novo["ALUNO_01"] != layout_prototipo["ALUNO_01"]
    assert cl.vetor(personas[0], novo["ALUNO_01"], campos, novo[ANCORA]).faixa != "critico"
