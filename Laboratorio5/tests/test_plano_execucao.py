from collections import Counter

import pytest

from harness.plano_execucao import MAQUINAS, MODOS, ORDENS, gerar


def test_dois_modos_balanceado_por_modo_ordem_e_maquina():
    plano = gerar(12, semente=118)
    assert len(plano) == 24
    cont = Counter((c["modo"], c["ordem"], c["maquina"]) for c in plano)
    assert set(cont.values()) == {2}
    assert len(cont) == len(MODOS) * len(ORDENS) * len(MAQUINAS)


def test_so_incremental_com_10_cadeias_5_por_ordem_e_maquinas_4_3_3():
    plano = gerar(10, semente=118, modos=("incremental",))
    assert len(plano) == 10 and {c["modo"] for c in plano} == {"incremental"}
    assert Counter(c["ordem"] for c in plano) == {"A": 5, "B": 5}
    assert sorted(Counter(c["maquina"] for c in plano).values()) == [3, 3, 4]
    for ordem in ORDENS:  # tambem dentro de cada ordem, as maquinas diferem em no maximo 1
        qtd = Counter(c["maquina"] for c in plano if c["ordem"] == ordem)
        assert max(qtd.values()) - min(qtd.get(m, 0) for m in MAQUINAS) <= 1


def test_reproduzivel_e_depende_da_semente():
    assert gerar(10, 118, modos=("incremental",)) == gerar(10, 118, modos=("incremental",))
    assert gerar(10, 118, modos=("incremental",)) != gerar(10, 119, modos=("incremental",))


def test_posicoes_formam_fila_por_maquina():
    plano = gerar(10, 118, modos=("incremental",))
    for m in MAQUINAS:
        posicoes = sorted(c["posicao_na_maquina"] for c in plano if c["maquina"] == m)
        assert posicoes == list(range(1, len(posicoes) + 1))


def test_ids_unicos():
    plano = gerar(18, 118)
    assert len({c["cadeia_id"] for c in plano}) == len(plano)


def test_rejeita_numero_impar_de_cadeias():
    with pytest.raises(ValueError):
        gerar(9, 118)


def test_ordem_b_do_harness_bate_com_o_protocolo():
    from harness.executar import ORDEM_A, ORDEM_B
    from harness.config import LAB
    texto = (LAB / "docs" / "s02" / "protocolo-congelado.md").read_text(encoding="utf-8")
    assert ", ".join(ORDEM_A) in texto and ", ".join(ORDEM_B) in texto
    assert sorted(ORDEM_A) == sorted(ORDEM_B)
