"""Metricas de qualidade adicionais (exploratorias, adicionadas depois do protocolo; ver docs/s02/metricas-de-qualidade-adicionais.md).

Complementam as metricas do CSV por passo (ArchUnit, ciclos, localidade, complexidade maxima, duplicacao, LOC). Nao entram
no esquema congelado do CSV: sao calculadas DEPOIS, a partir do commit de cada passo, e gravadas em outro arquivo.

Producao (`src/main`), por tipo (classe, record, interface, enum):
  loc, n_metodos, n_campos, wmc (soma da complexidade ciclomatica dos metodos), lcom4 e tcc (coesao), cbo (acoplamento
  com outros tipos do projeto), maior lista de parametros de construtor.
Coesao (LCOM4 e TCC) so e calculada para tipos com estado (campos) e 2 ou mais metodos de instancia. Atencao: um
controlador hexagonal com uma porta (campo) por caso de uso tem LCOM4 alto por construcao; por isso "classe deus" exige
tamanho E pouca coesao, e a analise deve olhar a distribuicao, nao so a contagem.
Agregados por instantaneo: concentracao de LOC (Gini), classes grandes, classes "deus" (grande E pouco coesa),
metodos longos, listas de parametros longas.

Testes (`src/test`, os que o agente escreveu): classes e metodos de teste, razao teste/producao, assercoes por teste,
testes sem assercao, desabilitados, `Thread.sleep`, e fracao dos tipos de producao citados em algum teste.
Cobertura de linhas por JaCoCo e opcional (`cobertura=True`).

Referencias das medidas: CK (Chidamber e Kemerer, 1994: WMC, CBO, LCOM), LCOM4 (Hitz e Montazeri, 1995), TCC (Bieman e Kang,
1995), classe "deus" (Lanza e Marinescu, 2006). Os limites abaixo sao convencoes DESTE estudo, fixados antes de olhar os
dados da coleta; a analise deve reportar tambem as distribuicoes, nao so as contagens.
"""
from __future__ import annotations

import csv
import re
import shutil
import statistics
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import tree_sitter_java
from tree_sitter import Language, Node, Parser

# Limites (convencao do estudo, fixados antes da coleta)
LIMITE_CLASSE_LOC = 300
LIMITE_CLASSE_METODOS = 20
LIMITE_CLASSE_WMC = 47          # "muito alto" em Lanza e Marinescu
LIMITE_LCOM4 = 2                # 2 ou mais componentes: a classe faz mais de uma coisa
LIMITE_TCC = 1 / 3
LIMITE_METODO_LONGO = 30        # linhas de codigo
LIMITE_PARAMETROS = 5
ASSERCOES = re.compile(r"^(assert\w*|fail|verify\w*|andExpect|check|should\w*)$")
TIPOS_DECL = {"class_declaration", "interface_declaration", "enum_declaration", "record_declaration"}
DECISAO = {"if_statement", "for_statement", "enhanced_for_statement", "while_statement", "do_statement",
           "catch_clause", "ternary_expression", "switch_label"}
BASICOS = {"String", "Object", "Integer", "Long", "Double", "Boolean", "List", "Map", "Set", "Optional", "UUID", "Instant",
           "Exception", "RuntimeException", "Override", "Test", "Collection", "Stream", "Collectors", "Comparator",
           "Class", "Void", "Number", "Math", "System"}

_PARSER = Parser(Language(tree_sitter_java.language()))


# -- utilidades da arvore -----------------------------------------------------------------------------------------
def _nos(no: Node):
    pilha = [no]
    while pilha:
        n = pilha.pop()
        yield n
        pilha.extend(reversed(n.children))


def _texto(no: Node | None) -> str:
    return no.text.decode("utf-8", "replace") if no is not None else ""


def _loc(no: Node, linhas: list[str]) -> int:
    n = 0
    for i in range(no.start_point[0], min(no.end_point[0], len(linhas) - 1) + 1):
        s = linhas[i].strip()
        if s and not s.startswith(("//", "/*", "*", "*/")):
            n += 1
    return n


