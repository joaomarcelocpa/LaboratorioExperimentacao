"""Mede de novo os testes de passos da inc-05 a partir do bundle, sem chamar o agente.

Uso: python remedir.py <novo|antigo> <passo> [<passo> ...]
  novo   = auxiliar PapelNaTela atual (main)
  antigo = auxiliar de 62a62ef (o usado na coleta da máquina C)
Grava um JSON por passo nesta pasta. Desvio D6 (docs/s02/desvios.md).
Rodar da pasta Laboratorio5 com o Docker aberto: python results/raw/maquina-C/remedicao-d6/remedir.py novo 6 7 8 9 10
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parents[4]  # Laboratorio5/
sys.path.insert(0, str(LAB))
from harness.config import Config  # noqa: E402
from harness.medicao import Medidor, medir_testes  # noqa: E402

S = Path(tempfile.gettempdir()) / "lab05-remedicao-d6"  # clone e copia dos testes (descartaveis)
BUNDLE = LAB / "results/raw/maquina-C/workspaces/incremental-c05.bundle"
CLONE = S / "c05"
SAIDA = Path(__file__).resolve().parent  # JSONs ficam ao lado deste script
COMMIT_ANTIGO = "62a62ef"
AUX = ("tests/regression/src/test/java/labexp/regressao/PapelNaTela.java",
       "tests/acceptance/src/test/java/labexp/aceitacao/PapelNaTela.java")


def testes(versao: str) -> Path:
    if versao == "novo":
        return LAB / "tests"
    destino = S / "tests-antigo"
    if not destino.exists():
        shutil.copytree(LAB / "tests", destino, ignore=shutil.ignore_patterns("target"))
        for rel in AUX:
            antigo = subprocess.run(["git", "show", f"{COMMIT_ANTIGO}:Laboratorio5/{rel}"], cwd=LAB,
                                    capture_output=True, text=True, check=True).stdout
            (destino / rel.removeprefix("tests/")).write_text(antigo)
    return destino


class MedidorCom(Medidor):
    def __init__(self, cfg, pasta_testes: Path):
        super().__init__(cfg)
        self.pasta = pasta_testes

    def regressao(self):
        return self._suite("REGRESSAO", self.pasta / "regression", [])

    def aceitacao(self, pedido):
        return self._suite("ACEITACAO", self.pasta / "acceptance",
                           [f"-Dtest=**/{pedido.lower()}/*Test", "-Dsurefire.failIfNoSpecifiedTests=false"])


def main():
    versao, passos = sys.argv[1], [int(p) for p in sys.argv[2:]]
    S.mkdir(exist_ok=True)
    if not CLONE.exists():
        subprocess.run(["git", "clone", "-q", str(BUNDLE), str(CLONE)], check=True)
    log = subprocess.run(["git", "log", "--all", "--format=%h %s"], cwd=CLONE, capture_output=True, text=True, check=True).stdout
    commits = {int(l.split()[2].rstrip(":")): l.split()[0] for l in log.splitlines()}
    SAIDA.mkdir(exist_ok=True)
    cfg = Config.do_ambiente()
    m = MedidorCom(cfg, testes(versao))
    for passo in passos:
        cfg.compose_override = passo >= 9  # como no executar.py: P9 em diante precisa do override
        subprocess.run(["git", "checkout", "-q", "-f", commits[passo]], cwd=CLONE, check=True)
        subprocess.run(["git", "clean", "-q", "-fdx"], cwd=CLONE, check=True)
        res = {"passo": passo, "commit": commits[passo], "auxiliar": versao}
        try:
            res["build_ok"] = m.construir(CLONE)
            res["boot_ok"] = res["build_ok"] and m.subir(CLONE)
            if res["boot_ok"]:
                detalhe = {}
                res.update(medir_testes(m, f"P{passo}", detalhe))
                res["detalhe"] = detalhe
        finally:
            m.descer(CLONE)
        (SAIDA / f"p{passo:02d}-{versao}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
        print(passo, versao, {k: res.get(k) for k in ("build_ok", "boot_ok", "reg_failed", "acc_failed", "flaky")},
              res.get("detalhe", {}).get("regressao_falhos"), flush=True)


if __name__ == "__main__":
    main()
