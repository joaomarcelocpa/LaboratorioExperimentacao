"""Pipeline de análise: CSV por passo -> tabelas e figuras (desenho com um modo só: incremental).

    python -m analysis.run --sintetico                       # dados sintéticos
    python -m analysis.run --entrada results/raw/maquina-C/passos.csv
    python -m analysis.run --entrada a.csv b.csv c.csv       # várias máquinas juntas

O formato do CSV é o mesmo nos dois casos (analysis/schema.py). Linhas do modo regenerado,
que saiu do desenho (docs/s02/escopo-da-coleta.md), são descartadas com aviso. Saídas:

    <saida>/descritiva/         tabelas por passo e tipo de pedido (#123)
    <saida>/figures/            gráficos (#123 e #125)
    <saida>/modelos/            GLMM, permutação de H1 e H5, curvas de crescimento, H3 e diagnóstico (#124)
    <saida>/sobrevivencia/      Kaplan-Meier e sensibilidade ao tratamento da falha (#125)
    <saida>/alem-da-semente/    mudança em relação ao passo 0 da mesma cadeia (#125)
    <saida>/testes_holm.csv     família confirmatória com p e p de Holm (#125)

Um modelo que não é estimável com os dados (desfecho sem variação, uma cadeia só) não derruba o
pipeline: a tabela dele sai com a linha "(não estimável)" e o motivo, e o teste fica na família
de Holm com p NaN.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import descritiva, diagnostico, figuras, models, survival
from analysis.schema import carregar, validar
from analysis.synthetic import gerar

RAIZ = Path(__file__).resolve().parent.parent

# Subpasta de cada tabela dentro da pasta de saída (issues #123, #124 e #125).
PASTAS = {
    "resumo_da_coleta": "descritiva", "por_passo": "descritiva", "por_passo_completa": "descritiva",
    "por_tipo_de_pedido": "descritiva",
    "glmm": "modelos", "glmm_sensibilidade": "modelos", "glmm_covariaveis": "modelos", "diagnostico": "modelos", "crescimento": "modelos",
    "h5_tipo_de_pedido": "modelos", "variancia_entre_cadeias": "modelos", "h3_tendencia": "modelos",
    "h1_permutacao": "modelos", "h5_permutacao": "modelos",
    "tempos_ate_regressao": "sobrevivencia", "kaplan_meier": "sobrevivencia", "kaplan_meier_sensibilidade": "sobrevivencia",
    "alem_da_semente": "alem-da-semente",
    "testes_holm": ".",
}

# Desfechos das curvas de crescimento: files_touched e dup_pct são H2 (confirmatórios); arch_violations é exploratório.
DESFECHOS_CRESCIMENTO = ("arch_violations", "files_touched", "dup_pct")


def _nao_estimavel(erro: Exception, **extra) -> pd.DataFrame:
    return pd.DataFrame([{"termo": "(não estimável)", "p": np.nan, "erro": str(erro), **extra}])


def _p(tabela: pd.DataFrame, termo: str, **filtro) -> float:
    t = tabela
    for coluna, valor in filtro.items():
        t = t[t[coluna] == valor]
    t = t[t["termo"] == termo] if "termo" in t else t.iloc[0:0]
    return float(t["p"].iloc[0]) if len(t) else float("nan")


def _sobrevivencia(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Kaplan-Meier do passo da 1ª regressão (uma curva) e sensibilidade ao tratamento da cadeia que falhou."""
    sens = []
    for tratamento in survival.TRATAMENTOS_DA_FALHA:
        t = survival.tempos_ate_regressao(df, falha=tratamento)
        km = survival.kaplan_meier(t["tempo"], t["evento"]) if len(t) else pd.DataFrame(columns=["tempo", "sobrevivencia"])
        sens.append({"falha_tratada_como": tratamento, "cadeias": len(t), "eventos": int(t["evento"].sum()),
                     "sobrevivencia_no_fim": float(km["sobrevivencia"].iloc[-1]) if len(km) else float("nan")})
        if tratamento == "censura":
            principal_t, principal_km = t, km
    return {"tempos_ate_regressao": principal_t, "kaplan_meier": principal_km, "kaplan_meier_sensibilidade": pd.DataFrame(sens)}


