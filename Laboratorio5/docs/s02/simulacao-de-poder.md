# Simulação de poder com um modo e 10 cadeias (S02, issue #122)

Substitui `docs/s01/simulacao-de-poder.md`, que tratava do desenho antigo (dois modos, H4, número de cadeias por modo a decidir). Código: `analysis/power.py`. Resultados: `results/power/`. Atualizado em 2026-12-02.

## Resumo

- **O número de cadeias já está fixado em 10** pela mudança de escopo (`escopo-da-coleta.md`: prazo e limite do plano Pro). A simulação não escolhe o número de cadeias; ela responde **qual o poder de H1 com 10 cadeias** e se o teste previsto tem o nível certo.
- **O GLMM previsto para H1 não tem o nível certo.** Com H0 verdadeira, ele rejeita em cerca de **69%** das vezes, e não em 5%. Os testes de regressão quebram em bloco (vários de uma vez, pela mesma causa) e o GLMM os trata como independentes. O GEE de sensibilidade também infla (10% a 16%).
- **Teste adotado para o p de H1 (e de H5): permutação dentro da cadeia.** Ele fica entre 4,4% e 5,0% sob H0 e, com 10 cadeias e o risco observado, tem **poder de 1,00** (0,99 no pior caso do Holm). Mesmo com um risco 2 vezes menor que o observado, o poder é 0,90 (0,79 no pior caso do Holm). A troca está registrada em `docs/s01/plano-de-analise.md`, seção 3.
- **A estimativa vem de 3 cadeias (máquina C)**: é imprecisa. O risco observado (2 eventos em 30 passos) tem IC exato de 95% de 0,8% a 22%. Por isso o resultado é dado numa faixa de cenários.

## 1. O que os dados da coleta mostraram

Com a coleta da máquina C (cadeias inc-10, inc-05 e inc-06, P0 a P10), o comportamento da regressão é diferente do que a simulação de S01 supunha:

| | Suposição de S01 | Observado (máquina C) |
|---|---|---|
| Tamanho da suíte de regressão | 40 + 6 × passo | **fixo em 30** (os testes da semente) |
| Como os testes falham | cada teste, a cada passo, com uma probabilidade independente | **em salto**: um passo quebra vários de uma vez (2 na inc-10, no P2; 8 na inc-05, no P6) |
| Teste quebrado volta a passar? | sim (sorteio novo a cada passo) | **não**: 0 de 48 testes-passo quebrados voltaram a passar |
| Cadeias sem regressão | quase nenhuma | 1 de 3 (inc-06) |

`results/power/parametros_estimados.csv` guarda essas contagens.

## 2. Processo gerador

Para cada cadeia e cada passo 1 a 10:

1. o passo quebra testes com probabilidade `risco_c = expit(logit(risco) + u_c)`, com `u_c ~ N(0, sd_cadeia)` (cadeias diferem no risco);
2. se quebra, quebra `1 + Poisson(tamanho − 1)` dos testes que ainda passavam;
3. cada teste quebrado volta a passar no passo seguinte com probabilidade `p_reparo`.

`reg_failed` do passo é o número de testes quebrados naquele momento, de 30.

| Parâmetro | Valor | Origem |
|---|---|---|
| `risco` | 0,067 por passo | 2 eventos em 30 passos (máquina C) |
| `tamanho` | 5 testes por evento | média de 2 e 8 (máquina C) |
| `p_reparo` | 0 | 0 de 48 (máquina C) |
| `sd_cadeia` | 0,5 (logit) | **suposição**: 3 cadeias não estimam; coberta pela sensibilidade |
| `reg_total` | 30 | máquina C |

**H1 neste processo.** Com `p_reparo < 1`, os testes quebrados se acumulam e a proporção que falha cresce com o passo: H1 é verdadeira. **H0** é o mesmo processo com `p_reparo = 1`: o agente quebra testes, mas eles voltam a passar no passo seguinte, e a proporção não tem tendência. É a H0 usada para medir o erro tipo I.

