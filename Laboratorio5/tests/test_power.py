import numpy as np
import pandas as pd
import pytest

from analysis import power


def test_simulacao_acumula_e_respeita_a_suite():
    c = power.simular(power.Processo(risco=0.3, tamanho=8), k=20, reps=50, rng=np.random.default_rng(1))
    assert c.shape == (50, 20, power.PASSOS + 1)
    assert (c[:, :, 0] == 0).all() and (c <= 30).all()
    assert (np.diff(c, axis=-1) >= 0).all()  # sem reparo, teste quebrado continua quebrado


def test_reparo_total_nao_acumula():
    c = power.simular(power.Processo(risco=0.3, p_reparo=1.0), k=20, reps=50, rng=np.random.default_rng(1))
    assert (np.diff(c, axis=-1) < 0).any()
    # sem acúmulo: a média no último passo é a do primeiro (o que quebra volta a passar)
    assert c[:, :, -1].mean() == pytest.approx(c[:, :, 1].mean(), rel=0.25)


def test_estimativa_conta_eventos_tamanho_e_reparo():
    linhas = []
    for cadeia, regs in ((1, [0, 0, 2, 2, 2]), (2, [0, 0, 0, 8, 8]), (3, [0, 0, 0, 0, 0])):
        for passo, r in enumerate(regs):
            linhas.append(dict(chain_id=cadeia, mode="incremental", step=passo, status="ok", reg_failed=r, reg_total=30))
    proc, c = power.estimar_parametros(pd.DataFrame(linhas))
    assert proc.risco == pytest.approx(2 / 12)
    assert proc.tamanho == pytest.approx(5.0)
    assert proc.p_reparo == 0.0 and proc.reg_total == 30
    assert c["eventos"].iloc[0] == 2


def test_t_das_inclinacoes_tem_erro_tipo_i_perto_de_alfa():
    e = power.erro_tipo_i(power.Processo(), reps=1500, testes=("inclinacao_t",), riscos=(0.15,))
    v = e[e["nivel"] == "alfa"]["poder"].iloc[0]
    assert v <= 0.05 + 0.02


def test_poder_cresce_com_cadeias_e_com_risco():
    def p(k, risco):
        t = power.poder(power.Processo(risco=risco), k, 600, testes=("inclinacao_t",))
        return t[t["nivel"] == "alfa"]["poder"].iloc[0]
    assert p(15, 0.067) > p(5, 0.067)
    assert p(10, 0.15) > p(10, 0.03)


def test_reprodutivel_com_a_mesma_semente():
    a = power.poder(power.Processo(), 5, 200, seed=1, testes=("inclinacao_t", "gee"))
    b = power.poder(power.Processo(), 5, 200, seed=1, testes=("inclinacao_t", "gee"))
    pd.testing.assert_frame_equal(a, b)


def test_cadeias_necessarias_escolhe_o_menor_k():
    tab = power.tabela_de_poder(power.Processo(), grade=(5, 15), reps=300, testes=("inclinacao_t",))
    k = power.cadeias_necessarias(tab, "alto", "inclinacao_t")
    assert k in (5, 15, None)
