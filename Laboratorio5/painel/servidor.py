"""Servidor do painel (so biblioteca padrao). Escuta apenas em 127.0.0.1 e exige um token por sessao.

Seguranca:
- so aceita Host 127.0.0.1/localhost (contra DNS rebinding) e exige o cabecalho X-Painel-Token em /api;
- so executa comandos de uma lista fechada (ACOES), com argumentos validados; nunca recebe um comando livre;
- nunca devolve o valor de uma credencial: so se ela esta ou nao definida;
- acoes que gastam o plano do Claude Code exigem confirmacao explicita no corpo da requisicao.
"""
from __future__ import annotations

import csv
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from painel import coleta

LAB = Path(__file__).resolve().parent.parent
ESTATICO = Path(__file__).resolve().parent / "static"
PINS = LAB / "harness" / "ambiente.pins"
ENV = LAB / ".env"
ENV_EXEMPLO = LAB / ".env.example"
PILOTO = LAB / "results" / "pilot"
PY = sys.executable


def _ambiente() -> dict:
    """Ambiente dos comandos: o venv do painel vai na frente do PATH (lizard, pytest...), mesmo sem `activate`."""
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    env["PATH"] = str(Path(PY).parent) + os.pathsep + env.get("PATH", "")
    return env
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
TOKEN_CREDENCIAL = re.compile(r"^[A-Za-z0-9._\-]{20,}$")
PEDIDOS = re.compile(r"^P(10|[1-9])(,P(10|[1-9]))*$")
MODOS = ("incremental", "regenerado")
MAQUINAS = ("A", "B", "C")


# -- configuracao lida do repositorio ----------------------------------------------------------------------------
def ler_chaves(caminho: Path) -> dict[str, str]:
    chaves: dict[str, str] = {}
    if caminho.is_file():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                chaves[k.strip()] = "".join(v.split()).strip("\"'")
    return chaves


def pins() -> dict[str, str]:
    return ler_chaves(PINS)


