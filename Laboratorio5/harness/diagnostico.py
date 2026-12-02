"""Diagnostico de uma maquina: o que ja foi feito, o que ficou incompleto e o que a retomada vai fazer.

Le o plano de execucao, o CSV, os transcripts e os workspaces; nao altera nada. E o que a interface mostra antes de
"Iniciar" ou "Retomar" e o que `python -m harness.executar diagnostico --maquina X` imprime.
"""
from __future__ import annotations

import csv
import json
import os
import socket
import subprocess
from pathlib import Path

from harness import csvpassos, workspace
from harness.config import Config, LAB

PLANO = LAB / "docs" / "s02" / "plano-de-execucao.csv"


def _fila(plano: Path, maquina: str) -> list[dict]:
    with plano.open(newline="", encoding="utf-8") as f:
        return sorted((r for r in csv.DictReader(f) if r["maquina"] == maquina), key=lambda r: int(r["posicao_na_maquina"]))


def _docker(*args: str) -> list[str]:
    try:
        r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=10)
        return r.stdout.split() if r.returncode == 0 else []
    except (OSError, subprocess.TimeoutExpired):
        return []


def processo_vivo(resultados: Path) -> int | None:
    """PID do processo da coleta desta maquina, se ainda estiver rodando."""
    pidf = resultados / "coleta.pid"
    if not pidf.exists():
        return None
    try:
        pid = int(pidf.read_text().strip())
        os.kill(pid, 0)
        proc = Path(f"/proc/{pid}/cmdline")
        if proc.exists():
            cmd = proc.read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        else:  # macOS nao tem /proc: pergunta ao ps
            cmd = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
        return pid if "harness.executar" in cmd else None
    except (ValueError, OSError):
        return None


