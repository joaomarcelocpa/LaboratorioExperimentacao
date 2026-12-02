import numpy as np
import pandas as pd
import pytest

from analysis import models
from analysis.synthetic import Parametros, gerar


@pytest.fixture(scope="module")
def df():
    return gerar(12, seed=7)


def test_cliffs_delta_extremos_e_empate():
    assert models.cliffs_delta([5, 6], [1, 2]) == 1.0
    assert models.cliffs_delta([1, 2], [5, 6]) == -1.0
    assert models.cliffs_delta([1, 2], [1, 2]) == 0.0


def test_holm_confere_com_calculo_manual():
    t = models.holm(pd.DataFrame({"p": [0.01, 0.04, 0.03]}))
    # ordenados: 0.01*3, 0.03*2, 0.04*1 com monotonicidade => 0.03, 0.06, 0.06
    assert t["p_holm"].tolist() == pytest.approx([0.03, 0.06, 0.06])
    assert t["rejeita_h0"].tolist() == [True, False, False]


def test_holm_conservador_conta_o_teste_nao_estimavel():
    t = models.holm(pd.DataFrame({"p": [0.01, np.nan, 0.03]}), conta_nao_estimaveis=True)
    # família de 3 mesmo com um teste sem p: 0.01*3, 0.03*2
    assert t["p_holm"].iloc[0] == pytest.approx(0.03) and t["p_holm"].iloc[2] == pytest.approx(0.06)
    assert np.isnan(t["p_holm"].iloc[1]) and not t["rejeita_h0"].iloc[1] and np.isnan(t["p"].iloc[1])


def test_glmm_recupera_a_inclinacao_verdadeira():
    d = gerar(25, parametros=Parametros(inclinacao_regen=0.0, inclinacao_extra_inc=0.15), seed=3)
    out = models.glmm_regressao(d).set_index("termo")
    assert "inc:step" not in out.index and "inc" not in out.index  # um modo só: sem termo de modo
    assert out.loc["step", "coef"] == pytest.approx(0.15, abs=0.05)
    assert out.loc["step", "odds_ratio"] > 1


def test_glmm_sem_efeito_nao_acusa_inclinacao_grande():
    d = gerar(25, parametros=Parametros(inclinacao_regen=0.0, inclinacao_extra_inc=0.0, efeito_tensiona=0.0), seed=3)
    assert abs(models.glmm_regressao(d).set_index("termo").loc["step", "coef"]) < 0.05


def test_gee_concorda_em_sinal_com_glmm(df):
    a = models.glmm_regressao(df).set_index("termo")["coef"]
    b = models.glmm_sensibilidade(df).set_index("termo")["coef"]
    assert np.sign(a["step"]) == np.sign(b["step"])


def test_curva_de_crescimento_acha_a_inclinacao(df):
    t = models.curva_de_crescimento(df, "dup_pct").set_index("termo")
    assert set(t.index) == {"Intercept", "step"}
    assert t.loc["step", "coef"] > 0
    assert t.loc["step", "p"] < 0.05


def test_curva_de_crescimento_sem_variacao_diz_por_que(df):
    with pytest.raises(models.SemVariacao, match="não varia"):
        models.curva_de_crescimento(df.assign(arch_violations=0), "arch_violations")


def test_curva_de_files_touched_ignora_a_semente(df):
    # no passo 0 o diff é a semente inteira; um valor absurdo ali não pode mexer na curva
    a = models.curva_de_crescimento(df, "files_touched").set_index("termo")
    b = models.curva_de_crescimento(df.assign(files_touched=df["files_touched"].where(df["step"] > 0, 999)), "files_touched").set_index("termo")
    assert a.loc["step", "coef"] == pytest.approx(b.loc["step", "coef"])


def test_uma_cadeia_so_nao_e_estimavel(df):
    uma = df[df["chain_id"] == 1]
    for f in (models.glmm_regressao, models.glmm_sensibilidade, lambda d: models.curva_de_crescimento(d, "dup_pct")):
        with pytest.raises(models.SemVariacao, match="uma cadeia"):
            f(uma)


def test_so_incremental_descarta_outro_modo():
    d = gerar(3, seed=1, modos=("incremental", "regenerado"))
    assert set(models.so_incremental(d)["mode"]) == {"incremental"}