def familia_holm(h1: pd.DataFrame, crescimento: pd.DataFrame, h5: pd.DataFrame, h3: pd.DataFrame) -> pd.DataFrame:
    """Família confirmatória de docs/s01/plano-de-analise.md, seção 4: 6 testes.

    H1 e H5 usam o p dos testes de permutação dentro da cadeia, e não o do GLMM (a simulação de poder,
    docs/s02/simulacao-de-poder.md, mostrou que o GLMM rejeita H0 verdadeira com frequência muito acima de 5%).
    """
    familia = [
        ("H1", "permutação: inclinação da taxa de regressão com o passo", float(h1["p"].iloc[0])),
        ("H2", "crescimento files_touched: inclinação do passo", _p(crescimento, "step", desfecho="files_touched")),
        ("H2", "crescimento dup_pct: inclinação do passo", _p(crescimento, "step", desfecho="dup_pct")),
        ("H3", "variância de arch_violations entre cadeias × passo (Spearman)", float(h3["p"].iloc[0])),
        ("H5", "permutação: pedido que tensiona (testes que passam a falhar)", float(h5["p"].iloc[0])),
        ("H5", "permutação: pedido que tensiona (violações novas)", float(h5["p"].iloc[1])),
    ]
    return models.holm(pd.DataFrame(familia, columns=["hipotese", "teste", "p"]), conta_nao_estimaveis=True)


def analisar(df: pd.DataFrame, saida: Path) -> dict[str, pd.DataFrame]:
    descartadas = int((df["mode"] != models.MODO).sum())
    if descartadas:
        print(f"aviso: {descartadas} linha(s) de outro modo descartada(s); o desenho tem só o modo {models.MODO}")
    df = models.so_incremental(df)
    out: dict[str, pd.DataFrame] = dict(descritiva.tabelas(df))

    # Plano B (plano de análise, seção 3): se o GLMM não for estimável, o GEE vira o modelo principal.
    try:
        gee = models.glmm_sensibilidade(df)
    except Exception as erro:
        gee = _nao_estimavel(erro)
    try:
        glmm, fonte = models.glmm_regressao(df), "GLMM"
    except Exception as erro:
        glmm, fonte = gee.copy(), f"GEE (plano B: {erro})"
    out["glmm"], out["glmm_sensibilidade"] = glmm.assign(modelo=fonte), gee
    try:
        out["glmm_covariaveis"] = models.glmm_covariaveis(df)
    except Exception as erro:
        out["glmm_covariaveis"] = _nao_estimavel(erro)

    out.update(_sobrevivencia(df))

    curvas = []
    for desfecho in DESFECHOS_CRESCIMENTO:
        try:
            curvas.append(models.curva_de_crescimento(df, desfecho))
        except Exception as erro:
            curvas.append(_nao_estimavel(erro, desfecho=desfecho))
    out["crescimento"] = crescimento = pd.concat(curvas, ignore_index=True)
    out["h5_tipo_de_pedido"] = models.efeito_tipo_de_pedido(df)
    out["h1_permutacao"] = models.h1_permutacao(df)
    out["h5_permutacao"] = models.h5_permutacao(df)
    var = models.variancia_entre_cadeias(df)
    out["variancia_entre_cadeias"] = var
    out["h3_tendencia"] = var.attrs["tendencia"]
    out["alem_da_semente"] = models.alem_da_semente(df)
    out["diagnostico"] = diagnostico.diagnosticar(df, glmm, gee, fonte, desfechos=DESFECHOS_CRESCIMENTO)
    out["testes_holm"] = familia_holm(out["h1_permutacao"], crescimento, out["h5_permutacao"], out["h3_tendencia"])

    for nome, tabela in out.items():
        pasta = saida / PASTAS[nome]
        pasta.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(pasta / f"{nome}.csv", index=False)
    figuras.todas(df, out["kaplan_meier"], out["alem_da_semente"], saida / "figures")
    return out


def principal(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Pipeline de análise do Lab05 (só modo incremental).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sintetico", action="store_true", help="gera e analisa dados sintéticos")
    g.add_argument("--entrada", type=Path, nargs="+", help="CSV(s) por passo; vários são concatenados (uma máquina por arquivo)")
    ap.add_argument("--cadeias", type=int, default=10, help="cadeias no sintético")
    ap.add_argument("--saida", type=Path, default=None)
    args = ap.parse_args(argv)

    if args.sintetico:
        df = gerar(args.cadeias)
        pasta_dados = RAIZ / "data" / "synthetic"
        pasta_dados.mkdir(parents=True, exist_ok=True)
        df.to_csv(pasta_dados / "passos_sintetico.csv", index=False)
        saida = args.saida or RAIZ / "results" / "sintetico"
    else:
        df = pd.concat([carregar(c) for c in args.entrada], ignore_index=True)
        nome = args.entrada[0].stem if len(args.entrada) == 1 else "coleta"
        saida = args.saida or RAIZ / "results" / nome
    erros = validar(df)
    if erros:
        raise SystemExit("CSV inválido:\n - " + "\n - ".join(erros))
    out = analisar(df, saida)
    print(f"{len(df)} linhas, {df['chain_id'].nunique()} cadeias. Saídas em {saida}")
    print(out["testes_holm"].round(4).to_string(index=False))


if __name__ == "__main__":
    principal()
