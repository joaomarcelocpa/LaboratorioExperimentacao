# Simulação de poder com um modo e 10 cadeias (S02, issue #122)

Substitui `docs/s01/simulacao-de-poder.md`, que tratava do desenho antigo (dois modos, H4, número de cadeias por modo a decidir). Código: `analysis/power.py`. Resultados: `results/power/`. Atualizado em 2026-12-03 com as **10 cadeias** das máquinas A, B e C, já corrigidas pelo desvio D6.

## Resumo

- **O número de cadeias já está fixado em 10** pela mudança de escopo (`escopo-da-coleta.md`: prazo e limite do plano Pro). A simulação não escolhe o número de cadeias. Ela responde **qual o poder de H1 com 10 cadeias** e se o teste previsto tem o nível certo.
- **A regressão é rara.** Nas 10 cadeias, só 2 passos em 100 quebraram testes (inc-03 e inc-10, os dois no pedido P2). As 8 regressões que a inc-05 parecia ter eram do auxiliar de papel antigo, e foram corrigidas pela nova medição do D6.
- **Com 10 cadeias e o risco observado, o poder de H1 é de 0,78** (0,61 no pior caso do Holm), abaixo dos 80% usuais. Em 11% das repetições nenhuma das 10 cadeias quebra um teste sequer, e então H1 nem pode ser testada. Para 80% no pior caso do Holm seriam necessárias 15 cadeias.
- **Consequência para o relatório:** H1 não foi significativa (p = 0,20), e isso **não** mostra que não há erosão. O relatório dá a estimativa e diz que o estudo tinha poder limitado para um risco tão pequeno (`relatorio-de-analise.md`, seções 6 e 7).
- **O GLMM previsto para H1 não tem o nível certo.** Com H0 verdadeira, ele rejeita em 43% a 55% das vezes, e não em 5%. O p de H1 (e de H5) vem de uma **permutação dentro da cadeia**, que fica entre 4,1% e 4,6% sob H0. A troca está registrada em `docs/s01/plano-de-analise.md`, seção 3.
- **A estimativa vem de 2 eventos**: é imprecisa. O IC exato de 95% do risco vai de 0,2% a 7,0% por passo. Por isso o resultado é dado em três cenários.

## 1. O que os dados da coleta mostraram

Com as 10 cadeias (A: inc-07, inc-09, inc-04; B: inc-08, inc-02, inc-03, inc-01; C: inc-10, inc-05, inc-06), de P0 a P10, o comportamento da regressão é diferente do que a simulação de S01 supunha:

| | Suposição de S01 | Observado (10 cadeias) |
|---|---|---|
| Tamanho da suíte de regressão | 40 + 6 × passo | **fixo em 30** (os testes da semente) |
| Como os testes falham | cada teste, a cada passo, com uma probabilidade independente | **em salto**: um passo quebra vários de uma vez (2 na inc-10, 1 na inc-03, os dois no P2) |
| Teste quebrado volta a passar? | sim (sorteio novo a cada passo) | **não**: 0 de 25 testes-passo quebrados voltaram a passar |
| Cadeias sem regressão | quase nenhuma | **8 de 10** |

`results/power/parametros_estimados.csv` guarda essas contagens.

## 2. Processo gerador

Para cada cadeia e cada passo de 1 a 10:

1. o passo quebra testes com probabilidade `risco_c = expit(logit(risco) + u_c)`, com `u_c ~ N(0, sd_cadeia)` (as cadeias diferem no risco);
2. se quebra, quebra `1 + Poisson(tamanho − 1)` dos testes que ainda passavam;
3. cada teste quebrado volta a passar no passo seguinte com probabilidade `p_reparo`.

`reg_failed` do passo é o número de testes quebrados naquele momento, de 30.

| Parâmetro | Valor | Origem |
|---|---|---|
| `risco` | 0,02 por passo | 2 eventos em 100 passos |
| `tamanho` | 1,5 teste por evento | média de 1 e 2 |
| `p_reparo` | 0 | 0 de 25 |
| `sd_cadeia` | 0,5 (logit) | **suposição**: 2 eventos não estimam; coberta pela sensibilidade |
| `reg_total` | 30 | suíte fixa |

