import pandas as pd
import pytest

from analysis import qualidade


@pytest.fixture
def q():
    linhas = []
    for cadeia, pior_fim in ((1, "Importacao"), (2, "Servico")):
        for passo in range(0, 4):
            linhas.append(dict(chain_id=cadeia, step=passo, request_id=f"P{passo}",
                               prod_wmc_max=10 + cadeia * passo, prod_tcc_medio=0.8 - 0.1 * passo,
                               prod_pior_classe=pior_fim if passo >= 2 else "Tarefa", prod_loc_maxima_classe=50 + passo))
    return pd.DataFrame(linhas)


def test_por_passo_resume_as_cadeias(q):
    t = qualidade.por_passo(q, metricas=("prod_wmc_max",)).set_index("passo")
    assert t.loc[0, "media"] == 10 and t.loc[3, "maximo"] == 16 and t.loc[3, "cadeias"] == 2


def test_alem_da_semente_usa_o_passo_0_da_mesma_cadeia(q):
    t = qualidade.alem_da_semente(q, metricas=("prod_wmc_max", "prod_tcc_medio"))
    wmc = t[(t["metrica"] == "prod_wmc_max") & (t["passo"] == 3)].iloc[0]
    assert wmc["delta_media"] == pytest.approx((3 + 6) / 2)
    assert wmc["acima_da_semente"] == 1.0
    tcc = t[(t["metrica"] == "prod_tcc_medio") & (t["passo"] == 3)].iloc[0]
    assert tcc["abaixo_da_semente"] == 1.0


def test_pior_classe_aponta_o_pedido_em_que_apareceu(q):
    t = qualidade.pior_classe(q).set_index("cadeia")
    assert t.loc[1, "pior_classe"] == "Importacao"
    assert t.loc[1, "pior_desde_o_passo"] == 2 and t.loc[1, "pedido"] == "P2"
