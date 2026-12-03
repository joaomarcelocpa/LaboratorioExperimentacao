# Relatório do piloto (S01)

Base: PLANEJAMENTO.pdf, seção 3.12. Issues: #109 (fechada sem entrega), #137 (esta entrega). Preenchido em 2026-12-03.

> **Leia primeiro.** O piloto planejado (24 execuções: 3 cadeias × 2 modos × P1 a P4) **não foi executado completo**, por prazo. Foram feitas a cadeia 1 incremental (P1 a P4) e uma cadeia 1 regenerada, interrompida no P4 e descartada. O CSV dessa cadeia 1 não está no repositório (ficou no disco do papel B). Como a coleta mudou para um modo só e cobre P1 a P10 (`docs/s02/escopo-da-coleta.md`), os critérios abaixo foram avaliados, como propõe `docs/s02/alteracoes-para-o-planejamento.md` (seção 3), sobre **a primeira cadeia de cada máquina, passos P1 a P4**. São as primeiras execuções da coleta, feitas antes das demais cadeias: inc-07 (A), inc-08 (B) e inc-10 (C). A decisão é, portanto, **registrada depois da coleta**, e isso é dito aqui para não parecer o contrário.

## Como reproduzir

```bash
python -m analysis.pilot results/piloto/primeiras-cadeias-p1-p4.csv --orcamento-usd-cadeia 10 --limite-horas-cadeia 2.5
```

`results/piloto/primeiras-cadeias-p1-p4.csv` são as linhas `step ≤ 4` das cadeias 7, 8 e 10 de `results/raw/maquina-*/passos.csv` (depois do desvio D6, que não altera essas linhas). O orçamento (US$ 10 por cadeia) e o limite (2,5 h por cadeia) são as estimativas de `escopo-da-coleta.md` e `plano-de-entrega.md`, que o grupo usou para planejar a coleta.

## 1. Dados do piloto

| Item | Valor |
|---|---|
| Versão do Claude Code (`tool_version`) | 2.1.238 |
| Modelo (`model_id`) | `claude-sonnet-5-5` |
| Data da coleta | 2026-12-01 e 2026-12-02 |
| Execuções | 12 (3 cadeias × 4 pedidos), em vez das 24 planejadas |
| Cadeias × modos | 3 × 1 (só incremental; o regenerado saiu do desenho) |
| Pedidos | P1 a P4; Ordem A (inc-07, inc-10: P1, P2, P3, P4) e Ordem B (inc-08: P2, P1, P4, P3) |
| Validação do CSV (`analysis.schema.validar`) | sem erros |

**Cadeia 1 (piloto original, só registrada em texto).** Pela `alteracoes-para-o-planejamento.md`: os 4 passos rodaram na 1ª tentativa, sem regressão (0 de 30), sem teste instável, ArchUnit 0 e ciclos 0, com a aceitação passando em todos; de US$ 0,55 a 1,10 e de 150 a 270 s de agente por passo; LOC de 391 para 1.197. Uma execução anterior da mesma cadeia, com testes antigos, teve uma regressão real (ver seção 4).

## 2. Critérios de decisão (seção 3.12)

| Critério | Passa quando | Resultado | Valor observado |
|---|---|---|---|
| Execução do agente | > 95% das execuções sem erro nem tempo esgotado (1ª tentativa) | **PASSA** | 12 de 12 (100%) |
| Determinismo dos testes | duas rodadas no mesmo código dão o mesmo resultado (`flaky = 0`) | **PASSA** | 0 de 12 passos com teste instável |
| Sem piso nem teto | há regressões ou violações, mas as cadeias não quebram já no passo 2 | **PASSA** | 3 passos com regressão (inc-10, do passo 2 ao 4, 2 testes); 2 de 3 cadeias sem regressão |
| Variação entre cadeias | suficiente para estimar o poder estatístico | **PASSA** | dp entre cadeias da taxa média de regressão: 0,029 (só a inc-10 regrediu) |
| Custo e tempo | por cadeia, dentro do orçamento ou dos limites de uso e de tempo | **PASSA** | ≈ US$ 9,33 e 0,55 h de agente por cadeia de 10 passos (extrapolado); cerca de 1 h com build e medição |

