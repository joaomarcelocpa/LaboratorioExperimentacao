"""Orquestra cadeias do experimento: protocolo por passo (planejamento, secao 3.5) gravando uma linha por passo.

    python -m harness.executar cadeia --cadeia 1 --modo incremental --executar
    python -m harness.executar piloto --executar        # 3 cadeias x 2 modos x P1..P4 = 24 execucoes

Sem --executar o comando so mostra o que faria. O agente SO roda com --executar (custa dinheiro e tempo).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from analysis.schema import MODOS
from harness import agente, csvpassos, pedidos as ped, workspace
from harness.config import Config, LAB
from harness.medicao import ErroDeInfra, Medidor, medir_testes

PEDIDOS_PILOTO = ["P1", "P2", "P3", "P4"]
# As duas ordens do protocolo (docs/s02/protocolo-congelado.md, secao 3): a B inverte os pares do mesmo tipo.
ORDEM_A = ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10"]
ORDEM_B = ["P2", "P1", "P4", "P3", "P6", "P5", "P8", "P7", "P10", "P9"]
CADEIAS_PILOTO = 3


def agora_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tipo_do_pedido(cfg: Config, pedido_id: str) -> str:
    cabecalho = ped.arquivo(cfg, pedido_id).read_text(encoding="utf-8").split("---", 1)[0]
    m = re.search(r"\*\*Tipo:\*\*\s*(\w+)", cabecalho)
    if not m:
        raise ped.PedidoInexistente(f"{pedido_id}: sem '**Tipo:**' no cabecalho")
    palavra = m.group(1).lower()
    if palavra not in ("cabe", "tensiona"):
        raise ped.PedidoInexistente(f"{pedido_id}: tipo desconhecido '{palavra}'")
    return palavra


def versao_do_claude(cfg: Config) -> str:
    """Versao de `claude --version` (primeiro token). Em modo container a versao e a da imagem, fixada no pin."""
    if cfg.container and cfg.versao_claude:
        return cfg.versao_claude
    r = subprocess.run([*cfg.claude, "--version"], capture_output=True, text=True, timeout=60)
    saida = (r.stdout or "").split()
    if r.returncode != 0 or not saida:
        raise ErroDeInfra(f"nao consegui ler a versao do Claude Code: {r.stderr.strip()}")
    return saida[0]


# Resiliencia a falhas de infraestrutura (rede instavel, Docker travado). Valem para a espera entre tentativas e para
# a conferencia da medicao; nada disso muda o que e medido quando o ambiente esta saudavel.
ESPERAS_INFRA = (60, 120, 240, 480, 900)   # segundos antes de refazer o passo cujo agente terminou sem resultado
ESPERA_MAXIMA_REDE_S = 1800                # quanto esperar a rede voltar antes de tentar de qualquer jeito
MAX_MEDICOES = 3                           # a medicao suspeita e repetida ate 3 vezes (so a medicao, nunca o agente)
ESPERA_ENTRE_MEDICOES_S = 30
LIMITE_FLAKY_SUSPEITO = 5
SERVICOS_DA_REDE = ("https://api.anthropic.com", "https://repo.maven.apache.org/maven2/")


def rede_ok(timeout: float = 8.0) -> bool:
    """Verdadeiro se o agente (API) e o Maven Central (dentro do container do agente) seriam alcancaveis."""
    import urllib.request
    for url in SERVICOS_DA_REDE:
        try:
            urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=timeout)
        except urllib.error.HTTPError:
            continue  # o servidor respondeu (qualquer status): ha rede
        except Exception:  # noqa: BLE001
            return False
    return True


FASES = ("agente", "build", "subir", "regressao_1", "regressao_2", "aceitacao_1", "aceitacao_2", "metricas", "qualidade", "gravar")


@dataclass
class Contexto:
    cfg: Config
    medidor: object
    saida: Path
    pedidos: list[str]
    agora: Callable[[], str] = agora_utc
    maquina: str = "?"
    cadeia_id: str = ""
    ordem: str = ""
    _estado: dict = field(default_factory=dict)

    # -- progresso: o que a interface mostra "ao vivo" (arquivo efemero, nao e dado bruto) ----------------------------
    @property
    def progresso(self) -> Path:
        return self.cfg.resultados / "progresso.json"

    def _escrever(self, estado: str = "executando", mensagem: str = "") -> None:
        e = self._estado
        corpo = {"estado": estado, "mensagem": mensagem, "maquina": self.maquina, "cadeia_id": self.cadeia_id,
                 "ordem": self.ordem, "chain": e.get("chain"), "modo": e.get("modo"), "passo": e.get("passo"),
                 "pedido": e.get("pedido"), "total_passos": len(self.pedidos), "pedidos": list(self.pedidos),
                 "fase": e.get("fase"), "fase_inicio": e.get("fase_inicio"), "tentativa": e.get("tentativa"),
                 "fases": e.get("fases", []), "atualizado_em": self.agora(), "pid": os.getpid()}
        self.progresso.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.progresso.with_suffix(".tmp")
        tmp.write_text(json.dumps(corpo, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.progresso)

    def iniciar_passo(self, chain: int, modo: str, passo: int, pedido: str) -> None:
        self._estado = {"chain": chain, "modo": modo, "passo": passo, "pedido": pedido, "fases": [], "fase": None}
        self._escrever()

    def fase(self, nome: str, tentativa: int | None = None) -> None:
        """Marca o inicio de uma fase do passo (e fecha a anterior), para a interface acompanhar."""
        e = self._estado
        agora = self.agora()
        if e.get("fases") and e["fases"][-1].get("fim") is None:
            ultima = e["fases"][-1]
            ultima["fim"] = agora
            ultima["segundos"] = round((datetime.fromisoformat(agora.replace("Z", "+00:00"))
                                        - datetime.fromisoformat(ultima["inicio"].replace("Z", "+00:00"))).total_seconds(), 1)
        e["fase"], e["fase_inicio"], e["tentativa"] = nome, agora, tentativa
        e.setdefault("fases", []).append({"nome": nome, "inicio": agora, "fim": None, "segundos": None})
        self._escrever()

    def fim_passo(self) -> None:
        self.fase("concluido")
        e = self._estado
        self.registrar(evento="fases", chain=e.get("chain"), modo=e.get("modo"), passo=e.get("passo"),
                       pedido=e.get("pedido"),
                       fases=[{"nome": f["nome"], "segundos": f["segundos"]} for f in e["fases"] if f["nome"] != "concluido"])

    def parado_ou_pausa(self) -> None:
        """Pausa ao fim do passo: com o arquivo PAUSAR presente, espera (processo vivo, nada se perde)."""
        pausou = False
        while (self.cfg.resultados / "PAUSAR").exists() and not (self.cfg.resultados / "PARAR").exists():
            pausou = True
            self._escrever("pausada", "pausada ao fim do passo; clique em Continuar")
            time.sleep(2)
        if pausou:
            self._escrever("executando")

    @property
    def log(self) -> Path:
        return self.cfg.resultados / "execucoes.jsonl"

    def registrar(self, **registro) -> None:
        """Log bruto de tudo o que aconteceu (inclui tentativas e custos da 1a tentativa). So acrescenta."""
        self.log.parent.mkdir(parents=True, exist_ok=True)
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False, default=str) + "\n")


def registrar_qualidade(ctx: Contexto, ws: Path, chain: int, modo: str, passo: int, pedido: str) -> None:
    """Metricas de qualidade adicionais (coesao, classes grandes, testes do agente) do estado deste passo.
    Grava uma linha em <resultados>/qualidade/<modo>-cNN.csv e o evento `qualidade` no log bruto. Nunca derruba o passo:
    se falhar, so registra o motivo (as metricas podem ser recalculadas depois pelo commit)."""
    ctx.fase("qualidade")
    try:
        from metrics import qualidade
        commit = workspace.head(ws)
        linha = qualidade.linha_do_passo(ws, chain, modo, passo, pedido, commit[:10],
                                         cobertura=os.environ.get("HARNESS_COBERTURA") == "1")
        qualidade.gravar_linha(ctx.cfg.resultados / "qualidade" / f"{modo}-c{chain:02d}.csv", linha)
        ctx.registrar(evento="qualidade", chain=chain, modo=modo, passo=passo, pedido=pedido, commit=commit, metricas=linha)
    except Exception as e:  # noqa: BLE001 - metrica exploratoria nao pode interromper a coleta
        ctx.registrar(evento="qualidade_falhou", chain=chain, modo=modo, passo=passo, pedido=pedido, erro=repr(e))


def _linha_base(ctx: Contexto, chain: int, modo: str, passo: int, pedido: str, tipo: str, versao: str) -> dict:
    return {"chain_id": chain, "mode": modo, "step": passo, "request_id": pedido, "request_type": tipo,
            "tool_version": versao, "model_id": ctx.cfg.modelo}


def _medir_estado(ctx: Contexto, ws: Path, pedido: str | None, build_ok: int) -> dict:
    """boot, duas rodadas de regressao e de aceitacao e metricas do produto, no estado atual do workspace."""
    m = ctx.medidor
    boot_ok = 0
    nomes: dict = {}
    try:
        ctx.fase("subir")
        boot_ok = int(m.subir(ws))
        testes = medir_testes(m, pedido, nomes, ctx.fase)
    finally:
        m.descer(ws)
    ctx.fase("metricas")
    produto = m.produto(ws, "HEAD")
    medidas = {"build_ok": build_ok, "boot_ok": boot_ok, **testes,
               **{k: produto[k] for k in ("arch_violations", "cycles", "files_touched", "modules_touched",
                                           "max_ccn", "dup_pct", "loc", "doc_drift")}}
    return {"medidas": medidas, "detalhe": {**(produto.get("detalhe") or {}), "testes": nomes}}


def _medicao_suspeita(m: dict) -> str | None:
    """Resultado que parece sintoma de ambiente doente, e nao do codigo: aplicacao fora do ar, muitos instaveis ou uma
    suite inteira falhando (>= 50%)."""
    if m.get("boot_ok") == 0:
        return "a aplicação não respondeu em /health"
    if (m.get("flaky") or 0) >= LIMITE_FLAKY_SUSPEITO:
        return f"{m['flaky']} testes instáveis"
    for prefixo, nome in (("reg", "regressão"), ("acc", "aceitação")):
        total = m.get(f"{prefixo}_total") or 0
        falhos = m.get(f"{prefixo}_failed") or 0
        if total and falhos / total >= 0.5:
            return f"{falhos} de {total} testes de {nome} falharam"
    return None


def _medir_com_guarda(ctx: Contexto, ws: Path, pedido: str | None, build_ok: int, chain: int, modo: str, passo: int) -> dict:
    """Mede o estado do workspace e, se o resultado parecer sintoma de ambiente doente, repete SO A MEDICAO (ate
    MAX_MEDICOES vezes, com espera). Nunca chama o agente de novo. Todas as medicoes ficam no log (`medicao_suspeita`)."""
    for n in range(1, MAX_MEDICOES + 1):
        medido = _medir_estado(ctx, ws, pedido, build_ok)
        motivo = _medicao_suspeita(medido["medidas"])
        medido["detalhe"]["medicoes"] = n
        if not motivo or n == MAX_MEDICOES:
            medido["detalhe"]["medicao_suspeita"] = motivo
            return medido
        ctx.registrar(evento="medicao_suspeita", chain=chain, modo=modo, passo=passo, pedido=pedido, medicao_n=n,
                      motivo=motivo, medidas=medido["medidas"])
        ctx.fase("aguardando_ambiente")
        time.sleep(ESPERA_ENTRE_MEDICOES_S)
    return medido  # inalcancavel


def esperar_rede(ctx: Contexto, segundos: int) -> None:
    """Espera `segundos` e depois ate a rede voltar (no maximo ESPERA_MAXIMA_REDE_S), respeitando PARAR."""
    ctx.fase("aguardando_rede")
    fim = time.monotonic() + segundos
    while time.monotonic() < fim and not parada_pedida(ctx):
        time.sleep(min(5, max(0.0, fim - time.monotonic())))
    limite = time.monotonic() + ESPERA_MAXIMA_REDE_S
    while not rede_ok() and time.monotonic() < limite and not parada_pedida(ctx):
        ctx._escrever("executando", "sem rede: aguardando a conexão voltar")
        time.sleep(15)


def _ws_do_passo(ctx: Contexto, base: Path, modo: str, passo: int) -> Path:
    return base / ("ws" if modo == "incremental" else f"ws-p{passo}")


def limpar_restos_de_execucao_interrompida(cfg: Config) -> None:
    """Remove containers, volumes e redes do harness que sobraram de uma execucao interrompida (so nomes lab05-*).
    Sem isso a aplicacao do passo interrompido segue ocupando a porta 8080."""
    import subprocess
    def _ids(*args):
        r = subprocess.run(["docker", *args], capture_output=True, text=True)
        return r.stdout.split() if r.returncode == 0 else []
    for cid in _ids("ps", "-aq", "--filter", "name=lab05-"):
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
    for cid in _ids("ps", "-aq", "--filter", f"label=com.docker.compose.project={cfg.projeto_compose}"):
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
    for vid in _ids("volume", "ls", "-q", "--filter", f"label=com.docker.compose.project={cfg.projeto_compose}"):
        subprocess.run(["docker", "volume", "rm", "-f", vid], capture_output=True)
    for nid in _ids("network", "ls", "-q", "--filter", f"label=com.docker.compose.project={cfg.projeto_compose}"):
        subprocess.run(["docker", "network", "rm", nid], capture_output=True)


def _arquivar_transcript_antigo(ctx: Contexto, transcript: Path) -> None:
    """Uma tentativa interrompida (credencial, limite, rede) deixa o transcript no disco. Ao refazer o passo ele vai para
    `transcripts/interrompidos/` (nada e apagado) e a nova tentativa grava o seu."""
    if not transcript.exists():
        return
    destino = transcript.parent / "interrompidos"
    destino.mkdir(exist_ok=True)
    sufixo = ctx.agora().replace(":", "")
    movidos = []
    for f in (transcript, transcript.with_suffix(".stderr")):
        if f.exists():
            alvo = destino / f"{f.name}.{sufixo}"
            f.rename(alvo)
            movidos.append(alvo.name)
    ctx.registrar(evento="transcript_arquivado", transcript=transcript.name, arquivados=movidos,
                  motivo="tentativa anterior interrompida antes de gravar a linha do passo")


def parada_pedida(ctx: Contexto) -> bool:
    """`touch <pasta de resultados>/PARAR` pede para parar depois do passo atual (sem perder trabalho)."""
    return (ctx.saida.parent / "PARAR").exists()


def rodar_cadeia(ctx: Contexto, chain: int, modo: str) -> str:
    """Executa (ou retoma) uma cadeia. Devolve 'completa', 'censurada' ou 'ja_completa'.

    Ao terminar (completa ou censurada) guarda o repositorio do workspace em `<resultados>/workspaces/` (bundle git)."""
    resultado = _rodar_cadeia(ctx, chain, modo)
    ws = ctx.cfg.work_root / f"{modo}-c{chain:02d}" / "ws"
    if modo == "incremental" and ws.exists() and (ws / ".git").exists():
        try:
            workspace.arquivar_bundle(ws, ctx.cfg.resultados / "workspaces" / f"{modo}-c{chain:02d}.bundle")
        except Exception as e:  # nao pode derrubar a coleta: o workspace continua no disco
            print(f"aviso: nao foi possivel arquivar o workspace da cadeia {chain}: {e}")
    return resultado


def _rodar_cadeia(ctx: Contexto, chain: int, modo: str) -> str:
    cfg = ctx.cfg
    base = cfg.work_root / f"{modo}-c{chain:02d}"
    versao = versao_do_claude(cfg)
    existentes = csvpassos.da_cadeia(ctx.saida, chain, modo)
    if existentes:
        if existentes[-1]["status"] == "falha":
            return "ja_completa"
        if int(existentes[-1]["step"]) >= len(ctx.pedidos):
            return "ja_completa"
        if modo == "incremental":
            ws = base / "ws"
            if not ws.exists():
                raise ErroDeInfra(
                    f"cadeia {chain}/{modo} tem {len(existentes)} linhas mas o workspace nao existe; dados "
                    "brutos nao se sobrescrevem: registre como desvio e use outro chain_id")
            commits = workspace.contar_commits(ws)
            if commits == len(existentes) + 1:
                # o passo foi commitado mas a execucao parou antes de gravar a linha (medicao incompleta):
                # descarta esse commit e refaz o passo, arquivando os transcripts da tentativa interrompida
                proximo = len(existentes)
                workspace.restaurar(ws, "HEAD~1", cfg.work_root)
                pasta = cfg.resultados / "transcripts"
                arquivados = []
                if pasta.is_dir():
                    destino = pasta / "interrompidos"
                    destino.mkdir(exist_ok=True)
                    for f in sorted(pasta.glob(f"{modo}-c{chain:02d}-p{proximo:02d}-t*")):
                        alvo = destino / f"{f.name}.{ctx.agora().replace(':', '')}"
                        f.rename(alvo)
                        arquivados.append(alvo.name)
                ctx.registrar(evento="passo_descartado_na_retomada", chain=chain, modo=modo, passo=proximo,
                              motivo="execucao interrompida depois do commit do passo e antes da linha do CSV",
                              transcripts_arquivados=arquivados)
                print(f"aviso: passo {proximo} da cadeia {chain} estava incompleto (sem linha no CSV); sera refeito")
            elif commits != len(existentes):
                raise ErroDeInfra(
                    f"cadeia {chain}/{modo} tem {len(existentes)} linhas mas o workspace tem {commits} commits; dados "
                    "brutos nao se sobrescrevem: registre como desvio e use outro chain_id")
        primeiro = len(existentes)
        if modo == "incremental":
            # uma execucao interrompida no meio de um passo deixa alteracoes soltas no workspace: volta ao ultimo commit
            workspace.restaurar(ws, workspace.head(ws), cfg.work_root)
    else:
        # sem linhas no CSV: qualquer pasta de trabalho existente e resto de uma execucao interrompida ou arquivada
        afastada = workspace.afastar(base)
        if afastada:
            print(f"aviso: pasta de trabalho antiga movida para {afastada}")
        ws0 = _ws_do_passo(ctx, base, modo, 0)
        ctx.iniciar_passo(chain, modo, 0, "P0")
        workspace.preparar(cfg.seed, ws0)
        ctx.fase("build")
        if not ctx.medidor.construir(ws0):
            raise ErroDeInfra("a semente nao compila: nao ha linha-base valida")
        medido = _medir_com_guarda(ctx, ws0, None, 1, chain, modo, 0)
        linha = _linha_base(ctx, chain, modo, 0, "P0", "semente", versao)
        linha.update(medido["medidas"], timestamp=ctx.agora(), run_ok=1, retry=0, status="ok")
        csvpassos.anexar(ctx.saida, linha)
        ctx.registrar(evento="passo0", chain=chain, modo=modo, medicao=medido["medidas"], detalhe=medido["detalhe"])
        registrar_qualidade(ctx, ws0, chain, modo, 0, "P0")
        ctx.fim_passo()
        primeiro = 1

    for passo in range(primeiro, len(ctx.pedidos) + 1):
        if parada_pedida(ctx):
            raise ErroDeInfra("parada pedida (arquivo PARAR): nada foi perdido; remova o arquivo e rode de novo para continuar")
        ctx.parado_ou_pausa()
        if parada_pedida(ctx):
            raise ErroDeInfra("parada pedida (arquivo PARAR): nada foi perdido; remova o arquivo e rode de novo para continuar")
        pedido = ctx.pedidos[passo - 1]
        ctx.iniciar_passo(chain, modo, passo, pedido)
        ws = _ws_do_passo(ctx, base, modo, passo)
        if modo == "regenerado":
            base_commit = workspace.preparar(cfg.seed, ws, f"semente (passo {passo}, regenerado)")
        else:
            base_commit = workspace.head(ws)
        prompt = ped.prompt_do_passo(cfg, modo, ctx.pedidos, passo)

        final = None
        for tentativa in (1, 2):
            transcript = cfg.resultados / "transcripts" / f"{modo}-c{chain:02d}-p{passo:02d}-t{tentativa}.jsonl"
            workspace.verificar_isolamento(ws)
            infra = 0
            while True:
                _arquivar_transcript_antigo(ctx, transcript)
                ctx.fase("agente", tentativa)
                res = agente.executar(cfg, ws, prompt, transcript)
                if res.motivo != "sem_resultado" or infra >= len(ESPERAS_INFRA) or parada_pedida(ctx):
                    break
                # o agente terminou sem resultado: ambiente (rede, Docker), nao o agente. Espera e refaz o MESMO
                # passo, sem gastar a nova tentativa nem censurar a cadeia; a tentativa interrompida fica arquivada.
                ctx.registrar(evento="reintento_por_infra", chain=chain, modo=modo, passo=passo, pedido=pedido,
                              tentativa=tentativa, reintento=infra + 1, espera_s=ESPERAS_INFRA[infra],
                              duration_s=res.duration_s)
                workspace.restaurar(ws, base_commit, cfg.work_root)
                esperar_rede(ctx, ESPERAS_INFRA[infra])
                infra += 1
            if res.motivo in ("autenticacao", "limite_de_uso", "sem_resultado"):
                # nao e dado sobre o agente: nao grava linha, nao censura, nao usa a nova tentativa
                ctx.registrar(evento="interrompido", chain=chain, modo=modo, passo=passo, pedido=pedido,
                              tentativa=tentativa, motivo=res.motivo, mensagem=res.mensagem,
                              transcript=str(transcript))
                workspace.restaurar(ws, base_commit, cfg.work_root)
                dica = {"autenticacao": "a credencial foi recusada (token invalido ou incompleto): gere outro com "
                                        "`claude setup-token` e salve em .env",
                        "limite_de_uso": "o limite de uso do plano foi atingido: espere a janela renovar e rode de novo, "
                                         "a cadeia continua deste passo",
                        "sem_resultado": "o agente terminou sem resultado (container morto, rede ou Docker instavel?): "
                                         "confira a rede e o Docker e rode de novo, a cadeia continua deste passo; "
                                         "isto NAO conta como falha do agente nem encerra a cadeia"}[res.motivo]
                raise ErroDeInfra(f"passo {passo} ({pedido}) interrompido, nada foi gravado no CSV: {dica}. "
                                  f"Mensagem do agente: {res.mensagem}")
            build_ok = 0
            commit = None
            if res.ok:
                ctx.fase("build", tentativa)
                commit = workspace.fechar_passo(ws, base_commit, f"passo {passo}: {pedido}")
                build_ok = int(ctx.medidor.construir(ws))
            ctx.registrar(evento="tentativa", chain=chain, modo=modo, passo=passo, pedido=pedido,
                          tentativa=tentativa, ok=res.ok, motivo=res.motivo, build_ok=build_ok, commit=commit,
                          tokens_in=res.tokens_in, tokens_out=res.tokens_out, cost_usd=res.cost_usd,
                          turns=res.turns, duration_s=res.duration_s, agent_ran_tests=res.agent_ran_tests,
                          comandos_de_teste=res.comandos_de_teste, session_id=res.session_id,
                          transcript=str(transcript), timestamp=ctx.agora())
            final = (tentativa, res, build_ok)
            if res.ok and build_ok:
                break
            if tentativa == 1:
                # nova tentativa a partir do MESMO estado e sem feedback do erro
                workspace.restaurar(ws, base_commit, cfg.work_root)

        tentativa, res, build_ok = final
        linha = _linha_base(ctx, chain, modo, passo, pedido, tipo_do_pedido(cfg, pedido), versao)
        linha.update(timestamp=ctx.agora(), tokens_in=res.tokens_in, tokens_out=res.tokens_out, cost_usd=res.cost_usd,
                     duration_s=res.duration_s, turns=res.turns, agent_ran_tests=res.agent_ran_tests,
                     run_ok=int(res.ok), retry=int(tentativa == 2), build_ok=build_ok)
        if not (res.ok and build_ok):
            # falha de passo: medidas do produto vazias, a cadeia termina e o dado e censurado
            linha.update(status="falha", build_ok=0)
            ctx.fase("gravar")
            csvpassos.anexar(ctx.saida, linha)
            ctx.registrar(evento="cadeia_censurada", chain=chain, modo=modo, passo=passo, motivo=res.motivo)
            ctx.fim_passo()
            return "censurada"
        medido = _medir_com_guarda(ctx, ws, pedido, build_ok, chain, modo, passo)
        linha.update(medido["medidas"], status="ok")
        registrar_qualidade(ctx, ws, chain, modo, passo, pedido)
        ctx.fase("gravar")
        csvpassos.anexar(ctx.saida, linha)
        ctx.registrar(evento="medicao", chain=chain, modo=modo, passo=passo, medicao=medido["medidas"],
                      detalhe=medido["detalhe"])
        ctx.fim_passo()
    return "completa"


def verificar_ambiente(cfg: Config, maquina: str) -> None:
    saida = cfg.resultados / f"ambiente-{maquina}-{datetime.now(timezone.utc):%Y%m%d}.json"
    r = subprocess.run([str(cfg.lab / "harness" / "check-env"), "--maquina", maquina, "--saida", str(saida),
                        "--workspace", str(cfg.work_root)], capture_output=True, text=True)
    print(r.stdout)
    if r.returncode != 0:
        raise ErroDeInfra("ambiente nao conforme (harness/check-env): corrija antes de executar")


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", required=True)
    ds = sub.add_parser("descartar", help="descarta uma cadeia (nada e apagado) para refaze-la do zero; e um desvio do protocolo")
    ds.add_argument("--maquina", required=True, choices=["A", "B", "C"])
    ds.add_argument("--cadeia", type=int, required=True)
    ds.add_argument("--modo", choices=MODOS, default="incremental")
    ds.add_argument("--motivo", required=True)
    ds.add_argument("--resultados", type=Path, default=None)
    ds.add_argument("--confirmo", action="store_true", help="confirma o descarte")
    dg = sub.add_parser("diagnostico", help="mostra o que ficou incompleto e o que a retomada fara (nao altera nada)")
    dg.add_argument("--maquina", required=True, choices=["A", "B", "C"])
    dg.add_argument("--resultados", type=Path, default=None)
    c = sub.add_parser("colecao", help="roda as cadeias de UMA maquina conforme o plano de execucao")
    c.add_argument("--maquina", required=True, choices=["A", "B", "C"])
    c.add_argument("--plano", type=Path, default=LAB / "docs" / "s02" / "plano-de-execucao.csv")
    c.add_argument("--resultados", type=Path, default=None, help="pasta de saida (padrao: results/pilot)")
    c.add_argument("--executar", action="store_true", help="roda de verdade (sem isso, so mostra o plano)")
    c.add_argument("--sem-container", action="store_true", help="SO para testar o harness")
    c.add_argument("--sem-check-env", action="store_true", help="SO para testar o harness")
    c.add_argument("--leve", action="store_true", help="SO para testar o harness")
    c.add_argument("--so-uma", action="store_true", help="roda so a primeira cadeia pendente da fila (teste)")
    for nome in ("cadeia", "piloto"):
        s = sub.add_parser(nome)
        s.add_argument("--executar", action="store_true", help="roda de verdade (sem isso, so mostra o plano)")
        s.add_argument("--pedidos", default=",".join(PEDIDOS_PILOTO))
        s.add_argument("--saida", type=Path, default=None, help="CSV por passo (padrao: results/pilot/passos.csv)")
        s.add_argument("--sem-container", action="store_true", help="SO para testar o harness: agente no host")
        s.add_argument("--sem-check-env", action="store_true", help="SO para testar o harness")
        s.add_argument("--leve", action="store_true", help="SO para testar o harness: pula ArchUnit/jdeps/jscpd")
        s.add_argument("--maquina", default="?")
        if nome == "cadeia":
            s.add_argument("--cadeia", type=int, required=True)
            s.add_argument("--modo", choices=MODOS, required=True)
        else:
            s.add_argument("--cadeias", type=int, default=CADEIAS_PILOTO)
            s.add_argument("--modos", default=",".join(MODOS), help="modos do piloto separados por virgula")
    return p.parse_args(argv)


def _colecao(a) -> int:
    """Roda, nesta maquina, as cadeias que o plano de execucao lhe atribui, na ordem da fila."""
    import csv
    with a.plano.open(newline="", encoding="utf-8") as f:
        fila = sorted((r for r in csv.DictReader(f) if r["maquina"] == a.maquina),
                      key=lambda r: int(r["posicao_na_maquina"]))
    print(f"maquina {a.maquina}: {len(fila)} cadeia(s) no plano {a.plano.name}")
    for r in fila:
        print(f"  {r['posicao_na_maquina']}. {r['cadeia_id']} ({r['modo']}, ordem {r['ordem']})")
    if not a.executar:
        print("nada foi executado (use --executar; cada execucao consome o plano do Claude Code)")
        return 0
    cfg = Config.do_ambiente(container=not a.sem_container)
    if a.resultados:
        cfg.resultados = a.resultados
    saida = cfg.resultados / "passos.csv"
    ultimo_ctx = Contexto(cfg, None, saida, list(ORDEM_A), maquina=a.maquina)
    try:
        ultimo_ctx._escrever("iniciando", "conferindo o ambiente")
        if not a.sem_check_env:
            verificar_ambiente(cfg, a.maquina)
        limpar_restos_de_execucao_interrompida(cfg)
        for r in fila:
            if (cfg.resultados / "PARAR").exists():
                raise ErroDeInfra("parada pedida (arquivo PARAR)")
            pedidos = ORDEM_A if r["ordem"] == "A" else ORDEM_B
            cfg.compose_override = "P9" in pedidos
            ctx = Contexto(cfg, Medidor(cfg, leve=a.leve), saida, list(pedidos), maquina=a.maquina,
                           cadeia_id=r["cadeia_id"], ordem=r["ordem"])
            ctx.parado_ou_pausa()
            ultimo_ctx = ctx
            resultado = rodar_cadeia(ctx, int(r["cadeia_id"].split("-")[1]), r["modo"])
            print(f"== {r['cadeia_id']} / {r['modo']} / ordem {r['ordem']}: {resultado}")
            if a.so_uma and resultado != "ja_completa":
                break
    except (ErroDeInfra, workspace.IsolamentoViolado, ped.PedidoInexistente) as e:
        print(f"ERRO: {e}", file=sys.stderr)
        parada = "parada pedida" in str(e)
        ultimo_ctx._escrever("parada" if parada else "erro", str(e))
        return 0 if parada else 1
    except BaseException:
        ultimo_ctx._escrever("erro", "interrompida de forma inesperada")
        raise
    problemas = csvpassos.validar_arquivo(saida)
    for pr in problemas:
        print(f"CSV invalido: {pr}", file=sys.stderr)
    ultimo_ctx._escrever("finalizada", "todas as cadeias desta máquina foram processadas")
    return 1 if problemas else 0


def principal(argv: list[str] | None = None) -> int:
    a = _argumentos(argv)
    if a.comando == "colecao":
        return _colecao(a)
    if a.comando == "descartar":
        from harness import descartar
        cfg = Config.do_ambiente()
        res = a.resultados or LAB / "results" / "raw" / f"maquina-{a.maquina}"
        if not a.confirmo:
            print("nada foi feito: acrescente --confirmo (as linhas, transcripts e o workspace da cadeia vao para descartadas/)")
            return 0
        try:
            info = descartar.descartar_cadeia(cfg, res, a.cadeia, a.modo, a.motivo)
        except (ValueError, RuntimeError, FileNotFoundError) as e:
            print(f"ERRO: {e}", file=sys.stderr)
            return 1
        print(f"cadeia {a.cadeia}/{a.modo} descartada: {info['linhas_descartadas']} linhas guardadas em {info['destino']}")
        return 0
    if a.comando == "diagnostico":
        from harness import diagnostico
        return diagnostico.principal(["--maquina", a.maquina, *(["--resultados", str(a.resultados)] if a.resultados else [])])
    cfg = Config.do_ambiente(container=not a.sem_container)
    cfg.compose_override = "P9" in a.pedidos.replace(" ", "").split(",")
    saida = a.saida or cfg.resultados / "passos.csv"
    lista = [x.strip() for x in a.pedidos.split(",") if x.strip()]
    if a.comando == "cadeia":
        plano = [(a.cadeia, a.modo)]
    else:
        plano = [(c, m) for c in range(1, a.cadeias + 1) for m in a.modos.split(",") if m in MODOS]
    print(f"{len(plano)} cadeia(s) x {len(lista)} pedido(s) = {len(plano) * len(lista)} execucao(oes) do agente")
    for c, m in plano:
        print(f"  cadeia {c} modo {m}: {', '.join(lista)}")
    if not a.executar:
        print("nada foi executado (use --executar; cada execucao consome o plano do Claude Code)")
        return 0
    try:
        if not a.sem_check_env:
            verificar_ambiente(cfg, a.maquina)
        ctx = Contexto(cfg, Medidor(cfg, leve=a.leve), saida, lista)
        for c, m in plano:
            print(f"== cadeia {c} / {m}: {rodar_cadeia(ctx, c, m)}")
    except (ErroDeInfra, workspace.IsolamentoViolado, ped.PedidoInexistente) as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1
    problemas = csvpassos.validar_arquivo(saida)
    for pr in problemas:
        print(f"CSV invalido: {pr}", file=sys.stderr)
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(principal())