# -- acoes permitidas ---------------------------------------------------------------------------------------------
def _inteiro(valor, minimo: int, maximo: int, nome: str) -> int:
    try:
        n = int(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{nome} deve ser um numero inteiro")
    if not minimo <= n <= maximo:
        raise ValueError(f"{nome} deve estar entre {minimo} e {maximo}")
    return n


def _maquina(p: dict) -> str:
    m = str(p.get("maquina", "A"))
    if m not in MAQUINAS:
        raise ValueError("maquina deve ser A, B ou C")
    return m


def _pedidos(p: dict, padrao: str) -> str:
    v = str(p.get("pedidos", padrao)).replace(" ", "")
    if not PEDIDOS.match(v):
        raise ValueError("pedidos invalidos (ex.: P1,P2,P3,P4)")
    return v


def montar(acao: str, p: dict) -> tuple[list[str], bool, str]:
    """Devolve (comando, consome_plano, rotulo). Levanta ValueError se a acao ou os parametros forem invalidos."""
    if acao == "check_env":
        return [str(LAB / "harness" / "check-env"), "--maquina", _maquina(p)], False, "Conferir o ambiente"
    if acao == "imagem_construir":
        return [str(LAB / "harness/container/construir-imagem.sh")], False, "Construir a imagem do agente"
    if acao == "imagem_verificar":
        return [str(LAB / "harness/container/verificar-imagem.sh")], False, "Verificar a imagem do agente"
    if acao == "instalar_dependencias":
        return [PY, "-m", "pip", "install", "-r", "requirements.txt"], False, "Instalar dependencias Python"
    if acao == "testar_credencial":
        return [PY, "-m", "harness.credencial"], True, "Testar a credencial (uma chamada minima)"
    if acao == "qualidade":
        m = _maquina(p)
        n = _inteiro(p.get("cadeia", 1), 1, 50, "cadeia")
        try:
            return coleta.comando_qualidade(m, n), False, f"Métricas de qualidade da cadeia {n} (máquina {m})"
        except FileNotFoundError as e:
            raise ValueError(str(e))
    if acao == "piloto_plano":
        return [PY, "-m", "harness.executar", "piloto", "--modos", "incremental"], False, "Mostrar o plano do piloto (nao executa nada)"
    if acao == "cadeia":
        n = _inteiro(p.get("cadeia", 1), 1, 50, "cadeia")
        modo = str(p.get("modo", ""))
        if modo not in MODOS:
            raise ValueError("modo deve ser incremental ou regenerado")
        ped = _pedidos(p, "P1,P2,P3,P4")
        cmd = [PY, "-m", "harness.executar", "cadeia", "--cadeia", str(n), "--modo", modo,
               "--maquina", _maquina(p), "--pedidos", ped, "--executar"]
        return cmd, True, f"Cadeia {n} / {modo} ({ped})"
    if acao == "piloto":
        return ([PY, "-m", "harness.executar", "piloto", "--modos", "incremental", "--maquina", _maquina(p),
                 "--executar"], True, "Piloto so no modo incremental (12 execucoes)")
    if acao == "colecao":
        cmd = [PY, "-m", "harness.executar", "colecao", "--maquina", _maquina(p), "--executar"]
        if p.get("so_uma"):
            cmd.append("--so-uma")
        return cmd, True, "Coleta: cadeias desta maquina" + (" (so a primeira pendente)" if p.get("so_uma") else "")
    if acao == "aceitacao":
        ped = _pedidos(p, "P1,P2,P3,P4,P5,P6,P7,P8,P9,P10").replace(",", " ")
        cmd = [str(LAB / "tests/acceptance/rodar.sh"), "--pedidos", ped,
               "--rodadas", str(_inteiro(p.get("rodadas", 1), 1, 5, "rodadas"))]
        if p.get("regressao"):
            cmd.append("--regressao")
        return cmd, False, f"Testes de aceitacao na referencia ({ped})"
    if acao == "testes_harness":
        return ([PY, "-m", "pytest", "-q", "tests/test_harness.py", "tests/test_plano_execucao.py",
                 "tests/test_schema.py"], False, "Testes do harness e do esquema")
    if acao == "gerar_plano":
        n = _inteiro(p.get("cadeias_por_modo", 12), 6, 60, "cadeias por modo")
        s = _inteiro(p.get("semente", 118), 0, 10**9, "semente")
        return ([PY, "-m", "harness.plano_execucao", "--cadeias-por-modo", str(n), "--semente", str(s)], False,
                f"Gerar o plano de execucao ({n} cadeias por modo, semente {s})")
    raise ValueError(f"acao desconhecida: {acao}")


# -- um trabalho por vez ------------------------------------------------------------------------------------------
class Trabalho:
    def __init__(self, acao: str, rotulo: str, argv: list[str], consome: bool):
        self.id = secrets.token_hex(4)
        self.acao, self.rotulo, self.argv, self.consome = acao, rotulo, argv, consome
        self.inicio = datetime.now().isoformat(timespec="seconds")
        self.fim: str | None = None
        self.codigo: int | None = None
        self.linhas: list[str] = []
        self.parado = False
        self.trava = threading.Lock()
        env = _ambiente()
        self.proc = subprocess.Popen(argv, cwd=LAB, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, text=True, bufsize=1, start_new_session=True,
                                     errors="replace")
        threading.Thread(target=self._ler, daemon=True).start()

    def _ler(self) -> None:
        for linha in self.proc.stdout:
            with self.trava:
                self.linhas.append(ANSI.sub("", linha.rstrip("\n")))
        self.codigo = self.proc.wait()
        self.fim = datetime.now().isoformat(timespec="seconds")

    def rodando(self) -> bool:
        return self.codigo is None

    def parar(self) -> None:
        if not self.rodando():
            return
        self.parado = True
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            return

        def _matar():
            time.sleep(10)
            if self.rodando():
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        threading.Thread(target=_matar, daemon=True).start()

    def meta(self) -> dict:
        return {"id": self.id, "acao": self.acao, "rotulo": self.rotulo, "consome_plano": self.consome,
                "inicio": self.inicio, "fim": self.fim, "codigo": self.codigo, "rodando": self.rodando(),
                "parado": self.parado}


ATUAL: Trabalho | None = None
TRAVA = threading.Lock()


def iniciar(acao: str, params: dict) -> Trabalho:
    global ATUAL
    argv, consome, rotulo = montar(acao, params)
    if consome and params.get("confirmo") is not True:
        raise PermissionError("esta acao consome o plano do Claude Code: confirme explicitamente")
    with TRAVA:
        if ATUAL and ATUAL.rodando():
            raise RuntimeError("ja existe um trabalho em andamento; espere ou pare-o")
        ATUAL = Trabalho(acao, rotulo, argv, consome)
        return ATUAL


# -- estado do ambiente --------------------------------------------------------------------------------------------
def _rodar(cmd: list[str], limite: int = 10) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, cwd=LAB, capture_output=True, text=True, timeout=limite, env=_ambiente())
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def porta_ocupada(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def estado() -> dict:
    p = pins()
    do_env = ler_chaves(ENV)

    def definida(nome: str) -> bool:
        return bool(do_env.get(nome) or os.environ.get(nome))

    versao = p.get("CLAUDE_CODE", "")
    docker_ok = _rodar(["docker", "info"], 8)[0] == 0
    imagem_ok = docker_ok and _rodar(["docker", "image", "inspect", f"lab05-agente:{versao}"], 8)[0] == 0
    try:
        import importlib.util as iu
        deps_ok = all(iu.find_spec(m) for m in ("pandas", "numpy", "scipy", "statsmodels", "lizard"))
    except Exception:
        deps_ok = False
    git = _rodar(["git", "rev-parse", "--abbrev-ref", "HEAD"], 5)[1]
    commit = _rodar(["git", "rev-parse", "--short", "HEAD"], 5)[1]
    return {
        "docker": docker_ok,
        "imagem": imagem_ok,
        "imagem_nome": f"lab05-agente:{versao}",
        "env_existe": ENV.is_file(),
        "token_oauth": definida("CLAUDE_CODE_OAUTH_TOKEN"),
        "chave_api": definida("ANTHROPIC_API_KEY"),
        "modelo": definida("ANTHROPIC_MODEL"),
        "modelo_pin": p.get("MODELO", ""),
        "autoupdate_off": (do_env.get("DISABLE_AUTOUPDATER") or os.environ.get("DISABLE_AUTOUPDATER")) == "1",
        "deps_python": deps_ok,
        "venv": sys.prefix != sys.base_prefix,
        "jscpd": shutil.which("jscpd") is not None,
        "claude": shutil.which("claude") is not None,
        "porta_8080_ocupada": porta_ocupada(8080),
        "pins": p,
        "ramo": git,
        "commit": commit,
        "resultados_existem": (PILOTO / "passos.csv").is_file(),
        "trabalho": ATUAL.meta() if ATUAL else None,
        "home_work": os.environ.get("HARNESS_WORK") or str(Path.home() / "lab05-harness"),
    }


LINHA_ENV = re.compile(r"^(?P<n>\S+)\s+(?P<e>\S+)\s+(?P<o>.+?)\s+(?P<s>ok|DIVERGE|SEM PIN)\s*$")


def checar_ambiente(maquina: str) -> dict:
    cod, saida = _rodar([str(LAB / "harness" / "check-env"), "--maquina", maquina], 60)
    itens = []
    for linha in saida.splitlines():
        m = LINHA_ENV.match(linha)
        if m and m["n"] != "ferramenta":
            itens.append({"nome": m["n"], "esperado": m["e"], "observado": m["o"], "estado": m["s"]})
    return {"conforme": cod == 0, "itens": itens, "saida": ANSI.sub("", saida)}


# -- resultados --------------------------------------------------------------------------------------------------
def _csv(caminho: Path) -> list[dict]:
    if not caminho.is_file():
        return []
    with caminho.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def resultados() -> dict:
    execucoes = []
    arq = PILOTO / "execucoes.jsonl"
    if arq.is_file():
        for linha in arq.read_text(encoding="utf-8").splitlines():
            try:
                execucoes.append(json.loads(linha))
            except json.JSONDecodeError:
                pass
    transcritos = sorted(p.name for p in (PILOTO / "transcripts").glob("*")) if (PILOTO / "transcripts").is_dir() else []
    return {"passos": _csv(PILOTO / "passos.csv"), "execucoes": execucoes, "transcripts": transcritos,
            "plano_coleta": _csv(LAB / "docs" / "s02" / "plano-de-execucao.csv")}


def transcript(nome: str) -> dict:
    if not re.fullmatch(r"[\w.\-]+", nome):
        raise ValueError("nome invalido")
    arq = PILOTO / "transcripts" / nome
    if not arq.is_file():
        raise FileNotFoundError(nome)
    texto = arq.read_text(encoding="utf-8", errors="replace")
    if nome.endswith(".stderr"):
        return {"tipo": "stderr", "texto": texto[:20000]}
    eventos = []
    for linha in texto.splitlines()[:5000]:
        try:
            e = json.loads(linha)
        except json.JSONDecodeError:
            continue
        t = e.get("type")
        if t == "assistant":
            for c in (e.get("message") or {}).get("content", []):
                if c.get("type") == "text" and c.get("text", "").strip():
                    eventos.append({"tipo": "agente", "texto": c["text"][:1500]})
                elif c.get("type") == "tool_use":
                    entrada = json.dumps(c.get("input", {}), ensure_ascii=False)
                    eventos.append({"tipo": "ferramenta", "texto": f"{c.get('name')}: {entrada[:400]}"})
        elif t == "result":
            eventos.append({"tipo": "resultado", "texto": json.dumps(
                {k: e.get(k) for k in ("subtype", "is_error", "num_turns", "total_cost_usd", "duration_ms")},
                ensure_ascii=False)})
    return {"tipo": "eventos", "eventos": eventos}


# -- escritas --------------------------------------------------------------------------------------------------------
def salvar_token(valor: str) -> None:
    limpo = "".join(str(valor).split())
    if not TOKEN_CREDENCIAL.match(limpo):
        raise ValueError("o token parece incompleto ou invalido (confira se colou tudo)")
    if not ENV.exists():
        shutil.copyfile(ENV_EXEMPLO, ENV)
    ENV.chmod(0o600)
    linhas = ENV.read_text(encoding="utf-8").splitlines()
    novas, achou = [], False
    for l in linhas:
        if re.match(r"^\s*CLAUDE_CODE_OAUTH_TOKEN\s*=", l):
            novas.append(f"CLAUDE_CODE_OAUTH_TOKEN={limpo}")
            achou = True
        else:
            novas.append(l)
    if not achou:
        novas.append(f"CLAUDE_CODE_OAUTH_TOKEN={limpo}")
    ENV.write_text("\n".join(novas) + "\n", encoding="utf-8")
    ENV.chmod(0o600)


def criar_env() -> None:
    if not ENV.exists():
        shutil.copyfile(ENV_EXEMPLO, ENV)
    ENV.chmod(0o600)


def arquivar_resultados() -> str:
    if not PILOTO.exists():
        raise FileNotFoundError("nao ha resultados do piloto")
    destino = LAB / "results" / f"pilot-arquivo-{datetime.now():%Y%m%d-%H%M%S}"
    shutil.move(str(PILOTO), str(destino))
    return destino.name


# -- http ----------------------------------------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    token = ""
    porta = 0
    server_version = "painel"

    def log_message(self, *a):  # silencioso
        pass

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _json(self, dados, status: int = 200) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    @staticmethod
    def _maq(ident: dict) -> str:
        if not ident.get("maquina"):
            raise ValueError("escolha antes quem é o pesquisador (máquina A, B ou C) na aba Executar")
        return ident["maquina"]

    def _autorizado(self) -> bool:
        return secrets.compare_digest(self.headers.get("X-Painel-Token", ""), self.token)

    def do_GET(self):
        if not self._host_ok():
            return self._json({"erro": "host invalido"}, 403)
        u = urlparse(self.path)
        if u.path == "/":
            q = parse_qs(u.query)
            if not secrets.compare_digest(q.get("t", [""])[0], self.token):
                return self._json({"erro": "abra o endereco completo impresso no terminal (com ?t=...)"}, 403)
            html = (ESTATICO / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", self.token)
            corpo = html.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)
            return
        if not u.path.startswith("/api/") or not self._autorizado():
            return self._json({"erro": "nao autorizado"}, 403)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/estado":
                return self._json(estado())
            if u.path == "/api/checkenv":
                return self._json(checar_ambiente(q.get("maquina", ["A"])[0] if q.get("maquina", ["A"])[0] in MAQUINAS else "A"))
            if u.path == "/api/resultados":
                return self._json(resultados())
            if u.path == "/api/transcript":
                return self._json(transcript(q.get("nome", [""])[0]))
            if u.path == "/api/identidade":
                return self._json(coleta.identidade())
            ident = coleta.identidade()
            if u.path == "/api/coleta":
                return self._json(coleta.status(self._maq(ident)))
            if u.path == "/api/diagnostico":
                return self._json(coleta.diagnostico_da_maquina(self._maq(ident)))
            if u.path == "/api/dados":
                return self._json(coleta.dados(self._maq(ident)))
            if u.path == "/api/dados_todas":
                return self._json(coleta.dados_todas())
            if u.path == "/api/pedido":
                return self._json(coleta.pedido_texto(q.get("id", [""])[0]))
            if u.path == "/api/transcript_da_maquina":
                return self._json(coleta.transcript(self._maq(ident), q.get("nome", [""])[0]))
            if u.path == "/api/trabalho":
                desde = int(q.get("desde", ["0"])[0])
                if not ATUAL:
                    return self._json({"trabalho": None, "linhas": [], "total": 0})
                with ATUAL.trava:
                    total = len(ATUAL.linhas)
                    novas = ATUAL.linhas[desde:]
                return self._json({"trabalho": ATUAL.meta(), "linhas": novas, "total": total})
        except (ValueError, FileNotFoundError) as e:
            return self._json({"erro": str(e)}, 400)
        return self._json({"erro": "rota desconhecida"}, 404)

    def do_POST(self):
        if not self._host_ok() or not self._autorizado():
            return self._json({"erro": "nao autorizado"}, 403)
        origem = self.headers.get("Origin")
        if origem and urlparse(origem).hostname not in ("127.0.0.1", "localhost"):
            return self._json({"erro": "origem invalida"}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            dados = json.loads(self.rfile.read(min(n, 20000)) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json({"erro": "corpo invalido"}, 400)
        caminho = urlparse(self.path).path
        try:
            if caminho == "/api/identidade":
                return self._json(coleta.definir_identidade(str(dados.get("maquina", "")), str(dados.get("pesquisador", ""))))
            if caminho.startswith("/api/coleta/") or caminho == "/api/versionar":
                m = self._maq(coleta.identidade())
                if caminho == "/api/coleta/iniciar":
                    if dados.get("confirmo") is not True:
                        raise PermissionError("iniciar a coleta consome o plano do Claude Code: confirme explicitamente")
                    return self._json(coleta.iniciar(m))
                if caminho == "/api/coleta/descartar":
                    if dados.get("confirmo") is not True:
                        raise PermissionError("confirme o descarte: a cadeia será refeita do zero e isso é um desvio do protocolo")
                    return self._json(coleta.descartar(m, int(dados.get("cadeia", 0)), str(dados.get("modo", "incremental")), str(dados.get("motivo", ""))))
                if caminho == "/api/coleta/pausar":
                    coleta.pausar(m); return self._json({"ok": True})
                if caminho == "/api/coleta/continuar":
                    coleta.continuar(m); return self._json({"ok": True})
                if caminho == "/api/coleta/parar-fim-do-passo":
                    coleta.parar_ao_fim_do_passo(m); return self._json({"ok": True})
                if caminho == "/api/coleta/parar-agora":
                    if dados.get("confirmo") is not True:
                        raise PermissionError("confirme: o passo em andamento será refeito ao retomar")
                    return self._json(coleta.parar_agora(m))
                if caminho == "/api/versionar":
                    if dados.get("confirmo") is not True:
                        raise PermissionError("confirme o commit local dos dados desta máquina")
                    return self._json(coleta.versionar(m))
            if caminho == "/api/acao":
                dados_acao = dict(dados)
                if dados_acao.get("acao") == "qualidade":
                    dados_acao["maquina"] = self._maq(coleta.identidade())
                t = iniciar(str(dados.get("acao", "")), dados_acao)
                return self._json(t.meta())
            if caminho == "/api/parar":
                if ATUAL:
                    ATUAL.parar()
                return self._json({"ok": True})
            if caminho == "/api/env/token":
                salvar_token(dados.get("valor", ""))
                return self._json({"ok": True})
            if caminho == "/api/env/criar":
                criar_env()
                return self._json({"ok": True})
            if caminho == "/api/arquivar":
                if ATUAL and ATUAL.rodando():
                    raise RuntimeError("ha um trabalho em andamento")
                if dados.get("confirmo") is not True:
                    raise PermissionError("confirme o arquivamento")
                return self._json({"ok": True, "pasta": arquivar_resultados()})
        except PermissionError as e:
            return self._json({"erro": str(e)}, 403)
        except (ValueError, RuntimeError, FileNotFoundError) as e:
            return self._json({"erro": str(e)}, 400)
        return self._json({"erro": "rota desconhecida"}, 404)


def principal(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Painel local do Laboratorio 5")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--sem-navegador", action="store_true")
    a = ap.parse_args(argv)
    Handler.token = secrets.token_urlsafe(24)
    servidor = None
    for porta in range(a.porta, a.porta + 20):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
            break
        except OSError:
            continue
    if servidor is None:
        print("nenhuma porta livre", file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{servidor.server_address[1]}/?t={Handler.token}"
    print(f"Painel do Laboratorio 5: {url}\n(so aceita conexoes desta maquina; Ctrl+C encerra)", flush=True)
    if not a.sem_navegador:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        if ATUAL and ATUAL.rodando():
            ATUAL.parar()
    return 0
