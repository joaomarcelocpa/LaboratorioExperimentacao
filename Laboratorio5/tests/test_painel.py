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
