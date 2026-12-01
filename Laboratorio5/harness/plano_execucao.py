"""Plano de execucao da coleta: tabela cadeia x modo x ordem x maquina, sorteada com semente fixa.

Uso:
    python -m harness.plano_execucao --cadeias-por-modo 12 --semente 118 --saida docs/s02/plano-de-execucao.csv

Balanceamento: dentro de cada modo, metade das cadeias em cada ordem e as maquinas diferindo em no maximo uma
cadeia (tambem dentro de cada ordem). Use --modos incremental para a coleta so no modo incremental. O sorteio nao usa o modulo random, cujo embaralhamento
pode mudar entre versoes do Python: ordena por SHA-256 de "semente:chave", reproduzivel em qualquer maquina.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

MODOS = ("incremental", "regenerado")
ORDENS = ("A", "B")
MAQUINAS = ("A", "B", "C")
COLUNAS = ("cadeia_id", "modo", "ordem", "maquina", "posicao_na_maquina")


def _chave(semente: int, texto: str) -> str:
    return hashlib.sha256(f"{semente}:{texto}".encode()).hexdigest()


def _sortear(itens: list, semente: int, rotulo: str) -> list:
    return sorted(itens, key=lambda i: _chave(semente, f"{rotulo}:{i}"))


def gerar(cadeias_por_modo: int, semente: int, maquinas: tuple[str, ...] = MAQUINAS,
          modos: tuple[str, ...] = MODOS) -> list[dict]:
    """Plano balanceado: dentro de cada modo, metade das cadeias em cada ordem (exige numero par) e as maquinas
    diferem em no maximo uma cadeia, tambem dentro de cada ordem. Com 1 modo e 10 cadeias: 5 por ordem, 4/3/3 por
    maquina."""
    if cadeias_por_modo % 2:
        raise ValueError("cadeias por modo deve ser par: metade em cada ordem (protocolo, secao 3)")
    plano: list[dict] = []
    for modo in modos:
        anel = _sortear(list(maquinas), semente, f"anel:{modo}")
        casas = []
        posicao = 0
        for ordem in ORDENS:  # metade das cadeias em cada ordem; o anel de maquinas continua de uma ordem para a outra
            for _ in range(cadeias_por_modo // 2):
                casas.append((ordem, anel[posicao % len(anel)]))
                posicao += 1
        # quem recebe qual numero de cadeia e sorteado, para o numero nao correlacionar com ordem nem maquina
        sorteadas = _sortear([(i, o, m) for i, (o, m) in enumerate(casas)], semente, f"celula:{modo}")
        for n, (_, ordem, maquina) in enumerate(sorteadas, start=1):
            plano.append({"cadeia_id": f"{modo[:3]}-{n:02d}", "modo": modo, "ordem": ordem,
                          "maquina": maquina, "posicao_na_maquina": 0})
    # fila de execucao em cada maquina: ordens (e modos) misturados, para a deriva do ambiente nao coincidir com um fator
    for maquina in maquinas:
        dela = [c for c in plano if c["maquina"] == maquina]
        fila = sorted(dela, key=lambda c: _chave(semente, f"fila:{maquina}:{c['cadeia_id']}"))
        for pos, c in enumerate(fila, start=1):
            c["posicao_na_maquina"] = pos
    return sorted(plano, key=lambda c: (c["maquina"], c["posicao_na_maquina"]))


def escrever(plano: list[dict], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(plano)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cadeias-por-modo", type=int, required=True)
    p.add_argument("--semente", type=int, default=118)
    p.add_argument("--modos", default=",".join(MODOS), help="modos separados por virgula (padrao: os dois)")
    p.add_argument("--saida", type=Path, default=Path("docs/s02/plano-de-execucao.csv"))
    a = p.parse_args(argv)
    modos = tuple(m.strip() for m in a.modos.split(",") if m.strip())
    for m in modos:
        if m not in MODOS:
            p.error(f"modo desconhecido: {m}")
    plano = gerar(a.cadeias_por_modo, a.semente, modos=modos)
    escrever(plano, a.saida)
    print(f"{len(plano)} cadeias em {a.saida} (semente {a.semente})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