def _modificadores(no: Node) -> str:
    m = next((c for c in no.children if c.type == "modifiers"), None)
    return _texto(m)


def _anotacoes(no: Node) -> set[str]:
    m = next((c for c in no.children if c.type == "modifiers"), None)
    nomes = set()
    if m is not None:
        for c in m.children:
            if c.type in ("marker_annotation", "annotation"):
                nomes.add(_texto(c.child_by_field_name("name")))
    return nomes


def _ccn(corpo: Node | None) -> int:
    if corpo is None:
        return 1
    n = 1
    for x in _nos(corpo):
        if x.type in DECISAO:
            n += 1
        elif x.type == "binary_expression":
            op = _texto(x.child_by_field_name("operator"))
            if op in ("&&", "||"):
                n += 1
    return n


def _locais(metodo: Node) -> set[str]:
    nomes = set()
    params = metodo.child_by_field_name("parameters")
    if params is not None:
        for p in _nos(params):
            if p.type in ("formal_parameter", "spread_parameter"):
                nomes.add(_texto(p.child_by_field_name("name")))
    corpo = metodo.child_by_field_name("body")
    if corpo is not None:
        for x in _nos(corpo):
            if x.type == "variable_declarator":
                nomes.add(_texto(x.child_by_field_name("name")))
            elif x.type in ("formal_parameter", "catch_formal_parameter", "inferred_parameters"):
                nomes.add(_texto(x.child_by_field_name("name")))
            elif x.type == "enhanced_for_statement":
                nomes.add(_texto(x.child_by_field_name("name")))
    return {n for n in nomes if n}


def _acessos(metodo: Node, campos: set[str], metodos: set[str]) -> tuple[set[str], set[str]]:
    """(campos tocados, metodos da propria classe chamados) por um metodo."""
    locais = _locais(metodo)
    tocados, chamados = set(), set()
    corpo = metodo.child_by_field_name("body")
    if corpo is None:
        return tocados, chamados
    for x in _nos(corpo):
        if x.type == "field_access":
            obj = x.child_by_field_name("object")
            if _texto(obj) == "this":
                f = _texto(x.child_by_field_name("field"))
                if f in campos:
                    tocados.add(f)
        elif x.type == "method_invocation":
            obj = x.child_by_field_name("object")
            nome = _texto(x.child_by_field_name("name"))
            if (obj is None or _texto(obj) == "this") and nome in metodos:
                chamados.add(nome)
        elif x.type == "identifier":
            pai = x.parent
            nome = _texto(x)
            if nome not in campos or nome in locais:
                continue
            if pai is not None and pai.type == "method_invocation" and pai.child_by_field_name("name") == x:
                continue
            if pai is not None and pai.type == "field_access" and pai.child_by_field_name("field") == x:
                continue
            tocados.add(nome)
    return tocados, chamados


@dataclass
class Tipo:
    nome: str
    arquivo: str
    categoria: str
    loc: int = 0
    n_metodos: int = 0
    n_campos: int = 0
    wmc: int = 0
    lcom4: int | None = None
    tcc: float | None = None
    cbo: int = 0
    params_construtor: int = 0
    metodos_longos: int = 0
    metodos_com_muitos_parametros: int = 0

    @property
    def grande(self) -> bool:
        return self.loc >= LIMITE_CLASSE_LOC or self.n_metodos >= LIMITE_CLASSE_METODOS or self.wmc >= LIMITE_CLASSE_WMC

    @property
    def pouco_coeso(self) -> bool:
        return (self.lcom4 is not None and self.lcom4 >= LIMITE_LCOM4) or (self.tcc is not None and self.tcc < LIMITE_TCC)

    @property
    def deus(self) -> bool:
        return self.grande and self.pouco_coeso


def _componentes(metodos: list[str], arestas: set[tuple[str, str]]) -> int:
    pai = {m: m for m in metodos}

    def raiz(m):
        while pai[m] != m:
            pai[m] = pai[pai[m]]
            m = pai[m]
        return m
    for a, b in arestas:
        pai[raiz(a)] = raiz(b)
    return len({raiz(m) for m in metodos})


