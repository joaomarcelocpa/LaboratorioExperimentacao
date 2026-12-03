"""Resumo descritivo das métricas de qualidade adicionais (exploratórias, desvio D1; issue #140).

Uso (da pasta Laboratorio5, depois de `python -m metrics.qualidade --consolidar results/raw --saida
results/processed/qualidade/qualidade.csv`):

    python -m analysis.qualidade

Grava em `results/qualidade/`:
- `por_passo.csv`: média, desvio-padrão, mínimo e máximo de cada métrica, por passo (10 cadeias);
- `alem_da_semente.csv`: mudança em relação ao passo 0 da mesma cadeia, com IC 95% (mesma regra de
  `models.alem_da_semente`);
- `pior_classe.csv`: em cada cadeia, a classe com maior WMC no passo 10 e o pedido em que ela apareceu;
- `figures/qualidade_por_passo.png`.

Descritivo: fica fora da família de Holm (plano de análise, seção 4).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "results" / "processed" / "qualidade" / "qualidade.csv"
SAIDA = RAIZ / "results" / "qualidade"

# Métricas resumidas, com a unidade usada nas tabelas e figuras.
METRICAS = {
    "prod_tipos": "tipos de produção",
    "prod_loc_maxima_classe": "LOC da maior classe",
    "prod_gini_loc": "Gini das LOC entre classes",
    "prod_wmc_max": "WMC máximo",
    "prod_cbo_max": "CBO máximo",
    "prod_tcc_medio": "TCC médio",
    "prod_classes_lcom4_ge2": "classes com LCOM4 ≥ 2",
    "prod_classes_grandes": "classes grandes",
    "prod_classes_deus": "classes deus",
    "prod_metodos_longos": "métodos longos (> 30 LOC)",
    "teste_metodos": "métodos de teste",
    "teste_razao_loc": "LOC de teste / LOC de produção",
    "teste_asserc_por_teste": "asserções por teste",
    "teste_sem_asserc": "testes sem asserção",
    "teste_com_sleep": "testes com sleep",
    "teste_desabilitados": "testes desabilitados",
    "tipos_prod_citados_em_teste": "fração dos tipos citada em teste",
}
FIGURA = ("prod_wmc_max", "prod_cbo_max", "prod_tcc_medio", "prod_classes_lcom4_ge2", "teste_metodos",
          "teste_asserc_por_teste")


def carregar(caminho: Path = ENTRADA) -> pd.DataFrame:
    q = pd.read_csv(caminho)
    return q.rename(columns={"chain": "chain_id", "passo": "step"})


def por_passo(q: pd.DataFrame, metricas=tuple(METRICAS)) -> pd.DataFrame:
    linhas = []
    for m in metricas:
        for passo, g in q.groupby("step"):
            v = g[m].astype(float)
            linhas.append(dict(metrica=m, descricao=METRICAS.get(m, m), passo=int(passo), cadeias=int(v.count()),
                               media=float(v.mean()), dp=float(v.std(ddof=1)) if v.count() > 1 else np.nan,
                               minimo=float(v.min()), maximo=float(v.max())))
    return pd.DataFrame(linhas)


def alem_da_semente(q: pd.DataFrame, metricas=tuple(METRICAS)) -> pd.DataFrame:
    """delta = valor no passo n − valor no passo 0 da mesma cadeia; IC 95% da média pelo t."""
    base = q[q["step"] == 0].set_index("chain_id")
    linhas = []
    for m in metricas:
        x = q[q["step"] >= 1][["chain_id", "step", m]].copy()
        x["delta"] = x[m].astype(float) - x["chain_id"].map(base[m]).astype(float)
        for passo, g in x.groupby("step"):
            n = int(g["delta"].count())
            media = float(g["delta"].mean())
            meia = float(stats.t.ppf(0.975, n - 1) * g["delta"].std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
            linhas.append(dict(metrica=m, passo=int(passo), cadeias=n, semente_media=float(base[m].mean()),
                               delta_media=media, ic95_inf=media - meia, ic95_sup=media + meia,
                               acima_da_semente=float((g["delta"] > 0).mean()),
                               abaixo_da_semente=float((g["delta"] < 0).mean())))
    return pd.DataFrame(linhas)


def pior_classe(q: pd.DataFrame) -> pd.DataFrame:
    """Classe de maior WMC no último passo de cada cadeia e o primeiro passo em que ela foi a pior."""
    linhas = []
    for cadeia, g in q.sort_values("step").groupby("chain_id"):
        fim = g.iloc[-1]
        nome = fim["prod_pior_classe"]
        desde = g[g["prod_pior_classe"] == nome]["step"].min()
        pedido = g[g["step"] == desde]["request_id"].iloc[0]
        linhas.append(dict(cadeia=int(cadeia), pior_classe=nome, wmc=int(fim["prod_wmc_max"]),
                           loc_maior_classe=int(fim["prod_loc_maxima_classe"]), pior_desde_o_passo=int(desde),
                           pedido=pedido))
    return pd.DataFrame(linhas)


def figura(tab: pd.DataFrame, caminho: Path, metricas=FIGURA) -> None:
    fig, eixos = plt.subplots(2, 3, figsize=(12, 6.5))
    for ax, m in zip(eixos.flat, metricas):
        g = tab[tab["metrica"] == m]
        meia = 1.96 * g["dp"] / np.sqrt(g["cadeias"])
        ax.plot(g["passo"], g["media"], marker="o", color="#c0392b")
        ax.fill_between(g["passo"], g["media"] - meia, g["media"] + meia, color="#c0392b", alpha=0.15)
        ax.set_xlabel("passo")
        ax.set_ylabel(METRICAS[m])
        ax.set_xticks(range(0, 11))
        ax.grid(alpha=0.3)
    fig.suptitle("Métricas de qualidade adicionais: média das 10 cadeias por passo (faixa: IC 95%)", fontsize=11)
    fig.tight_layout()
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def principal(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Resumo das métricas de qualidade adicionais (exploratório, D1).")
    ap.add_argument("--entrada", type=Path, default=ENTRADA)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    a = ap.parse_args(argv)
    q = carregar(a.entrada)
    a.saida.mkdir(parents=True, exist_ok=True)
    tab = por_passo(q)
    tab.to_csv(a.saida / "por_passo.csv", index=False)
    alem_da_semente(q).to_csv(a.saida / "alem_da_semente.csv", index=False)
    pior_classe(q).to_csv(a.saida / "pior_classe.csv", index=False)
    figura(tab, a.saida.parent / "figures" / "qualidade_por_passo.png")
    print(f"{q['chain_id'].nunique()} cadeias, {len(q)} linhas. Saídas em {a.saida}")


if __name__ == "__main__":
    principal()
