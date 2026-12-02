"""Gráficos da análise (issues #123 e #125). Todos com eixos rotulados e unidades.

Desenho com um modo só (incremental): média entre cadeias com IC 95% (média ± 1,96
erro-padrão entre cadeias); traços individuais por cadeia onde a issue pede. Nenhum índice composto.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analysis import descritiva

COR = "#c0392b"
CORES_TIPO = {"cabe": "#2c6fbb", "tensiona": "#c0392b"}
MARCADORES = {"cabe": "o", "tensiona": "s"}
PASSOS = list(range(0, 11))


def _salvar(fig, caminho: Path) -> None:
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def _media_ic(valores: pd.Series) -> tuple[float, float]:
    v = valores.dropna().astype(float)
    if len(v) == 0:
        return np.nan, np.nan
    meia = 1.96 * v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else 0.0
    return float(v.mean()), float(meia)


def _linha_media(ax, d: pd.DataFrame, coluna: str, rotulo: str | None = None, cor: str = COR, **kw) -> None:
    passos, medias, meias = [], [], []
    for passo, g in d.groupby("step"):
        m, h = _media_ic(g[coluna])
        passos.append(passo); medias.append(m); meias.append(h)
    passos, medias, meias = map(np.asarray, (passos, medias, meias))
    ax.plot(passos, medias, marker="o", color=cor, label=rotulo, **kw)
    ax.fill_between(passos, medias - meias, medias + meias, color=cor, alpha=0.15)


def regressao_por_cadeia(df: pd.DataFrame, caminho: Path) -> None:
    """Regressão por passo: um traço por cadeia e a média entre cadeias.

    A suíte de regressão acumula os testes de todos os pedidos aceitos, então a
    fração que falha no passo n já é o estado acumulado até ali.
    """
    d = df[df["status"] == "ok"].copy()
    d["taxa"] = 100 * d["reg_failed"].astype(float) / d["reg_total"].astype(float)
    fig, ax = plt.subplots(figsize=(7, 4))
    for _, c in d.groupby("chain_id"):
        ax.plot(c["step"], c["taxa"], color="#555", alpha=0.35, lw=0.8)
    ax.plot([], [], color="#555", alpha=0.35, lw=0.8, label="uma cadeia")
    _linha_media(ax, d, "taxa", rotulo=f"média ({d['chain_id'].nunique()} cadeias)", lw=2.2)
    ax.set_xlabel("passo"); ax.set_xticks(PASSOS); ax.grid(alpha=0.3); ax.legend(loc="upper left")
    ax.set_ylabel(descritiva.UNIDADES["taxa_regressao"])
    _salvar(fig, caminho)


def regressao_acumulada(df: pd.DataFrame, caminho: Path) -> None:
    """Fração das cadeias que já regrediram em algum passo até n."""
    t = descritiva.regressao_acumulada(df)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(t["step"], 100 * t["regressao_acumulada"], marker="o", color=COR)
    ax.set_xlabel("passo"); ax.set_xticks(PASSOS); ax.set_ylim(-2, 102)
    ax.set_ylabel("% das cadeias com ao menos uma regressão até o passo"); ax.grid(alpha=0.3)
    _salvar(fig, caminho)


def estrutura_por_passo(df: pd.DataFrame, caminho: Path) -> None:
    """Violações, localidade (arquivos e módulos tocados) e duplicação por passo."""
    d = df[df["status"] == "ok"]
    paineis = ("arch_violations", "files_touched", "modules_touched", "dup_pct")
    fig, eixos = plt.subplots(2, 2, figsize=(10, 7))
    for ax, metrica in zip(eixos.flat, paineis):
        base = d if metrica in ("arch_violations", "dup_pct") else d[d["step"] >= 1]
        _linha_media(ax, base, metrica)
        ax.set_xlabel("passo"); ax.set_xticks(PASSOS); ax.set_ylabel(descritiva.UNIDADES[metrica]); ax.grid(alpha=0.3)
    fig.suptitle("Média entre cadeias por passo (faixa: IC 95%)", fontsize=10)
    _salvar(fig, caminho)


def cabe_tensiona(df: pd.DataFrame, caminho: Path) -> None:
    """H5: regressão e violações novas nos passos cujo pedido cabe × tensiona a arquitetura."""
    d = descritiva.violacoes_novas(df).copy()
    d["taxa"] = 100 * d["reg_failed"].astype(float) / d["reg_total"].astype(float)
    paineis = (("taxa", descritiva.UNIDADES["taxa_regressao"]), ("violacoes_novas", "violações ArchUnit novas no passo"))
    fig, eixos = plt.subplots(1, 2, figsize=(10, 4))
    tipos = ("cabe", "tensiona")
    for ax, (coluna, rotulo) in zip(eixos, paineis):
        for i, tipo in enumerate(tipos):
            m, h = _media_ic(d[d["request_type"] == tipo][coluna])
            ax.errorbar(i, m, yerr=h, fmt=MARCADORES[tipo], color=CORES_TIPO[tipo], capsize=4)
        ax.set_xticks(range(len(tipos))); ax.set_xticklabels([f"pedido que {t}" for t in tipos]); ax.set_xlim(-0.6, 1.6)
        ax.set_ylabel(rotulo); ax.grid(alpha=0.3, axis="y")
    fig.suptitle("Média dos passos por tipo de pedido (barra: IC 95%)", fontsize=10)
    _salvar(fig, caminho)


def kaplan_meier(km: pd.DataFrame, caminho: Path) -> None:
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.step(km["tempo"], km["sobrevivencia"], where="post", color=COR)
    ax.fill_between(km["tempo"], km["ic_inf"], km["ic_sup"], step="post", alpha=0.15, color=COR)
    ax.set_xlabel("passo"); ax.set_xticks(PASSOS); ax.set_ylabel("P(sem regressão até o passo)")
    ax.set_ylim(0, 1.02); ax.grid(alpha=0.3)
    _salvar(fig, caminho)


def alem_da_semente(tabela: pd.DataFrame, caminho: Path) -> None:
    """Mudança em relação à semente (passo 0) por passo: média do delta com IC 95%, uma métrica por painel."""
    metricas = [m for m in ("taxa_regressao", "arch_violations", "max_ccn", "dup_pct", "loc", "doc_drift") if m in set(tabela.get("metrica", []))]
    fig, eixos = plt.subplots(2, 3, figsize=(12, 6.5))
    for ax, metrica in zip(eixos.flat, metricas):
        g = tabela[tabela["metrica"] == metrica].sort_values("passo")
        ax.axhline(0, color="black", lw=0.8)
        ax.plot(g["passo"], g["delta_media"], marker="o", color=COR)
        ax.fill_between(g["passo"], g["ic95_inf"], g["ic95_sup"], color=COR, alpha=0.15)
        ax.set_xlabel("passo"); ax.set_xticks(range(1, 11)); ax.grid(alpha=0.3)
        ax.set_ylabel(f"Δ em relação à semente\n{descritiva.UNIDADES[metrica]}", fontsize=8)
    for ax in list(eixos.flat)[len(metricas):]:
        ax.axis("off")
    fig.suptitle("Efeito além da semente: passo n − passo 0 da mesma cadeia (faixa: IC 95%)", fontsize=10)
    _salvar(fig, caminho)


def todas(df: pd.DataFrame, km: pd.DataFrame, alem: pd.DataFrame, pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    regressao_por_cadeia(df, pasta / "regressao_por_cadeia.png")
    regressao_acumulada(df, pasta / "regressao_acumulada.png")
    estrutura_por_passo(df, pasta / "estrutura_por_passo.png")
    cabe_tensiona(df, pasta / "cabe_tensiona.png")
    kaplan_meier(km, pasta / "kaplan_meier.png")
    alem_da_semente(alem, pasta / "alem_da_semente.png")