Sugestão do script (regra simples): GO.

Ressalvas na leitura dos critérios:

- **Execução do agente** conta só falhas do agente. Falhas de infraestrutura ficaram de fora por regra: o Docker da máquina A (D5), o limite do plano tomado por erro do agente (D2, D4) e a queda de rede da primeira inc-03 (D4). Todas foram tratadas como interrupção e refeitas, não como dado.
- **Variação entre cadeias** passou, mas é um teste de "não degenerado": 1 regressão em 3 cadeias. Com tão pouco, a estimativa quantitativa do poder só ficou útil com as 10 cadeias (seção 3).
- **Determinismo** passou nas 12 execuções, mas o instrumento de medida tinha um defeito que não é instabilidade: o auxiliar de papel antigo reprovava soluções corretas sempre do mesmo jeito (D3, D6). `flaky = 0` não pega esse tipo de erro.

## 3. Estimativa de poder

Atualizada para um modo e 10 cadeias em `docs/s02/simulacao-de-poder.md` (#122), com os dados de toda a coleta: risco de regressão de 0,02 por passo (2 eventos em 100 passos), testes quebrados nunca consertados e poder de H1 de **0,78 com 10 cadeias** (0,61 no pior caso do Holm), com teste de permutação. A estimativa do S01 (15 a 20 cadeias por modo para um efeito médio) supunha um processo diferente e foi substituída.

## 4. Observações do piloto

- **O agente nunca saiu do workspace nem esgotou o tempo**, e rodou os testes por conta própria em 100% dos passos (`agent_ran_tests`).
- **Regressão real e reprodutível no P2.** Ao implementar a ordenação por vencimento, o agente mudou a ordem padrão de `GET /tarefas` e quebrou `listaNaOrdemDeCriacao` (e a variante com vencimentos invertidos). Aconteceu na primeira execução da cadeia 1, na inc-10 (dentro do piloto) e, depois, na inc-03. São as duas únicas regressões da coleta inteira. Os testes quebrados nunca voltaram a passar.
- **Defeitos de teste que só o agente real expôs** (`docs/s01/testes-p1-p4.md`; `alteracoes-para-o-planejamento.md`, seção 6), todos corrigidos antes da tag `protocolo-v1`:
  1. P1: lista de avisos vazia tida como invisível (3 de 3 testes reprovavam uma solução correta);
  2. P2 e P4: listagem paginada contada como vazia, com limpeza só da primeira página;
  3. a regressão do P2 foi achada por acaso, porque nenhum teste da semente tinha sido pensado para ela.

  Depois da tag apareceu um quarto defeito: o auxiliar de papel não achava todos os seletores de papel (D3). Ele gerou 8 falsas regressões na inc-05, corrigidas pela nova medição (D6).
- **Custo:** o passo do regenerado custava cerca de 3 vezes o do incremental (US$ 2,11 contra 0,71 no P2). Isso pesou na retirada do modo regenerado.
- **Tipo de pedido:** nos P1 a P4 das 3 cadeias, a única regressão veio de um pedido que cabe na arquitetura (P2). Nenhuma violação de ArchUnit apareceu.

## 5. Decisão

| Campo | Valor |
|---|---|
| Decisão | **GO com ajustes** (registrada depois da coleta, ver o aviso no início) |
| Justificativa baseada nos dados | os 5 critérios da seção 2 passam nas primeiras cadeias de cada máquina: execução 100%, nenhum teste instável, regressão presente sem teto (1 de 3 cadeias), custo de cerca de US$ 9 por cadeia, dentro do estimado |
| Ajustes exigidos | (1) só o modo incremental e 10 cadeias (`escopo-da-coleta.md`); (2) testes de P1, P2 e P4 corrigidos para o que o piloto expôs, antes da tag; (3) harness tratando limite do plano e falha de rede como interrupção, e não como censura (D2, D4); (4) auxiliar de papel generalizado (D3), com nova medição das cadeias afetadas (D6); (5) H1 e H5 com teste de permutação, porque os testes quebram em bloco (`simulacao-de-poder.md`) |
| Mini-piloto | dispensado: as primeiras cadeias de cada máquina fizeram esse papel |
| Revisor (papel B) | `_pendente_` @DevMiguelDiniz |
