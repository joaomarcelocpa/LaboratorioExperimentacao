# Validação dos dados (S02, issues #120 e #132)

Gerado em 2026-12-03 com `python -m harness.consolidar`, sobre `results/raw/maquina-{A,B,C}/`. Tabelas em `results/processed/validacao/`; metadados e checksums em `results/metadados.json`. Os números abaixo saem desses arquivos.

## Resumo

- **110 linhas, 10 cadeias, 3 máquinas**, todas completas (P0 a P10). O CSV consolidado (`results/processed/passos.csv`) passa em `analysis.schema.validar` e bate com o plano de execução (máquina e ordem de cada cadeia).
- **Mesma versão e mesmo modelo em todas as linhas:** Claude Code 2.1.238 e `claude-sonnet-5-5`. Os 4 `check-env` das máquinas deram "conforme".
- **100 execuções, 100 com `run_ok = 1` na primeira tentativa**, nenhuma nova tentativa e nenhuma cadeia censurada nos dados válidos.
- **Nenhum teste instável** (`flaky = 0`) nos dados válidos. Os 20 testes instáveis do log são de uma execução descartada (D4).
- **26 valores atípicos** em custo, duração, turnos e LOC, todos **mantidos**: são comportamento real do agente, não erro de medida.
- **Dados afetados por desvio** estão listados na seção 6; só o D6 mudou valores de linhas válidas.
- **A análise dá o mesmo resultado** lendo o consolidado ou os três brutos (testes de Holm, modelos e Kaplan-Meier idênticos; descritivas iguais até o arredondamento, 10⁻¹³).

## 1. Colunas e formato

- Colunas iguais às do esquema (`docs/s01/esquema-de-dados.md`, 32 colunas, de `chain_id` a `status`), na mesma ordem, sem mudança desde o piloto. A coluna da máquina não entra no CSV: está em `metadados.json` e na tabela de execução.
- Brutos (`results/raw/`) e processados (`results/processed/`) ficam separados. `harness.consolidar` não escreve nos brutos (há teste para isso em `tests/test_consolidar.py`) e regenera os processados.
- Chave `(chain_id, mode, step)` única; cadeias contíguas de 0 a 10; nenhum passo depois de uma falha (regras de `analysis.schema.validar`).

## 2. Metadados (`results/metadados.json`)

| Máquina | Cadeias | Primeiro passo (UTC) | Último passo (UTC) | `check-env` |
|---|---|---|---|---|
| A | inc-04, inc-07, inc-09 | 2026-12-02 10:53 | 2026-12-02 16:10 | 1 conforme |
| B | inc-01, inc-02, inc-03, inc-08 | 2026-12-01 19:10 | 2026-12-02 23:57 | 2 conformes |
| C | inc-05, inc-06, inc-10 | 2026-12-02 03:22 | 2026-12-02 13:27 | 1 conforme |

Versões nos `check-env`: Java 21, Maven 3.9, ArchUnit 1.3.0, lizard 1.26.1, jscpd 5.4.3, Docker 29, Postgres 16, atualização automática do Claude Code desativada, testes ocultos conformes.

**Integridade.** `metadados.json` guarda o SHA-256 de `passos.csv`, `execucoes.jsonl` e de cada `workspaces/*.bundle` de cada máquina. Para conferir depois: `python -m harness.consolidar` regrava o arquivo, e `git diff results/metadados.json` mostra qualquer bruto alterado.

## 3. Execuções sem erro

De `execucao_por_maquina.csv` e `tentativas.csv`:

| Máquina | Execuções válidas | `run_ok` | Novas tentativas | Passos com falha | Cadeias completas |
|---|---|---|---|---|---|
| A | 30 | 30 | 0 | 0 | 3 de 3 |
| B | 40 | 40 | 0 | 0 | 4 de 4 |
| C | 30 | 30 | 0 | 0 | 3 de 3 |

Tentativas do agente registradas no log, incluindo as que não viraram dado:

| Máquina | Ok, válidas | Ok, de execução descartada | Falhas (`erro_do_agente`) |
|---|---|---|---|
| A | 30 | 0 | 0 |
| B | 41 | 7 | 4, todas de execuções descartadas da inc-03 (P7 por rede; P2 por limite do plano; D4) |
| C | 30 | 0 | 2, na inc-06, P8 (limite do plano; censura desfeita, D2) |

