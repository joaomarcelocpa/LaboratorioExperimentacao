import pandas as pd
import pytest

from analysis import codificacao as c


def _df():
    linhas = []
    for ch in range(1, 11):
        for p in range(1, 11):
            linhas.append(dict(chain_id=ch, mode="incremental", step=p, request_id=f"P{p}",
                               request_type="cabe" if p % 2 else "tensiona", status="ok"))
    return pd.DataFrame(linhas)


def test_sorteio_reprodutivel_e_estratificado():
    a, b = c.sortear(_df()), c.sortear(_df())
    assert a.equals(b) and len(a) == 20
    assert a["request_type"].value_counts().to_dict() == {"cabe": 10, "tensiona": 10}


def test_kappa_concordancia_total_e_acaso():
    assert c.kappa_cohen(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == 1.0
    assert c.kappa_cohen(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
    assert c.kappa_cohen(["a", "a"], ["a", "a"]) == 1.0


def _cod(valores):
    return pd.DataFrame({"cadeia_id": ["1"] * len(valores), "passo": list(range(1, len(valores) + 1)),
                         **{k: valores for k in c.CATEGORIAS}})


def test_conjuntos_nao_dependem_da_ordem():
    a, b = _cod(["LOC-DOM, LOC-APP", "X"]), _cod(["LOC-APP,LOC-DOM", "X"])
    assert (c.kappa_por_categoria(a, b)["concordancia"] == 1.0).all()
    assert c.discordancias(a, b).empty


def test_exige_mesmos_commits_e_codigo_preenchido():
    a, b = _cod(["x", "y"]), _cod(["x"])
    with pytest.raises(ValueError):
        c.kappa_por_categoria(a, b)
    with pytest.raises(ValueError):
        c.kappa_por_categoria(_cod(["x", ""]), _cod(["x", "y"]))


def test_fleiss_e_tres_avaliadores():
    assert c.kappa_fleiss([["a", "a", "a"], ["b", "b", "b"]]) == 1.0
    assert c.kappa_fleiss([["a", "a", "b"], ["b", "b", "a"], ["a", "b", "b"], ["a", "a", "a"]]) < 1.0
    a = b = z = _cod(["x", "y", "x"])
    r = c.kappa_tres(a, b, z)
    assert (r["fleiss"] == 1.0).all() and (r["kappa_AB"] == 1.0).all()