def _porta_ocupada(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def diagnosticar(maquina: str, resultados: Path, plano: Path = PLANO, cfg: Config | None = None) -> dict:
    cfg = cfg or Config.do_ambiente()
    cfg.resultados = resultados
    linhas = csvpassos.linhas(resultados / "passos.csv")
    total_passos = 10
    cadeias = []
    for r in _fila(plano, maquina):
        n = int(r["cadeia_id"].split("-")[1])
        modo = r["modo"]
        existentes = [l for l in linhas if int(l["chain_id"]) == n and l["mode"] == modo]
        ws = cfg.work_root / f"{modo}-c{n:02d}" / "ws"
        problemas: list[dict] = []
        acoes: list[str] = []
        ultimo = max((int(l["step"]) for l in existentes), default=-1)
        censurada = any(l["status"] == "falha" for l in existentes)
        if not existentes:
            estado = "nao_iniciada"
            if ws.parent.exists():
                problemas.append({"gravidade": "aviso", "codigo": "workspace_antigo",
                                  "texto": "existe uma pasta de trabalho sem nenhuma linha no CSV (resto de uma execução anterior)"})
                acoes.append("a pasta antiga será movida para o lado (nada é apagado) e a cadeia começa do zero")
            else:
                acoes.append("começa do zero: semente (passo 0) e depois os 10 pedidos")
        elif censurada:
            estado = "censurada"
            acoes.append("cadeia encerrada por falha do agente em dois tentativas: não será refeita")
        elif ultimo >= total_passos:
            estado = "completa"
        else:
            estado = "em_andamento"
            if not ws.exists():
                problemas.append({"gravidade": "grave", "codigo": "workspace_ausente",
                                  "texto": f"há {len(existentes)} linhas no CSV mas a pasta de trabalho {ws} não existe"})
                acoes.append("NÃO dá para retomar sozinho: o histórico do código se perdeu. Registre como desvio e use o bundle em workspaces/, se houver")
            else:
                commits = workspace.contar_commits(ws)
                if commits == len(existentes) + 1:
                    problemas.append({"gravidade": "aviso", "codigo": "passo_sem_linha",
                                      "texto": f"o passo {len(existentes)} foi commitado, mas a execução parou antes de gravar a linha"})
                    acoes.append(f"o passo {len(existentes)} será refeito (o transcript da tentativa interrompida é arquivado)")
                elif commits != len(existentes):
                    problemas.append({"gravidade": "grave", "codigo": "workspace_inconsistente",
                                      "texto": f"{len(existentes)} linhas no CSV, mas o workspace tem {commits} commits"})
                    acoes.append("NÃO dá para retomar sozinho: registre como desvio")
                sujo = subprocess.run(["git", "-C", str(ws), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
                if sujo:
                    problemas.append({"gravidade": "aviso", "codigo": "alteracoes_soltas",
                                      "texto": "há alterações soltas no workspace (passo interrompido no meio)"})
                    acoes.append("as alterações soltas serão descartadas e o passo reiniciado do último commit")
            if not acoes:
                acoes.append(f"continua do passo {ultimo + 1}")
        bundle = resultados / "workspaces" / f"{modo}-c{n:02d}.bundle"
        cadeias.append({"cadeia_id": r["cadeia_id"], "chain": n, "modo": modo, "ordem": r["ordem"], "posicao": int(r["posicao_na_maquina"]),
                        "estado": estado, "passos_gravados": max(ultimo, 0), "ultimo_passo": ultimo, "total_passos": total_passos,
                        "workspace": str(ws), "workspace_existe": ws.exists(), "bundle": bundle.exists(),
                        "problemas": problemas, "acoes": acoes})
    globais: list[dict] = []
    pid = processo_vivo(resultados)
    if pid:
        globais.append({"gravidade": "info", "codigo": "coleta_rodando", "texto": f"a coleta desta máquina já está rodando (pid {pid})"})
    for flag, texto in (("PAUSAR", "pausa pedida: a coleta espera ao fim do passo atual"), ("PARAR", "parada pedida: a coleta termina ao fim do passo atual")):
        if (resultados / flag).exists():
            globais.append({"gravidade": "info", "codigo": flag.lower(), "texto": texto})
    if not pid:
        restos = _docker("ps", "-aq", "--filter", "name=lab05-")
        if restos:
            globais.append({"gravidade": "aviso", "codigo": "containers_restantes",
                            "texto": f"{len(restos)} container(s) do harness ficaram de uma execução interrompida (serão removidos ao iniciar)"})
        if _porta_ocupada(8080):
            globais.append({"gravidade": "grave", "codigo": "porta_8080", "texto": "a porta 8080 está ocupada: o harness sobe a aplicação nela"})
    try:
        csv_problemas = csvpassos.validar_arquivo(resultados / "passos.csv") if (resultados / "passos.csv").exists() else []
    except Exception as e:  # CSV ilegivel
        csv_problemas = [str(e)]
    for p in csv_problemas:
        globais.append({"gravidade": "grave", "codigo": "csv_invalido", "texto": f"CSV inválido: {p}"})
    # transcripts de cadeias que nao tem linha correspondente (sobra de execucao interrompida)
    orfaos = []
    pasta = resultados / "transcripts"
    if pasta.is_dir():
        passos_com_linha = {(int(l["chain_id"]), int(l["step"])) for l in linhas}
        for f in sorted(pasta.glob("*-c??-p??-t?.jsonl")):
            partes = f.name.split("-")
            try:
                n = int(partes[1][1:]); passo = int(partes[2][1:])
            except (IndexError, ValueError):
                continue
            if (n, passo) not in passos_com_linha:
                orfaos.append(f.name)
    if orfaos and not pid:
        globais.append({"gravidade": "info", "codigo": "transcripts_sem_linha",
                        "texto": f"{len(orfaos)} transcript(s) de passos sem linha no CSV; serão arquivados na retomada"})
    pendentes = [c for c in cadeias if c["estado"] in ("nao_iniciada", "em_andamento")]
    graves = [p for c in cadeias for p in c["problemas"] if p["gravidade"] == "grave"] + [g for g in globais if g["gravidade"] == "grave"]
    return {"maquina": maquina, "resultados": str(resultados), "cadeias": cadeias, "globais": globais,
            "pendentes": len(pendentes), "pode_iniciar": not graves and not pid and bool(pendentes),
            "bloqueios": [g["texto"] for g in graves]}


def principal(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--maquina", required=True, choices=["A", "B", "C"])
    ap.add_argument("--resultados", type=Path, default=None)
    a = ap.parse_args(argv)
    res = a.resultados or LAB / "results" / "raw" / f"maquina-{a.maquina}"
    d = diagnosticar(a.maquina, res)
    print(json.dumps(d, ensure_ascii=False, indent=2))
    return 0