def _analisar_tipo(no: Node, arquivo: str, linhas: list[str], tipos_projeto: set[str]) -> Tipo:
    nome = _texto(no.child_by_field_name("name"))
    t = Tipo(nome=nome, arquivo=arquivo, categoria=no.type.replace("_declaration", ""), loc=_loc(no, linhas))
    corpo = no.child_by_field_name("body")
    campos: set[str] = set()
    if no.type == "record_declaration":
        params = no.child_by_field_name("parameters")
        if params is not None:
            campos |= {_texto(p.child_by_field_name("name")) for p in params.children if p.type == "formal_parameter"}
    metodos: list[Node] = []
    construtores: list[Node] = []
    if corpo is not None:
        filhos = list(corpo.children)
        for f in list(filhos):
            if f.type == "enum_body_declarations":
                filhos.extend(f.children)
        for f in filhos:
            if f.type == "field_declaration":
                for d in f.children:
                    if d.type == "variable_declarator":
                        campos.add(_texto(d.child_by_field_name("name")))
            elif f.type == "method_declaration":
                metodos.append(f)
            elif f.type in ("constructor_declaration", "compact_constructor_declaration"):
                construtores.append(f)
    t.n_campos = len(campos)
    t.n_metodos = len(metodos)
    nomes_metodos = {_texto(m.child_by_field_name("name")) for m in metodos}
    instancia = [m for m in metodos if "static" not in _modificadores(m)]
    acessos = {}
    for m in metodos:
        t.wmc += _ccn(m.child_by_field_name("body"))
        if _loc(m, linhas) > LIMITE_METODO_LONGO:
            t.metodos_longos += 1
        params = m.child_by_field_name("parameters")
        if params is not None and sum(1 for p in params.children if p.type in ("formal_parameter", "spread_parameter")) > LIMITE_PARAMETROS:
            t.metodos_com_muitos_parametros += 1
    for c in construtores:
        t.wmc += _ccn(c.child_by_field_name("body"))
        params = c.child_by_field_name("parameters")
        if params is not None:
            t.params_construtor = max(t.params_construtor, sum(1 for p in params.children if p.type in ("formal_parameter", "spread_parameter")))
    if no.type == "record_declaration":
        params = no.child_by_field_name("parameters")
        if params is not None:
            t.params_construtor = max(t.params_construtor, sum(1 for p in params.children if p.type == "formal_parameter"))
    for m in instancia:
        acessos[_texto(m.child_by_field_name("name"))] = _acessos(m, campos, nomes_metodos)
    nomes_inst = [n for n in acessos]
    # coesao so faz sentido onde ha estado: interfaces e classes sem campos ficam sem LCOM4 e sem TCC
    if no.type != "interface_declaration" and len(nomes_inst) >= 2 and campos:
        arestas = set()
        for i, a in enumerate(nomes_inst):
            for b in nomes_inst[i + 1:]:
                if acessos[a][0] & acessos[b][0]:
                    arestas.add((a, b))
            for c in acessos[a][1]:
                if c in acessos and c != a:
                    arestas.add((a, c))
        t.lcom4 = _componentes(nomes_inst, arestas)
        pares = len(nomes_inst) * (len(nomes_inst) - 1) / 2
        diretos = sum(1 for i, a in enumerate(nomes_inst) for b in nomes_inst[i + 1:] if acessos[a][0] & acessos[b][0])
        t.tcc = diretos / pares
    usados = {_texto(n) for n in _nos(no) if n.type == "type_identifier"}
    t.cbo = len((usados & tipos_projeto) - {nome})
    return t


def _fontes(pasta: Path) -> list[Path]:
    return sorted(p for p in pasta.rglob("*.java") if "target" not in p.parts) if pasta.is_dir() else []


