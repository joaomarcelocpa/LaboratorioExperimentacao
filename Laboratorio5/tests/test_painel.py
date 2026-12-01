import pytest

from painel import servidor as s


def test_montar_rejeita_acao_desconhecida_e_parametros_perigosos():
    with pytest.raises(ValueError):
        s.montar("rm -rf", {})
    with pytest.raises(ValueError):
        s.montar("aceitacao", {"pedidos": "P1;rm -rf /"})
    with pytest.raises(ValueError):
        s.montar("cadeia", {"cadeia": 1, "modo": "x", "pedidos": "P1"})
    with pytest.raises(ValueError):
        s.montar("cadeia", {"cadeia": 999, "modo": "incremental", "pedidos": "P1"})
    with pytest.raises(ValueError):
        s.montar("check_env", {"maquina": "Z"})


def test_cadeia_consome_plano_e_exige_confirmacao():
    argv, consome, _ = s.montar("cadeia", {"cadeia": 1, "modo": "incremental", "pedidos": "P1"})
    assert consome and "--executar" in argv
    with pytest.raises(PermissionError):
        s.iniciar("cadeia", {"cadeia": 1, "modo": "incremental", "pedidos": "P1"})


def test_acoes_de_leitura_nao_consomem_plano():
    for acao in ("check_env", "piloto_plano", "imagem_verificar", "testes_harness", "gerar_plano"):
        _, consome, _ = s.montar(acao, {})
        assert not consome


def test_salvar_token_junta_linhas_e_nao_devolve_valor(tmp_path, monkeypatch):
    modelo = tmp_path / ".env.example"
    modelo.write_text("CLAUDE_CODE_OAUTH_TOKEN=\nANTHROPIC_MODEL=claude-sonnet-5-5\n")
    env = tmp_path / ".env"
    monkeypatch.setattr(s, "ENV", env)
    monkeypatch.setattr(s, "ENV_EXEMPLO", modelo)
    s.salvar_token("sk-ant-oat01-abcdefghij\nklmnopqrstuvwxyz0123456789 ")
    assert "CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-abcdefghijklmnopqrstuvwxyz0123456789" in env.read_text()
    assert "ANTHROPIC_MODEL=claude-sonnet-5-5" in env.read_text()
    assert oct(env.stat().st_mode & 0o777) == "0o600"
    with pytest.raises(ValueError):
        s.salvar_token("curto")


def test_transcript_so_aceita_nome_simples():
    with pytest.raises(ValueError):
        s.transcript("../../.env")


def test_testar_credencial_exige_confirmacao():
    _, consome, _ = s.montar("testar_credencial", {})
    assert consome
    with pytest.raises(PermissionError):
        s.iniciar("testar_credencial", {})


# ---- coleta por pesquisador (painel/coleta.py) -------------------------------------------------------------------------
import json
import subprocess
import sys
import threading
import time
import urllib.request

from painel import coleta


@pytest.fixture
def pasta_isolada(tmp_path, monkeypatch):
    monkeypatch.setattr(coleta, "RAW", tmp_path / "raw")
    monkeypatch.setattr(coleta, "ESTADO", tmp_path / "estado.json")
    return tmp_path


def test_identidade_separa_os_dados_por_maquina_e_exige_nome(pasta_isolada):
    assert coleta.identidade()["maquina"] is None
    with pytest.raises(ValueError):
        coleta.definir_identidade("Z", "Ana")
    with pytest.raises(ValueError):
        coleta.definir_identidade("A", " ")
    r = coleta.definir_identidade("B", "  Ana   Souza ")
    assert r["maquina"] == "B" and r["pesquisador"] == "Ana Souza"
    assert (pasta_isolada / "raw" / "maquina-B" / "pesquisador.json").exists()
    assert not (pasta_isolada / "raw" / "maquina-A").exists()
    coleta.definir_identidade("B", "Bruno")  # troca de pesquisador: o anterior fica no historico
    d = json.loads((pasta_isolada / "raw" / "maquina-B" / "pesquisador.json").read_text(encoding="utf-8"))
    assert d["pesquisador"] == "Bruno" and d["historico"][0]["pesquisador"] == "Ana Souza"


def _processo_de_mentira(pasta):
    """Um processo longo cuja linha de comando contem 'harness.executar', como o de verdade."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)", "harness.executar"], start_new_session=True)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "coleta.pid").write_text(str(p.pid))
    return p


def test_pausar_continuar_e_parar_usam_arquivos_de_controle_e_encerram_o_processo(pasta_isolada):
    coleta.definir_identidade("A", "Ana")
    pasta = coleta.pasta("A")
    p = _processo_de_mentira(pasta)
    try:
        assert coleta.status("A")["rodando"]
        coleta.pausar("A")
        assert (pasta / "PAUSAR").exists() and coleta.status("A")["pausa_pedida"]
        coleta.continuar("A")
        assert not (pasta / "PAUSAR").exists()
        coleta.parar_ao_fim_do_passo("A")
        assert (pasta / "PARAR").exists()
        (pasta / "PARAR").unlink()
        coleta.parar_agora("A")
        p.wait(timeout=10)
        assert not coleta.status("A")["rodando"]
        assert not (pasta / "coleta.pid").exists()
    finally:
        p.kill()


def test_nao_troca_de_pesquisador_com_coleta_rodando(pasta_isolada):
    coleta.definir_identidade("A", "Ana")
    p = _processo_de_mentira(coleta.pasta("A"))
    try:
        with pytest.raises(RuntimeError):
            coleta.definir_identidade("B", "Bruno")
    finally:
        p.kill()


def test_status_marca_interrompida_quando_o_processo_sumiu(pasta_isolada):
    coleta.definir_identidade("C", "Caio")
    (coleta.pasta("C") / "progresso.json").write_text(json.dumps({"estado": "executando", "fase": "agente", "passo": 2}))
    s = coleta.status("C")
    assert not s["rodando"] and s["estado"] == "interrompida"


@pytest.fixture
def servidor_http(pasta_isolada):
    from http.server import ThreadingHTTPServer
    from painel.servidor import Handler
    Handler.token = "segredo"
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(base, caminho, corpo, token="segredo"):
    req = urllib.request.Request(base + caminho, data=json.dumps(corpo).encode(), method="POST",
                                 headers={"X-Painel-Token": token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_iniciar_exige_token_identidade_e_confirmacao(servidor_http):
    assert _post(servidor_http, "/api/coleta/iniciar", {"confirmo": True}, token="errado")[0] == 403
    status, corpo = _post(servidor_http, "/api/coleta/iniciar", {"confirmo": True})
    assert status == 400 and "pesquisador" in corpo["erro"]
    assert _post(servidor_http, "/api/identidade", {"maquina": "A", "pesquisador": "Ana"})[0] == 200
    status, corpo = _post(servidor_http, "/api/coleta/iniciar", {})
    assert status == 403 and "consome" in corpo["erro"]
    assert _post(servidor_http, "/api/coleta/parar-agora", {})[0] == 403
    assert _post(servidor_http, "/api/versionar", {})[0] == 403
