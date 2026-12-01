from pathlib import Path

import pytest

from metrics import qualidade as q


def projeto(tmp_path: Path, producao: dict[str, str], testes: dict[str, str] | None = None) -> Path:
    for nome, codigo in producao.items():
        arq = tmp_path / "src" / "main" / "java" / "x" / f"{nome}.java"
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text("package x;\n" + codigo, encoding="utf-8")
    for nome, codigo in (testes or {}).items():
        arq = tmp_path / "src" / "test" / "java" / "x" / f"{nome}.java"
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text("package x;\n" + codigo, encoding="utf-8")
    return tmp_path


def tipo(tmp_path, producao, nome):
    return next(t for t in q.tipos_de_producao(projeto(tmp_path, producao)) if t.nome == nome)


def test_classe_coesa_tem_lcom4_1_e_tcc_1(tmp_path):
    t = tipo(tmp_path, {"A": "class A { int a; void m1() { a++; } void m2() { a--; } }"}, "A")
    assert t.lcom4 == 1 and t.tcc == 1.0


def test_duas_responsabilidades_dao_lcom4_2(tmp_path):
    codigo = """class A { int a; int b;
        void m1() { a++; } void m2() { a--; } void m3() { b++; } void m4() { b--; } }"""
    t = tipo(tmp_path, {"A": codigo}, "A")
    assert t.lcom4 == 2
    assert t.tcc == pytest.approx(2 / 6)
    assert t.pouco_coeso


def test_chamada_entre_metodos_conecta_os_grupos(tmp_path):
    codigo = "class A { int a; int b; void m1() { a++; m2(); } void m2() { b++; } }"
    assert tipo(tmp_path, {"A": codigo}, "A").lcom4 == 1


def test_variavel_local_com_nome_de_campo_nao_conta_como_acesso(tmp_path):
    codigo = "class A { int a; void m1() { int a = 1; a++; } void m2() { a++; } }"
    assert tipo(tmp_path, {"A": codigo}, "A").lcom4 == 2


def test_sem_campos_ou_interface_nao_tem_coesao(tmp_path):
    ts = q.tipos_de_producao(projeto(tmp_path, {"A": "class A { void m1() {} void m2() {} }", "I": "interface I { void a(); void b(); }"}))
    assert all(t.lcom4 is None and t.tcc is None for t in ts)


def test_record_usa_os_componentes_como_campos(tmp_path):
    codigo = "record R(int x, int y) { int soma() { return x + y; } int dobro() { return x * 2; } }"
    t = tipo(tmp_path, {"R": codigo}, "R")
    assert t.n_campos == 2 and t.lcom4 == 1


def test_complexidade_conta_decisoes_e_operadores_logicos(tmp_path):
    codigo = "class A { int m(int x) { if (x > 0 && x < 9) { return 1; } for (int i = 0; i < x; i++) { } return x > 3 ? 1 : 0; } }"
    assert tipo(tmp_path, {"A": codigo}, "A").wmc == 1 + 1 + 1 + 1 + 1


def test_classe_deus_exige_tamanho_e_pouca_coesao(tmp_path):
    campos = " ".join(f"int f{i};" for i in range(25))
    metodos = " ".join(f"void m{i}() {{ f{i}++; }}" for i in range(25))
    grande_e_incoesa = tipo(tmp_path, {"G": f"class G {{ {campos} {metodos} }}"}, "G")
    assert grande_e_incoesa.grande and grande_e_incoesa.pouco_coeso and grande_e_incoesa.deus
    pequena = tipo(tmp_path / "b", {"P": "class P { int a; int b; void m1() { a++; } void m2() { b++; } }"}, "P")
    assert pequena.pouco_coeso and not pequena.grande and not pequena.deus


def test_cbo_conta_so_tipos_do_projeto(tmp_path):
    ts = q.tipos_de_producao(projeto(tmp_path, {"A": "class A { B b; C c; String s; }", "B": "class B {}", "C": "class C {}"}))
    assert next(t for t in ts if t.nome == "A").cbo == 2


def test_metricas_de_teste_do_agente(tmp_path):
    prod = {"Servico": "class Servico { int a; void faz() { a++; } }", "Outro": "class Outro { int b; void faz() { b++; } }"}
    testes = {"ServicoTest": """import org.junit.jupiter.api.Test; import org.junit.jupiter.api.Disabled;
        class ServicoTest {
            @Test void um() { assertEquals(1, 1); assertTrue(true); }
            @Test void sem() { new Servico().faz(); }
            @Test @Disabled void off() { assertEquals(1, 1); }
            @Test void dorme() throws Exception { Thread.sleep(10); assertEquals(1, 1); }
        }"""}
    r = q.medir(projeto(tmp_path, prod, testes))
    assert r["teste_classes"] == 1 and r["teste_metodos"] == 4
    assert r["teste_asserc_total"] == 4 and r["teste_sem_asserc"] == 1
    assert r["teste_desabilitados"] == 1 and r["teste_com_sleep"] == 1
    assert r["tipos_prod_citados_em_teste"] == 0.5  # Servico citado, Outro nao


def test_historico_le_um_commit_por_passo(tmp_path):
    import subprocess
    repo = tmp_path / "repo"
    projeto(repo, {"A": "class A { int a; void m() { a++; } }"})
    def git(*a):
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
    git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-q", "-m", "passo 0: semente")
    (repo / "src/main/java/x/B.java").write_text("package x;\nclass B { }\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-q", "-m", "passo 1: P2")
    h = q.historico(repo)
    assert [(l["passo"], l["request_id"], l["prod_tipos"]) for l in h] == [(0, "P0", 1), (1, "P2", 2)]
