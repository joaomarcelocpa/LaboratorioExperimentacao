"""Simulação de poder para H1 no desenho com um modo só (incremental, 10 cadeias).

Desenho do Lab04 reaproveitado: Monte Carlo com default_rng(42), poder = proporção de p < alfa,
margem de erro de 95% da proporção e calibração pelo erro tipo I. Issue #122; documento em
docs/s02/simulacao-de-poder.md.

Processo gerador (calibrado com a coleta da máquina C): a suíte de regressão é fixa (os 30 testes
da semente) e uma regressão é um salto que persiste. Em cada passo 1..10 de uma cadeia:

    risco do passo = expit(logit(risco) + inclinacao_risco * (passo - 1) + u_cadeia), u ~ N(0, sd_cadeia)
    com esse risco, o passo quebra 1 + Poisson(tamanho - 1) testes que ainda passavam
    cada teste quebrado volta a passar no passo seguinte com probabilidade p_reparo

`reg_failed` do passo é o número de testes quebrados naquele momento. H1 ("a proporção de testes
que falham cresce com o passo") é verdadeira quando há acúmulo (p_reparo < 1 e risco > 0).
A hipótese nula usada no erro tipo I é o mesmo processo com p_reparo = 1: o agente quebra testes,
mas eles voltam a passar no passo seguinte, e a proporção não tem tendência.

Testes simulados, todos para o termo do passo, bicaudais:
  permutacao   o teste de H1 que entra no Holm (models.p_permutacao_inclinacao; 999 permutações por repetição);
  inclinacao_t teste t de uma amostra nas inclinações por cadeia (taxa ~ passo, MQO), resumo por cadeia;
  gee          a sensibilidade do pipeline (GEE binomial, correlação permutável);
  glmm         o GLMM do pipeline (models.glmm_regressao, Bayes variacional); caro, menos repetições.
O GLMM e o GEE aparecem para mostrar o erro tipo I deles: com testes que quebram em bloco, os dois
rejeitam H0 verdadeira bem mais que 5%, e por isso H1 usa a permutação (docs/s02/simulacao-de-poder.md).
Repetição em que o modelo não é estimável (nenhum teste quebrou em nenhuma cadeia) conta como não rejeição,
como no pipeline. Poder com alfa = 0,05 e com alfa = 0,05/6 (o pior caso do Holm na família de 6 testes).
"""

from __future__ import annotations

import argparse
import time
import warnings
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ALFA = 0.05
FAMILIA_HOLM = 6
SEMENTE = 42
REPETICOES = 2000
REPETICOES_GLMM = 300
GRADE_CADEIAS = (3, 5, 8, 10, 12, 15)
CADEIAS_DO_DESENHO = 10
ALVO_PODER = 0.80
PASSOS = 10

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "results" / "power"


@dataclass(frozen=True)
class Processo:
    """Parâmetros do processo de regressão acumulada (padrão: estimativas das máquinas A e C após o D6, ver estimar_parametros)."""

    risco: float = 0.017           # P(o passo quebra testes) no passo 1: 1 evento em 60 passos (máquinas A e C, após o D6)
    inclinacao_risco: float = 0.0  # logit por passo: o risco muda ao longo da cadeia? (0 = constante)
    sd_cadeia: float = 0.5         # desvio-padrão do efeito da cadeia no logit do risco (suposição: 3 cadeias não estimam)
    tamanho: float = 2.0           # testes quebrados por evento, em média (o único evento, inc-10 P2, quebrou 2)
    p_reparo: float = 0.0          # P(um teste quebrado volta a passar no passo seguinte): 0 de 16 testes-passo expostos
    reg_total: int = 30            # suíte de regressão fixa (os 30 testes da semente)

    def com(self, **kw) -> "Processo":
        return replace(self, **kw)


def _logit(p):
    return np.log(p / (1 - p))


