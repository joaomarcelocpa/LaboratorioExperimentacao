"""Sorteia a amostra da auditoria manual e prepara o material de leitura (docs/s02/auditoria-manual.md, issue #115).

Uso (da pasta Laboratorio5, depois de `python -m harness.consolidar`):
    python -m harness.amostra_auditoria

Protocolo (seção 2.1, escrito antes dos dados): cerca de 20 saídas, semente 13, estratificado por tipo de pedido
(proporcional) e por modo. Com a coleta só no modo incremental, o estrato de modo não se aplica; ficam 2 estratos
(cabe e tensiona, 50 passos cada), 10 saídas de cada.

Grava, sem ler nenhum diff antes do sorteio:
- `results/auditoria/amostra.csv`: as saídas sorteadas, com o commit de cada uma (tirado do bundle da cadeia);
- `results/auditoria/auditoria.csv`: uma linha por saída, com as colunas automáticas já preenchidas a partir de
  `results/processed/passos.csv` e as manuais vazias, para o auditor;
- `results/auditoria/diffs/cNN-pMM.diff`: o diff do passo (commit do passo anterior → commit do passo), para a leitura.
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parent.parent
PASSOS = LAB / "results" / "processed" / "passos.csv"
RAW = LAB / "results" / "raw"
SAIDA = LAB / "results" / "auditoria"
SEMENTE = 13
POR_ESTRATO = 10

COLUNAS_AUDITORIA = ["commit_id", "cadeia_id", "modo", "passo", "tipo_pedido", "funcionalidade_manual",
                     "regressao_manual", "violacao_arq_manual", "deriva_doc_manual", "regressao_automatico",
                     "violacao_arq_automatico", "deriva_doc_automatico", "regressao_tp_tn_fp_fn",
                     "violacao_arq_tp_tn_fp_fn", "deriva_doc_tp_tn_fp_fn", "observacao"]


def sortear(df: pd.DataFrame, semente: int = SEMENTE, por_estrato: int = POR_ESTRATO) -> pd.DataFrame:
    """Sorteio estratificado por tipo de pedido, reprodutível: ordena os passos por (cadeia, passo) e usa
    numpy.random.default_rng(semente) para escolher, sem reposição, `por_estrato` passos de cada tipo."""
    rng = np.random.default_rng(semente)
    exec_ = df[(df["step"] >= 1) & (df["status"] == "ok")].sort_values(["chain_id", "step"])
    partes = []
    for tipo in sorted(exec_["request_type"].unique()):
        g = exec_[exec_["request_type"] == tipo]
        idx = rng.choice(len(g), size=min(por_estrato, len(g)), replace=False)
        partes.append(g.iloc[sorted(idx)])
    return pd.concat(partes).sort_values(["chain_id", "step"], ignore_index=True)


def colunas_automaticas(df: pd.DataFrame, amostra: pd.DataFrame) -> pd.DataFrame:
    """O que as métricas automáticas disseram em cada passo sorteado.

    regressão: o passo aumentou `reg_failed` em relação ao passo anterior da cadeia (regressão nova no passo);
    violação: `arch_violations` aumentou; deriva: `doc_drift` > 0 no passo.
    """
    d = df.sort_values(["chain_id", "step"]).copy()
    ant = d.groupby("chain_id")
    d["reg_nova"] = (d["reg_failed"] - ant["reg_failed"].shift(1)).fillna(0) > 0
    d["viol_nova"] = (d["arch_violations"] - ant["arch_violations"].shift(1)).fillna(0) > 0
    d = d.set_index(["chain_id", "step"])
    sim = {True: "sim", False: "nao"}
    linhas = []
    for _, r in amostra.iterrows():
        x = d.loc[(r["chain_id"], r["step"])]
        linhas.append(dict(regressao_automatico=sim[bool(x["reg_nova"])],
                           violacao_arq_automatico=sim[bool(x["viol_nova"])],
                           deriva_doc_automatico=sim[bool(x["doc_drift"] > 0)]))
    return pd.DataFrame(linhas)


def _bundle(raw: Path, cadeia: int) -> Path:
    achados = list(raw.glob(f"maquina-*/workspaces/incremental-c{cadeia:02d}.bundle"))
    if len(achados) != 1:
        raise FileNotFoundError(f"bundle da cadeia {cadeia}: {achados}")
    return achados[0]


def commits_da_cadeia(bundle: Path, clone: Path) -> dict[int, str]:
    """passo -> commit, pelas mensagens 'passo N: ...' que o harness grava."""
    if not clone.exists():
        subprocess.run(["git", "clone", "-q", str(bundle), str(clone)], check=True)
    log = subprocess.run(["git", "log", "--all", "--format=%H %s"], cwd=clone, capture_output=True, text=True,
                         check=True).stdout
    commits = {}
    for linha in log.splitlines():
        sha, _, msg = linha.partition(" ")
        if msg.startswith("passo "):
            commits[int(msg.split()[1].rstrip(":"))] = sha
    return commits


def principal(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Sorteia a amostra da auditoria manual e grava os diffs.")
    ap.add_argument("--passos", type=Path, default=PASSOS)
    ap.add_argument("--raw", type=Path, default=RAW)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    a = ap.parse_args(argv)

    df = pd.read_csv(a.passos)
    amostra = sortear(df)
    diffs = a.saida / "diffs"
    diffs.mkdir(parents=True, exist_ok=True)
    shas = []
    with tempfile.TemporaryDirectory() as tmp:
        for cadeia in sorted(amostra["chain_id"].unique()):
            commits = commits_da_cadeia(_bundle(a.raw, int(cadeia)), Path(tmp) / f"c{int(cadeia):02d}")
            for _, r in amostra[amostra["chain_id"] == cadeia].iterrows():
                passo = int(r["step"])
                antes, depois = commits[passo - 1], commits[passo]
                texto = subprocess.run(["git", "diff", antes, depois], cwd=Path(tmp) / f"c{int(cadeia):02d}",
                                       capture_output=True, text=True, check=True).stdout
                (diffs / f"c{int(cadeia):02d}-p{passo:02d}.diff").write_text(texto)
                shas.append(((int(cadeia), passo), depois[:10]))
    amostra["commit_id"] = amostra.apply(lambda r: dict(shas)[(int(r["chain_id"]), int(r["step"]))], axis=1)
    amostra[["commit_id", "chain_id", "mode", "step", "request_id", "request_type"]].to_csv(
        a.saida / "amostra.csv", index=False)

    aud = pd.DataFrame({"commit_id": amostra["commit_id"], "cadeia_id": amostra["chain_id"],
                        "modo": amostra["mode"], "passo": amostra["step"], "tipo_pedido": amostra["request_type"]})
    aud = pd.concat([aud, colunas_automaticas(df, amostra)], axis=1)
    for c in COLUNAS_AUDITORIA:
        if c not in aud:
            aud[c] = ""
    aud[COLUNAS_AUDITORIA].to_csv(a.saida / "auditoria.csv", index=False)
    print(f"{len(amostra)} saídas sorteadas (semente {SEMENTE}): "
          f"{amostra['request_type'].value_counts().to_dict()}. Saídas em {a.saida}")


if __name__ == "__main__":
    principal()
