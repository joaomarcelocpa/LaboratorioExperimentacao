import json

import pandas as pd
import pytest

from analysis import schema
from analysis.synthetic import gerar
from harness import consolidar


def _brutos(tmp_path, cadeias_por_maquina, plano_extra=()):
    """Monta results/raw com um passos.csv sintetico por maquina e um plano de execucao coerente."""
    df = gerar(sum(len(c) for c in cadeias_por_maquina.values()), seed=3)
    ids = sorted(df["chain_id"].unique())
    raw = tmp_path / "raw"
    linhas_plano = ["cadeia_id,modo,ordem,maquina,posicao_na_maquina"]
    i = 0
    for maquina, cadeias in cadeias_por_maquina.items():
        pasta = raw / f"maquina-{maquina}"
        pasta.mkdir(parents=True)
        partes = []
        for pos, cadeia in enumerate(cadeias, 1):
            g = df[df["chain_id"] == ids[i]].copy()
            i += 1
            g["chain_id"] = cadeia
            partes.append(g)
            ordem = consolidar.ordem_da_cadeia(g) or "A"
            linhas_plano.append(f"inc-{cadeia:02d},incremental,{ordem},{maquina},{pos}")
        pd.concat(partes).to_csv(pasta / "passos.csv", index=False)
        (pasta / "execucoes.jsonl").write_text("")
    linhas_plano += list(plano_extra)
    plano = tmp_path / "plano.csv"
    plano.write_text("\n".join(linhas_plano) + "\n")
    return raw, plano


def test_consolida_valida_e_bate_com_o_plano(tmp_path):
    raw, plano = _brutos(tmp_path, {"A": [1, 2], "B": [3]})
    df = consolidar.consolidar(raw)
    assert df["chain_id"].nunique() == 3
    assert schema.validar(df[list(schema.NOMES)]) == []
    assert consolidar.conferir_plano(df, plano) == []


def test_principal_grava_processados_sem_mexer_nos_brutos(tmp_path):
    raw, plano = _brutos(tmp_path, {"A": [1], "C": [2]})
    antes = (raw / "maquina-A" / "passos.csv").read_bytes()
    saida, meta = tmp_path / "processed", tmp_path / "metadados.json"
    assert consolidar.principal(["--raw", str(raw), "--plano", str(plano), "--saida", str(saida),
                                 "--metadados", str(meta)]) == 0
    assert (raw / "maquina-A" / "passos.csv").read_bytes() == antes
    out = schema.carregar(saida / "passos.csv")
    assert tuple(out.columns) == schema.NOMES and schema.validar(out) == []
    m = json.loads(meta.read_text())
    assert set(m["maquinas"]) == {"A", "C"}
    assert "maquina-A/passos.csv" in m["maquinas"]["A"]["sha256"]


def test_recusa_cadeia_na_maquina_errada(tmp_path):
    raw, plano = _brutos(tmp_path, {"A": [1], "B": [2]})
    plano.write_text(plano.read_text().replace("inc-02,incremental,A,B", "inc-02,incremental,A,C")
                     .replace("inc-02,incremental,B,B", "inc-02,incremental,B,C"))
    erros = consolidar.conferir_plano(consolidar.consolidar(raw), plano)
    assert any("cadeia 2" in e and "maquina" in e for e in erros)


def test_aponta_cadeia_do_plano_sem_dados(tmp_path):
    raw, plano = _brutos(tmp_path, {"A": [1]}, plano_extra=["inc-09,incremental,B,A,2"])
    erros = consolidar.conferir_plano(consolidar.consolidar(raw), plano)
    assert any("inc-09" in e for e in erros)


def test_recusa_chave_repetida(tmp_path):
    raw, plano = _brutos(tmp_path, {"A": [1], "B": [1]})
    df = consolidar.consolidar(raw)
    assert any("repetido" in e for e in schema.validar(df[list(schema.NOMES)]))
    assert consolidar.principal(["--raw", str(raw), "--plano", str(plano), "--saida", str(tmp_path / "p"),
                                 "--metadados", str(tmp_path / "m.json")]) == 1


def test_eventos_de_execucao_descartada_sao_marcados(tmp_path):
    raw, _ = _brutos(tmp_path, {"B": [3]})
    eventos = [
        {"evento": "medicao", "chain": 3, "modo": "incremental", "passo": 5,
         "detalhe": {"testes": {"regressao_instaveis": ["T.a"], "aceitacao_instaveis": []}}},
        {"evento": "cadeia_descartada", "chain": 3, "modo": "incremental", "motivo": "x"},
        {"evento": "medicao", "chain": 3, "modo": "incremental", "passo": 5,
         "detalhe": {"testes": {"regressao_instaveis": ["T.b"], "aceitacao_instaveis": []}}},
    ]
    (raw / "maquina-B" / "execucoes.jsonl").write_text("\n".join(json.dumps(e) for e in eventos) + "\n")
    t = consolidar.instaveis(raw).set_index("teste")
    assert bool(t.loc["T.a", "execucao_descartada"]) is True
    assert bool(t.loc["T.b", "execucao_descartada"]) is False


def test_outlier_compara_o_mesmo_pedido():
    linhas = [dict(chain_id=c, step=1, status="ok", request_id="P1", maquina="A", cost_usd=1.0 + 0.01 * c,
                   duration_s=100.0, turns=10, loc=500) for c in range(1, 10)]
    linhas.append(dict(chain_id=10, step=1, status="ok", request_id="P1", maquina="A", cost_usd=9.0,
                       duration_s=100.0, turns=10, loc=500))
    linhas += [dict(chain_id=c, step=2, status="ok", request_id="P2", maquina="A", cost_usd=9.0,
                    duration_s=100.0, turns=10, loc=500) for c in range(1, 11)]
    out = consolidar.outliers(pd.DataFrame(linhas))
    custo = out[out["metrica"] == "cost_usd"]
    assert custo[["pedido", "cadeia"]].values.tolist() == [["P1", 10]]  # o P2 caro nao e atipico no proprio pedido
    assert (out["decisao"] == "manter").all()


@pytest.mark.parametrize("primeiro,ordem", [("P1", "A"), ("P2", "B"), ("P5", None)])
def test_ordem_pela_primeira_tarefa(primeiro, ordem):
    g = pd.DataFrame({"step": [0, 1], "request_id": ["P0", primeiro]})
    assert consolidar.ordem_da_cadeia(g) == ordem


def test_amostra_da_auditoria_e_estratificada_e_reprodutivel():
    from harness import amostra_auditoria
    df = gerar(10, seed=5)
    df = df[df["mode"] == df["mode"].iloc[0]]
    a = amostra_auditoria.sortear(df, semente=13, por_estrato=4)
    b = amostra_auditoria.sortear(df, semente=13, por_estrato=4)
    pd.testing.assert_frame_equal(a, b)
    assert (a["step"] >= 1).all()
    assert a["request_type"].value_counts().to_dict() == {t: 4 for t in a["request_type"].unique()}