def simular(proc: Processo, k: int, reps: int, rng) -> np.ndarray:
    """Testes quebrados por passo, formato (reps, k, PASSOS + 1); o passo 0 (semente) tem 0."""
    u = rng.normal(0, proc.sd_cadeia, size=(reps, k))
    quebrados = np.zeros((reps, k), dtype=int)
    saida = np.zeros((reps, k, PASSOS + 1), dtype=int)
    for passo in range(1, PASSOS + 1):
        if proc.p_reparo > 0:
            quebrados -= rng.binomial(quebrados, proc.p_reparo)
        eta = _logit(proc.risco) + proc.inclinacao_risco * (passo - 1) + u
        evento = rng.random((reps, k)) < 1 / (1 + np.exp(-eta))
        novos = 1 + rng.poisson(max(proc.tamanho - 1, 0), size=(reps, k))
        quebrados = quebrados + np.where(evento, np.minimum(novos, proc.reg_total - quebrados), 0)
        saida[:, :, passo] = quebrados
    return saida


def como_csv(contagens: np.ndarray, reg_total: int) -> pd.DataFrame:
    """Uma repetição (k, PASSOS + 1) no formato mínimo que models.glmm_regressao lê."""
    k = contagens.shape[0]
    return pd.DataFrame({
        "chain_id": np.repeat(np.arange(1, k + 1), PASSOS + 1),
        "mode": "incremental",
        "step": np.tile(np.arange(PASSOS + 1), k),
        "reg_total": reg_total,
        "reg_failed": contagens.ravel(),
        "status": "ok",
        "request_type": "cabe",
        "request_id": np.tile(["P0"] + [f"P{i}" for i in range(1, PASSOS + 1)], k),
        "agent_ran_tests": 1,
    })


def _p_inclinacao_t(contagens: np.ndarray, reg_total: int) -> np.ndarray:
    """p do teste t de uma amostra nas inclinações por cadeia, para cada repetição (vetorizado)."""
    passos = np.arange(1, PASSOS + 1, dtype=float)
    taxa = contagens[:, :, 1:] / reg_total
    x = passos - passos.mean()
    incl = (taxa * x).sum(axis=-1) / (x**2).sum()  # (reps, k)
    with warnings.catch_warnings(), np.errstate(invalid="ignore", divide="ignore"):
        warnings.simplefilter("ignore")
        p = stats.ttest_1samp(incl, 0.0, axis=1).pvalue
    return np.where(np.isfinite(p), p, 1.0)


N_PERM_SIMULACAO = 999


def _p_permutacao(contagens: np.ndarray, reg_total: int, rng) -> np.ndarray:
    """p da permutação de H1 para cada repetição de `contagens` (reps, k, PASSOS + 1)."""
    from analysis import models
    passos = np.arange(1, PASSOS + 1)
    out = np.empty(len(contagens))
    for i, c in enumerate(contagens):
        taxa = 100 * c[:, 1:] / reg_total
        _, out[i] = models.p_permutacao_inclinacao(list(taxa), [passos] * len(taxa), N_PERM_SIMULACAO, rng)
    return np.where(np.isfinite(out), out, 1.0)


def _p_modelo(contagens: np.ndarray, reg_total: int, qual: str) -> float:
    from analysis import models
    try:
        df = como_csv(contagens, reg_total)
        t = models.glmm_regressao(df) if qual == "glmm" else models.glmm_sensibilidade(df)
        p = float(t.set_index("termo").loc["step", "p"])
    except Exception:  # não estimável (sem regressão em nenhuma cadeia) ou ajuste que falhou
        return 1.0
    return p if np.isfinite(p) else 1.0


def poder(proc: Processo, k: int, reps: int = REPETICOES, seed: int = SEMENTE, testes=("permutacao", "inclinacao_t", "gee"),
          reps_glmm: int = REPETICOES_GLMM) -> pd.DataFrame:
    """Uma linha por teste: poder com alfa e com alfa/6, e a fração de repetições sem nenhuma regressão."""
    rng = np.random.default_rng(seed)
    cont = simular(proc, k, reps, rng)
    linhas = []
    for teste in testes:
        n = min(reps, reps_glmm) if teste == "glmm" else reps
        if teste == "inclinacao_t":
            p = _p_inclinacao_t(cont[:n], proc.reg_total)
        elif teste == "permutacao":
            p = _p_permutacao(cont[:n], proc.reg_total, np.random.default_rng(seed + 1))
        else:
            p = np.array([_p_modelo(cont[i], proc.reg_total, teste) for i in range(n)])
        for alfa, rotulo in ((ALFA, "alfa"), (ALFA / FAMILIA_HOLM, "alfa_holm_pior_caso")):
            v = float(np.mean(p < alfa))
            linhas.append({"teste": teste, "nivel": rotulo, "alfa": alfa, "cadeias": k, "poder": v,
                           "margem_erro_95": margem_de_erro(v, n), "repeticoes": n})
    sem = float(np.mean(cont[:, :, -1].sum(axis=1) == 0))
    return pd.DataFrame(linhas).assign(repeticoes_sem_regressao=sem)


