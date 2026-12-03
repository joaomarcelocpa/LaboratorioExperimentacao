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
