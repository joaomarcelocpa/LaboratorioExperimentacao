"""Consolida e valida os dados brutos das tres maquinas (issues #132 e #120).

Uso (da pasta Laboratorio5):
    python -m harness.consolidar

Le `results/raw/maquina-<X>/passos.csv`, `execucoes.jsonl` e `ambiente-*.json`, sem altera-los, e grava:
- `results/processed/passos.csv`: as linhas das tres maquinas, colunas do esquema, ordenadas por cadeia e passo;
- `results/processed/validacao/*.csv`: tabelas do relatorio de validacao (`docs/s02/validacao-dos-dados.md`);
- `results/metadados.json`: versoes, datas, hosts e checksums SHA-256 dos brutos.

Os processados sao regeneraveis a partir dos brutos: rodar de novo sobre os mesmos brutos da os mesmos arquivos.
Para se o CSV consolidado nao passar em `analysis.schema.validar` ou nao bater com o plano de execucao.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from analysis.schema import NOMES, carregar, validar

LAB = Path(__file__).resolve().parent.parent
RAW = LAB / "results" / "raw"
PLANO = LAB / "docs" / "s02" / "plano-de-execucao.csv"
SAIDA = LAB / "results" / "processed"
METADADOS = LAB / "results" / "metadados.json"

# Desfechos em que se procuram valores atipicos, comparando a mesma tarefa (pedido) entre cadeias.
METRICAS_OUTLIER = ("cost_usd", "duration_s", "turns", "loc")
# Eventos do execucoes.jsonl que registram algo fora do fluxo normal (desvios, descartes, retomadas).
EVENTOS_ESPECIAIS = ("interrompido", "cadeia_censurada", "censura_desfeita", "cadeia_descartada",
                     "passo_descartado_na_retomada", "remedicao")


def _maquinas(raw: Path) -> list[str]:
    return sorted(p.name.removeprefix("maquina-") for p in raw.glob("maquina-*") if (p / "passos.csv").exists())


def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _eventos(raw: Path, maquina: str) -> list[dict]:
    """Eventos do execucoes.jsonl, com `_descartado` = True nos que pertencem a uma execucao depois descartada.

    O log so cresce: quando uma cadeia e descartada (`cadeia_descartada`), os eventos dela anteriores ao descarte
    continuam no arquivo, mas nao correspondem a nenhuma linha do passos.csv.
    """
    caminho = raw / f"maquina-{maquina}" / "execucoes.jsonl"
    if not caminho.exists():
        return []
    eventos = [json.loads(linha) for linha in caminho.read_text().splitlines() if linha.strip()]
    for e in eventos:
        e["_descartado"] = False
    for i, e in enumerate(eventos):
        if e.get("evento") == "cadeia_descartada":
            for anterior in eventos[:i]:
                if anterior.get("chain") == e.get("chain") and anterior.get("modo") == e.get("modo"):
                    anterior["_descartado"] = True
    return eventos


def consolidar(raw: Path = RAW) -> pd.DataFrame:
    """Junta os passos.csv das maquinas. Acrescenta `maquina` so para conferencia; a saida usa as colunas do esquema."""
    partes = []
    for m in _maquinas(raw):
        df = carregar(raw / f"maquina-{m}" / "passos.csv")
        partes.append(df.assign(maquina=m))
    if not partes:
        raise ValueError(f"nenhum passos.csv em {raw}/maquina-*")
    return pd.concat(partes, ignore_index=True).sort_values(["chain_id", "mode", "step"], ignore_index=True)


def ordem_da_cadeia(g: pd.DataFrame) -> str | None:
    """Ordem A comeca pelo P1; ordem B, pelo P2 (plano de execucao)."""
    p1 = g[g["step"] == 1]["request_id"]
    if p1.empty:
        return None
    return {"P1": "A", "P2": "B"}.get(p1.iloc[0])


def conferir_plano(df: pd.DataFrame, plano: Path = PLANO) -> list[str]:
    """Cada cadeia do CSV esta no plano, na maquina e na ordem previstas; cadeia do plano sem dados e apontada."""
    erros = []
    with open(plano, newline="") as f:
        linhas = list(csv.DictReader(f))
    previsto = {(int(l["cadeia_id"].split("-")[1]), l["modo"]): l for l in linhas}
    for (cadeia, modo), g in df.groupby(["chain_id", "mode"]):
        l = previsto.get((int(cadeia), modo))
        if l is None:
            erros.append(f"cadeia {cadeia}/{modo} fora do plano de execucao")
            continue
        maquinas = sorted(g["maquina"].unique())
        if maquinas != [l["maquina"]]:
            erros.append(f"cadeia {cadeia}: maquina {maquinas}, plano diz {l['maquina']}")
        ordem = ordem_da_cadeia(g)
        if ordem is not None and ordem != l["ordem"]:
            erros.append(f"cadeia {cadeia}: ordem {ordem}, plano diz {l['ordem']}")
    presentes = set(zip(df["chain_id"].astype(int), df["mode"]))
    for chave, l in previsto.items():
        if chave not in presentes:
            erros.append(f"{l['cadeia_id']} ({l['modo']}) do plano sem nenhuma linha")
    return erros


def resumo_execucao(df: pd.DataFrame) -> pd.DataFrame:
    """Por maquina: cadeias, passos, run_ok, novas tentativas, falhas, cadeias completas e instaveis."""
    linhas = []
    for m, g in df.groupby("maquina"):
        exec_ = g[g["step"] >= 1]
        completas = sum(1 for _, c in g.groupby("chain_id") if c["step"].max() == 10 and (c["status"] == "ok").all())
        linhas.append(dict(
            maquina=m, cadeias=g["chain_id"].nunique(), linhas=len(g), execucoes=len(exec_),
            run_ok=int(exec_["run_ok"].sum()), novas_tentativas=int(exec_["retry"].sum()),
            passos_com_falha=int((g["status"] == "falha").sum()), cadeias_completas=completas,
            passos_instaveis=int((g["flaky"].fillna(0) > 0).sum()),
            primeiro_passo_utc=exec_["timestamp"].min(), ultimo_passo_utc=exec_["timestamp"].max(),
        ))
    return pd.DataFrame(linhas)


def tentativas(raw: Path = RAW) -> pd.DataFrame:
    """Tentativas do agente por maquina e motivo (inclui as de cadeias depois descartadas)."""
    linhas = []
    for m in _maquinas(raw):
        for e in _eventos(raw, m):
            if e.get("evento") == "tentativa":
                linhas.append(dict(maquina=m, ok=bool(e.get("ok")), motivo=e.get("motivo"),
                                   execucao_descartada=e["_descartado"]))
    if not linhas:
        return pd.DataFrame(columns=["maquina", "ok", "motivo", "execucao_descartada", "tentativas"])
    return pd.DataFrame(linhas).value_counts().rename("tentativas").reset_index().sort_values(["maquina", "ok", "motivo"])


def eventos_especiais(raw: Path = RAW) -> pd.DataFrame:
    """Eventos fora do fluxo normal (descartes, censuras, retomadas, nova medicao), com o motivo registrado."""
    linhas = []
    for m in _maquinas(raw):
        for e in _eventos(raw, m):
            if e.get("evento") in EVENTOS_ESPECIAIS:
                linhas.append(dict(maquina=m, evento=e["evento"], cadeia=e.get("chain"),
                                   passo=None if e.get("passo") is None else int(e["passo"]),
                                   desvio=e.get("desvio", ""), motivo=str(e.get("motivo", ""))[:200]))
    t = pd.DataFrame(linhas, columns=["maquina", "evento", "cadeia", "passo", "desvio", "motivo"])
    return t.astype({"cadeia": "Int64", "passo": "Int64"})


def instaveis(raw: Path = RAW) -> pd.DataFrame:
    """Nomes dos testes instaveis registrados em cada medicao (detalhe.testes), marcando os de execucoes descartadas."""
    linhas = []
    for m in _maquinas(raw):
        for e in _eventos(raw, m):
            testes = (e.get("detalhe") or {}).get("testes") or {}
            for chave in ("regressao_instaveis", "aceitacao_instaveis"):
                for t in testes.get(chave, []):
                    linhas.append(dict(maquina=m, cadeia=e.get("chain"), passo=e.get("passo"), suite=chave, teste=t,
                                       execucao_descartada=e["_descartado"]))
    return pd.DataFrame(linhas, columns=["maquina", "cadeia", "passo", "suite", "teste", "execucao_descartada"])


def outliers(df: pd.DataFrame, metricas=METRICAS_OUTLIER, k: float = 1.5) -> pd.DataFrame:
    """Valores fora das cercas de Tukey (Q1 - k IQR, Q3 + k IQR), comparando o mesmo pedido entre as cadeias.

    Comparar dentro do pedido evita marcar como atipico o que so reflete o tamanho do pedido (P2 e P4 sao maiores).
    Decisao padrao: manter (nenhum valor e excluido); o relatorio de validacao discute os casos.
    """
    linhas = []
    exec_ = df[(df["step"] >= 1) & (df["status"] == "ok")]
    for metrica in metricas:
        for pedido, g in exec_.groupby("request_id"):
            v = g[metrica].astype(float)
            q1, q3 = v.quantile(0.25), v.quantile(0.75)
            iqr = q3 - q1
            baixo, alto = q1 - k * iqr, q3 + k * iqr
            for _, r in g[(v < baixo) | (v > alto)].iterrows():
                linhas.append(dict(metrica=metrica, pedido=pedido, cadeia=int(r["chain_id"]), passo=int(r["step"]),
                                   maquina=r["maquina"], valor=float(r[metrica]), mediana_do_pedido=float(v.median()),
                                   cerca_inferior=baixo, cerca_superior=alto, decisao="manter"))
    return pd.DataFrame(linhas, columns=["metrica", "pedido", "cadeia", "passo", "maquina", "valor",
                                         "mediana_do_pedido", "cerca_inferior", "cerca_superior", "decisao"])


def metadados(df: pd.DataFrame, raw: Path = RAW) -> dict:
    """Versoes, modelo, datas e checksums dos brutos, por maquina."""
    saida = {"versao_claude_code": sorted(df["tool_version"].dropna().unique().tolist()),
             "modelo": sorted(df["model_id"].dropna().unique().tolist()),
             "cadeias": int(df["chain_id"].nunique()), "linhas": int(len(df)), "maquinas": {}}
    for m in _maquinas(raw):
        pasta = raw / f"maquina-{m}"
        g = df[df["maquina"] == m]
        ambientes = {}
        for a in sorted(pasta.glob("ambiente-*.json")):
            d = json.loads(a.read_text())
            ambientes[a.name] = {"data_utc": d.get("data_utc"), "conforme": d.get("conforme"),
                                 "commit": d.get("commit"), "ferramentas": d.get("ferramentas", {})}
        arquivos = [pasta / "passos.csv", pasta / "execucoes.jsonl", *sorted((pasta / "workspaces").glob("*.bundle"))]
        saida["maquinas"][m] = {
            "cadeias": sorted(int(c) for c in g["chain_id"].unique()),
            "primeiro_passo_utc": g["timestamp"].min(), "ultimo_passo_utc": g["timestamp"].max(),
            "ambientes": ambientes,
            "sha256": {str(a.relative_to(raw)): _sha256(a) for a in arquivos if a.exists()},
        }
    return saida


def principal(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Consolida e valida os brutos das maquinas (#132, #120).")
    ap.add_argument("--raw", type=Path, default=RAW)
    ap.add_argument("--plano", type=Path, default=PLANO)
    ap.add_argument("--saida", type=Path, default=SAIDA)
    ap.add_argument("--metadados", type=Path, default=METADADOS)
    a = ap.parse_args(argv)

    df = consolidar(a.raw)
    erros = validar(df[list(NOMES)]) + conferir_plano(df, a.plano)
    if erros:
        print("Consolidacao recusada:\n - " + "\n - ".join(erros), file=sys.stderr)
        return 1

    a.saida.mkdir(parents=True, exist_ok=True)
    df[list(NOMES)].to_csv(a.saida / "passos.csv", index=False)
    val = a.saida / "validacao"
    val.mkdir(exist_ok=True)
    tabelas = {"execucao_por_maquina": resumo_execucao(df), "tentativas": tentativas(a.raw),
               "eventos_especiais": eventos_especiais(a.raw), "testes_instaveis": instaveis(a.raw),
               "outliers": outliers(df)}
    for nome, t in tabelas.items():
        t.to_csv(val / f"{nome}.csv", index=False)
    a.metadados.write_text(json.dumps(metadados(df, a.raw), ensure_ascii=False, indent=2) + "\n")

    print(f"{len(df)} linhas, {df['chain_id'].nunique()} cadeias, maquinas {', '.join(_maquinas(a.raw))}: "
          f"validas e de acordo com o plano. Saidas em {a.saida} e {a.metadados}")
    for nome, t in tabelas.items():
        print(f"  {nome}: {len(t)} linha(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
