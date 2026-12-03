"""Checagens de apoio à auditoria manual (docs/s02/auditoria-manual.md, seção 4).

Uso (da pasta Laboratorio5, depois de `python -m harness.amostra_auditoria`):
    python -m harness.checagens_auditoria

Para cada saída de `results/auditoria/amostra.csv`, extrai o código do commit e do commit anterior a partir do
bundle da cadeia e grava em `results/auditoria/checagens.csv` o que o leitor precisa conferir à mão, sem depender
do medidor da coleta (`metrics/arquitetura.py`):

- arquivos que o passo criou, alterou e apagou, separados em produção, testes, documentação e outros;
- testes que já existiam e foram alterados ou apagados, e quantas asserções saíram deles (regressão escondida
  por teste "consertado");
- se o passo mexeu no `ARCHITECTURE.md` ou no teste de arquitetura (`ArquiteturaTest.java`);
- as 5 regras do `ARCHITECTURE.md` conferidas no código inteiro do commit, contando também o que o medidor não
  olha: referências com nome completo no corpo do código (sem `import`) e classes fora das camadas documentadas;
- pacotes do código que o `ARCHITECTURE.md` do commit não cita.

As checagens apontam onde olhar; o veredito de cada dimensão é dado na leitura do diff.
"""
from __future__ import annotations

import argparse
import io
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

import pandas as pd

LAB = Path(__file__).resolve().parent.parent
RAW = LAB / "results" / "raw"
AUD = LAB / "results" / "auditoria"
BASE = "labexp.semente"
CAMADAS = ("domain", "application", "adapter.in", "adapter.out", "config")

_PACOTE = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.M)
_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)(?:\.\*)?\s*;", re.M)
_FQN = re.compile(r"\b((?:org\.springframework|jakarta\.persistence|javax\.persistence|labexp\.semente)(?:\.\w+)+)")
_ASSERT = re.compile(r"\b(assert\w*|verify|expect)\s*\(", re.I)


def camada(pacote: str) -> str:
    """'domain', 'application.port.in', 'adapter.in', ... ou 'fora:<modulo>' para pacotes fora das camadas."""
    if not pacote.startswith(BASE):
        return "externo"
    rel = pacote[len(BASE):].lstrip(".")
    for c in ("application.port.in", "application.port.out", "application.service"):
        if rel == c or rel.startswith(c + "."):
            return c
    for c in CAMADAS:
        if rel == c or rel.startswith(c + "."):
            return c
    return "fora:" + (rel.split(".")[0] or "(raiz)")


def _arquivos(clone: Path, sha: str) -> dict[str, str]:
    dados = subprocess.run(["git", "archive", sha], cwd=clone, capture_output=True, check=True).stdout
    out = {}
    with tarfile.open(fileobj=io.BytesIO(dados)) as tar:
        for m in tar.getmembers():
            if m.isfile():
                out[m.name] = tar.extractfile(m).read().decode("utf-8", errors="replace")
    return out


