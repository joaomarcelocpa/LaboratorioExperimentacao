"""Codificação das decisões do Claude Code: amostra de calibração, diffs para leitura e kappa de Cohen (#114, #121).

Uso (da pasta Laboratorio5, depois de `python -m harness.consolidar`):
    python -m analysis.codificacao amostra                      # sorteia a calibração e grava os diffs
    python -m analysis.codificacao kappa A.csv B.csv [C.csv]    # kappa por categoria e tabela de discordâncias
                                                                # com 3 avaliadores: pares (Cohen) e Fleiss

Amostra (livro de códigos, "Protocolo de calibração"): 20% dos commits (mínimo 20), semente 7, estratificada por
tipo de pedido (cabe e tensiona, mesmo número de cada). Com a coleta só no modo incremental, o estrato de modo não
se aplica. O sorteio não lê nenhum diff.

Kappa: por categoria (LOC, EST_C, EST_I, TST, DOC). Como um commit pode receber mais de um código por categoria,
o "rótulo" do commit na categoria é o conjunto de códigos (ordenado); dois avaliadores concordam se os conjuntos
são iguais. É a leitura mais severa; `kappa_por_codigo` dá também o kappa binário de cada código.
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parent.parent
PASSOS = LAB / "results" / "processed" / "passos.csv"
RAW = LAB / "results" / "raw"
SAIDA = LAB / "results" / "codificacao"
SEMENTE = 7
FRACAO = 0.20
MINIMO = 20
CATEGORIAS = ["LOC", "EST_C", "EST_I", "TST", "DOC"]
COLUNAS = ["cadeia_id", "modo", "passo", "pedido", "tipo_pedido", *CATEGORIAS, "observacao"]


def sortear(df: pd.DataFrame, semente: int = SEMENTE) -> pd.DataFrame:
    """Calibração: max(20% dos commits, 20), igual número de cada tipo de pedido, sem reposição."""
    exec_ = df[(df["step"] >= 1) & (df["status"] == "ok")].sort_values(["chain_id", "step"])
    total = max(MINIMO, int(np.ceil(FRACAO * len(exec_))))
    tipos = sorted(exec_["request_type"].unique())
    por_tipo = int(np.ceil(total / len(tipos)))
    rng = np.random.default_rng(semente)
    partes = []
    for t in tipos:
        g = exec_[exec_["request_type"] == t]
        idx = rng.choice(len(g), size=min(por_tipo, len(g)), replace=False)
        partes.append(g.iloc[sorted(idx)])
    return pd.concat(partes).sort_values(["chain_id", "step"], ignore_index=True)


def _commits(bundle: Path, clone: Path) -> dict[int, str]:
    from harness.amostra_auditoria import commits_da_cadeia
    return commits_da_cadeia(bundle, clone)


def gravar_amostra(df: pd.DataFrame, raw: Path, saida: Path) -> pd.DataFrame:
    from harness.amostra_auditoria import _bundle
    amostra = sortear(df)
    diffs = saida / "diffs"
    diffs.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for cadeia in sorted(amostra["chain_id"].unique()):
            clone = Path(tmp) / f"c{int(cadeia):02d}"
            commits = _commits(_bundle(raw, int(cadeia)), clone)
            for _, r in amostra[amostra["chain_id"] == cadeia].iterrows():
                p = int(r["step"])
                texto = subprocess.run(["git", "diff", commits[p - 1], commits[p]], cwd=clone, capture_output=True,
                                       text=True, check=True).stdout
                (diffs / f"c{int(cadeia):02d}-p{p:02d}.diff").write_text(texto)
    modelo = pd.DataFrame({"cadeia_id": amostra["chain_id"], "modo": amostra["mode"], "passo": amostra["step"],
                           "pedido": amostra["request_id"], "tipo_pedido": amostra["request_type"]})
    modelo.to_csv(saida / "amostra-calibracao.csv", index=False)
    return modelo


def _rotulo(v) -> str:
    if pd.isna(v) or str(v).strip() == "":
        return ""
    return "+".join(sorted(c.strip() for c in str(v).split(",") if c.strip()))


def kappa_cohen(a: list[str], b: list[str]) -> float:
    """Kappa de Cohen entre dois vetores de rótulos. Com concordância esperada 1 (tudo igual), devolve 1.0."""
    n = len(a)
    if n == 0 or n != len(b):
        raise ValueError("vetores vazios ou de tamanhos diferentes")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def _juntar(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    chave = ["cadeia_id", "passo"]
    j = a.merge(b, on=chave, suffixes=("_a", "_b"))
    if len(j) != len(a) or len(j) != len(b):
        raise ValueError(f"os dois arquivos não cobrem os mesmos commits (A {len(a)}, B {len(b)}, em comum {len(j)})")
    return j


def kappa_por_categoria(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    j = _juntar(a, b)
    linhas = []
    for c in CATEGORIAS:
        ra, rb = j[f"{c}_a"].map(_rotulo).tolist(), j[f"{c}_b"].map(_rotulo).tolist()
        if "" in ra or "" in rb:
            raise ValueError(f"categoria {c} com commit sem código")
        linhas.append(dict(categoria=c, n=len(j), concordancia=round(sum(x == y for x, y in zip(ra, rb)) / len(j), 3),
                           kappa=round(kappa_cohen(ra, rb), 3)))
    return pd.DataFrame(linhas)


def kappa_fleiss(rotulos: list[list[str]]) -> float:
    """Kappa de Fleiss: `rotulos[i]` são os rótulos que os avaliadores deram ao item i (mesmo número de avaliadores)."""
    n_itens, m = len(rotulos), len(rotulos[0])
    if n_itens == 0 or any(len(r) != m for r in rotulos) or m < 2:
        raise ValueError("itens vazios ou número de avaliadores diferente")
    cats = sorted({x for r in rotulos for x in r})
    cont = [[r.count(c) for c in cats] for r in rotulos]
    p_i = [(sum(x * x for x in linha) - m) / (m * (m - 1)) for linha in cont]
    p_j = [sum(linha[j] for linha in cont) / (n_itens * m) for j in range(len(cats))]
    pe = sum(x * x for x in p_j)
    po = sum(p_i) / n_itens
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def kappa_tres(a: pd.DataFrame, b: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """Cohen por par e Fleiss dos três, por categoria."""
    ab, ac, bc = kappa_por_categoria(a, b), kappa_por_categoria(a, c), kappa_por_categoria(b, c)
    j = _juntar(_juntar(a, b)[["cadeia_id", "passo"]], c[["cadeia_id", "passo"]])
    linhas = []
    for i, cat in enumerate(CATEGORIAS):
        por_id = {}
        for nome, d in (("a", a), ("b", b), ("c", c)):
            por_id[nome] = {(r["cadeia_id"], r["passo"]): _rotulo(r[cat]) for _, r in d.iterrows()}
        itens = [[por_id[n][(r["cadeia_id"], r["passo"])] for n in "abc"] for _, r in j.iterrows()]
        linhas.append(dict(categoria=cat, n=len(j), kappa_AB=ab.iloc[i]["kappa"], kappa_AC=ac.iloc[i]["kappa"],
                           kappa_BC=bc.iloc[i]["kappa"], fleiss=round(kappa_fleiss(itens), 3)))
    return pd.DataFrame(linhas)


def kappa_por_codigo(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    j = _juntar(a, b)
    linhas = []
    for c in CATEGORIAS:
        sa = j[f"{c}_a"].map(lambda v: set(_rotulo(v).split("+")) - {""})
        sb = j[f"{c}_b"].map(lambda v: set(_rotulo(v).split("+")) - {""})
        for cod in sorted(set().union(*sa, *sb)):
            x = [str(cod in s) for s in sa]
            y = [str(cod in s) for s in sb]
            linhas.append(dict(categoria=c, codigo=cod, em_a=x.count("True"), em_b=y.count("True"),
                               kappa=round(kappa_cohen(x, y), 3)))
    return pd.DataFrame(linhas)


def discordancias(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    j = _juntar(a, b)
    linhas = []
    for _, r in j.iterrows():
        for c in CATEGORIAS:
            if _rotulo(r[f"{c}_a"]) != _rotulo(r[f"{c}_b"]):
                linhas.append(dict(cadeia_id=r["cadeia_id"], passo=r["passo"], categoria=c,
                                   codigo_a=_rotulo(r[f"{c}_a"]), codigo_b=_rotulo(r[f"{c}_b"])))
    return pd.DataFrame(linhas, columns=["cadeia_id", "passo", "categoria", "codigo_a", "codigo_b"])


def principal(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("amostra")
    s.add_argument("--passos", type=Path, default=PASSOS)
    s.add_argument("--raw", type=Path, default=RAW)
    s.add_argument("--saida", type=Path, default=SAIDA)
    k = sub.add_parser("kappa")
    k.add_argument("avaliador_1", type=Path)
    k.add_argument("avaliador_2", type=Path)
    k.add_argument("avaliador_3", type=Path, nargs="?")
    a = ap.parse_args(argv)
    if a.cmd == "amostra":
        m = gravar_amostra(pd.read_csv(a.passos), a.raw, a.saida)
        print(f"{len(m)} commits sorteados (semente {SEMENTE}): {m['tipo_pedido'].value_counts().to_dict()}")
    else:
        x, y = pd.read_csv(a.avaliador_1, dtype=str), pd.read_csv(a.avaliador_2, dtype=str)
        x["passo"], y["passo"] = x["passo"].astype(int), y["passo"].astype(int)
        if a.avaliador_3:
            z = pd.read_csv(a.avaliador_3, dtype=str)
            z["passo"] = z["passo"].astype(int)
            print(kappa_tres(x, y, z).to_string(index=False))
            print()
        print(kappa_por_categoria(x, y).to_string(index=False))
        print()
        print(kappa_por_codigo(x, y).to_string(index=False))
        print()
        print(discordancias(x, y).to_string(index=False))


if __name__ == "__main__":
    principal()
