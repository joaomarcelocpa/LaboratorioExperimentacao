"""Modelos do plano de análise (PLANEJAMENTO.pdf, seção 3.9), desenho com um modo só (incremental).

H1     GLMM binomial: regressão ~ passo, cadeia como efeito aleatório.
H2     Modelo misto de curva de crescimento (inclinação aleatória por cadeia).
H3     Variância entre cadeias por passo.
H5     Pedido que tensiona × pedido que cabe.
Extra  Mudança em relação à semente (passo 0) da própria cadeia e correção de Holm.

Desde a mudança de escopo (docs/s02/escopo-da-coleta.md) não há braço regenerado: o termo
modo × passo, a diferença pareada e o log-rank entre modos saíram. Linhas de outro modo que
cheguem aqui são descartadas por `so_incremental`.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests


def ordem_das_cadeias(df: pd.DataFrame) -> pd.Series:
    """Ordem de cada (chain_id, mode), deduzida do pedido do passo 1.

    O esquema congelado não tem coluna de ordem; o protocolo (seção 3) define
    a Ordem A começando por P1 e a Ordem B começando por P2.
    """
    p1 = df[df["step"] == 1].set_index(["chain_id", "mode"])["request_id"]
    return p1.map({"P1": "A", "P2": "B"}).rename("ordem")


MODO = "incremental"


class SemVariacao(ValueError):
    """O desfecho não varia nos dados: o modelo não é estimável (não é erro de código)."""


def so_incremental(df: pd.DataFrame) -> pd.DataFrame:
    """Só as linhas do modo incremental (o regenerado saiu do desenho)."""
    return df[df["mode"] == MODO].copy()


def _passos_validos(df: pd.DataFrame) -> pd.DataFrame:
    """Passos 1..10 com execução concluída (status ok), com as covariáveis codificadas."""
    d = df[(df["step"] >= 1) & (df["status"] == "ok")].copy()
    for c in ("reg_total", "reg_failed", "step", "chain_id"):
        d[c] = d[c].astype(int)
    d["tensiona"] = (d["request_type"] == "tensiona").astype(int)
    d["rodou_testes"] = d["agent_ran_tests"].astype(float).fillna(0).astype(int)
    ordem = ordem_das_cadeias(df)
    d["ordem_b"] = [int(ordem.get((c, m)) == "B") for c, m in zip(d["chain_id"], d["mode"])]
    return d


def expandir_testes(d: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por teste de regressão executado (y = 1 se falhou)."""
    repete = d["reg_total"].to_numpy()
    base = d.loc[d.index.repeat(repete), ["chain_id", "mode", "step", "tensiona", "rodou_testes", "ordem_b"]].reset_index(drop=True)
    y = np.zeros(len(base), dtype=int)
    fim = np.cumsum(repete)
    ini = fim - repete
    for i, k in enumerate(d["reg_failed"].to_numpy()):
        y[ini[i]: ini[i] + k] = 1
    base["y"] = y
    return base


def _or_table(nome, estimativa, erro) -> dict:
    return {
        "termo": nome, "coef": estimativa, "erro_padrao": erro,
        "odds_ratio": float(np.exp(estimativa)),
        "ic95_inf": float(np.exp(estimativa - 1.96 * erro)),
        "ic95_sup": float(np.exp(estimativa + 1.96 * erro)),
        "p": float(2 * stats.norm.sf(abs(estimativa / erro))) if erro > 0 else np.nan,
    }


def glmm_regressao(df: pd.DataFrame, formula_fixa: str = "y ~ step", _dados: pd.DataFrame | None = None) -> pd.DataFrame:
    """GLMM binomial com intercepto aleatório por cadeia (Bayes variacional). H1 é o termo `step`.

    statsmodels não traz GLMM por máxima verossimilhança; BinomialBayesMixedGLM
    ajusta o mesmo modelo por aproximação variacional. Os "IC 95%" são
    intervalos de credibilidade aproximados (média ± 1,96 dp a posteriori) e
    tendem a ser estreitos; por isso `glmm_sensibilidade` confere com GEE.
    """
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

    t = expandir_testes(_dados if _dados is not None else _passos_validos(df))
    if t["y"].nunique() < 2:
        raise SemVariacao("sem variação no desfecho (nenhum teste falhou, ou todos falharam): GLMM não estimável")
    if t["chain_id"].nunique() < 2:
        raise SemVariacao("uma cadeia só: o efeito aleatório da cadeia não é estimável")
    t["cadeia"] = t["chain_id"].astype(str)
    modelo = BinomialBayesMixedGLM.from_formula(formula_fixa, {"cadeia": "0 + C(cadeia)"}, t)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = modelo.fit_vb()
    linhas = [
        _or_table(nome, res.fe_mean[i], res.fe_sd[i])
        for i, nome in enumerate(modelo.exog_names)
    ]
    out = pd.DataFrame(linhas)
    out["sd_cadeia_logit"] = float(np.exp(res.vcp_mean[0]))
    return out