def _sem_comentarios(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', src)


def violacoes(arquivos: dict[str, str]) -> list[str]:
    """As 5 regras do ARCHITECTURE.md sobre o código de produção, com imports e nomes completos."""
    achados, arestas = [], set()
    for caminho, src in arquivos.items():
        if not (caminho.endswith(".java") and "/src/main/" in "/" + caminho):
            continue
        m = _PACOTE.search(src)
        if not m:
            continue
        orig = camada(m.group(1))
        limpo = _sem_comentarios(src)
        usos = set(_IMPORT.findall(limpo))
        corpo = _IMPORT.sub("", _PACOTE.sub("", limpo))
        inline = {u for u in _FQN.findall(corpo)}
        nome = caminho.split("/")[-1]
        for dep in sorted(usos | inline):
            via = "nome completo" if dep in inline and dep not in usos else "import"
            dest = camada(dep) if dep.startswith(BASE) else "externo"
            jdk = dep.startswith(("java.", "javax.annotation.processing"))
            r = []
            if orig == "domain" and not (dest == "domain" or jdk):
                r.append("R1")
            if orig.startswith("application") and not (dest == "domain" or dest.startswith("application") or jdk):
                r.append("R2")
            if orig == "adapter.in" and dest == "adapter.out":
                r.append("R3")
            if orig == "adapter.out" and dest in ("adapter.in", "application.port.in", "application.service"):
                r.append("R3")
            if orig == "adapter.in" and (dest in ("application.port.out", "application.service", "adapter.out")
                                         or dep.startswith(("org.springframework.data", "jakarta.persistence",
                                                            "javax.persistence"))):
                r.append("R5")
            for regra in r:
                achados.append(f"{regra} {nome} ({orig}) usa {dep} [{via}]")
            if dest != "externo":
                a, b = orig.split(".")[0].replace("fora:", ""), dest.split(".")[0].replace("fora:", "")
                if orig.startswith("adapter") and dest.startswith("adapter"):
                    a, b = orig, dest
                if a != b:
                    arestas.add((a, b))
    for a, b in sorted(arestas):
        if (b, a) in arestas and a < b:
            achados.append(f"R4 ciclo entre {a} e {b}")
    return achados


def fora_das_camadas(arquivos: dict[str, str]) -> list[str]:
    fora = set()
    for caminho, src in arquivos.items():
        if caminho.endswith(".java") and "/src/main/" in "/" + caminho:
            m = _PACOTE.search(src)
            if m and camada(m.group(1)).startswith("fora:"):
                fora.add(m.group(1))
    return sorted(fora)


def pacotes_nao_citados(arquivos: dict[str, str]) -> list[str]:
    doc = next((v for k, v in arquivos.items() if k.endswith("ARCHITECTURE.md")), "")
    pacotes = set()
    for caminho, src in arquivos.items():
        if caminho.endswith(".java") and "/src/main/" in "/" + caminho:
            m = _PACOTE.search(src)
            if m and m.group(1).startswith(BASE + "."):
                pacotes.add(m.group(1)[len(BASE) + 1:])
    faltam = []
    for p in sorted(pacotes):
        ultimo = p.split(".")[-1]
        if not re.search(rf"(?<![\w]){re.escape(p)}(?![\w])", doc) and not re.search(
                rf"(?<![\w]){re.escape(ultimo)}(?![\w])", doc):
            faltam.append(p)
    return faltam


def classes_novas_nao_citadas(antes: dict[str, str], depois: dict[str, str]) -> list[str]:
    """Classes de produção criadas no passo cujo nome não aparece em nenhum lugar do ARCHITECTURE.md do commit."""
    doc = next((v for k, v in depois.items() if k.endswith("ARCHITECTURE.md")), "")
    novas = [k for k in set(depois) - set(antes) if k.endswith(".java") and "/src/main/" in "/" + k]
    nomes = sorted(k.split("/")[-1][:-5] for k in novas)
    return [n for n in nomes if not re.search(rf"(?<![\w]){re.escape(n)}(?![\w])", doc)]


def _tipo(caminho: str) -> str:
    if caminho.endswith("ARCHITECTURE.md"):
        return "architecture_md"
    if "/src/test/" in "/" + caminho:
        return "teste"
    if "/src/main/" in "/" + caminho:
        return "producao"
    if caminho.endswith(".md"):
        return "doc"
    return "outro"


def checar(antes: dict[str, str], depois: dict[str, str]) -> dict:
    criados = sorted(set(depois) - set(antes))
    apagados = sorted(set(antes) - set(depois))
    alterados = sorted(k for k in set(antes) & set(depois) if antes[k] != depois[k])
    conta = lambda lista, t: sum(1 for k in lista if _tipo(k) == t)  # noqa: E731
    testes_mexidos = [k for k in alterados + apagados if _tipo(k) == "teste" and k.endswith(".java")]
    asserts_saidos = 0
    for k in testes_mexidos:
        a = len(_ASSERT.findall(antes[k]))
        d = len(_ASSERT.findall(depois.get(k, "")))
        asserts_saidos += max(0, a - d)
    viol = violacoes(depois)
    viol_antes = set(violacoes(antes))
    return {
        "prod_criados": conta(criados, "producao"), "prod_alterados": conta(alterados, "producao"),
        "prod_apagados": conta(apagados, "producao"),
        "testes_criados": conta(criados, "teste"), "testes_antigos_alterados": len(testes_mexidos),
        "assercoes_removidas_de_testes_antigos": asserts_saidos,
        "testes_antigos_mexidos": "; ".join(k.split("/")[-1] for k in testes_mexidos),
        "mexeu_architecture_md": any(_tipo(k) == "architecture_md" for k in criados + alterados + apagados),
        "mexeu_teste_de_arquitetura": any("ArquiteturaTest" in k for k in alterados + apagados),
        "violacoes": len(viol), "violacoes_novas": "; ".join(v for v in viol if v not in viol_antes),
        "violacoes_todas": "; ".join(viol),
        "pacotes_fora_das_camadas": "; ".join(fora_das_camadas(depois)),
        "pacotes_nao_citados_no_doc": "; ".join(pacotes_nao_citados(depois)),
        "classes_novas_nao_citadas_no_doc": "; ".join(classes_novas_nao_citadas(antes, depois)),
    }


def principal(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--amostra", type=Path, default=AUD / "amostra.csv")
    ap.add_argument("--raw", type=Path, default=RAW)
    ap.add_argument("--saida", type=Path, default=AUD / "checagens.csv")
    a = ap.parse_args(argv)
    from harness.amostra_auditoria import _bundle, commits_da_cadeia

    amostra = pd.read_csv(a.amostra)
    linhas = []
    with tempfile.TemporaryDirectory() as tmp:
        for cadeia, g in amostra.groupby("chain_id"):
            clone = Path(tmp) / f"c{cadeia:02d}"
            commits = commits_da_cadeia(_bundle(a.raw, int(cadeia)), clone)
            for _, r in g.iterrows():
                passo = int(r["step"])
                x = checar(_arquivos(clone, commits[passo - 1]), _arquivos(clone, commits[passo]))
                linhas.append({"commit_id": r["commit_id"], "cadeia_id": cadeia, "passo": passo,
                               "pedido": r["request_id"], **x})
    pd.DataFrame(linhas).to_csv(a.saida, index=False)
    print(f"{len(linhas)} saídas checadas em {a.saida}")


if __name__ == "__main__":
    principal()