def margem_de_erro(p: float, reps: int) -> float:
    return float(1.96 * np.sqrt(p * (1 - p) / reps))


# Cenários do risco por passo (o "tamanho do efeito" de H1 neste processo): metade, o observado e o dobro.
def cenarios(risco: float) -> dict[str, float]:
    return {"baixo": risco / 2, "observado": risco, "alto": risco * 2}


def tabela_de_poder(proc: Processo, grade=GRADE_CADEIAS, reps: int = REPETICOES, reps_glmm: int = REPETICOES_GLMM,
                    seed: int = SEMENTE, testes=("permutacao", "inclinacao_t", "gee")) -> pd.DataFrame:
    partes = []
    for nome, risco in cenarios(proc.risco).items():
        for k in grade:
            partes.append(poder(proc.com(risco=risco), k, reps, seed, testes, reps_glmm).assign(cenario=nome, risco=risco))
    return pd.concat(partes, ignore_index=True)


def erro_tipo_i(proc: Processo, k: int = CADEIAS_DO_DESENHO, reps: int = REPETICOES, reps_glmm: int = REPETICOES_GLMM,
                seed: int = SEMENTE, testes=("permutacao", "inclinacao_t", "gee", "glmm"), riscos=(0.067, 0.15, 0.3)) -> pd.DataFrame:
    """Sob H0 (p_reparo = 1: quebra e conserta, sem acúmulo), a taxa de rejeição deve ficar perto de alfa."""
    partes = [poder(proc.com(risco=r, p_reparo=1.0), k, reps, seed, testes, reps_glmm).assign(risco=r) for r in riscos]
    return pd.concat(partes, ignore_index=True)


SENSIBILIDADE = {
    "sd_cadeia": (0.0, 0.5, 1.0, 1.5),
    "tamanho": (1.0, 2.0, 5.0, 8.0),
    "p_reparo": (0.0, 0.2, 0.5),
}


def sensibilidade(proc: Processo, k: int = CADEIAS_DO_DESENHO, reps: int = REPETICOES, reps_glmm: int = REPETICOES_GLMM,
                  seed: int = SEMENTE, testes=("permutacao", "inclinacao_t")) -> pd.DataFrame:
    """Poder com k cadeias variando um parâmetro incerto por vez (os outros no valor observado)."""
    partes = []
    for parametro, valores in SENSIBILIDADE.items():
        for v in valores:
            partes.append(poder(proc.com(**{parametro: v}), k, reps, seed, testes, reps_glmm).assign(parametro=parametro, valor=v))
    return pd.concat(partes, ignore_index=True)


def cadeias_necessarias(tabela: pd.DataFrame, cenario: str = "observado", teste: str = "permutacao", nivel: str = "alfa",
                        alvo: float = ALVO_PODER) -> int | None:
    """Menor número de cadeias da grade que atinge o poder-alvo; None se nenhum atinge."""
    t = tabela[(tabela["cenario"] == cenario) & (tabela["teste"] == teste) & (tabela["nivel"] == nivel) & (tabela["poder"] >= alvo)]
    return int(t["cadeias"].min()) if len(t) else None


