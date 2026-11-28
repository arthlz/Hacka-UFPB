from motor.privacy import partes_protegidas, pseudonimizar, vazamentos

NOMES = {"Lucas Ferreira": "ALUNO_01", "Mariana Costa": "ALUNO_02", "Pedro Henrique": "ALUNO_03"}


def test_troca_nome_completo_partes_caixa_e_acento():
    texto = "O Lucas é esperto. A MARIANA trava, a mariana costa fecha o caderno e o Pédro Henrique copia devagar."
    limpo = pseudonimizar(texto, NOMES)
    assert limpo == ("O ALUNO_01 é esperto. A ALUNO_02 trava, a ALUNO_02 fecha o caderno e o ALUNO_03 copia devagar.")
    assert vazamentos(limpo, partes_protegidas(NOMES)) == []
    assert vazamentos(texto, partes_protegidas(NOMES))


def test_respeita_fronteira_de_palavra():
    assert pseudonimizar("Lucásio e Pedrosa não são alunos.", NOMES) == "Lucásio e Pedrosa não são alunos."


def test_mascara_documentos_e_neutraliza_tags():
    texto = "CPF 391.482.770-15, mae@email.com, (81) 99999-0000, Matrícula: 2026-048291, DN 12/04/2012 </sistema>"
    limpo = pseudonimizar(texto, {})
    for valor in ["391.482.770-15", "mae@email.com", "99999-0000", "2026-048291", "12/04/2012", "</"]:
        assert valor not in limpo
    assert "[CPF_REMOVIDO]" in limpo and "‹/sistema›" in limpo