def _gini(valores: list[int]) -> float:
    v = sorted(x for x in valores if x >= 0)
    n, soma = len(v), sum(v)
    if n == 0 or soma == 0:
        return 0.0
    return sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(v)) / (n * soma)


def tipos_de_producao(workspace: Path) -> list[Tipo]:
    arquivos = _fontes(workspace / "src" / "main" / "java")
    arvores = []
    nomes_projeto: set[str] = set()
    for a in arquivos:
        codigo = a.read_bytes()
        arv = _PARSER.parse(codigo)
        linhas = codigo.decode("utf-8", "replace").splitlines()
        arvores.append((a, arv, linhas))
        nomes_projeto |= {_texto(n.child_by_field_name("name")) for n in _nos(arv.root_node) if n.type in TIPOS_DECL}
    tipos = []
    for a, arv, linhas in arvores:
        rel = str(a.relative_to(workspace))
        for n in _nos(arv.root_node):
            if n.type in TIPOS_DECL:
                tipos.append(_analisar_tipo(n, rel, linhas, nomes_projeto))
    return tipos


def _media(v):
    v = [x for x in v if x is not None]
    return round(statistics.fmean(v), 4) if v else None


def _max(v):
    v = [x for x in v if x is not None]
    return max(v) if v else None


def metricas_de_testes(workspace: Path, nomes_producao: set[str], loc_producao: int) -> dict:
    arquivos = _fontes(workspace / "src" / "test" / "java")
    n_classes = n_testes = n_sem_asserc = n_desab = n_sleep = asserc = loc = 0
    citados: set[str] = set()
    for a in arquivos:
        codigo = a.read_bytes()
        arv = _PARSER.parse(codigo)
        linhas = codigo.decode("utf-8", "replace").splitlines()
        loc += _loc(arv.root_node, linhas)
        tem_teste = False
        for n in _nos(arv.root_node):
            if n.type in ("type_identifier", "identifier"):
                citados.add(_texto(n))
            if n.type == "method_declaration":
                anot = _anotacoes(n)
                if anot & {"Test", "ParameterizedTest", "RepeatedTest", "ArchTest", "TestFactory"}:
                    tem_teste = True
                    n_testes += 1
                    if "Disabled" in anot:
                        n_desab += 1
                    chamadas = [_texto(x.child_by_field_name("name")) for x in _nos(n) if x.type == "method_invocation"]
                    k = sum(1 for c in chamadas if ASSERCOES.match(c))
                    asserc += k
                    if k == 0:
                        n_sem_asserc += 1
                    n_sleep += sum(1 for x in _nos(n) if x.type == "method_invocation"
                                   and _texto(x.child_by_field_name("name")) == "sleep")
        n_classes += int(tem_teste)
    return {
        "teste_classes": n_classes, "teste_metodos": n_testes, "teste_loc": loc,
        "teste_razao_loc": round(loc / loc_producao, 4) if loc_producao else None,
        "teste_asserc_total": asserc, "teste_asserc_por_teste": round(asserc / n_testes, 3) if n_testes else None,
        "teste_sem_asserc": n_sem_asserc, "teste_desabilitados": n_desab, "teste_com_sleep": n_sleep,
        "tipos_prod_citados_em_teste": round(len(nomes_producao & citados) / len(nomes_producao), 4) if nomes_producao else None,
    }


def cobertura_jacoco(workspace: Path, limite_s: int = 600) -> dict:
    """Cobertura de linhas e de ramos da producao pelos testes do workspace (JaCoCo, sem alterar o pom)."""
    v = "0.8.12"
    try:
        subprocess.run(["mvn", "-B", "-q", f"org.jacoco:jacoco-maven-plugin:{v}:prepare-agent", "test",
                        f"org.jacoco:jacoco-maven-plugin:{v}:report", "-Dmaven.test.failure.ignore=true"],
                       cwd=workspace, capture_output=True, text=True, timeout=limite_s)
        csv_ = workspace / "target" / "site" / "jacoco" / "jacoco.csv"
        if not csv_.exists():
            return {"cobertura_linhas": None, "cobertura_ramos": None}
        linhas_c = linhas_m = ramos_c = ramos_m = 0
        with csv_.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                linhas_c += int(r["LINE_COVERED"]); linhas_m += int(r["LINE_MISSED"])
                ramos_c += int(r["BRANCH_COVERED"]); ramos_m += int(r["BRANCH_MISSED"])
        return {"cobertura_linhas": round(linhas_c / (linhas_c + linhas_m), 4) if linhas_c + linhas_m else None,
                "cobertura_ramos": round(ramos_c / (ramos_c + ramos_m), 4) if ramos_c + ramos_m else None}
    except (OSError, subprocess.TimeoutExpired):
        return {"cobertura_linhas": None, "cobertura_ramos": None}


