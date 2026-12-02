# Simulação de poder com um modo e 10 cadeias (S02, issue #122)

Substitui `docs/s01/simulacao-de-poder.md`, que tratava do desenho antigo (dois modos, H4, número de cadeias por modo a decidir). Código: `analysis/power.py`. Resultados: `results/power/`. Atualizado em 2026-12-02 com os dados das máquinas A e C, já corrigidos pelo desvio D6.

## Resumo

- **O número de cadeias já está fixado em 10** pela mudança de escopo (`escopo-da-coleta.md`: prazo e limite do plano Pro). A simulação não escolhe o número de cadeias. Ela responde **qual o poder de H1 com 10 cadeias** e se o teste previsto tem o nível certo.
- **A regressão é rara.** Nas 6 cadeias das máquinas A e C, só 1 passo em 60 quebrou testes (inc-10, P2, 2 testes). As 8 regressões que a inc-05 parecia ter eram do auxiliar de papel antigo, e foram corrigidas pela nova medição do D6.
- **Com 10 cadeias e o risco observado, o poder de H1 é de 0,71** (0,51 no pior caso do Holm), abaixo dos 80% usuais. Em 16% das repetições nenhuma das 10 cadeias quebra um teste sequer, e então H1 nem pode ser testada. Para 80% no pior caso do Holm seriam necessárias mais de 15 cadeias, o que o prazo e o plano não permitem.
- **Consequência para o relatório:** se H1 não for significativa, isso **não** mostra que não há erosão. O relatório deve dar a estimativa com o intervalo e dizer que o estudo tinha poder baixo para um risco tão pequeno.
- **O GLMM previsto para H1 não tem o nível certo.** Com H0 verdadeira, ele rejeita em 52% a 57% das vezes, e não em 5%. O p de H1 (e de H5) vem de uma **permutação dentro da cadeia**, que fica entre 4,4% e 5,1% sob H0. A troca está registrada em `docs/s01/plano-de-analise.md`, seção 3.
- **A estimativa vem de 1 evento**: é muito imprecisa. O IC exato de 95% do risco vai de 0,04% a 8,9% por passo. Por isso o resultado é dado em três cenários. Os números serão refeitos quando a máquina B subir os dados.

## 1. O que os dados da coleta mostraram

Com as cadeias das máquinas A (inc-07, inc-09, inc-04) e C (inc-10, inc-05, inc-06), de P0 a P10, o comportamento da regressão é diferente do que a simulação de S01 supunha:

| | Suposição de S01 | Observado (máquinas A e C) |
|---|---|---|
| Tamanho da suíte de regressão | 40 + 6 × passo | **fixo em 30** (os testes da semente) |
| Como os testes falham | cada teste, a cada passo, com uma probabilidade independente | **em salto**: um passo quebra vários de uma vez (2 na inc-10, no P2) |
| Teste quebrado volta a passar? | sim (sorteio novo a cada passo) | **não**: 0 de 16 testes-passo quebrados voltaram a passar |
| Cadeias sem regressão | quase nenhuma | **5 de 6** |

`results/power/parametros_estimados.csv` guarda essas contagens.

## 2. Processo gerador

Para cada cadeia e cada passo de 1 a 10:

1. o passo quebra testes com probabilidade `risco_c = expit(logit(risco) + u_c)`, com `u_c ~ N(0, sd_cadeia)` (as cadeias diferem no risco);
2. se quebra, quebra `1 + Poisson(tamanho − 1)` dos testes que ainda passavam;
3. cada teste quebrado volta a passar no passo seguinte com probabilidade `p_reparo`.

`reg_failed` do passo é o número de testes quebrados naquele momento, de 30.

| Parâmetro | Valor | Origem |
|---|---|---|
| `risco` | 0,017 por passo | 1 evento em 60 passos (máquinas A e C) |
| `tamanho` | 2 testes por evento | o único evento (inc-10, P2) |
| `p_reparo` | 0 | 0 de 16 |
| `sd_cadeia` | 0,5 (logit) | **suposição**: 6 cadeias com 1 evento não estimam; coberta pela sensibilidade |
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
| permutação | **0,044** | **0,051** | **0,047** |
| inclinação (t) | 0,027 | 0,046 | 0,043 |
| GEE | 0,158 | 0,118 | 0,098 |
| GLMM | **0,567** | **0,517** | **0,553** |

A permutação fica no nível nominal. O teste t fica no nível ou abaixo dele (conservador). O GEE rejeita 2 a 3 vezes mais que o devido, e o GLMM, mais de 10 vezes. Com o GLMM, um resultado "significativo" de H1 não diria nada.

**H5 tem o mesmo problema.** Numa conferência menor (120 repetições, 10 cadeias, sem efeito do tipo de pedido), o GLMM de `tensiona` rejeitou em 18% (com acúmulo) e em 50% (sem acúmulo). Por isso o p de H5 também passou para permutação (`models.h5_permutacao`). O poder de H5 não foi simulado, porque não há nenhuma estimativa do efeito do tipo de pedido.

