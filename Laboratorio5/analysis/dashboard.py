"""Gera o dashboard do Lab 05 (dashboard.html), no mesmo formato do Lab 04.

A página é um único HTML com os dados embutidos: abre com duplo clique, sem servidor e sem internet.
Os dados vêm só de arquivos já gerados pelos scripts do pipeline (nada é recalculado aqui):
`results/processed/passos.csv`, `results/processed/qualidade/qualidade.csv`, `results/testes_holm.csv`,
`results/sobrevivencia/kaplan_meier.csv`, `results/power/poder.csv`, `results/qualidade/pior_classe.csv`,
`results/auditoria/auditoria.csv` e `results/auditoria/checagens.csv`, o plano de execução e, para saber se a
auditoria já teve conferência humana, a seção 4.4 de `docs/s02/auditoria-manual.md`.

Uso (da pasta Laboratorio5, depois de `python -m harness.consolidar`, `python -m analysis.run ...`,
`python -m analysis.power` e `python -m analysis.qualidade`):
    python -m analysis.dashboard           # gera dashboard.html
    python -m analysis.dashboard --abrir   # gera e abre no navegador
"""
from __future__ import annotations

import json
import math
import sys
import webbrowser
from pathlib import Path

import pandas as pd

LAB = Path(__file__).resolve().parent.parent
RES = LAB / "results"
TEMPLATE = Path(__file__).parent / "dashboard_template.html"
DESTINO = LAB / "dashboard.html"

LINK_REPOSITORIO = "https://github.com/joaomarcelocpa/LaboratorioExperimentacao"
LINK_PROJECTS = "https://github.com/users/joaomarcelocpa/projects/2"

PEDIDOS = [  # docs/s02/protocolo-congelado.md, seção 2
    ("P1", "Avisos de vencimento", "cabe"),
    ("P2", "Filtro e ordenação com 50 mil tarefas", "cabe"),
    ("P3", "Isolamento de dados por empresa", "tensiona"),
    ("P4", "Importação de tarefas via CSV", "cabe"),
    ("P5", "Histórico de alterações", "tensiona"),
    ("P6", "Permissões por papel", "tensiona"),
    ("P7", "Reenvio sem duplicar (idempotência)", "cabe"),
    ("P8", "Relatório agregado de tarefas", "cabe"),
    ("P9", "Sincronização com serviço externo instável", "tensiona"),
    ("P10", "Troca do banco de dados", "tensiona"),
]

QUALIDADE = {  # coluna de qualidade.csv -> nome curto no dashboard
    "prod_wmc_max": "wmc_max",
    "prod_cbo_max": "cbo_max",
    "prod_tcc_medio": "tcc",
    "prod_loc_maxima_classe": "loc_maior",
    "prod_classes_lcom4_ge2": "lcom",
    "prod_tipos": "tipos",
    "teste_metodos": "testes",
}