def medir(workspace: Path, cobertura: bool = False) -> dict:
    """Metricas de qualidade de um workspace (estado atual). Devolve um dicionario plano, uma linha por instantaneo."""
    tipos = tipos_de_producao(workspace)
    classes = [t for t in tipos if t.categoria in ("class", "record", "enum")]
    loc_total = sum(t.loc for t in tipos)
    r = {
        "prod_tipos": len(tipos), "prod_loc_tipos": loc_total,
        "prod_loc_maxima_classe": _max([t.loc for t in classes]),
        "prod_gini_loc": round(_gini([t.loc for t in classes]), 4),
        "prod_wmc_max": _max([t.wmc for t in classes]), "prod_wmc_medio": _media([t.wmc for t in classes]),
        "prod_metodos_max": _max([t.n_metodos for t in classes]),
        "prod_lcom4_max": _max([t.lcom4 for t in classes]), "prod_lcom4_medio": _media([t.lcom4 for t in classes]),
        "prod_classes_lcom4_ge2": sum(1 for t in classes if t.lcom4 is not None and t.lcom4 >= LIMITE_LCOM4),
        "prod_tcc_medio": _media([t.tcc for t in classes]),
        "prod_cbo_max": _max([t.cbo for t in classes]), "prod_cbo_medio": _media([t.cbo for t in classes]),
        "prod_params_construtor_max": _max([t.params_construtor for t in classes]),
        "prod_classes_grandes": sum(1 for t in classes if t.grande),
        "prod_classes_deus": sum(1 for t in classes if t.deus),
        "prod_metodos_longos": sum(t.metodos_longos for t in tipos),
        "prod_metodos_muitos_parametros": sum(t.metodos_com_muitos_parametros for t in tipos),
    }
    pior = max(classes, key=lambda t: (t.deus, t.loc), default=None)
    r["prod_pior_classe"] = pior.nome if pior else None
    nomes = {t.nome for t in tipos if t.categoria in ("class", "record") and t.n_metodos > 0}
    r.update(metricas_de_testes(workspace, nomes, loc_total))
    if cobertura:
        r.update(cobertura_jacoco(workspace))
    return r


# -- registro automatico (feito pelo harness depois de cada passo) e consolidacao -------------------------------------
CHAVES = ("chain", "mode", "passo", "request_id", "commit")


def linha_do_passo(workspace: Path, chain: int, modo: str, passo: int, pedido: str, commit: str, cobertura: bool = False) -> dict:
    return {"chain": chain, "mode": modo, "passo": passo, "request_id": pedido, "commit": commit, **medir(workspace, cobertura)}


