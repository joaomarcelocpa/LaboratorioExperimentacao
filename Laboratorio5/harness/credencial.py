"""Testa se a credencial do .env e aceita pelo Claude Code, com UMA chamada minima (gasta quase nada do plano).

Uso: python -m harness.credencial
Sai com 0 se aceita; 1 se recusada (token invalido ou incompleto) ou se o limite do plano foi atingido.
"""
from __future__ import annotations

import json
import subprocess
import sys

from harness.agente import classificar_mensagem
import os

from harness.config import Config, ENV_ARQUIVO, carregar_env


def _limpo(v: str | None) -> str:
    return "".join((v or "").split())


def _diagnostico() -> None:
    """Mostra DE ONDE vem o token (terminal ou .env) sem revelar o valor: so o tamanho e o inicio.

    Uma variavel ja exportada no terminal vence o .env; um token velho exportado la faz o novo ser ignorado.
    """
    do_terminal = _limpo(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))
    do_env = ""
    if ENV_ARQUIVO.is_file():
        for linha in ENV_ARQUIVO.read_text(encoding="utf-8").splitlines():
            if linha.strip().startswith("CLAUDE_CODE_OAUTH_TOKEN="):
                do_env = _limpo(linha.split("=", 1)[1])
    def mostra(rotulo: str, v: str) -> None:
        print(f"  {rotulo}: " + (f"inicio {v[:10]}, tamanho {len(v)}" if v else "nao definido"))
    print("token (sem mostrar o valor):")
    mostra("terminal", do_terminal)
    mostra(".env    ", do_env)
    if do_terminal and do_env and do_terminal != do_env:
        print("  ATENCAO: o do terminal vence o do .env e eles sao DIFERENTES. "
              "Rode `unset CLAUDE_CODE_OAUTH_TOKEN` e teste de novo.")
    if os.environ.get("ANTHROPIC_API_KEY"):
        print("  ATENCAO: ANTHROPIC_API_KEY esta definida e pode ter prioridade sobre o token (e cobra por token).")


def principal() -> int:
    _diagnostico()
    carregar_env()
    cfg = Config.do_ambiente()
    cmd = [*cfg.claude, "-p", "Responda apenas com a palavra: ok", "--model", cfg.modelo, "--output-format", "json",
           "--no-session-persistence", "--setting-sources", "project"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"nao foi possivel chamar o claude: {e}")
        return 1
    try:
        # so o primeiro objeto JSON: o Claude Code pode escrever linhas de log (de servidores MCP, por exemplo) depois dele
        dados, _ = json.JSONDecoder().raw_decode(r.stdout.lstrip())
    except json.JSONDecodeError:
        print(f"resposta inesperada: {(r.stdout + r.stderr)[:300]}")
        return 1
    mensagem = str(dados.get("result") or "")
    if dados.get("is_error"):
        tipo = classificar_mensagem(mensagem)
        print(f"RECUSADA ({tipo or 'erro'}): {mensagem}")
        if tipo == "autenticacao":
            print("O token esta invalido ou incompleto. Gere outro com `claude setup-token` e salve de novo.")
        return 1
    print(f"ACEITA. Resposta: {mensagem.strip()[:40]} (custo estimado: US$ {dados.get('total_cost_usd', 0)})")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