def estimar_parametros(df: pd.DataFrame, base: Processo | None = None) -> tuple[Processo, pd.DataFrame]:
    """Estima risco, tamanho e reparo a partir do CSV por passo (modo incremental, passos ok).

    Evento: passo em que reg_failed sobe em relação ao passo anterior da mesma cadeia. Reparo: testes
    que deixam de falhar (queda de reg_failed) sobre os testes que estavam quebrados. sd_cadeia não é
    estimado (precisa de muitas cadeias); fica a suposição de `base`, coberta pela sensibilidade.
    Devolve também a tabela com o que foi contado.
    """
    proc = base or Processo()
    d = df[(df["mode"] == "incremental") & (df["status"] == "ok")].sort_values(["chain_id", "step"]).copy()
    d["reg_failed"] = d["reg_failed"].astype(int)
    d["anterior"] = d.groupby("chain_id")["reg_failed"].shift()
    passos = d[d["step"] >= 1].dropna(subset=["anterior"])
    subida = passos["reg_failed"] - passos["anterior"]
    eventos = int((subida > 0).sum())
    expostos = int(passos["anterior"].sum())
    reparados = int((-subida[subida < 0]).sum())
    contagem = pd.DataFrame([{
        "cadeias": int(d["chain_id"].nunique()), "passos": len(passos), "eventos": eventos,
        "testes_quebrados_por_evento": float(subida[subida > 0].mean()) if eventos else np.nan,
        "teste_passo_quebrado": expostos, "reparados": reparados,
        "reg_total": int(d["reg_total"].astype(int).mode().iloc[0]) if len(d) else proc.reg_total,
    }])
    risco = eventos / len(passos) if len(passos) else proc.risco
    return proc.com(
        risco=float(np.clip(risco, 0.005, 0.9)) if eventos else proc.risco,
        tamanho=float(contagem["testes_quebrados_por_evento"].iloc[0]) if eventos else proc.tamanho,
        p_reparo=reparados / expostos if expostos else proc.p_reparo,
        reg_total=int(contagem["reg_total"].iloc[0]),
    ), contagem


def principal(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Simulação de poder de H1 (um modo, 10 cadeias).")
    ap.add_argument("--dados", type=Path, nargs="*", default=sorted((RAIZ / "results" / "raw").glob("maquina-*/passos.csv")),
                    help="CSV(s) por passo para estimar os parâmetros (padrão: todas as máquinas em results/raw)")
    ap.add_argument("--repeticoes", type=int, default=REPETICOES)
    ap.add_argument("--repeticoes-glmm", type=int, default=REPETICOES_GLMM)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args(argv)

    from analysis.schema import carregar
    inicio = time.monotonic()
    dados = pd.concat([carregar(c) for c in args.dados], ignore_index=True) if args.dados else None
    proc, contagem = estimar_parametros(dados) if dados is not None else (Processo(), pd.DataFrame())
    args.saida.mkdir(parents=True, exist_ok=True)
    contagem.assign(fontes=";".join(str(c.relative_to(RAIZ)) if c.is_absolute() and c.is_relative_to(RAIZ) else str(c) for c in args.dados)) \
        .to_csv(args.saida / "parametros_estimados.csv", index=False)
    (args.saida / "parametros.txt").write_text(repr(proc) + "\n")

    r, g = args.repeticoes, args.repeticoes_glmm
    tab = tabela_de_poder(proc, reps=r, reps_glmm=g)
    tab.to_csv(args.saida / "poder.csv", index=False)
    erro1 = erro_tipo_i(proc, reps=r, reps_glmm=g)
    erro1.to_csv(args.saida / "erro_tipo_i.csv", index=False)
    sens = sensibilidade(proc, reps=r, reps_glmm=g)
    sens.to_csv(args.saida / "sensibilidade.csv", index=False)

    print(repr(proc))
    for cen in cenarios(proc.risco):
        print(f"{cen:9s}: cadeias para poder >= {ALVO_PODER:.0%} (permutação, alfa 0,05/6) = {cadeias_necessarias(tab, cen, nivel='alfa_holm_pior_caso')}")
    k10 = tab[(tab["cadeias"] == CADEIAS_DO_DESENHO) & (tab["nivel"] == "alfa")]
    print(k10.pivot_table(index="cenario", columns="teste", values="poder").round(3).to_string())
    print("erro tipo I (k=10):")
    print(erro1[erro1["nivel"] == "alfa"][["risco", "teste", "poder"]].round(3).to_string(index=False))
    print(f"{time.monotonic() - inicio:.0f} s")


if __name__ == "__main__":
    principal()
