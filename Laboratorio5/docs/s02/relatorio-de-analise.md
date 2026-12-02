# Relatório de análise (S02)

Base: PLANEJAMENTO.pdf, seção 4.1. Issues: #126 (relatório), #123 (descritiva), #124 (modelos mistos), #125 (sobrevivência, efeito além da semente e Holm).

> **Status: estrutura pronta, sem números.** Reescrita em 2026-12-02 para o desenho com um modo só: só o incremental, 10 cadeias, sem braço regenerado e sem H4 (`escopo-da-coleta.md`). Até agora só a máquina C (3 de 10 cadeias) está no repositório, e **nenhum número deste documento é real**. Os métodos (seções 2 e 3) foram fixados antes dos dados das máquinas A e B e não mudam depois deles; mudança de método depois de abrir os dados vai para `desvios.md`. Os resultados (seção 5) vêm dos arquivos de `results/` gerados por script. Cada lacuna está marcada com `▢` e diz de qual arquivo e coluna sai o número.

## Como gerar os números

Com os brutos das três máquinas no repositório (ou com o CSV consolidado da #132, `results/processed/passos.csv`):

```bash
python -m analysis.run --entrada results/raw/maquina-A/passos.csv results/raw/maquina-B/passos.csv results/raw/maquina-C/passos.csv --saida results
python -m analysis.power --dados results/raw/maquina-A/passos.csv results/raw/maquina-B/passos.csv results/raw/maquina-C/passos.csv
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

A simulação de poder (`simulacao-de-poder.md`) gerou dados com o comportamento visto na coleta. A suíte tem 30 testes fixos. Os testes quebram em bloco (2 de uma vez, na inc-10) e continuam quebrados.

Com H0 verdadeira, o GLMM rejeitou de 52% a 57% das vezes e o GEE de 10% a 16%, quando o certo seria 5%. Os dois tratam como independentes testes que quebram juntos, pela mesma causa. A permutação dentro da cadeia ficou entre 4,4% e 5,1%.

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

▢ De `descritiva/resumo_da_coleta.csv`:

| Cadeias | Passos executados | Passos ok | Novas tentativas | Censuradas por falha | Completas | Custo (USD) | Duração (h) | Agente rodou testes (%) |
|---|---|---|---|---|---|---|---|---|
| ▢ | ▢ | ▢ | ▢ | ▢ | ▢ | ▢ | ▢ | ▢ |

| Máquina | Cadeias | Completas | Interrupções por limite | Observações |
|---|---|---|---|---|
| A | inc-07, inc-09, inc-04 | ▢ | ▢ | ▢ |
| B | inc-08, inc-02, inc-03, inc-01 | ▢ | ▢ | ▢ |
| C | inc-10, inc-05, inc-06 | ▢ 3 de 3 (conferir) | ▢ 1, na inc-06, P8 (D2) | ▢ |

- Cadeias por ordem: ▢ (esperado: 5 A e 5 B).
- Desvios de protocolo (`desvios.md`): ▢ (até agora: D1, métricas adicionais, sem impacto nos dados; D2, censura indevida da inc-06 desfeita).
- Testes instáveis (`flaky` > 0): ▢.
- Cadeias abandonadas por prazo ou limite do plano: ▢.

---

## 5. Resultados

> Só números e o que eles mostram. A interpretação fica na seção 6.

### 5.1 Descritiva por passo

▢ Tabela resumida de `descritiva/por_passo.csv`, uma linha por passo: `cadeias_ok`, `censuradas_ate_o_passo`, `taxa_regressao`, `regressao_acumulada`, `arch_violations`, `files_touched`, `dup_pct`, `max_ccn`, `loc`.

| Passo | Cadeias ok | Taxa de regressão (%) | Cadeias que já regrediram (%) | Violações | Arquivos tocados | Duplicação (%) |
|---|---|---|---|---|---|---|
| 0 (semente) | ▢ | ▢ | ▢ | ▢ | — | ▢ |
| 1 a 10 | ▢ | ▢ | ▢ | ▢ | ▢ | ▢ |

Figuras: `figures/regressao_por_cadeia.png`, `figures/regressao_acumulada.png`, `figures/estrutura_por_passo.png`.

### 5.2 H1: regressão ao longo dos passos

| Teste | Estatística | p | p (Holm) |
|---|---|---|---|
| Permutação (`modelos/h1_permutacao.csv`) | inclinação média: ▢ p.p. por passo | ▢ | ▢ |

| Tamanho de efeito | Odds ratio por passo | IC 95% (estreito demais, ver 2.2) | Modelo |
|---|---|---|---|
| GLMM (`modelos/glmm.csv`, termo `step`) | ▢ | ▢ | ▢ (GLMM ou plano B) |
| GEE (`modelos/glmm_sensibilidade.csv`) | ▢ | ▢ | sensibilidade |
| GLMM com `agent_ran_tests` e ordem (`modelos/glmm_covariaveis.csv`) | ▢ | ▢ | sensibilidade |

- Quantas cadeias regrediram e em que passo, com quantos testes de uma vez (`sobrevivencia/tempos_ate_regressao.csv` e `passos.csv`): ▢.
- Algum teste quebrado voltou a passar depois? (`results/power/parametros_estimados.csv`, coluna `reparados`): ▢.
- Diagnóstico (`modelos/diagnostico.csv`), citando cada verificação que falhou: ▢.

### 5.3 H2: localidade e duplicação

▢ De `modelos/crescimento.csv`:

| Desfecho | Coeficiente do passo | IC 95% | p | p (Holm) | Efeitos aleatórios |
|---|---|---|---|---|---|
| `files_touched` (passos 1 a 10) | ▢ | ▢ | ▢ | ▢ | ▢ |
| `dup_pct` | ▢ | ▢ | ▢ | ▢ | ▢ |
| `arch_violations` | ▢ | ▢ | ▢ | fora da família | ▢ |

Diagnóstico das curvas (`modelos/diagnostico.csv`, linhas `crescimento ...`): ▢.

### 5.4 H3: divergência entre cadeias

▢ De `modelos/variancia_entre_cadeias.csv` (variância por passo) e `modelos/h3_tendencia.csv`: ρ = ▢, p = ▢, p (Holm) = ▢. Se `nota` disser "não estimável", registrar o motivo aqui.

### 5.5 H5: pedidos que tensionam × que cabem

▢ De `modelos/h5_permutacao.csv` (p que entra no Holm):

| Desfecho | Diferença média (tensiona − cabe) | p | p (Holm) | Nota |
|---|---|---|---|---|
| testes que passam a falhar no passo | ▢ | ▢ | ▢ | ▢ |
| violações novas no passo | ▢ | ▢ | ▢ | ▢ |

- Tamanho de efeito pelos modelos (`modelos/h5_tipo_de_pedido.csv`): odds ratio de `tensiona` ▢; coeficiente nas violações novas ▢.
- Descritiva (`descritiva/por_tipo_de_pedido.csv`, `figures/cabe_tensiona.png`): ▢.

### 5.6 Sobrevivência: passo da primeira regressão (descritivo)

▢ De `sobrevivencia/kaplan_meier.csv` e `figures/kaplan_meier.png`: proporção de cadeias sem regressão no passo 5 ▢ e no passo 10 ▢.

| Tratamento da cadeia com passo falho | Cadeias | Eventos | Sem regressão no fim |
|---|---|---|---|
| censura (principal) | ▢ | ▢ | ▢ |
| evento (pior caso) | ▢ | ▢ | ▢ |
| exclui | ▢ | ▢ | ▢ |

### 5.7 Efeito além da semente (descritivo)

▢ De `alem-da-semente/alem_da_semente.csv` e `figures/alem_da_semente.png`. No passo 10, para cada métrica: delta médio, IC 95% e fração das cadeias acima da semente.

| Métrica | Semente | Delta médio no passo 10 | IC 95% | Cadeias acima da semente |
|---|---|---|---|---|
| taxa de regressão (%) | 0 | ▢ | ▢ | ▢ |
| `arch_violations` | ▢ | ▢ | ▢ | ▢ |
| `max_ccn` | ▢ | ▢ | ▢ | ▢ |
| `dup_pct` | ▢ | ▢ | ▢ | ▢ |
| `loc` (contexto) | ▢ | ▢ | ▢ | ▢ |

### 5.8 Correção de Holm

▢ `testes_holm.csv` completo (6 linhas), com p e p de Holm lado a lado.

### 5.9 Codificação das decisões do Claude Code

▢ Kappa de Cohen entre os 2 avaliadores, por categoria e final, de `docs/s02/codificacao-decisoes.md`, seções 3.2 e 5 (#121; primeira codificação pelo papel A). Uso descritivo. A amostra é estratificada por tipo de pedido e por ordem, não mais por modo.

### 5.10 Auditoria manual × métricas automáticas

▢ De `docs/s02/auditoria-manual.md`, seções 4 e 5: verdadeiros e falsos positivos e negativos dos testes de regressão e do ArchUnit. Em especial: as regressões contadas em 5.2 são reais (e não defeito de teste, como os que o piloto achou)?

### 5.11 Métricas de qualidade adicionais (exploratório, D1)

▢ Coesão, classes grandes e testes escritos pelo agente, de `results/raw/maquina-*/qualidade/` (`docs/s02/metricas-de-qualidade-adicionais.md`). Fora da família de Holm.

---

## 6. Interpretação

> Separada dos resultados. Cada afirmação aponta para a linha da seção 5 que a sustenta.

| Hipótese | Resposta (sim / não / inconclusivo / não estimável) | Evidência (seção 5) | Incerteza |
|---|---|---|---|
| H1 | ▢ | 5.2 | ▢ |
| H2 | ▢ | 5.3 | ▢ |
| H3 | ▢ | 5.4 | ▢ |
| H5 | ▢ | 5.5 | ▢ |

Como redigir cada resposta:

- **Sim:** p de Holm < 0,05, com o sinal esperado.
- **Não:** p de Holm ≥ 0,05 e IC compatível com efeito nulo ou pequeno.
- **Inconclusivo:** p de Holm ≥ 0,05 com IC largo.
- **Não estimável:** o desfecho não variou nos dados. Isso também é um resultado: em H3 e na parte de violações de H5, `arch_violations` igual a 0 em todo passo quer dizer que o ArchUnit não acusou nenhuma violação nas regras definidas, o que liga com a ameaça 3.2.

## 7. Ligação com as ameaças à validade

Para cada ameaça de `docs/s02/ameacas-a-validade.md` que os dados confirmaram ou afastaram, citar o número que mostra isso:

| Ameaça | O que conferir | Onde |
|---|---|---|
| 1.1 Número de cadeias e poder | poder de H1 recalculado com as 10 cadeias: ▢ (com as máquinas A e C, após o D6: 0,71; 0,51 no pior caso do Holm) | `results/power/poder.csv`, `simulacao-de-poder.md` |
| 1.2 Testes instáveis | `flaky` total: ▢ | `descritiva/resumo_da_coleta.csv`, `execucoes.jsonl` |
| 1.3 Poucos dados nos passos avançados | `cadeias_ok` no passo 10: ▢ | `descritiva/por_passo.csv` |
| 2.1 Efeito de ordem | termo `ordem_b`: ▢ | `modelos/glmm_covariaveis.csv` |
| 2.2 Versão ou modelo mudando | `tool_version` e `model_id` constantes (o `validar` recusa o CSV se não forem) | `analysis/schema.py` |
| 2.3 Falhas de passo e censura | cadeias censuradas: ▢; sensibilidade do Kaplan-Meier: ▢ | `sobrevivencia/kaplan_meier_sensibilidade.csv` |
| 3.1 Testes não medem qualidade interna | ▢ | 5.7 e 5.11 |
| 3.2 ArchUnit e a arquitetura de partida | violações sempre 0? ▢ | 5.4 e 5.5 |
| 3.3 Auditoria manual | falsos negativos: ▢ | 5.10 |
| **Nova: sem grupo de controle** | o efeito do passo mistura erosão e crescimento da aplicação | seções 1 e 3; pedir ao papel A para incluir em `ameacas-a-validade.md` |
| **Nova: testes quebram em bloco** | o GLMM subestima a incerteza; por isso a permutação | 2.2 e `simulacao-de-poder.md` |

## 8. Revisão

| Papel | Membro | Revisou? |
|---|---|---|
| B | @DevMiguelDiniz | _pendente_ |