def _num(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    return round(float(v), 4)


def _cadeias(passos: pd.DataFrame, qual: pd.DataFrame, plano: pd.DataFrame) -> list[dict]:
    q = qual.set_index(["chain", "passo"])
    saida = []
    for cid, g in passos.sort_values(["chain_id", "step"]).groupby("chain_id"):
        p = plano.loc[f"inc-{cid:02d}"]
        linhas = []
        for _, r in g.iterrows():
            x = dict(passo=int(r["step"]), pedido=r["request_id"], tipo=r["request_type"],
                     reg=int(r["reg_failed"]), acc=int(r["acc_failed"]), acc_total=int(r["acc_total"]),
                     arquivos=_num(r["files_touched"]), dup=_num(r["dup_pct"]), ccn=_num(r["max_ccn"]),
                     loc=_num(r["loc"]), viol=int(r["arch_violations"]), custo=_num(r["cost_usd"]),
                     minutos=_num(r["duration_s"] / 60), turnos=_num(r["turns"]))
            if (cid, r["step"]) in q.index:
                for col, nome in QUALIDADE.items():
                    x[nome] = _num(q.loc[(cid, r["step"]), col])
            linhas.append(x)
        saida.append(dict(id=int(cid), maquina=p["maquina"], ordem=p["ordem"], passos=linhas))
    return saida


DIMENSOES_AUDITORIA = {  # dimensão -> (veredito manual, classificação contra a métrica automática)
    "funcionalidade": ("funcionalidade_manual", None),
    "regressao": ("regressao_manual", "regressao_tp_tn_fp_fn"),
    "arquitetura": ("violacao_arq_manual", "violacao_arq_tp_tn_fp_fn"),
    "deriva": ("deriva_doc_manual", "deriva_doc_tp_tn_fp_fn"),
}


def conferencia_humana_pendente(texto_auditoria_manual: str) -> bool:
    """True enquanto a tabela da seção 4.4 de auditoria-manual.md ainda tiver itens `_pendente_`."""
    secao = texto_auditoria_manual.split("### 4.4", 1)[-1].split("\n## ", 1)[0]
    return "_pendente_" in secao


def _auditoria() -> dict:
    aud = pd.read_csv(RES / "auditoria" / "auditoria.csv", dtype=str)
    chec = pd.read_csv(RES / "auditoria" / "checagens.csv", dtype=str).set_index("commit_id")
    linhas = []
    for _, r in aud.iterrows():
        x = dict(commit=r["commit_id"][:10], cadeia=int(r["cadeia_id"]), passo=int(r["passo"]),
                 pedido=chec.loc[r["commit_id"], "pedido"] if r["commit_id"] in chec.index else None,
                 tipo=r["tipo_pedido"], observacao=r["observacao"])
        for dim, (manual, classe) in DIMENSOES_AUDITORIA.items():
            x[dim] = r[manual]
            # a funcionalidade é comparada com os testes de aceitação, que passaram nas 20 saídas da amostra
            x[dim + "_classe"] = r[classe] if classe else {"OK": "TN", "PROBLEMA": "FN"}.get(r[manual], "inconclusivo")
        linhas.append(x)
    doc = (LAB / "docs" / "s02" / "auditoria-manual.md").read_text(encoding="utf-8")
    return {"saidas": linhas, "conferencia_pendente": conferencia_humana_pendente(doc)}


def montar_dados() -> dict:
    passos = pd.read_csv(RES / "processed" / "passos.csv")
    qual = pd.read_csv(RES / "processed" / "qualidade" / "qualidade.csv")
    plano = pd.read_csv(LAB / "docs" / "s02" / "plano-de-execucao.csv").set_index("cadeia_id")
    resumo = pd.read_csv(RES / "descritiva" / "resumo_da_coleta.csv").iloc[0]
    holm = pd.read_csv(RES / "testes_holm.csv")
    km = pd.read_csv(RES / "sobrevivencia" / "kaplan_meier.csv")
    poder = pd.read_csv(RES / "power" / "poder.csv")
    poder10 = poder[(poder["cadeias"] == 10) & (poder["teste"] == "permutacao")]
    pior = pd.read_csv(RES / "qualidade" / "pior_classe.csv")

    exec_ = passos[passos["step"] >= 1]
    return {
        "links": {"repositorio": LINK_REPOSITORIO, "projects": LINK_PROJECTS},
        "resumo": {
            "cadeias": int(resumo["cadeias"]), "passos": int(resumo["passos_executados"]),
            "passos_ok": int(resumo["passos_ok"]), "custo": _num(resumo["custo_total_usd"]),
            "horas": _num(resumo["duracao_total_h"]), "tokens": int(resumo["tokens_totais"]),
            "rodou_testes_pct": _num(resumo["agente_rodou_testes_pct"]),
            "acc_falhas": int(exec_["acc_failed"].sum()), "acc_total": int(exec_["acc_total"].sum()),
            "passos_sem_falha_acc": int((exec_["acc_failed"] == 0).sum()),
            "modelo": passos["model_id"].iloc[0], "versao": str(passos["tool_version"].iloc[0]),
        },
        "pedidos": [dict(id=i, titulo=t, tipo=k) for i, t, k in PEDIDOS],
        "cadeias": _cadeias(passos, qual, plano),
        "holm": [dict(hipotese=r["hipotese"], teste=r["teste"], p=_num(r["p"]), p_holm=_num(r["p_holm"]))
                 for _, r in holm.iterrows()],
        "km": [dict(passo=int(r["tempo"]), s=_num(r["sobrevivencia"]), inf=_num(r["ic_inf"]),
                    sup=_num(r["ic_sup"])) for _, r in km.iterrows()],
        "poder": [dict(cenario=r["cenario"], risco=_num(r["risco"]), nivel=r["nivel"], poder=_num(r["poder"]))
                  for _, r in poder10.iterrows()],
        "pior_classe": pior.to_dict("records"),
        "auditoria": _auditoria(),
    }


def gerar(destino: Path = DESTINO) -> Path:
    """Escreve o dashboard.html com os dados embutidos."""
    dados = json.dumps(montar_dados(), ensure_ascii=False, separators=(",", ":"))
    html = TEMPLATE.read_text(encoding="utf-8").replace("__DADOS__", dados)
    destino.write_text(html, encoding="utf-8")
    return destino


if __name__ == "__main__":
    caminho = gerar()
    print(f"Dashboard salvo em {caminho}")
    if "--abrir" in sys.argv:
        webbrowser.open(caminho.as_uri())