- As 6 falhas foram de infraestrutura, classificadas por engano como erro do agente. Nenhuma ficou nos dados: a inc-03 foi refeita do zero e o passo da inc-06 foi refeito na retomada.
- A tentativa válida a mais da máquina B (41 para 40 linhas) é o passo 4 da inc-08: a execução parou depois do commit e antes de gravar a linha, e o passo foi refeito na retomada (`passo_descartado_na_retomada`).
- Nenhum evento `interrompido` (limite do plano ou credencial reconhecidos na hora) foi registrado. As tentativas iniciais da máquina A que falharam pelo Docker foram para `descarte/` antes do log atual (D5).

## 4. Estabilidade dos testes

- `flaky > 0` em **nenhum** dos 110 passos válidos.
- `testes_instaveis.csv` lista 20 testes de regressão instáveis, todos da inc-03, passo 5, numa **execução descartada** (coluna `execucao_descartada`). O auxiliar de papel antigo fazia os testes de interface esperar 30 s, e a medição repetida divergiu. A cadeia foi refeita (D3, D4).
- Um defeito que `flaky` não pega: o auxiliar antigo reprovava soluções corretas **sempre do mesmo jeito**, sem instabilidade. Foi achado pelos nomes dos testes que falhavam e corrigido pela nova medição (D6). Por isso toda regressão foi conferida pelo nome do teste antes da análise.

## 5. Valores atípicos

Regra: cercas de Tukey (1,5 × IQR) **dentro do mesmo pedido**, comparando as 10 cadeias. Comparar dentro do pedido evita marcar como atípico o que só reflete o tamanho do pedido (P2 e P4, com 50 mil tarefas e 20 mil linhas, são maiores). Lista completa em `outliers.csv`.

| Métrica | Valores atípicos | Casos mais distantes |
|---|---|---|
| `duration_s` | 12 | inc-09, P3: 403 s (mediana do pedido 170 s); inc-01, P10: 538 s (mediana 272 s); inc-03, P9: 502 s (mediana 235 s) |
| `cost_usd` | 5 | inc-09, P3: US$ 2,24 (mediana US$ 1,16) |
| `loc` | 5 | inc-09 acima e inc-08 abaixo das demais a partir do P5 |
| `turns` | 4 | inc-09, P3: 35 turnos (mediana 20,5) |

**Decisão: manter todos.** Nenhum é erro de medida: são passos em que o agente trabalhou mais (a inc-09 no P3 aparece em custo, tempo e turnos ao mesmo tempo) ou cadeias com soluções maiores ou menores. Custo, duração e turnos não entram nos testes de hipótese. LOC entra só como contexto (`relatorio-de-analise.md`, 5.7).

## 6. Falhas e dados afetados por desvio

Nenhuma linha foi apagada dos brutos. O que mudou ou foi refeito está em `eventos_especiais.csv` e em `docs/s02/desvios.md`:

| Desvio | Cadeia e passos | O que aconteceu com os dados |
|---|---|---|
| D2 | inc-06, P8 (passo 7) | linha de falha retirada (limite do plano não censura); passo refeito na retomada |
| D3, D4 | inc-03, inteira | duas execuções descartadas (auxiliar, rede, limite do plano), guardadas em `maquina-B/descartadas/`; a cadeia refeita é a que conta |
| D5 | máquina A, passo 1 das três cadeias | tentativas iniciais (Docker) em `descarte/maquina-A/`; cadeias refeitas do passo 0 |
| D6 | inc-05, passos 6 a 10 | `reg_failed`, `acc_failed` e `flaky` trocados pela nova medição com o auxiliar corrigido; valores originais em `maquina-C/remedicao-d6/` |
| — | inc-08, passo 4 | refeito na retomada (execução parou antes da linha do CSV); sem desvio, previsto pela regra de interrupção |

## 7. Como reproduzir

```bash
python -m harness.consolidar
python -m analysis.run --entrada results/processed/passos.csv --saida results
```

## 8. Revisão

| Papel | Membro | Revisou? |
|---|---|---|
| B (responsável original da #120 e #132) | @DevMiguelDiniz | sim, em 2026-12-03: `harness.consolidar` reexecutado sobre os brutos das três máquinas deu as mesmas 110 linhas e os mesmos checksums de `metadados.json`; esquema válido; 188 testes de Python passam; sem credencial nos dados |
