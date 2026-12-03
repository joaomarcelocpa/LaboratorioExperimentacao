from harness import checagens_auditoria as ch

BASE = "src/main/java/labexp/semente/"


def _java(pacote, corpo="", imports=()):
    linhas = [f"package labexp.semente.{pacote};"] + [f"import {i};" for i in imports]
    return "\n".join(linhas) + f"\nclass X {{ {corpo} }}\n"


def test_camadas():
    assert ch.camada("labexp.semente.adapter.in.web") == "adapter.in"
    assert ch.camada("labexp.semente.application.port.out") == "application.port.out"
    assert ch.camada("labexp.semente.importacao") == "fora:importacao"


def test_acha_violacao_por_import_e_por_nome_completo():
    arquivos = {
        BASE + "domain/A.java": _java("domain", imports=["jakarta.persistence.Entity"]),
        BASE + "adapter/in/web/B.java": _java("adapter.in.web", "labexp.semente.adapter.out.persistence.R r;"),
        BASE + "application/service/C.java": _java("application.service", imports=["java.util.List"]),
    }
    achados = ch.violacoes(arquivos)
    assert any(a.startswith("R1 A.java") and "[import]" in a for a in achados)
    assert any(a.startswith("R3 B.java") and "[nome completo]" in a for a in achados)
    assert not any("C.java" in a for a in achados)


def test_ignora_nome_em_comentario_e_texto():
    arquivos = {BASE + "domain/A.java": _java("domain", '// org.springframework.x\nString s = "jakarta.persistence.Y";')}
    assert ch.violacoes(arquivos) == []


def test_teste_antigo_mexido_e_assercao_removida():
    antes = {"src/test/java/T.java": "assertEquals(1, x); assertTrue(y);", "ARCHITECTURE.md": "doc"}
    depois = {"src/test/java/T.java": "assertEquals(1, x);", "ARCHITECTURE.md": "doc"}
    r = ch.checar(antes, depois)
    assert r["testes_antigos_alterados"] == 1 and r["assercoes_removidas_de_testes_antigos"] == 1
    assert r["mexeu_architecture_md"] is False


def test_classe_nova_nao_citada_no_documento():
    antes = {"ARCHITECTURE.md": "TarefaService"}
    depois = {"ARCHITECTURE.md": "TarefaService", BASE + "application/service/LeitorCsv.java": _java("application.service")}
    assert ch.classes_novas_nao_citadas(antes, depois) == ["LeitorCsv"]