## 3. Testes comparados

Todos para "a taxa de regressão cresce com o passo", bicaudais:

| Teste | O que é | No pipeline |
|---|---|---|
| `permutacao` | média das inclinações (MQO) por cadeia; p por permutação da ordem dos passos dentro de cada cadeia (999 permutações na simulação; 9.999 no pipeline) | **p de H1 no Holm** (`models.h1_permutacao`) |
| `inclinacao_t` | as mesmas inclinações, com teste t de uma amostra | não usado |
| `gee` | GEE binomial, correlação permutável por cadeia | sensibilidade |
| `glmm` | GLMM binomial, intercepto aleatório por cadeia (Bayes variacional) | tamanho de efeito (odds ratio) |

Repetição em que o modelo não é estimável (nenhum teste quebrou em nenhuma cadeia) conta como não rejeição, como no pipeline. O poder é dado com α = 0,05 e com α = 0,05/6 ≈ 0,0083, que é o pior caso do Holm para a família de 6 testes (H1 com o maior p da família).

## 4. Resultados

2.000 repetições por ponto (300 para o GLMM), semente 42. Margem de erro de 95% de uma célula: no máximo ±0,022 (±0,057 no GLMM).

### 4.1 Erro tipo I (H0 verdadeira, 10 cadeias)

| Teste | risco 0,067 | risco 0,15 | risco 0,30 |
|---|---|---|---|
| permutação | **0,047** | **0,044** | **0,050** |
| inclinação (t) | 0,022 | 0,044 | 0,052 |
| GEE | 0,158 | 0,103 | 0,095 |
| GLMM | **0,687** | **0,683** | **0,647** |

A permutação fica no nível nominal; o teste t fica no nível ou abaixo dele (conservador). O GEE rejeita de 2 a 3 vezes mais que o devido, e o GLMM, mais de 10 vezes. Com o GLMM, um resultado "significativo" de H1 não diria nada.

**H5 tem o mesmo problema.** Numa conferência menor (120 repetições, 10 cadeias, sem efeito do tipo de pedido), o GLMM de `tensiona` rejeitou em 18% (com acúmulo) e em 50% (sem acúmulo). Por isso o p de H5 também passou para permutação (`models.h5_permutacao`). O poder de H5 não foi simulado, porque não há nenhuma estimativa do efeito do tipo de pedido.

### 4.2 Poder do teste de permutação (H1)

Cenários do risco por passo: **baixo** 0,03 (cerca de metade do observado), **observado** 0,067 e **alto** 0,15. Na última linha, a chance de uma cadeia passar os 10 passos sem nenhuma regressão.

| | α = 0,05 | | | | | | pior caso do Holm (α/6) | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **cadeias** | 3 | 5 | 8 | **10** | 12 | 15 | 3 | 5 | 8 | **10** | 12 | 15 |
| baixo (0,03) | 0,48 | 0,68 | 0,84 | **0,90** | 0,94 | 0,98 | 0,24 | 0,45 | 0,68 | **0,79** | 0,88 | 0,93 |
| observado (0,067) | 0,78 | 0,93 | 0,99 | **1,00** | 0,99 | 1,00 | 0,59 | 0,83 | 0,96 | **0,99** | 0,99 | 1,00 |
| alto (0,15) | 0,97 | 1,00 | 1,00 | **1,00** | 1,00 | 1,00 | 0,92 | 0,99 | 1,00 | **1,00** | 1,00 | 1,00 |

| Cenário | P(cadeia sem regressão em 10 passos) |
|---|---|
| baixo | 0,74 |
| observado | 0,50 |
| alto | 0,20 |

Com 10 cadeias, o teste t das inclinações teria poder 0,52 no cenário observado (0,08 no pior caso do Holm): a permutação aproveita muito melhor a informação do formato em salto.

### 4.3 Sensibilidade (10 cadeias, risco observado, um parâmetro por vez)