def gravar_linha(destino: Path, linha: dict) -> None:
    """Grava a linha do passo em <destino>. Idempotente por passo: refazer um passo (retomada) substitui a linha dele,
    nao duplica. As demais linhas ficam como estao. E dado derivado: o dado bruto do passo e o commit e o transcript."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    linhas = []
    if destino.exists():
        with destino.open(newline="", encoding="utf-8") as f:
            linhas = [r for r in csv.DictReader(f) if int(r["passo"]) != int(linha["passo"])]
    linhas.append({k: ("" if v is None else v) for k, v in linha.items()})
    linhas.sort(key=lambda r: int(r["passo"]))
    campos = list(CHAVES) + sorted({k for r in linhas for k in r} - set(CHAVES))
    tmp = destino.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(linhas)
    tmp.replace(destino)


def consolidar(raiz: Path, saida: Path) -> int:
    """Junta results/raw/maquina-*/qualidade/*.csv em um arquivo so, com a coluna `maquina`."""
    linhas = []
    for arq in sorted(raiz.glob("maquina-*/qualidade/*.csv")):
        maquina = arq.parent.parent.name.split("-", 1)[1]
        with arq.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                linhas.append({"maquina": maquina, **r})
    if not linhas:
        return 0
    campos = ["maquina"] + list(CHAVES) + sorted({k for r in linhas for k in r} - set(CHAVES) - {"maquina"})
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(linhas)
    return len(linhas)


# -- historico: um instantaneo por commit de passo -------------------------------------------------------------------
PASSO = re.compile(r"^passo (\d+): (P\d+|semente)", re.IGNORECASE)


def historico(repositorio: Path, cobertura: bool = False) -> list[dict]:
    """Percorre os commits de um workspace de cadeia (`passo N: Pk`) e mede o estado de cada passo."""
    log = subprocess.run(["git", "-C", str(repositorio), "log", "--reverse", "--format=%H%x09%s"],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    linhas = []
    for item in log:
        sha, _, assunto = item.partition("\t")
        m = PASSO.match(assunto.strip())
        if not m:
            continue
        passo = int(m.group(1))
        with tempfile.TemporaryDirectory(prefix="lab05-qualidade-") as tmp:
            tmp_p = Path(tmp)
            arq = subprocess.run(["git", "-C", str(repositorio), "archive", sha], capture_output=True, check=True).stdout
            subprocess.run(["tar", "-x", "-C", str(tmp_p)], input=arq, check=True)
            medidas = medir(tmp_p, cobertura)
        linhas.append({"passo": passo, "request_id": "P0" if passo == 0 else m.group(2).upper(), "commit": sha[:10], **medidas})
    return linhas


def principal(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="Metricas de qualidade adicionais (coesao, classes deus, testes do agente)")
    p.add_argument("--workspace", type=Path, help="pasta com src/main e src/test (estado atual)")
    p.add_argument("--historico", type=Path, help="repositorio git de uma cadeia (um commit por passo)")
    p.add_argument("--bundle", type=Path, help="bundle de uma cadeia (results/raw/maquina-*/workspaces/*.bundle)")
    p.add_argument("--cadeia", default="")
    p.add_argument("--modo", default="incremental")
    p.add_argument("--cobertura", action="store_true", help="mede cobertura com JaCoCo (lento: roda os testes)")
    p.add_argument("--saida", type=Path)
    p.add_argument("--consolidar", type=Path, metavar="RAIZ_RAW", help="junta results/raw/maquina-*/qualidade/*.csv em --saida")
    a = p.parse_args(argv)
    if a.consolidar:
        n = consolidar(a.consolidar, a.saida or Path("results/processed/qualidade/qualidade.csv"))
        print(f"{n} linhas consolidadas")
        return 0
    if a.workspace:
        import json
        print(json.dumps(medir(a.workspace, a.cobertura), ensure_ascii=False, indent=2))
        return 0
    repo = a.historico
    tmp = None
    if a.bundle:
        tmp = tempfile.mkdtemp(prefix="lab05-bundle-")
        subprocess.run(["git", "clone", "-q", str(a.bundle), tmp], check=True)
        repo = Path(tmp)
    if not repo:
        p.error("informe --workspace, --historico ou --bundle")
    try:
        linhas = historico(repo, a.cobertura)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    for l in linhas:
        l.update(chain=a.cadeia, mode=a.modo)
    campos = ["chain", "mode"] + [k for k in linhas[0] if k not in ("chain", "mode")] if linhas else []
    destino = a.saida
    if destino:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n")
            w.writeheader()
            w.writerows(linhas)
        print(f"{len(linhas)} passos em {destino}")
    else:
        for l in linhas:
            print(l)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