### 4.2 Poder do teste de permutação (H1)

Os cenários do risco por passo acompanham o observado: **baixo** é metade dele (0,008), **observado** é 0,017 e **alto** é o dobro (0,033). Todos ficam dentro do IC de 95% do risco.

| | α = 0,05 | | | | | | pior caso do Holm (α/6) | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **cadeias** | 3 | 5 | 8 | **10** | 12 | 15 | 3 | 5 | 8 | **10** | 12 | 15 |
| baixo (0,008) | 0,17 | 0,27 | 0,38 | **0,46** | 0,55 | 0,62 | 0,05 | 0,11 | 0,17 | **0,24** | 0,30 | 0,39 |
| observado (0,017) | 0,31 | 0,47 | 0,64 | **0,71** | 0,79 | 0,86 | 0,12 | 0,24 | 0,41 | **0,51** | 0,60 | 0,72 |
| alto (0,033) | 0,53 | 0,71 | 0,87 | **0,92** | 0,96 | 0,98 | 0,30 | 0,52 | 0,74 | **0,84** | 0,91 | 0,94 |

| Cenário | P(uma cadeia sem regressão em 10 passos) |
|---|---|
| baixo | 0,92 |
| observado | 0,85 |
| alto | 0,71 |

O limite do poder é a raridade do evento: no cenário observado, em 16% das repetições nenhuma das 10 cadeias tem regressão, e o teste não pode rejeitar. Com 10 cadeias, o teste t das inclinações teria poder 0,02 no cenário observado: a permutação aproveita muito melhor a informação do formato em salto.

### 4.3 Sensibilidade (10 cadeias, risco observado, um parâmetro por vez)

| Parâmetro | Valores | Poder da permutação (α = 0,05 / α/6) |
|---|---|---|
| `sd_cadeia` | 0; 0,5; 1,0; 1,5 | 0,68 / 0,47; 0,71 / 0,51; 0,82 / 0,67; 0,90 / 0,80 |
| `tamanho` | 1; 2; 5; 8 testes por evento | 0,71 a 0,73 / 0,51 em todos |
| `p_reparo` | 0; 0,2; 0,5 | 0,71 / 0,51; **0,34 / 0,17**; **0,16 / 0,05** |

O poder não depende de quantos testes quebram por vez. Ele sobe quando as cadeias diferem mais entre si, porque algumas cadeias passam a concentrar as regressões. E cai quando os testes quebrados são consertados nos passos seguintes. Isso é o esperado, porque H1 pergunta justamente se a regressão se acumula.

## 5. Leitura e recomendação

1. **10 cadeias não bastam para 80% de poder em H1 com o risco observado.** O poder é de 0,71, ou 0,51 no pior caso do Holm. Só no cenário alto (o dobro do observado) passa de 80% no pior caso do Holm. Não há como aumentar o número de cadeias dentro do prazo e do plano (`escopo-da-coleta.md`).
2. **Como relatar H1:** dar a inclinação média e o p da permutação, dizer quantas cadeias tiveram alguma regressão e citar este poder. Um p acima de 0,05 deve ser lido como "não deu para detectar com 10 cadeias", e não como "não há erosão". O fato de a regressão ser rara (1 evento em 60 passos até aqui) é, por si só, um resultado descritivo a relatar.
3. **O p de H1 e de H5 vem da permutação dentro da cadeia**, e não do GLMM. O GLMM continua no pipeline para o odds ratio, com a ressalva de que o intervalo dele é estreito demais.
4. **Refazer a simulação quando a máquina B subir os dados**:

   ```bash
   python -m analysis.power
   ```

   Por padrão o comando lê todos os `results/raw/maquina-*/passos.csv`. Com 10 cadeias o risco fica mais preciso, mas continuará vindo de poucos eventos.

## 6. Limitações

- **Um evento.** Risco, tamanho e reparo vêm de 1 evento em 60 passos. O IC do risco vai de 0,04% a 8,9%. Os três cenários (0,8% a 3,3%) cobrem só a parte de baixo desse intervalo. Se o risco real estiver perto do topo do IC, o poder fica perto de 1 (ver a versão anterior desta simulação, com risco 0,067).
- **Risco constante ao longo da cadeia** (`inclinacao_risco = 0`). Se o risco cresce com o passo, H1 fica mais fácil de detectar. O parâmetro existe no código, mas não foi variado.
- **Só a regressão (H1).** H2 (localidade, duplicação) e H3 (variância de violações) não foram simulados. Nas máquinas A e C, `arch_violations` vale 0 em todos os passos, o que tornaria H3 e a parte de violações de H5 não estimáveis.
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
