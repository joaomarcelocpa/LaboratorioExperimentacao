"""Testa se a credencial do .env e aceita pelo Claude Code, com UMA chamada minima (gasta quase nada do plano).

Uso: python -m harness.credencial
Sai com 0 se aceita; 1 se recusada (token invalido ou incompleto) ou se o limite do plano foi atingido.
"""
from __future__ import annotations

import json
import subprocess
import sys

from harness.agente import classificar_mensagem
from harness.config import Config, carregar_env


def principal() -> int:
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
        dados = json.loads(r.stdout)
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