def test_alem_da_semente_mede_contra_o_passo_0():
    linhas = []
    for cadeia, locs in ((1, [100, 150, 220]), (2, [200, 260, 300])):
        for passo, loc in enumerate(locs):
            linhas.append(dict(chain_id=cadeia, mode="incremental", step=passo, status="ok", reg_failed=0, reg_total=30, loc=loc))
    t = models.alem_da_semente(pd.DataFrame(linhas), metricas=("loc", "taxa_regressao")).set_index(["metrica", "passo"])
    assert t.loc[("loc", 1), "delta_media"] == pytest.approx(55)  # (50 + 60) / 2
    assert t.loc[("loc", 2), "delta_mediana"] == pytest.approx(110)  # (120 + 100) / 2
    assert t.loc[("loc", 2), "acima_da_semente"] == 1.0
    assert t.loc[("taxa_regressao", 2), "delta_media"] == 0


def test_h5_devolve_regressao_e_violacoes(df):
    r = models.efeito_tipo_de_pedido(df)
    assert len(r) == 2
    assert r.iloc[0]["odds_ratio"] > 1  # pedido que tensiona regride mais (efeito 0,5 no gerador)


def test_h5_sem_violacoes_devolve_nan_com_nota(df):
    r = models.efeito_tipo_de_pedido(df.assign(arch_violations=0))
    assert len(r) == 2 and np.isnan(r.iloc[1]["p"]) and "não estimável" in r.iloc[1]["nota"]


def test_variancia_entre_cadeias_formato(df):
    v = models.variancia_entre_cadeias(df)
    assert {"step", "variancia", "cadeias"} <= set(v.columns)
    assert len(v.attrs["tendencia"]) == 1 and np.isfinite(v.attrs["tendencia"]["p"].iloc[0])
    sem = models.variancia_entre_cadeias(df.assign(arch_violations=0)).attrs["tendencia"]
    assert np.isnan(sem["p"].iloc[0]) and "não estimável" in sem["nota"].iloc[0]


def test_ordem_deduzida_do_pedido_do_passo_1(df):
    ordem = models.ordem_das_cadeias(df)
    assert set(ordem) == {"A", "B"}
    assert ordem.loc[(1, "incremental")] == "A" and ordem.loc[(2, "incremental")] == "B"


def test_tipos_seguem_o_protocolo_congelado(df):
    tipos = df[df["step"] >= 1].groupby("request_id")["request_type"].first()
    assert sorted(tipos[tipos == "tensiona"].index) == ["P10", "P3", "P5", "P6", "P9"]


def test_glmm_com_covariaveis_mantem_a_inclinacao(df):
    cov = models.glmm_covariaveis(df).set_index("termo")
    assert {"rodou_testes", "ordem_b", "step"} <= set(cov.index)
    base = models.glmm_regressao(df).set_index("termo")
    assert np.sign(cov.loc["step", "coef"]) == np.sign(base.loc["step", "coef"])


def test_glmm_sem_variacao_no_desfecho_falha_com_mensagem(df):
    sem_regressao = df.assign(reg_failed=0)
    with pytest.raises(ValueError, match="sem variação"):
        models.glmm_regressao(sem_regressao)


def test_diagnostico_tem_uma_linha_por_verificacao(df):
    from analysis import diagnostico
    glmm, gee = models.glmm_regressao(df), models.glmm_sensibilidade(df)
    d = diagnostico.diagnosticar(df, glmm, gee, "GLMM")
    assert {"modelo", "verificacao", "valor", "ok", "se_falhar"} <= set(d.columns)
    assert d["modelo"].str.startswith("crescimento").sum() == 15
    assert d.loc[d["verificacao"] == "otimizador convergiu", "ok"].all()


def test_permutacao_h1_acha_acumulo_e_respeita_h0():
    from analysis import power
    rng = np.random.default_rng(5)
    passos = np.arange(1, 11)
    com = power.simular(power.Processo(risco=0.15), 10, 1, rng)[0][:, 1:]
    _, p_acumula = models.p_permutacao_inclinacao(list(com), [passos] * 10, 999, rng)
    assert p_acumula < 0.01
    plano = np.tile(np.r_[0, 0, 3, 0, 0, 3, 0, 0, 3, 0], (10, 1))  # sobe e desce sem tendência
    est, p_plano = models.p_permutacao_inclinacao(list(plano), [passos] * 10, 999, rng)
    assert p_plano > 0.2


def test_h1_e_h5_permutacao_no_formato_do_pipeline(df):
    h1 = models.h1_permutacao(df, n_perm=499)
    assert h1["termo"].iloc[0] == "step" and h1["inclinacao_pp_por_passo"].iloc[0] > 0 and h1["p"].iloc[0] < 0.05
    h5 = models.h5_permutacao(df, n_perm=499)
    assert len(h5) == 2 and h5["p"].between(0, 1).all()
    sem = models.h5_permutacao(df.assign(arch_violations=0), n_perm=99)
    assert np.isnan(sem["p"].iloc[1]) and "não muda" in sem["nota"].iloc[1]