**H1 neste processo.** Com `p_reparo < 1`, os testes quebrados se acumulam e a proporção que falha cresce com o passo: H1 é verdadeira. **H0** é o mesmo processo com `p_reparo = 1`: o agente quebra testes, mas eles voltam a passar no passo seguinte, e a proporção não tem tendência. É a H0 usada para medir o erro tipo I.

## 3. Testes comparados

Todos testam se "a taxa de regressão cresce com o passo" e são bicaudais:

| Teste | O que é | No pipeline |
|---|---|---|
| `permutacao` | média das inclinações (MQO) por cadeia; p por permutação da ordem dos passos dentro de cada cadeia (999 permutações na simulação; 9.999 no pipeline) | **p de H1 no Holm** (`models.h1_permutacao`) |
| `inclinacao_t` | as mesmas inclinações, com teste t de uma amostra | não usado |
| `gee` | GEE binomial, correlação permutável por cadeia | sensibilidade |
| `glmm` | GLMM binomial, intercepto aleatório por cadeia (Bayes variacional) | tamanho de efeito (odds ratio) |

Uma repetição em que o modelo não é estimável (nenhum teste quebrou em nenhuma cadeia) conta como não rejeição, como no pipeline. O poder é dado com α = 0,05 e com α = 0,05/6 ≈ 0,0083, que é o pior caso do Holm para a família de 6 testes (H1 com o maior p da família).

## 4. Resultados

2.000 repetições por ponto (300 para o GLMM), semente 42. Margem de erro de 95% de uma célula: no máximo ±0,022 (±0,057 no GLMM).

### 4.1 Erro tipo I (H0 verdadeira, 10 cadeias)

O erro tipo I é medido com riscos maiores que o observado, porque com o risco observado quase nenhuma repetição teria um teste quebrado e o teste quase nunca seria estimável.

| Teste | risco 0,067 | risco 0,15 | risco 0,30 |
|---|---|---|---|
| permutação | **0,041** | **0,044** | **0,046** |
| inclinação (t) | 0,024 | 0,044 | 0,052 |
| GEE | 0,152 | 0,124 | 0,104 |
| GLMM | **0,547** | **0,460** | **0,430** |

A permutação fica no nível nominal ou um pouco abaixo. O teste t também, mas é conservador. O GEE rejeita 2 a 3 vezes mais que o devido, e o GLMM, quase 10 vezes. Com o GLMM, um resultado "significativo" de H1 não diria nada.

**H5 tem o mesmo problema.** Numa conferência menor (120 repetições, 10 cadeias, sem efeito do tipo de pedido), o GLMM de `tensiona` rejeitou em 18% (com acúmulo) e em 50% (sem acúmulo). Por isso o p de H5 também passou para permutação (`models.h5_permutacao`). O poder de H5 não foi simulado, porque não há nenhuma estimativa do efeito do tipo de pedido.

### 4.2 Poder do teste de permutação (H1)

Os cenários do risco por passo acompanham o observado: **baixo** é metade dele (0,01), **observado** é 0,02 e **alto** é o dobro (0,04). Todos ficam dentro do IC de 95% do risco.

| | α = 0,05 | | | | | | pior caso do Holm (α/6) | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **cadeias** | 3 | 5 | 8 | **10** | 12 | 15 | 3 | 5 | 8 | **10** | 12 | 15 |
| baixo (0,01) | 0,20 | 0,32 | 0,45 | **0,54** | 0,61 | 0,68 | 0,06 | 0,12 | 0,23 | **0,29** | 0,38 | 0,46 |
| observado (0,02) | 0,36 | 0,54 | 0,70 | **0,78** | 0,84 | 0,91 | 0,16 | 0,30 | 0,50 | **0,61** | 0,70 | 0,81 |
| alto (0,04) | 0,59 | 0,79 | 0,93 | **0,95** | 0,98 | 0,99 | 0,36 | 0,61 | 0,83 | **0,90** | 0,94 | 0,98 |

| Cenário | P(uma cadeia sem regressão em 10 passos) |
|---|---|
| baixo | 0,90 |
| observado | 0,82 |
| alto | 0,66 |