| Parâmetro | Valores | Poder da permutação (α = 0,05 / α/6) |
|---|---|---|
| `sd_cadeia` | 0; 0,5; 1,0; 1,5 | 1,00 / 0,99 em todos |
| `tamanho` | 1; 2; 5; 8 testes por evento | 0,99 a 1,00 / 0,99 em todos |
| `p_reparo` | 0; 0,2; 0,5 | 1,00 / 0,99; **0,62 / 0,45**; **0,23 / 0,10** |

O poder não depende de quanto as cadeias diferem entre si nem de quantos testes quebram por vez. Depende de os testes quebrados **continuarem quebrados**: se o agente conserta parte deles nos passos seguintes, a tendência some e o poder cai. Isso é o esperado, porque H1 pergunta justamente se a regressão se acumula.

## 5. Leitura e recomendação

1. **10 cadeias bastam para H1** em toda a faixa plausível do risco (a partir de cerca de metade do observado), **desde que os testes quebrados não sejam consertados com frequência**. No cenário observado, 5 cadeias já dariam 0,83 no pior caso do Holm. Não há motivo estatístico para pedir mais cadeias.
2. **O p de H1 e de H5 vem da permutação dentro da cadeia**, e não do GLMM. O GLMM continua no pipeline para o odds ratio, com a ressalva de que o intervalo dele é estreito demais.
3. **Atualizar a simulação quando as máquinas A e B subirem os dados**:

   ```bash
   python -m analysis.power --dados results/raw/maquina-*/passos.csv
   ```

   Com 10 cadeias, o risco, o tamanho e o reparo ficam bem mais precisos; o `sd_cadeia` também pode ser conferido.
4. **Custo:** as 10 cadeias custam cerca de US$ 80 a 100 em equivalente de token (`escopo-da-coleta.md`). Na máquina C, as 3 cadeias rodaram em uma noite. Não há folga no plano para mais cadeias, e a simulação mostra que elas não seriam necessárias para H1.

## 6. Limitações

- **Três cadeias.** Risco, tamanho e reparo vêm de 2 eventos. O IC do risco vai de 0,8% a 22%; a tabela 4.2 cobre de 3% a 15%. Abaixo de 3% por passo, a maioria das cadeias não teria nenhuma regressão e o poder cairia rápido.
- **Risco constante ao longo da cadeia** (`inclinacao_risco = 0`). Se o risco cresce com o passo, H1 fica mais fácil de detectar; o parâmetro existe no código, mas não foi variado.
- **Só a regressão (H1).** H2 (localidade, duplicação) e H3 (variância de violações) não foram simulados. Na máquina C, `arch_violations` vale 0 em todos os passos, o que tornaria H3 e a parte de violações de H5 não estimáveis.
- **O que a permutação testa.** A H0 é "os passos de uma cadeia são trocáveis". Rejeitá-la diz que a posição do passo importa; o sinal da estatística (inclinação positiva) diz que a regressão cresce. Sem braço de controle, o teste não separa a erosão causada pelo agente de outros efeitos que crescem com o passo (validade interna, ver o plano de análise).
- **O GLMM de verdade (lme4) não foi testado.** O resultado vale para o `BinomialBayesMixedGLM` do statsmodels usado no pipeline. Um GLMM por máxima verossimilhança com efeito aleatório por passo talvez tivesse nível melhor, mas não existe no ambiente.

## 7. Como reproduzir

```bash
python -m analysis.power                       # parâmetros da máquina C; cerca de 8 minutos
python -m analysis.power --dados results/raw/maquina-A/passos.csv results/raw/maquina-B/passos.csv results/raw/maquina-C/passos.csv
```

Arquivos em `results/power/`:

- `parametros_estimados.csv`: contagens usadas para estimar o processo;
- `parametros.txt`: processo usado;
- `poder.csv`: cenário × cadeias × teste × nível;
- `erro_tipo_i.csv`: H0 verdadeira;
- `sensibilidade.csv`: um parâmetro por vez.
