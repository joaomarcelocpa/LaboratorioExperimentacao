import json

from analysis import dashboard


def test_dashboard_embute_os_dados_reais(tmp_path):
    destino = dashboard.gerar(tmp_path / "dashboard.html")
    html = destino.read_text(encoding="utf-8")
    assert "__DADOS__" not in html
    dados = json.loads(html.split("const D = ", 1)[1].split(";\n</script>", 1)[0])
    assert len(dados["cadeias"]) == 10
    assert all(len(c["passos"]) == 11 for c in dados["cadeias"])
    assert {p["id"] for p in dados["pedidos"]} == {f"P{i}" for i in range(1, 11)}
    assert dados["resumo"]["passos"] == 100


def test_dashboard_traz_a_auditoria(tmp_path):
    html = dashboard.gerar(tmp_path / "dashboard.html").read_text(encoding="utf-8")
    dados = json.loads(html.split("const D = ", 1)[1].split(";\n</script>", 1)[0])
    saidas = dados["auditoria"]["saidas"]
    assert len(saidas) == 20
    assert all(s["pedido"] for s in saidas)
    assert sum(s["deriva_classe"] == "FN" for s in saidas) == 2
    assert 'data-tab="auditoria"' in html


def test_conferencia_humana_pendente_le_a_secao_4_4():
    pendente = "## 4\n### 4.4 Conferência humana\n| a | _pendente_ (@x) |\n\n---\n\n## 5. Resumo\n_pendente_"
    feita = "## 4\n### 4.4 Conferência humana\n| a | @DevMiguelDiniz, 2026-12-04 |\n\n---\n\n## 5. Resumo\n_pendente_"
    assert dashboard.conferencia_humana_pendente(pendente)
    assert not dashboard.conferencia_humana_pendente(feita)
