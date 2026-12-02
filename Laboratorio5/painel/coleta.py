"""Gestao da coleta pelo painel: identidade do pesquisador (maquina A, B ou C), execucao separada por maquina,
pausa, parada, retomada, acompanhamento passo a passo e versionamento dos dados.

Os dados de cada pesquisador ficam isolados em `results/raw/maquina-<X>/` (e so se acrescenta nele):
    passos.csv, execucoes.jsonl, transcripts/, workspaces/*.bundle, qualidade/*.csv, ambiente-*.json, pesquisador.json
e os arquivos efemeros de controle (progresso.json, coleta.pid, PAUSAR, PARAR, colecao.log) nao sao versionados.

A coleta roda DESTACADA do painel (sessao propria, saida em colecao.log): fechar o painel nao a interrompe, e o painel
volta a enxerga-la pelo coleta.pid.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from harness import diagnostico
from harness.config import LAB

RAW = LAB / "results" / "raw"
ESTADO = LAB / ".painel-estado.json"
MAQUINAS = ("A", "B", "C")
PY = sys.executable
TRANSITORIOS = ("progresso.json", "coleta.pid", "PAUSAR", "PARAR", "colecao.log")


def ambiente() -> dict:
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    env["PATH"] = str(Path(PY).parent) + os.pathsep + env.get("PATH", "")
    return env


def _maquina(m: str) -> str:
    if m not in MAQUINAS:
        raise ValueError("a máquina deve ser A, B ou C")
    return m


def pasta(m: str) -> Path:
    return RAW / f"maquina-{_maquina(m)}"


# -- identidade ---------------------------------------------------------------------------------------------------
def identidade() -> dict:
    try:
        d = json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        d = {}
    m = d.get("maquina") if d.get("maquina") in MAQUINAS else None
    return {"maquina": m, "pesquisador": d.get("pesquisador", ""), "pasta": str(pasta(m)) if m else None,
            "coleta_rodando": bool(m and diagnostico.processo_vivo(pasta(m)))}


def definir_identidade(maquina: str, pesquisador: str) -> dict:
    _maquina(maquina)
    atual = identidade()
    if atual["coleta_rodando"]:
        raise RuntimeError(f"há uma coleta rodando na máquina {atual['maquina']}: pare-a antes de trocar de pesquisador")
    nome = " ".join(str(pesquisador).split())[:60]
    if len(nome) < 2:
        raise ValueError("informe o nome do pesquisador")
    if diagnostico.processo_vivo(pasta(maquina)):
        raise RuntimeError(f"a coleta da máquina {maquina} já está rodando (talvez em outro painel)")
    ESTADO.write_text(json.dumps({"maquina": maquina, "pesquisador": nome}, ensure_ascii=False), encoding="utf-8")
    p = pasta(maquina)
    p.mkdir(parents=True, exist_ok=True)
    arq = p / "pesquisador.json"
    existente = {}
    if arq.exists():
        try:
            existente = json.loads(arq.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existente = {}
    historico = existente.get("historico", [])
    if existente.get("pesquisador") and existente["pesquisador"] != nome:
        historico.append({"pesquisador": existente["pesquisador"], "ate": datetime.now().isoformat(timespec="seconds")})
    arq.write_text(json.dumps({"maquina": maquina, "pesquisador": nome, "definido_em": datetime.now().isoformat(timespec="seconds"),
                               "host": socket.gethostname(), "historico": historico}, ensure_ascii=False, indent=2), encoding="utf-8")
    return identidade()


# -- controle da coleta --------------------------------------------------------------------------------------------
def _flag(m: str, nome: str) -> Path:
    return pasta(m) / nome


def diagnostico_da_maquina(m: str) -> dict:
    return diagnostico.diagnosticar(_maquina(m), pasta(m))


def iniciar(m: str) -> dict:
    p = pasta(m)
    p.mkdir(parents=True, exist_ok=True)
    d = diagnostico.diagnosticar(m, p)
    if d["bloqueios"]:
        raise RuntimeError("não dá para iniciar: " + "; ".join(d["bloqueios"]))
    if diagnostico.processo_vivo(p):
        raise RuntimeError("a coleta desta máquina já está rodando")
    if not d["pendentes"]:
        raise RuntimeError("não há cadeias pendentes nesta máquina")
    for f in ("PAUSAR", "PARAR"):
        _flag(m, f).unlink(missing_ok=True)
    cmd = [PY, "-m", "harness.executar", "colecao", "--maquina", m, "--resultados", str(p), "--executar"]
    if shutil.which("systemd-inhibit"):  # impede o computador de suspender durante a coleta
        cmd = ["systemd-inhibit", "--what=sleep:idle", "--who=lab05", "--why=coleta do Laboratorio 5 em andamento", *cmd]
    log = (p / "colecao.log").open("ab")
    log.write(f"\n== iniciada em {datetime.now().isoformat(timespec='seconds')} pelo painel (máquina {m})\n".encode())
    log.flush()
    proc = subprocess.Popen(cmd, cwd=LAB, env=ambiente(), stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                            start_new_session=True)
    (p / "coleta.pid").write_text(str(proc.pid))
    return {"pid": proc.pid}


def descartar(m: str, chain: int, modo: str, motivo: str) -> dict:
    from harness import descartar as d
    from harness.config import Config
    if modo not in ("incremental", "regenerado"):
        raise ValueError("modo inválido")
    return d.descartar_cadeia(Config.do_ambiente(), pasta(m), int(chain), modo, motivo)


def pausar(m: str) -> None:
    if not diagnostico.processo_vivo(pasta(m)):
        raise RuntimeError("não há coleta rodando")
    _flag(m, "PAUSAR").write_text("")


def continuar(m: str) -> None:
    _flag(m, "PAUSAR").unlink(missing_ok=True)


def parar_ao_fim_do_passo(m: str) -> None:
    if not diagnostico.processo_vivo(pasta(m)):
        raise RuntimeError("não há coleta rodando")
    _flag(m, "PARAR").write_text("")
    _flag(m, "PAUSAR").unlink(missing_ok=True)


def parar_agora(m: str) -> dict:
    """Interrompe na hora (SIGTERM e, se preciso, SIGKILL) e limpa containers e volumes do harness. O passo em andamento
    fica incompleto; a retomada o detecta (diagnóstico) e o refaz sem perder nada do que já foi gravado."""
    p = pasta(m)
    pid = diagnostico.processo_vivo(p)
    if not pid:
        raise RuntimeError("não há coleta rodando")
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    for _ in range(20):
        if not diagnostico.processo_vivo(p):
            break
        time.sleep(0.5)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    for f in ("PAUSAR", "PARAR", "coleta.pid"):
        _flag(m, f).unlink(missing_ok=True)
    for cid in diagnostico._docker("ps", "-aq", "--filter", "name=lab05-"):
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
    prog = p / "progresso.json"
    if prog.exists():
        try:
            d = json.loads(prog.read_text(encoding="utf-8"))
            d.update(estado="parada", mensagem="parada manualmente; o passo em andamento será refeito ao retomar")
            prog.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        except json.JSONDecodeError:
            pass
    return {"parada": True}


# -- acompanhamento ---------------------------------------------------------------------------------------------------
def _json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _resumir_evento(e: dict) -> dict | None:
    t = e.get("type")
    if t == "assistant":
        for c in (e.get("message") or {}).get("content", []):
            if c.get("type") == "text" and c.get("text", "").strip():
                return {"tipo": "agente", "texto": c["text"].strip()[:400]}
            if c.get("type") == "tool_use":
                entrada = c.get("input", {})
                alvo = entrada.get("file_path") or entrada.get("command") or entrada.get("pattern") or json.dumps(entrada, ensure_ascii=False)
                return {"tipo": "ferramenta", "ferramenta": c.get("name"), "texto": str(alvo).strip()[:240]}
    if t == "result":
        return {"tipo": "resultado", "texto": f"fim: {e.get('subtype')}, {e.get('num_turns')} turnos"}
    return None


def eventos_do_agente(arquivo: Path, limite: int = 30) -> list[dict]:
    if not arquivo.is_file():
        return []
    eventos = []
    try:
        with arquivo.open("rb") as f:
            f.seek(max(0, arquivo.stat().st_size - 300_000))
            for linha in f.read().decode("utf-8", "replace").splitlines():
                try:
                    r = _resumir_evento(json.loads(linha))
                except json.JSONDecodeError:
                    continue
                if r:
                    eventos.append(r)
    except OSError:
        return []
    return eventos[-limite:]


def _cauda(p: Path, n: int = 40) -> list[str]:
    try:
        with p.open("rb") as f:
            f.seek(max(0, p.stat().st_size - 20_000))
            return f.read().decode("utf-8", "replace").splitlines()[-n:]
    except OSError:
        return []


def status(m: str) -> dict:
    p = pasta(m)
    pid = diagnostico.processo_vivo(p)
    prog = _json(p / "progresso.json")
    estado = None
    if prog:
        estado = prog.get("estado")
        if not pid and estado in ("executando", "pausada", "iniciando", "parando"):
            estado = "interrompida"
    ao_vivo, contagem = [], 0
    if pid and prog and prog.get("fase") == "agente" and prog.get("passo") is not None:
        nome = f"{prog['modo']}-c{int(prog['chain']):02d}-p{int(prog['passo']):02d}-t{prog.get('tentativa') or 1}.jsonl"
        ao_vivo = eventos_do_agente(p / "transcripts" / nome)
        contagem = sum(1 for e in ao_vivo if e["tipo"] == "ferramenta")
    return {"maquina": m, "rodando": bool(pid), "pid": pid, "estado": estado, "progresso": prog,
            "pausa_pedida": _flag(m, "PAUSAR").exists(), "parada_pedida": _flag(m, "PARAR").exists(),
            "agente_ao_vivo": ao_vivo, "log": _cauda(p / "colecao.log")}


# -- dados por passo -----------------------------------------------------------------------------------------------------
def _csv(p: Path) -> list[dict]:
    if not p.is_file():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pedido_texto(pid: str) -> dict:
    if not re.fullmatch(r"P(10|[1-9])", pid):
        raise ValueError("pedido inválido")
    for d in ("s01", "s02"):
        arq = LAB / "docs" / d / "pedidos" / f"{pid}.md"
        if arq.is_file():
            texto = arq.read_text(encoding="utf-8")
            cab, _, resto = texto.partition("---")
            corpo = resto.partition("---")[0].strip()
            titulo = cab.strip().splitlines()[0].lstrip("# ").strip() if cab.strip() else pid
            tipo = re.search(r"\*\*Tipo:\*\*\s*(.+)", cab)
            return {"id": pid, "titulo": titulo, "tipo": tipo.group(1).strip() if tipo else "", "texto": corpo}
    raise FileNotFoundError(pid)


def dados(m: str) -> dict:
    p = pasta(m)
    linhas = _csv(p / "passos.csv")
    eventos: dict[tuple[int, int], dict] = {}
    log = p / "execucoes.jsonl"
    if log.is_file():
        for l in log.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(l)
            except json.JSONDecodeError:
                continue
            chave = (int(e.get("chain", -1)), 0 if e["evento"] == "passo0" else int(e.get("passo", -1)))
            d = eventos.setdefault(chave, {"tentativas": [], "fases": [], "testes": {}, "violacoes": [], "avisos": []})
            ev = e["evento"]
            if ev == "tentativa":
                d["tentativas"].append({k: e.get(k) for k in ("tentativa", "ok", "motivo", "duration_s", "cost_usd", "turns", "tokens_in",
                                                              "tokens_out", "agent_ran_tests", "comandos_de_teste", "transcript")})
            elif ev == "fases":
                d["fases"] = e["fases"]
            elif ev in ("medicao", "passo0"):
                det = e.get("detalhe") or {}
                d["testes"] = det.get("testes", {})
                d["violacoes"] = det.get("violacoes", [])
                d["violacoes_por_regra"] = det.get("violacoes_por_regra", {})
            elif ev in ("interrompido", "passo_descartado_na_retomada", "cadeia_censurada"):
                d["avisos"].append({k: e.get(k) for k in ("evento", "motivo", "mensagem")})
    plano = []
    if diagnostico.PLANO.exists():
        plano = [r for r in _csv(diagnostico.PLANO) if r["maquina"] == m]
    from harness.executar import ORDEM_A, ORDEM_B
    cadeias = []
    for r in sorted(plano, key=lambda r: int(r["posicao_na_maquina"])):
        n = int(r["cadeia_id"].split("-")[1])
        pedidos = ORDEM_A if r["ordem"] == "A" else ORDEM_B
        passos = []
        for l in linhas:
            if int(l["chain_id"]) == n and l["mode"] == r["modo"]:
                passos.append({"passo": int(l["step"]), "pedido": l["request_id"], "linha": l,
                               **eventos.get((n, int(l["step"])), {"tentativas": [], "fases": [], "testes": {}, "violacoes": [], "avisos": []})})
        q = _csv(p / "qualidade" / f"{r['modo']}-c{n:02d}.csv")
        cadeias.append({"cadeia_id": r["cadeia_id"], "chain": n, "modo": r["modo"], "ordem": r["ordem"], "pedidos": pedidos,
                        "passos": passos, "qualidade": q})
    arquivos = []
    if p.is_dir():
        for f in sorted(p.rglob("*")):
            if f.is_file() and f.name not in TRANSITORIOS:
                arquivos.append({"caminho": str(f.relative_to(p)), "bytes": f.stat().st_size})
    return {"maquina": m, "pesquisador": (_json(p / "pesquisador.json") or {}).get("pesquisador", ""),
            "cadeias": cadeias, "arquivos": arquivos}


def dados_todas() -> dict:
    """Dados de todas as maquinas cujas pastas existem em results/raw (as dos outros pesquisadores aparecem depois do pull)."""
    maquinas = []
    for m in MAQUINAS:
        if (RAW / f"maquina-{m}" / "passos.csv").is_file():
            d = dados(m)
            maquinas.append({"maquina": m, "pesquisador": d["pesquisador"], "cadeias": d["cadeias"]})
    return {"maquinas": maquinas}


def transcript(m: str, nome: str) -> dict:
    if not re.fullmatch(r"[\w.\-]+", nome):
        raise ValueError("nome inválido")
    arq = pasta(m) / "transcripts" / nome
    if not arq.is_file():
        raise FileNotFoundError(nome)
    if nome.endswith(".stderr"):
        return {"tipo": "stderr", "texto": arq.read_text(encoding="utf-8", errors="replace")[:20000]}
    return {"tipo": "eventos", "eventos": eventos_do_agente(arq, 400)}


# -- versionamento --------------------------------------------------------------------------------------------------------
def versionar(m: str) -> dict:
    """Adiciona e commita (sem push) os dados brutos desta máquina. Só toca em results/raw/maquina-<X>/."""
    rel = f"Laboratorio5/results/raw/maquina-{_maquina(m)}"
    raiz = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=LAB, capture_output=True, text=True, check=True).stdout.strip())
    # os arquivos de controle nunca entram
    gi = RAW / ".gitignore"
    desejado = "\n".join(["# controle da execução (efêmero)", *[f"**/{t}" for t in TRANSITORIOS], "*.tmp", ""])
    if not gi.exists() or gi.read_text(encoding="utf-8") != desejado:
        gi.parent.mkdir(parents=True, exist_ok=True)
        gi.write_text(desejado, encoding="utf-8")
    subprocess.run(["git", "add", "--", rel, f"Laboratorio5/results/raw/.gitignore"], cwd=raiz, check=True)
    mudancas = subprocess.run(["git", "diff", "--cached", "--name-only", "--", rel], cwd=raiz, capture_output=True, text=True).stdout.split()
    if not mudancas:
        return {"commit": None, "arquivos": 0, "mensagem": "nada novo para versionar"}
    d = dados(m)
    n_passos = sum(max(0, len(c["passos"]) - 1) for c in d["cadeias"])
    msg = f"dados(lab05): coleta da máquina {m} ({d['pesquisador'] or 'sem nome'}), {n_passos} passos gravados"
    r = subprocess.run(["git", "commit", "-q", "-m", msg, "--", rel, "Laboratorio5/results/raw/.gitignore"], cwd=raiz, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=raiz, capture_output=True, text=True).stdout.strip()
    return {"commit": sha, "arquivos": len(mudancas), "mensagem": msg, "comando_push": "git push origin main"}


def comando_qualidade(m: str, n: int) -> list[str]:
    p = pasta(m)
    ws = Path(os.environ.get("HARNESS_WORK") or Path.home() / "lab05-harness") / f"incremental-c{n:02d}" / "ws"
    saida = p / "qualidade" / f"incremental-c{n:02d}.csv"
    bundle = p / "workspaces" / f"incremental-c{n:02d}.bundle"
    if ws.exists():
        return [PY, "-m", "metrics.qualidade", "--historico", str(ws), "--cadeia", str(n), "--saida", str(saida)]
    if bundle.exists():
        return [PY, "-m", "metrics.qualidade", "--bundle", str(bundle), "--cadeia", str(n), "--saida", str(saida)]
    raise FileNotFoundError("não há workspace nem bundle desta cadeia")
