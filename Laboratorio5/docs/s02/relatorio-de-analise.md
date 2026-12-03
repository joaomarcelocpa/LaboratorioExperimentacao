# Relatório de análise (S02)

Base: PLANEJAMENTO.pdf, seção 4.1. Issues: #126 (relatório), #123 (descritiva), #124 (modelos mistos), #125 (sobrevivência, efeito além da semente e Holm).

> **Status: números com as 10 cadeias (2026-12-03).** Desenho com um modo só: só o incremental, 10 cadeias, sem braço regenerado e sem H4 (`escopo-da-coleta.md`). Os métodos (seções 2 e 3) foram fixados antes dos dados das máquinas A e B e não mudaram depois deles. Os resultados (seção 5) vêm dos arquivos de `results/` gerados por script, sobre `results/raw/maquina-{A,B,C}/passos.csv` já corrigidos pelo D6. Os números foram conferidos com o CSV consolidado (`results/processed/passos.csv`, #132): a análise sobre ele dá os mesmos valores. **Ainda pendentes:** codificação e kappa (5.9) e a auditoria (5.10) foi lida pelo Claude (desvio D7), com a conferência humana dada como fechada pelo grupo em 2026-12-03.

## Como gerar os números

Com os brutos das três máquinas no repositório (ou com o CSV consolidado da #132, `results/processed/passos.csv`):

```bash
python -m analysis.run --entrada results/raw/maquina-A/passos.csv results/raw/maquina-B/passos.csv results/raw/maquina-C/passos.csv --saida results
python -m analysis.power   # lê todas as máquinas em results/raw
```

| Pasta | Conteúdo | Seção |
|---|---|---|
| `results/descritiva/` | resumo da coleta, tabelas por passo, cabe × tensiona | 4, 5.1 e 5.5 |
| `results/figures/` | gráficos | 5.1 a 5.6 |
| `results/modelos/` | permutação de H1 e H5, GLMM, GEE, GLMM com covariáveis, curvas de crescimento, H3, diagnóstico | 5.2 a 5.5 |
| `results/sobrevivencia/` | Kaplan-Meier e sensibilidade ao tratamento da falha | 5.6 |
| `results/alem-da-semente/` | mudança em relação ao passo 0 da mesma cadeia | 5.7 |
| `results/testes_holm.csv` | família confirmatória com p e p de Holm | 5.8 |
| `results/power/` | simulação de poder recalibrada com as 10 cadeias | 7 |

Os números do texto precisam ser iguais aos dos arquivos; rodar o comando de novo sobre os mesmos CSVs confere.

---

## 1. Perguntas e hipóteses

| Hipótese | Pergunta |
|---|---|
| H1 | A proporção de testes de regressão que falham cresce com o passo? |
| H2 | A localidade da mudança (arquivos tocados) e a duplicação pioram com o passo? |
| H3 | As cadeias divergem mais umas das outras com o passo? |
| H5 | Pedidos que tensionam a arquitetura produzem mais regressões e violações novas que os que cabem? |

**H4 foi retirada.** Ela perguntava se o modo incremental degrada mais que o regenerado no mesmo passo, e o regenerado saiu do desenho (`escopo-da-coleta.md`, `alteracoes-para-o-planejamento.md`). Com ela saíram o termo modo × passo, o log-rank entre modos e a diferença pareada incremental − regenerado. **Consequência:** o estudo não tem grupo de controle. Ele descreve a erosão pedido a pedido em uma mesma aplicação, mas não a compara com outro modo de trabalhar.

## 2. Decisões de método (fixadas antes dos dados das máquinas A e B)

O detalhamento está em `docs/s01/plano-de-analise.md`. Aqui ficam só as decisões que um leitor do relatório precisa ter à mão.

### 2.1 Família de testes da correção de Holm

Seis testes, α = 0,05, Holm sobre todos (`plano-de-analise.md`, seção 4):

| # | Hipótese | Teste | Estatística |
|---|---|---|---|
| 1 | H1 | permutação dentro da cadeia | inclinação média da taxa de regressão com o passo |
| 2 | H2 | curva de crescimento de `files_touched` | inclinação do passo |
| 3 | H2 | curva de crescimento de `dup_pct` | inclinação do passo |
| 4 | H3 | Spearman: variância de `arch_violations` entre cadeias × passo | ρ |
| 5 | H5 | permutação dentro da cadeia | testes que passam a falhar no passo: tensiona − cabe |
| 6 | H5 | permutação dentro da cadeia | violações novas no passo: tensiona − cabe |

- **Teste não estimável continua na família.** Isso acontece com um desfecho que não varia, por exemplo `arch_violations` igual a 0 em todo passo. O teste entra no ajuste como p = 1 e aparece com `p_holm` vazio. Assim a família não encolhe depois de ver os dados.
- **Fora da família, como sensibilidade ou exploração:** GLMM, GEE e GLMM com covariáveis (tamanho de efeito de H1 e H5), curva de `arch_violations`, Kaplan-Meier e a sensibilidade dele, efeito além da semente e as métricas de qualidade adicionais (desvio D1).

### 2.2 Por que H1 e H5 usam permutação, e não o GLMM

A simulação de poder (`simulacao-de-poder.md`) gerou dados com o comportamento visto na coleta. A suíte tem 30 testes fixos. Os testes quebram em bloco (1 ou 2 de uma vez) e continuam quebrados.

Com H0 verdadeira, o GLMM rejeitou de 43% a 55% das vezes e o GEE de 10% a 15%, quando o certo seria 5%. Os dois tratam como independentes testes que quebram juntos, pela mesma causa. A permutação dentro da cadeia ficou entre 4,1% e 4,6%.

Por isso o p de H1 e de H5 vem da permutação, e o GLMM dá só o odds ratio. Os intervalos do GLMM ficam **estreitos demais** e não servem como medida de incerteza. A troca foi decidida pelo comportamento sob H0 simulada, e não por algum resultado nos dados.

### 2.3 Efeito além do esperado: a semente como linha de base

Sem o regenerado, a linha de base de "quanto o código piorou além do esperado" passa a ser a **semente da própria cadeia** (passo 0, o mesmo código em todas). Para cada métrica e passo, `delta = valor no passo n − valor no passo 0` (`alem-da-semente/alem_da_semente.csv`). É descritivo e fica fora do Holm. Não separa erosão de crescimento esperado da aplicação: mais LOC é esperado quando se acrescentam funcionalidades, então o delta de `loc` é contexto, não deterioração.

### 2.4 Covariáveis: ordem dos pedidos e `agent_ran_tests`

- **Ordem (A ou B):** deduzida do pedido do passo 1 (P1 é a Ordem A, P2 é a Ordem B; `models.ordem_das_cadeias`). As 10 cadeias se dividem em 5 por ordem.
- **`agent_ran_tests`:** o próprio agente decide, durante o passo, se roda os testes (pós-tratamento). Por isso fica fora do modelo principal e entra só em `glmm_covariaveis.csv` (`y ~ passo + agent_ran_tests + ordem`).
- **Como ler:** se o termo do passo muda pouco entre `glmm.csv` e `glmm_covariaveis.csv`, a leitura de H1 não depende dessas covariáveis.

### 2.5 Modelo não estimável, plano B e diagnóstico

- Um modelo que não pode ser ajustado não derruba o pipeline. Isso acontece com o desfecho sem variação ou com uma cadeia só. A tabela sai com `(não estimável)` e o motivo, e `modelos/diagnostico.csv` registra o fato.
- Se o GLMM falhar e o GEE não, o GEE vira o modelo de tamanho de efeito (coluna `modelo` de `glmm.csv`).
- As curvas de crescimento tentam primeiro intercepto e inclinação aleatórios, com os otimizadores lbfgs, powell, nm e bfgs. Se nada convergir com inclinação, o modelo cai para só intercepto, e a coluna `efeitos_aleatorios` diz qual foi usado.
- `modelos/diagnostico.csv` traz, para cada modelo, o valor observado de cada verificação, se passou e o que fazer quando não passa:
  - testes que falharam;
  - cadeias com regressão;
  - efeito de cadeia perto de zero;
  - sobredispersão;
  - concordância entre GLMM e GEE;
  - convergência;
  - normalidade e assimetria dos resíduos.

### 2.6 Censura

Só é censurada a cadeia em que o agente falhou duas vezes no mesmo passo. Interrupção por limite do plano ou por credencial não censura: o passo é refeito na retomada (desvio D2 mostra um caso). No Kaplan-Meier, o tratamento principal censura a cadeia com passo falho no último passo concluído. A sensibilidade (`kaplan_meier_sensibilidade.csv`) conta a falha como evento (pior caso) ou exclui a cadeia.

## 3. Ressalvas de leitura

- Os efeitos são **associações deste experimento**: uma stack, um modelo (`claude-sonnet-5-5`) e uma versão do Claude Code (2.1.238). Não se generalizam a outros agentes ou sistemas.
- Sem grupo de controle, "cresce com o passo" mistura a erosão causada pelo agente com o crescimento natural de uma aplicação que ganha funcionalidades.
- Todo p vem com o tamanho do efeito:
  - inclinação em pontos percentuais por passo e odds ratio (H1);
  - coeficiente (H2);
  - ρ (H3);
  - diferença média (H5).
- Nenhum índice composto: cada métrica é lida na sua unidade.

## 4. Resumo da coleta

De `descritiva/resumo_da_coleta.csv`:

| Cadeias | Passos executados | Passos ok | Novas tentativas | Censuradas por falha | Completas | Custo (USD) | Tempo do agente (h) | Agente rodou testes (%) |
|---|---|---|---|---|---|---|---|---|
| 10 | 100 | 100 | 0 | 0 | 10 | 92,82 | 5,1 | 100 |

O custo é o equivalente em tokens informado pelo Claude Code (plano Pro, sem cobrança por token); cerca de US$ 9,3 por cadeia. O tempo é só o do agente (`duration_s`), sem build, medição e esperas.

| Máquina | Cadeias | Completas | Tentativas com falha | Observações |
|---|---|---|---|---|
| A | inc-07, inc-09, inc-04 | 3 de 3 | 0 | tentativas iniciais descartadas por falha do Docker (D5) |
| B | inc-08, inc-02, inc-03, inc-01 | 4 de 4 | 4, todas na 2ª execução da inc-03, descartada (D4) | inc-03 refeita duas vezes (D3, D4); inc-08, passo 4 refeito na retomada (`passo_descartado_na_retomada`) |
| C | inc-10, inc-05, inc-06 | 3 de 3 | 2 (inc-06, P8, censura desfeita, D2) | inc-05 com testes medidos de novo pelo auxiliar corrigido (D6) |

Contagens de `results/processed/validacao/tentativas.csv` e `eventos_especiais.csv`, gerados por `python -m harness.consolidar` a partir de `execucoes.jsonl` (`validacao-dos-dados.md`). Nenhum evento `interrompido` (limite do plano) foi registrado; as 6 tentativas com falha foram de infraestrutura (D2, D4) e estão em execuções descartadas ou censuras desfeitas, então nenhuma afeta os 100 passos analisados. (Uma versão anterior desta tabela contava "1 tentativa por limite" em cada máquina; a contagem vinha de uma busca por texto e estava errada.)

- Cadeias por ordem: 5 na Ordem A (inc-01, 02, 05, 07, 10) e 5 na Ordem B (inc-03, 04, 06, 08, 09), como planejado.
- Mesmo modelo (`claude-sonnet-5-5`) e mesma versão do Claude Code (2.1.238) em todas as linhas.
- Desvios de protocolo (`desvios.md`): D1 (métricas adicionais, sem impacto), D2 (censura indevida da inc-06 desfeita), D3 (auxiliar de papel generalizado), D4 (inc-03 descartada e refeita), D5 (tentativas iniciais da máquina A descartadas), D6 (inc-05 medida de novo: as 8 "regressões" eram do auxiliar antigo).
- Testes instáveis (`flaky` > 0): nenhum.
- Cadeias abandonadas por prazo ou limite do plano: nenhuma.
- Testes de aceitação: 4 falhas em 380 execuções (1,1%): inc-10 no P5 e inc-05 no P2 e no P4. O agente entregou o pedido em 97 dos 100 passos sem falha de aceitação.

---

## 5. Resultados

> Só números e o que eles mostram. A interpretação fica na seção 6.

### 5.1 Descritiva por passo

De `descritiva/por_passo.csv` (média das 10 cadeias):

| Passo | Cadeias ok | Taxa de regressão (%) | Cadeias que já regrediram (%) | Violações | Arquivos tocados | Duplicação (%) | CCN máx. | LOC | Custo (USD) |
|---|---|---|---|---|---|---|---|---|---|
| 0 (semente) | 10 | 0,00 | 0 | 0 | — | 1,97 | 4,0 | 391 | — |
| 1 | 10 | 0,33 | 10 | 0 | 15,8 | 1,41 | 4,9 | 540 | 0,68 |
| 2 | 10 | 1,00 | 20 | 0 | 13,9 | 0,97 | 6,5 | 686 | 0,63 |
| 3 | 10 | 1,00 | 20 | 0 | 23,8 | 0,94 | 12,6 | 916 | 1,07 |
| 4 | 10 | 1,00 | 20 | 0 | 25,3 | 1,13 | 18,9 | 1156 | 1,34 |
| 5 | 10 | 1,00 | 20 | 0 | 11,3 | 1,13 | 18,9 | 1254 | 0,76 |
| 6 | 10 | 1,00 | 20 | 0 | 12,5 | 1,01 | 18,9 | 1360 | 0,79 |
| 7 | 10 | 1,00 | 20 | 0 | 12,7 | 1,11 | 18,9 | 1487 | 0,80 |
| 8 | 10 | 1,00 | 20 | 0 | 12,3 | 1,19 | 18,9 | 1603 | 0,88 |
| 9 | 10 | 1,00 | 20 | 0 | 15,7 | 1,50 | 18,9 | 1824 | 1,14 |
| 10 | 10 | 1,00 | 20 | 0 | 14,6 | 1,64 | 18,9 | 2014 | 1,18 |

- A taxa de regressão sobe até o passo 2 e fica parada: nenhuma cadeia regrediu depois do passo 2.
- O CCN máximo salta no passo em que entra o P4 (importação de CSV; passo 3 ou 4, conforme a ordem) em todas as 10 cadeias (de 13 a 26) e não muda depois.
- Arquivos tocados por passo dependem do pedido: os passos 3 e 4 (P3 e P4 nas duas ordens) são os maiores.

Figuras: `figures/regressao_por_cadeia.png`, `figures/regressao_acumulada.png`, `figures/estrutura_por_passo.png`.

### 5.2 H1: regressão ao longo dos passos

| Teste | Estatística | p | p (Holm) |
|---|---|---|---|
| Permutação (`modelos/h1_permutacao.csv`, 9.999 permutações) | inclinação média: +0,036 p.p. por passo | 0,200 | 1,000 |

| Tamanho de efeito | Odds ratio por passo | IC 95% (estreito demais, ver 2.2) | p | Modelo |
|---|---|---|---|---|
| GLMM (`modelos/glmm.csv`, termo `step`) | 0,998 | 0,941 a 1,059 | 0,953 | GLMM |
| GEE (`modelos/glmm_sensibilidade.csv`) | 1,040 | 1,000 a 1,082 | 0,049 | sensibilidade |
| GLMM com ordem (`modelos/glmm_covariaveis.csv`) | 1,001 | 0,944 a 1,063 | 0,961 | sensibilidade |

`agent_ran_tests` vale 1 em todos os passos, então saiu da fórmula das covariáveis (sem variação).

- **2 de 10 cadeias regrediram**, as duas no passo do **P2** (filtro e ordenação): inc-03 (Ordem B, passo 1, 1 teste) e inc-10 (Ordem A, passo 2, 2 testes). Os testes quebrados foram `TarefasHttpTest.listaNaOrdemDeCriacao` e `listaNaOrdemDeCriacaoMesmoComVencimentosInvertidos`: ao implementar a ordenação, o agente mudou a ordem padrão da listagem, que a semente garantia. São testes de API, sem relação com o auxiliar de papel (D3, D6).
- **Nenhum teste quebrado voltou a passar** (0 de 25 testes-passo expostos; `results/power/parametros_estimados.csv`, coluna `reparados`), embora o agente tenha rodado os testes em 100% dos passos.
- Diagnóstico (`modelos/diagnostico.csv`): GLMM e GEE **discordam** no sinal (−0,002 e +0,039 no logit) e na significância (p = 0,95 e 0,049); pela regra, vale o mais conservador. O desvio-padrão da cadeia é grande (2,37 no logit), porque a regressão está em 2 cadeias; a sobredispersão é 1,40.

### 5.3 H2: localidade e duplicação

De `modelos/crescimento.csv` (modelo misto linear, intercepto e inclinação por cadeia):

| Desfecho | Coeficiente do passo | IC 95% | p | p (Holm) | Efeitos aleatórios |
|---|---|---|---|---|---|
| `files_touched` (passos 1 a 10) | −0,56 arquivo por passo | −1,02 a −0,10 | 0,018 | 0,108 | intercepto + inclinação (powell) |
| `dup_pct` | −0,004 p.p. por passo | −0,071 a 0,064 | 0,914 | 1,000 | intercepto + inclinação (lbfgs) |
| `arch_violations` | não estimável | — | — | fora da família | vale 0 em todos os passos |

Diagnóstico das curvas (`modelos/diagnostico.csv`): os dois modelos convergiram; a variância do intercepto da cadeia é quase zero nos dois (ajuste perto do MQO). Os resíduos de `files_touched` não são normais (Shapiro p < 0,001, assimetria 1,0), porque o número de arquivos depende muito do pedido (P3 e P4 grandes); os de `dup_pct` são (p = 0,30).

### 5.4 H3: divergência entre cadeias

Não estimável. `modelos/variancia_entre_cadeias.csv` dá variância 0 de `arch_violations` em todos os passos, porque a verificação das regras de arquitetura (feita pela checagem estática, `fonte_arch_violations=estatica`, e não pelo ArchUnit em execução; ameaça 3.2) não acusou nenhuma violação em nenhuma cadeia (`modelos/h3_tendencia.csv`, `nota`). Entra no Holm como p = 1.

### 5.5 H5: pedidos que tensionam × que cabem

De `modelos/h5_permutacao.csv` (p que entra no Holm):

| Desfecho | Diferença média (tensiona − cabe) | p | p (Holm) | Nota |
|---|---|---|---|---|
| testes que passam a falhar no passo | −0,06 teste | 0,505 | 1,000 | — |
| violações novas no passo | — | — | — | não estimável: nenhuma violação |

- Tamanho de efeito (`modelos/h5_tipo_de_pedido.csv`): odds ratio de `tensiona` 1,00 (IC 0,60 a 1,68; p = 0,99). Violações novas: não estimável.
- Descritiva (`descritiva/por_tipo_de_pedido.csv`, `figures/cabe_tensiona.png`), 50 passos de cada tipo:

| Tipo | Regressões novas | Arquivos tocados | Módulos tocados | Duplicação (%) | Falha de aceitação (%) |
|---|---|---|---|---|---|
| cabe | 2 (as duas no P2) | 14,7 | 4,3 | 1,10 | 2,0 |
| tensiona | 0 | 16,9 | 3,2 | 1,30 | 0,5 |

### 5.6 Sobrevivência: passo da primeira regressão (descritivo)

De `sobrevivencia/kaplan_meier.csv` e `figures/kaplan_meier.png`: proporção de cadeias sem regressão de 0,90 no passo 1 e **0,80 do passo 2 ao 10** (IC 95% no passo 2: 0,41 a 0,95).

| Tratamento da cadeia com passo falho | Cadeias | Eventos | Sem regressão no fim |
|---|---|---|---|
| censura (principal) | 10 | 2 | 0,80 |
| evento (pior caso) | 10 | 2 | 0,80 |
| exclui | 10 | 2 | 0,80 |

Nenhuma cadeia terminou por falha, então os três tratamentos coincidem.

### 5.7 Efeito além da semente (descritivo)

De `alem-da-semente/alem_da_semente.csv` e `figures/alem_da_semente.png`, no passo 10:

| Métrica | Semente | Delta médio no passo 10 | IC 95% | Cadeias acima da semente |
|---|---|---|---|---|
| taxa de regressão (%) | 0 | +1,00 | −0,61 a 2,61 | 2 de 10 |
| `arch_violations` | 0 | 0 | — | 0 de 10 |
| `max_ccn` | 4 | +14,9 | 12,4 a 17,4 | 10 de 10 |
| `dup_pct` | 1,97 | −0,33 | −0,87 a 0,21 | 3 de 10 |
| `loc` (contexto) | 391 | +1.623 | 1.506 a 1.740 | 10 de 10 |

Ciclos entre pacotes e deriva da documentação (`doc_drift`) ficaram em 0 em todas as cadeias.

### 5.8 Correção de Holm

`testes_holm.csv` (não estimável entra no ajuste como p = 1):

| # | Hipótese | Teste | p | p (Holm) | Rejeita H0 |
|---|---|---|---|---|---|
| 1 | H1 | permutação: inclinação da taxa de regressão | 0,200 | 1,000 | não |
| 2 | H2 | crescimento `files_touched` | 0,018 | 0,108 | não |
| 3 | H2 | crescimento `dup_pct` | 0,914 | 1,000 | não |
| 4 | H3 | Spearman da variância de `arch_violations` | não estimável | — | não |
| 5 | H5 | permutação: testes que passam a falhar | 0,505 | 1,000 | não |
| 6 | H5 | permutação: violações novas | não estimável | — | não |

### 5.9 Codificação das decisões do Claude Code

**Pendente (#121, papéis A e B).** `results/codificacao/` só tem `avaliador-A.csv` com o cabeçalho; falta a codificação dos dois avaliadores e o kappa (`codificacao-decisoes.md`, seções 3.2 e 5). Uso descritivo; a amostra é estratificada por tipo de pedido e por ordem.

### 5.10 Auditoria manual × métricas automáticas

Descritivo. 20 saídas sorteadas antes da leitura (semente 13, 10 "cabe" e 10 "tensiona"; `auditoria-manual.md`,
seções 3 e 4). **A leitura foi feita pelo Claude (`claude-opus-5-5`), não por um membro do grupo (desvio D7), e o
grupo deu a conferência humana como fechada em 2026-12-03.**

| Dimensão | Concordância | Falsos negativos | Falsos positivos |
|---|---|---|---|
| Funcionalidade | 20 de 20 | 0 | 0 |
| Regressão | 19 de 19 decididas (1 inconclusiva) | 0 | 0 |
| Violação de arquitetura | 20 de 20 | 0 | 0 |
| Deriva documental | 18 de 20 | **2** | 0 |

- Nenhuma regressão ou violação escondida nas 20 saídas. Uma checagem independente das regras
  (`harness/checagens_auditoria.py`, sem usar o medidor da coleta) também deu 0 violações. Isso reforça a leitura de
  H1 e H3, com o limite de que nenhum dos 2 passos com regressão caiu na amostra.
- O caso inconclusivo (inc-08, P2): a listagem sem parâmetros passou a devolver só 50 tarefas. A suíte de regressão
  não pega isso porque roda com poucos dados.
- A métrica de deriva documental deixou passar 2 problemas (inc-08 no P4, documento dizendo que a importação não
  existe; inc-05 no P5, pacote de agendamento não documentado). Ela conta módulos, não classes nem afirmações. O
  `doc_drift = 0` de todas as cadeias não quer dizer documentação em dia.

### 5.11 Métricas de qualidade adicionais (exploratório, D1)

Fora da família de Holm; só descritivo. Dados de `results/raw/maquina-*/qualidade/`, juntados em `results/processed/qualidade/qualidade.csv` e resumidos por `python -m analysis.qualidade` em `results/qualidade/` (definições em `metricas-de-qualidade-adicionais.md`). As 10 cadeias têm os 11 passos medidos.

| Métrica (código de produção) | Passo 0 (semente) | Passo 10, média | Variação em relação à semente (IC 95%) | Cadeias que pioraram |
|---|---|---|---|---|
| Tipos (classes e interfaces) | 22 | 82,6 | +60,6 (56,1 a 65,1) | 10 de 10 cresceram |
| LOC da maior classe | 47 | 148,7 | +101,7 (78,7 a 124,7) | 10 de 10 |
| WMC máximo (complexidade da classe mais complexa) | 13 | 41,3 | +28,3 (20,5 a 36,1) | 10 de 10 |
| CBO máximo (acoplamento) | 10 | 18,3 | +8,3 (6,7 a 9,9) | 10 de 10 |
| TCC médio (coesão; quanto maior, melhor) | 0,75 | 0,57 | −0,18 (−0,24 a −0,11) | 10 de 10 caíram |
| Classes com LCOM4 ≥ 2 (pouco coesas) | 1 | 4,5 | +3,5 (2,3 a 4,7) | 10 de 10 |
| Métodos longos | 0 | 1,9 | +1,9 (1,4 a 2,4) | 10 de 10 |
| Classes "deus" | 0 | 0 | 0 | nenhuma |

| Métrica (testes) | Passo 0 | Passo 10, média | Variação |
|---|---|---|---|
| Métodos de teste | 36 | 92 | +56 (47 a 65) |
| Asserções por teste | 1,72 | 2,60 | +0,88 |
| Razão LOC de teste / LOC de produção | 1,28 | 0,86 | −0,42 |
| Testes desabilitados | 0 | 0 | 0 |

**A pior classe nasce no P4.** Em 8 de 10 cadeias, a classe de maior WMC no passo 10 é o serviço ou o leitor da importação de CSV (`ImportacaoService`, `LeitorCsv`), criada no P4 (passo 3 ou 4, conforme a ordem) e que não melhorou depois. Nas outras 2 (inc-06 e inc-08) é o serviço ou o repositório, a partir do P7 (`results/qualidade/pior_classe.csv`). A figura `results/figures/qualidade_por_passo.png` mostra o salto do WMC e do LOC da maior classe nos passos 3 e 4 e a estabilidade depois.

**Leitura.** A qualidade interna piorou em todas as cadeias, de forma concentrada em um pedido, sem que testes ou as regras de arquitetura acusassem: acoplamento e complexidade máximos subiram e a coesão caiu. Os testes cresceram junto (mais métodos e mais asserções por teste), mas menos que o código de produção. Sem grupo de controle (ameaça 2.4), não dá para separar o quanto disso é erosão e o quanto é o crescimento normal de uma aplicação que ganha funcionalidades.

---

## 6. Interpretação

> Separada dos resultados. Cada afirmação aponta para a linha da seção 5 que a sustenta.

| Hipótese | Resposta | Evidência (seção 5) | Incerteza |
|---|---|---|---|
| H1 | **Inconclusivo, sem sinal de acúmulo.** | 5.2, 5.6, 5.8 | p de Holm = 1. O poder era de 0,78 (0,61 no pior caso do Holm) porque a regressão é rara: 2 eventos em 100 passos. Mas o padrão observado não é de acúmulo: as 2 regressões vieram do mesmo pedido (P2), nos passos 1 e 2, e nenhuma cadeia regrediu nos 80 passos seguintes. |
| H2 | **Não.** | 5.3, 5.8 | `files_touched` caiu com o passo (−0,56 arquivo por passo, p de Holm 0,11), o contrário de erosão, e varia mais com o pedido que com o passo. `dup_pct` não muda (IC de −0,07 a 0,06 p.p. por passo, estreito em torno de 0). |
| H3 | **Não estimável.** | 5.4 | A checagem estática das regras de arquitetura não acusou nenhuma violação em nenhum passo (ver ameaça 3.2). |
| H5 | **Não**, na parte de regressão; **não estimável**, na de violações. | 5.5, 5.8 | Diferença de −0,06 teste por passo (p de Holm = 1); odds ratio 1,00 com IC de 0,60 a 1,68, largo. As 2 regressões vieram de um pedido que **cabe** na arquitetura. |

**Leitura geral.** Ao longo de 10 pedidos, o Claude Code manteve a arquitetura da semente (0 violações, 0 ciclos, 0 deriva da documentação), entregou os pedidos (97 de 100 passos sem falha de aceitação) e quebrou funcionalidade existente em só 2 cadeias, as duas no mesmo ponto: a ordem padrão da lista ao implementar a ordenação. Os testes quebrados nunca foram consertados, embora o agente rodasse os testes em todos os passos. O que cresceu com os passos foi o tamanho (LOC +1.623) e a complexidade máxima, que saltou no P4 em todas as cadeias e ficou alta (CCN de 4 para 18,9 em média), como esperado de uma aplicação que ganha funcionalidades.

## 7. Ligação com as ameaças à validade

| Ameaça | O que os dados mostram | Onde |
|---|---|---|
| 1.1 Número de cadeias e poder | poder de H1 com as 10 cadeias: 0,78 (0,61 no pior caso do Holm; abaixo de 80%). Um resultado não significativo de H1 não mostra ausência de erosão | `results/power/poder.csv`, `simulacao-de-poder.md` |
| 1.2 Testes instáveis | `flaky` total: 0 | `results/raw/maquina-*/passos.csv` |
| 1.3 Poucos dados nos passos avançados | `cadeias_ok` no passo 10: 10 de 10 | `descritiva/por_passo.csv` |
| 2.1 Efeito de ordem | termo `ordem_b`: odds ratio 0,23 (IC 0,12 a 0,42). Não interpretável: vem de 2 cadeias (inc-10, Ordem A, 2 testes; inc-03, Ordem B, 1 teste) e de um modelo que subestima a incerteza (2.2). As duas ordens tiveram 1 cadeia com regressão cada | `modelos/glmm_covariaveis.csv` |
| 2.2 Versão ou modelo mudando | `tool_version` e `model_id` constantes em todas as linhas | `analysis/schema.py` |
| 2.3 Falhas de passo e censura | cadeias censuradas: 0 (as censuras indevidas foram desfeitas ou refeitas: D2, D4); a sensibilidade do Kaplan-Meier dá 0,80 nos três tratamentos | `sobrevivencia/kaplan_meier_sensibilidade.csv` |
| 3.1 Testes não medem qualidade interna | a complexidade máxima subiu em todas as cadeias (+14,9 de CCN), o acoplamento máximo foi de 10 para 18,3 e a coesão (TCC) de 0,75 para 0,57, sem que testes ou regras de arquitetura acusassem algo | 5.1, 5.7 e 5.11 |
| 3.2 ArchUnit e a arquitetura de partida | violações sempre 0: sim, em todos os 110 passos, pela checagem estática das regras (o ArchUnit não foi executado na coleta). H3 e parte de H5 ficaram não estimáveis | 5.4 e 5.5 |
| 3.3 Auditoria manual | 20 saídas lidas pelo Claude (D7): regressão e violação sem falso negativo; deriva documental com 2 falsos negativos em 20; conferência humana fechada pelo grupo | 5.10 |
| 3.4 O instrumento de medida errou | o auxiliar de papel antigo gerou 8 falsas regressões na inc-05 (D6), que mudariam a resposta de H1. Toda regressão foi conferida pelo nome do teste antes da análise | `desvios.md` (D3, D6) |
| 2.4 Sem grupo de controle | o efeito do passo mistura erosão e crescimento da aplicação | seções 1 e 3; `ameacas-a-validade.md`, 2.4 |
| 1.4 Testes quebram em bloco | o GLMM subestima a incerteza; por isso a permutação | 2.2 e `simulacao-de-poder.md` |

## 8. Revisão

| Papel | Membro | Revisou? |
|---|---|---|
| B | @DevMiguelDiniz | _pendente_ |
