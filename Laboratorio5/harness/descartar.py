"""Descarta uma cadeia (por falha de infraestrutura na medicao, por exemplo) para refaze-la do zero.

Nada e apagado: as linhas do CSV, os transcripts, as metricas de qualidade, o bundle e o workspace da cadeia vao para
`<resultados>/descartadas/<modo>-cNN-<data>/` (e o workspace para ao lado da pasta de trabalho), com o motivo e um evento
`cadeia_descartada` no log bruto. Depois disso a cadeia volta a ser "nao iniciada" e a coleta a refaz com o mesmo
chain_id. E um DESVIO do protocolo: registre em docs/s02/desvios.md (o `motivo.json` gerado ajuda).
"""
from __future__ import annotations

import csv
import json
import shutil
from datetime import datetime
from pathlib import Path

from harness import csvpassos
from harness.config import Config
from harness.diagnostico import processo_vivo


def descartar_cadeia(cfg: Config, resultados: Path, chain: int, modo: str, motivo: str) -> dict:
    if len(motivo.strip()) < 10:
        raise ValueError("descreva o motivo (pelo menos uma frase): ele vira registro do desvio")
    if processo_vivo(resultados):
        raise RuntimeError("há uma coleta rodando nesta máquina: pare-a antes de descartar uma cadeia")
    csv_path = resultados / "passos.csv"
    if not csv_path.exists():
        raise FileNotFoundError("não há passos.csv")
    with csv_path.open(newline="", encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        campos = leitor.fieldnames or []
        todas = list(leitor)
    da_cadeia = [r for r in todas if int(r["chain_id"]) == chain and r["mode"] == modo]
    if not da_cadeia:
        raise ValueError(f"a cadeia {chain}/{modo} não tem linhas no CSV: não há o que descartar")
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = resultados / "descartadas" / f"{modo}-c{chain:02d}-{ts}"
    destino.mkdir(parents=True, exist_ok=False)
    # 1) copia o CSV inteiro de antes e grava as linhas da cadeia; reescreve o CSV sem elas
    shutil.copyfile(csv_path, destino / "passos-antes-do-descarte.csv")
    with (destino / "passos.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        w.writerows(da_cadeia)
    restantes = [r for r in todas if not (int(r["chain_id"]) == chain and r["mode"] == modo)]
    tmp = csv_path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        w.writerows(restantes)
    tmp.replace(csv_path)
    # 2) move os arquivos da cadeia
    movidos: list[str] = []
    prefixo = f"{modo}-c{chain:02d}"
    pasta = resultados / "transcripts"
    if pasta.is_dir():
        (destino / "transcripts").mkdir()
        for f in sorted(pasta.rglob(f"{prefixo}-*")):
            if f.is_file():
                alvo = destino / "transcripts" / f.relative_to(pasta)
                alvo.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(alvo))
                movidos.append(str(f.relative_to(resultados)))
    for rel in (f"qualidade/{prefixo}.csv", f"workspaces/{prefixo}.bundle"):
        f = resultados / rel
        if f.exists():
            (destino / Path(rel).parent.name).mkdir(exist_ok=True)
            shutil.move(str(f), str(destino / rel))
            movidos.append(rel)
    ws = cfg.work_root / prefixo
    ws_novo = None
    if ws.exists():
        ws_novo = cfg.work_root / f"{prefixo}.descartado-{ts}"
        ws.rename(ws_novo)
    # 3) registro
    info = {"cadeia": chain, "modo": modo, "motivo": motivo.strip(), "descartada_em": datetime.now().isoformat(timespec="seconds"),
            "linhas_descartadas": len(da_cadeia), "passos": [r["step"] for r in da_cadeia], "arquivos_movidos": movidos,
            "workspace_guardado_em": str(ws_novo) if ws_novo else None}
    (destino / "motivo.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    with (resultados / "execucoes.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"evento": "cadeia_descartada", "chain": chain, "modo": modo, "motivo": motivo.strip(),
                            "destino": str(destino.relative_to(resultados)), "linhas": len(da_cadeia)}, ensure_ascii=False) + "\n")
    return {**info, "destino": str(destino)}