O limite do poder é a raridade do evento: no cenário observado, em 11% das repetições nenhuma das 10 cadeias tem regressão, e o teste não pode rejeitar. Com 10 cadeias, o teste t das inclinações teria poder 0,03 no cenário observado: a permutação aproveita muito melhor a informação do formato em salto.

### 4.3 Sensibilidade (10 cadeias, risco observado, um parâmetro por vez)

| Parâmetro | Valores | Poder da permutação (α = 0,05 / α/6) |
|---|---|---|
| `sd_cadeia` | 0; 0,5; 1,0; 1,5 | 0,76 / 0,57; 0,78 / 0,61; 0,85 / 0,74; 0,91 / 0,84 |
| `tamanho` | 1; 2; 5; 8 testes por evento | 0,77 a 0,80 / 0,59 a 0,62 |
| `p_reparo` | 0; 0,2; 0,5 | 0,78 / 0,61; **0,37 / 0,19**; **0,16 / 0,05** |

O poder não depende de quantos testes quebram por vez. Ele sobe quando as cadeias diferem mais entre si, porque algumas cadeias passam a concentrar as regressões. E cai quando os testes quebrados são consertados nos passos seguintes. Isso é o esperado, porque H1 pergunta justamente se a regressão se acumula.

## 5. Leitura e recomendação

1. **10 cadeias dão 0,78 de poder para H1 com o risco observado** (0,61 no pior caso do Holm). Só no cenário alto (o dobro do observado) o poder passa de 80% no pior caso do Holm. Não havia como aumentar o número de cadeias dentro do prazo e do plano (`escopo-da-coleta.md`).
2. **Como foi relatado H1:** a inclinação média e o p da permutação, quantas cadeias tiveram alguma regressão e este poder. O p acima de 0,05 é lido como "não deu para detectar com 10 cadeias", e não como "não há erosão". O fato de a regressão ser rara (2 eventos em 100 passos) e de não crescer depois do passo 2 é um resultado descritivo.
3. **O p de H1 e de H5 vem da permutação dentro da cadeia**, e não do GLMM. O GLMM continua no pipeline para o odds ratio, com a ressalva de que o intervalo dele é estreito demais.

## 6. Limitações

- **Dois eventos.** Risco, tamanho e reparo vêm de 2 eventos em 100 passos. O IC do risco vai de 0,2% a 7,0%. Os três cenários (1% a 4%) cobrem a maior parte desse intervalo. Se o risco real estiver perto do topo do IC, o poder fica perto de 1.
- **Risco constante ao longo da cadeia** (`inclinacao_risco = 0`). Se o risco cresce com o passo, H1 fica mais fácil de detectar. O parâmetro existe no código, mas não foi variado. Nos dados, os 2 eventos vieram do mesmo pedido (P2), o que sugere que o risco depende mais do pedido que do passo.
- **Só a regressão (H1).** H2 (localidade, duplicação) e H3 (variância de violações) não foram simulados. Nas 10 cadeias, `arch_violations` vale 0 em todos os passos, o que tornou H3 e a parte de violações de H5 não estimáveis.
- **O que a permutação testa.** A H0 é "os passos de uma cadeia são trocáveis". Rejeitá-la diz que a posição do passo importa, e o sinal da estatística (inclinação positiva) diz que a regressão cresce. Sem braço de controle, o teste não separa a erosão causada pelo agente de outros efeitos que crescem com o passo (validade interna, ver o plano de análise).
- **O GLMM de verdade (lme4) não foi testado.** O resultado vale para o `BinomialBayesMixedGLM` do statsmodels usado no pipeline. Um GLMM por máxima verossimilhança com efeito aleatório por passo talvez tivesse nível melhor, mas não existe no ambiente.

## 7. Como reproduzir

```bash
python -m analysis.power                       # todas as máquinas em results/raw; cerca de 7 minutos
python -m analysis.power --dados results/raw/maquina-C/passos.csv   # só uma máquina
```

Arquivos em `results/power/`:

- `parametros_estimados.csv`: contagens usadas para estimar o processo;
- `parametros.txt`: processo usado;
- `poder.csv`: cenário × cadeias × teste × nível;
- `erro_tipo_i.csv`: H0 verdadeira;
- `sensibilidade.csv`: um parâmetro por vez.