def glmm_sensibilidade(df: pd.DataFrame, formula_fixa: str = "y ~ step") -> pd.DataFrame:
    """Mesma pergunta via GEE (correlação intra-cadeia permutável), erros robustos."""
    t = expandir_testes(_passos_validos(df))
    if t["y"].nunique() < 2:
        raise SemVariacao("sem variação no desfecho: GEE não estimável")
    if t["chain_id"].nunique() < 2:
        raise SemVariacao("uma cadeia só: o GEE precisa de mais de um grupo")
    modelo = smf.gee(formula_fixa, groups="chain_id", data=t, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = modelo.fit()
    return pd.DataFrame([_or_table(n, res.params[n], res.bse[n]) for n in res.params.index])


FORMULA_COVARIAVEIS = "y ~ step + rodou_testes + ordem_b"


def glmm_covariaveis(df: pd.DataFrame) -> pd.DataFrame:
    """GLMM de H1 ajustado por `agent_ran_tests` e pela ordem dos pedidos (sensibilidade).

    Fica fora do modelo principal porque `agent_ran_tests` é decidido pelo
    agente durante o passo (pós-tratamento): ajustar por ele pode absorver
    parte do efeito do passo. Se o termo step muda pouco entre os dois
    modelos, o resultado não depende dessas covariáveis. Termo que não varia
    nos dados (ex.: uma ordem só) sai da fórmula.
    """
    d = _passos_validos(df)
    formula = FORMULA_COVARIAVEIS
    for termo in ("rodou_testes", "ordem_b"):
        if d[termo].nunique() < 2:
            formula = formula.replace(f" + {termo}", "")
    return glmm_regressao(df, formula, _dados=d).assign(formula=formula)


# Desfechos medidos no diff do passo: no passo 0 o diff é a importação da semente inteira, não um pedido.
DESFECHOS_DO_DIFF = ("files_touched", "modules_touched")


def ajustar_crescimento(df: pd.DataFrame, desfecho: str):
    """Ajusta o modelo misto de `curva_de_crescimento`. Devolve (resultado, rótulo dos efeitos aleatórios, dados)."""
    d = df[df["status"] == "ok"].copy()
    if desfecho in DESFECHOS_DO_DIFF:
        d = d[d["step"].astype(int) >= 1]
    d = d[d[desfecho].notna()]
    d[desfecho] = d[desfecho].astype(float)
    d["step"] = d["step"].astype(int)
    d["chain_id"] = d["chain_id"].astype(int)
    if d[desfecho].nunique() < 2:
        raise SemVariacao(f"{desfecho} não varia nos dados (vale {d[desfecho].iloc[0] if len(d) else 'nada'} em todos os passos)")
    if d["chain_id"].nunique() < 2:
        raise SemVariacao("uma cadeia só: o efeito aleatório da cadeia não é estimável")
    formula = f"{desfecho} ~ step"
    # Ordem de preferência: inclinação aleatória antes de só intercepto; em cada
    # uma, tenta otimizadores até um convergir. Sem convergência em nenhum, usa o
    # primeiro ajuste com erros finitos e o diagnóstico acusa.
    reserva = None
    for re_formula, rotulo in (("~step", "intercepto+inclinação"), ("~1", "intercepto")):
        for metodo in ("lbfgs", "powell", "nm", "bfgs"):
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    m = smf.mixedlm(formula, d, groups=d["chain_id"], re_formula=re_formula)
                    r = m.fit(method=metodo, reml=True, maxiter=2000)
            except Exception:
                continue
            if not np.isfinite(r.bse_fe).all():
                continue
            if getattr(r, "converged", True):
                return r, f"{rotulo} ({metodo})", d
            reserva = reserva or (r, f"{rotulo} ({metodo}, sem convergência)", d)
    if reserva:
        return reserva
    raise RuntimeError(f"curva de crescimento de {desfecho} não convergiu")


def curva_de_crescimento(df: pd.DataFrame, desfecho: str) -> pd.DataFrame:
    """Modelo misto: desfecho ~ passo, intercepto e inclinação aleatórios por cadeia (H2 é o termo `step`).

    Se a inclinação aleatória não converge (poucas cadeias), cai para só
    intercepto aleatório e marca `efeitos_aleatorios` na saída.
    """
    resultado, tipo, _ = ajustar_crescimento(df, desfecho)
    return pd.DataFrame({
        "desfecho": desfecho, "termo": resultado.fe_params.index, "coef": resultado.fe_params.values,
        "erro_padrao": resultado.bse_fe.values, "p": resultado.pvalues[resultado.fe_params.index].values,
        "ic95_inf": resultado.fe_params.values - 1.96 * resultado.bse_fe.values,
        "ic95_sup": resultado.fe_params.values + 1.96 * resultado.bse_fe.values,
        "efeitos_aleatorios": tipo,
    })


def efeito_tipo_de_pedido(df: pd.DataFrame) -> pd.DataFrame:
    """H5: pedidos que tensionam produzem mais regressões e mais violações novas?

    Regressão: GLMM binomial com `tensiona`, ajustado pelo passo.
    Violações novas: mudança de arch_violations em relação ao passo anterior, modelo misto.
    Sempre duas linhas, nessa ordem; a que não é estimável sai com p NaN e o motivo em `nota`.
    """
    colunas = ["desfecho", "termo", "coef", "erro_padrao", "odds_ratio", "ic95_inf", "ic95_sup", "p", "nota"]
    try:
        glmm = glmm_regressao(df, "y ~ step + tensiona")
        glmm = glmm[glmm["termo"] == "tensiona"].assign(desfecho="regressao (odds ratio)", nota="")
    except SemVariacao as e:
        glmm = pd.DataFrame([{"desfecho": "regressao (odds ratio)", "termo": "tensiona", "p": np.nan, "nota": str(e)}])

    d = df[df["status"] == "ok"].sort_values(["chain_id", "mode", "step"]).copy()
    d["novas"] = d.groupby(["chain_id", "mode"])["arch_violations"].diff()
    d = d[(d["step"] >= 1) & d["novas"].notna()].copy()
    d["novas"] = d["novas"].astype(float)
    d["tensiona"] = (d["request_type"] == "tensiona").astype(int)
    d["chain_id"] = d["chain_id"].astype(int)
    d["step"] = d["step"].astype(int)
    rotulo = "violacoes novas por passo (diferenca media)"
    if d["novas"].nunique() < 2 or d["chain_id"].nunique() < 2:
        motivo = "violações novas não variam nos dados" if d["novas"].nunique() < 2 else "uma cadeia só"
        linha = pd.DataFrame([{"desfecho": rotulo, "termo": "tensiona", "p": np.nan, "nota": f"não estimável: {motivo}"}])
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = smf.mixedlm("novas ~ step + tensiona", d, groups=d["chain_id"]).fit(reml=True)
        linha = pd.DataFrame([{
            "termo": "tensiona", "coef": r.fe_params["tensiona"], "erro_padrao": r.bse_fe["tensiona"],
            "p": r.pvalues["tensiona"], "desfecho": rotulo, "nota": "",
        }])
    return pd.concat([glmm, linha], ignore_index=True).reindex(columns=colunas)


def cliffs_delta(x, y) -> float:
    """Delta de Cliff de x contra y: P(x > y) − P(x < y), em [−1, 1]."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    maior = (x[:, None] > y[None, :]).sum()
    menor = (x[:, None] < y[None, :]).sum()
    return float((maior - menor) / (len(x) * len(y)))


# Métricas comparadas com a semente em `alem_da_semente` (as do diff do passo não têm semente comparável).
METRICAS_ALEM_DA_SEMENTE = ("taxa_regressao", "arch_violations", "cycles", "max_ccn", "dup_pct", "loc", "doc_drift")


def alem_da_semente(df: pd.DataFrame, metricas=METRICAS_ALEM_DA_SEMENTE) -> pd.DataFrame:
    """Efeito além do esperado, com a semente como linha de base (sem o braço regenerado).

    Para cada cadeia, passo n >= 1 e métrica: delta = valor no passo n − valor no passo 0 da mesma
    cadeia. Por (passo, métrica): cadeias, média e mediana do delta, IC 95% da média (t) e a fração
    de cadeias acima da semente. Descritivo: fica fora da família de Holm. A taxa de regressão da
    semente é 0 por construção (a suíte passa na semente), então o delta dela é a própria taxa.
    """
    d = df[df["status"] == "ok"].copy()
    d["taxa_regressao"] = 100 * d["reg_failed"].astype(float) / d["reg_total"].astype(float)
    base = d[d["step"] == 0].set_index(["chain_id", "mode"])
    linhas = []
    for m in metricas:
        if m not in d or d[m].isna().all():
            continue
        x = d[d["step"] >= 1][["chain_id", "mode", "step", m]].dropna().copy()
        x["semente"] = [base[m].get((c, mo), np.nan) for c, mo in zip(x["chain_id"], x["mode"])]
        x["delta"] = x[m].astype(float) - x["semente"].astype(float)
        x = x.dropna(subset=["delta"])
        for passo, g in x.groupby("step"):
            n = len(g)
            media = float(g["delta"].mean())
            meia = float(stats.t.ppf(0.975, n - 1) * g["delta"].std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
            linhas.append({"metrica": m, "passo": int(passo), "cadeias": n, "semente_media": float(g["semente"].mean()),
                           "delta_media": media, "delta_mediana": float(g["delta"].median()),
                           "ic95_inf": media - meia, "ic95_sup": media + meia,
                           "acima_da_semente": float((g["delta"] > 0).mean())})
    return pd.DataFrame(linhas)


def variancia_entre_cadeias(df: pd.DataFrame, desfecho: str = "arch_violations") -> pd.DataFrame:
    """H3: variância do desfecho entre cadeias, por passo, e tendência (Spearman) da variância com o passo.

    Se a variância não muda (ex.: o desfecho vale 0 em toda cadeia), a tendência sai com p NaN e a nota diz por quê.
    """
    d = df[df["status"] == "ok"].copy()
    d[desfecho] = d[desfecho].astype(float)
    v = d.groupby("step")[desfecho].agg(["var", "count"]).reset_index().rename(columns={"var": "variancia", "count": "cadeias"})
    g = v.dropna()
    if len(g) >= 3 and g["variancia"].nunique() > 1:
        rho, p = stats.spearmanr(g["step"], g["variancia"])
        nota = ""
    else:
        rho, p = np.nan, np.nan
        nota = f"não estimável: a variância de {desfecho} entre cadeias não muda com o passo (ou há menos de 2 cadeias)"
    v.attrs["tendencia"] = pd.DataFrame([{"desfecho": desfecho, "spearman_rho": float(rho), "p": float(p), "nota": nota}])
    return v


def holm(tabela: pd.DataFrame, coluna_p: str = "p", alfa: float = 0.05, conta_nao_estimaveis: bool = False) -> pd.DataFrame:
    """Acrescenta p ajustado de Holm e a decisão (rejeita H0?) a uma tabela de testes.

    Com `conta_nao_estimaveis`, um teste da família sem p (não estimável) entra no ajuste como p = 1:
    a família declarada não encolhe depois de ver os dados, o que deixa o ajuste conservador.
    O p_holm dele continua NaN na saída.
    """
    t = tabela.copy()
    p = t[coluna_p].to_numpy(dtype=float)
    if conta_nao_estimaveis:
        faltam = ~np.isfinite(p)
        t = holm(t.assign(**{coluna_p: np.where(faltam, 1.0, p)}), coluna_p, alfa)
        t[coluna_p] = p
        t.loc[faltam, "p_holm"] = np.nan
        t.loc[faltam, "rejeita_h0"] = False
        return t
    ok = np.isfinite(p)
    ajustado = np.full(len(p), np.nan)
    rejeita = np.zeros(len(p), dtype=bool)
    if ok.any():
        r, pa, _, _ = multipletests(p[ok], alpha=alfa, method="holm")
        ajustado[ok] = pa
        rejeita[ok] = r
    t["p_holm"] = ajustado
    t["rejeita_h0"] = rejeita
    return t
