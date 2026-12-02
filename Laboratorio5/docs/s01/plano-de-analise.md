# Plano de análise (S01)

Base: PLANEJAMENTO.pdf, seções 3.5, 3.6, 3.7 e 3.9. Código: `analysis/`. Tudo roda com `python -m analysis.run --sintetico` (dados sintéticos) ou `python -m analysis.run --entrada <csv> [<csv> ...]` (piloto ou coleta; um CSV por máquina), com o mesmo formato de CSV nos dois casos.

**Desenho com um modo só (atualizado em 2026-12-02, issue #136).** Pela mudança de escopo (`docs/s02/escopo-da-coleta.md`), a coleta tem só o modo **incremental**: 10 cadeias, 5 em cada ordem de pedidos, sem braço regenerado. Consequências para este plano:

- **H4 saiu.** "O incremental degrada mais que o regenerado" não tem como ser testada. Com ela saem o termo `modo:passo` do GLMM e das curvas de crescimento, o log-rank entre modos e a diferença pareada incremental − regenerado.
- **A coluna `mode` continua no CSV**, constante em `incremental`. O pipeline descarta, com aviso, linhas de outro modo (`models.so_incremental`). A cadeia 1 regenerada do piloto não entra.
- **O estudo deixa de ter grupo de controle.** Ele mede a erosão pedido a pedido em uma mesma aplicação; não compara essa erosão com a de outro modo de trabalho. Isso vai para as ameaças à validade (validade interna: sem braço de controle, o efeito do passo também carrega o crescimento natural da aplicação).

## 1. Unidade de análise e desfechos

- **Unidade:** o passo de uma cadeia (`chain_id`, `step`), medido repetidamente de 0 a 10. O passo 0 é a semente (linha-base) e fica fora dos modelos de regressão.
- **Desfecho primário:** taxa de regressão por passo = `reg_failed / reg_total`. Um teste só conta como regressão se falha **nas duas rodadas** da suíte; teste que muda de resultado entre rodadas vai para `flaky`.
- **Desfechos secundários (explicativos, não definem deterioração):** `arch_violations`, `cycles`, `files_touched`, `modules_touched`, `dup_pct`, `max_ccn`, `loc`, `doc_drift`, tokens, turnos, duração e custo. Seguindo o aviso de Goodhart e McNamara do planejamento, não existe índice composto com pesos.
- **Evento de sobrevivência:** primeiro passo ≥ 1 com `reg_failed > 0`. Cadeia sem regressão até o fim, ou encerrada por falha de execução (`status = falha`), é **censurada** no último passo concluído com sucesso.

## 2. Hipóteses e método

| Hipótese | Pergunta | Método | Função |
|---|---|---|---|
| H1 | A proporção de testes de regressão que falham cresce com o passo? | **p:** teste de permutação da inclinação média por cadeia (ordem dos passos embaralhada dentro da cadeia). **Efeito:** GLMM binomial `reg_falhou ~ passo`, intercepto aleatório por cadeia; odds ratio por passo | `models.h1_permutacao`, `models.glmm_regressao` |
| H2 | A localidade da mudança piora com o passo? | Modelo misto de curva de crescimento `desfecho ~ passo` para `files_touched` e `dup_pct`, intercepto e inclinação aleatórios por cadeia; `arch_violations` como exploratório | `models.curva_de_crescimento` |
| H3 | As cadeias divergem mais com o passo? | Variância entre cadeias de `arch_violations` por passo; correlação de Spearman variância × passo | `models.variancia_entre_cadeias` |
| H5 | Pedidos que tensionam a arquitetura produzem mais violações e regressões? | **p:** permutação, dentro da cadeia, do tipo do pedido; estatística = média nos passos que tensionam − média nos que cabem, para os testes que passam a falhar no passo e para as violações novas no passo. **Efeito:** GLMM `reg_falhou ~ passo + tensiona` e modelo misto das violações novas `~ passo + tensiona` | `models.h5_permutacao`, `models.efeito_tipo_de_pedido` |
| ~~H4~~ | ~~O incremental degrada mais que o regenerado no mesmo passo?~~ | Removida com o braço regenerado (ver o início deste documento) | — |

Complementos do plano 3.9:

- **Efeito além do esperado.** A linha de base era o regenerado no mesmo passo. Sem ele, a linha de base passa a ser **a semente da própria cadeia** (passo 0, o mesmo código em todas as cadeias): para cada cadeia, passo *n* ≥ 1 e métrica, `delta = valor no passo n − valor no passo 0`. Por passo e métrica, o pipeline mostra o número de cadeias, a média e a mediana do delta, o IC 95% da média (t de Student) e a fração de cadeias acima da semente (`alem-da-semente/alem_da_semente.csv`, `figures/alem_da_semente.png`). Métricas: taxa de regressão, `arch_violations`, `cycles`, `max_ccn`, `dup_pct`, `loc` e `doc_drift`. `files_touched` e `modules_touched` ficam de fora porque medem o diff do passo, e o diff do passo 0 é a importação da semente inteira. A taxa de regressão da semente é 0 por construção (a suíte passa na semente), então o delta dela é a própria taxa. **Esta análise é descritiva e fica fora da família de Holm.** Ela não separa "erosão" de "crescimento esperado da aplicação" (mais LOC é esperado quando se acrescentam funcionalidades); por isso o texto do relatório deve ler o delta de `loc` como contexto, não como deterioração.
- **Livro de códigos** das decisões do Claude Code (2 avaliadores, kappa de Cohen): responsabilidade do papel A, fora deste pipeline.

## 3. Detalhes dos modelos

**Por que H1 e H5 usam permutação (decidido em 2026-12-02, issue #122, antes dos dados das máquinas A e B).** A simulação de poder (`docs/s02/simulacao-de-poder.md`) gerou dados com o comportamento observado na coleta: a suíte de regressão é fixa (30 testes), os testes quebram em bloco (2 e 8 de uma vez, nos dados da época; o bloco de 8 da inc-05 depois se mostrou erro do auxiliar de papel, desvio D6) e continuam quebrados. Com H0 verdadeira (testes quebram e voltam a passar, sem tendência), o GLMM rejeitou H0 em cerca de 70% das vezes, o GLMM com efeito aleatório por passo em cerca de 85% e o GEE em 12% a 16%, quando o certo seria 5%. Os modelos tratam como independentes testes que quebram juntos, pela mesma causa. O GLMM de H5 rejeitou entre 18% e 50%. O teste de permutação dentro da cadeia ficou entre 4% e 5%. Por isso **o p de H1 e de H5 na família de Holm vem da permutação**, e os modelos ficam para estimar o tamanho do efeito. A hipótese de cada teste não mudou, só o método do p. A troca foi decidida pelo comportamento dos testes sob H0 simulada, e não pelo resultado de algum teste nos dados reais.

**Permutação (H1).** Para cada cadeia, a inclinação de MQO da taxa de regressão (%) contra o passo; a estatística é a média das inclinações, cada cadeia com o mesmo peso. As permutações (9.999) embaralham a ordem dos passos dentro de cada cadeia. H0: os passos de uma cadeia são trocáveis, ou seja, a taxa não depende da posição do passo. Bicaudal. Funciona até com uma cadeia só.

**Permutação (H5).** Para cada passo, o quanto ele piorou: testes que passam a falhar (`reg_failed` − passo anterior) e violações novas (`arch_violations` − passo anterior). Estatística: média nos passos que tensionam − média nos que cabem. As permutações embaralham o tipo dentro de cada cadeia. **Limitação:** supõe que o risco de piorar não tem tendência ao longo da cadeia; nas duas ordens, os pedidos que tensionam ficam mais para o fim, então uma tendência forte confundiria tipo e posição.

**GLMM (H1, H5), para o tamanho do efeito.** Os dados entram expandidos: uma linha por teste de regressão executado, com `y = 1` se falhou. Efeito aleatório: intercepto por `chain_id`. O statsmodels não tem GLMM por máxima verossimilhança; usamos `BinomialBayesMixedGLM` (aproximação variacional). Os "IC 95%" que ele dá são intervalos de credibilidade aproximados e tendem a ser estreitos, então toda análise também roda um **GEE binomial com correlação permutável** (erros robustos) como sensibilidade (`glmm_sensibilidade.csv`). Se os dois discordarem em sinal ou em significância, vale o mais conservador e a divergência vai para as ameaças à validade. Se um dia houver R no ambiente, `lme4::glmer` é a conferência externa. A sensibilidade com covariáveis (`glmm_covariaveis.csv`) acrescenta `agent_ran_tests` e a ordem dos pedidos (A ou B).

**Curva de crescimento (H2).** `desfecho ~ passo`, inclinação aleatória por cadeia (`re_formula = ~passo`). Com poucas cadeias o ajuste pode não convergir; o código cai para intercepto aleatório e registra o que foi usado na coluna `efeitos_aleatorios`. Para `files_touched` o passo 0 sai do ajuste (o diff do passo 0 é a semente inteira).

**Kaplan-Meier.** Uma curva só: probabilidade de a cadeia chegar ao passo *n* sem nenhuma regressão, com IC de Greenwood (log-log), implementado em `analysis/survival.py` e conferido contra o exemplo clássico de Freireich nos testes. Sem segundo modo não há log-rank; a curva é descritiva. A sensibilidade (`kaplan_meier_sensibilidade.csv`) repete a curva tratando a cadeia que terminou por falha de execução como censura (principal), como evento (pior caso) ou excluída. A função `log_rank` continua no código porque a simulação de poder antiga a usa.

**Modelo não estimável.** Um modelo que não pode ser ajustado com os dados disponíveis não derruba o pipeline. Isso acontece com o desfecho sem variação (nenhuma regressão, ou `arch_violations` igual a 0 em todos os passos) ou com uma cadeia só (o piloto). A tabela do modelo sai com a linha `(não estimável)` e o motivo, o diagnóstico registra o fato e o teste fica na família de Holm com p vazio. Se o GLMM falhar e o GEE não, o GEE vira o modelo principal (plano B, coluna `modelo` de `glmm.csv`).

## 4. Comparações múltiplas (Holm)

**Família confirmatória, declarada antes da análise dos dados da coleta.** A família veio das hipóteses que sobraram (H1, H2, H3, H5), tirando da família antiga os testes de H4 e a diferença pareada. Nenhum teste foi acrescentado ou retirado por causa de resultado. São 6 testes:

| # | Hipótese | Teste | Termo |
|---|---|---|---|
| 1 | H1 | permutação dentro da cadeia | inclinação média da taxa de regressão com o passo |
| 2 | H2 | curva de crescimento de `files_touched` | inclinação do passo |
| 3 | H2 | curva de crescimento de `dup_pct` | inclinação do passo |
| 4 | H3 | variância de `arch_violations` entre cadeias × passo | ρ de Spearman |
| 5 | H5 | permutação dentro da cadeia | testes que passam a falhar: tensiona − cabe |
| 6 | H5 | permutação dentro da cadeia | violações novas: tensiona − cabe |

O Holm é aplicado aos 6 juntos (`models.holm`), e o relatório mostra `p` e `p_holm` lado a lado (`testes_holm.csv`). Alfa = 0,05. **Teste não estimável continua contando na família** (entra no ajuste como p = 1 e sai com `p_holm` vazio): a família não encolhe depois de ver os dados, o que mantém o ajuste conservador. Ficam fora da família, como exploratórios: a curva de `arch_violations`, as sensibilidades (GEE, covariáveis, tratamento da falha no Kaplan-Meier), o efeito além da semente e as métricas de qualidade adicionais (D1 em `docs/s02/desvios.md`). Tamanho de efeito acompanha todo p: inclinação em pontos percentuais por passo e odds ratio do GLMM (H1), coeficiente (modelos mistos), ρ (H3), diferença média e odds ratio (H5).

**Mudança na família depois da primeira versão (2026-12-02, #122):** os testes 1, 5 e 6 trocaram o método do p, de GLMM/modelo misto para permutação, pelo motivo da seção 3. A família continua com as mesmas 6 perguntas.

**Registro de quando a família foi fixada.** Em 2026-12-02, com só a máquina C coletada (3 de 10 cadeias). Esses dados foram usados apenas para conferir que o pipeline roda até o fim (a issue #136 pede isso). Não foram usados para escolher testes. Nesses dados `arch_violations` vale 0 em todos os passos, então os testes 4 e 6 já sairiam não estimáveis; mesmo assim eles ficam na família, como manda a regra acima. Esses dados também calibraram a simulação de poder (risco de quebrar testes por passo, quantos quebram de uma vez, se voltam a passar), que motivou a troca de método da H1 e da H5.

## 5. Validação dos dados antes de analisar

`analysis/schema.py::validar` roda antes de qualquer modelo e recusa o CSV se houver coluna fora do esquema ou da ordem, domínio inválido, contagem negativa, `reg_failed > reg_total`, passo repetido, cadeia não contígua, linhas depois de uma falha, ou `tool_version`/`model_id` mudando durante a coleta (desvio de protocolo). Detalhes em `esquema-de-dados.md`.

## 6. Decisões que o plano deixa para depois do piloto

- Com uma cadeia só (o piloto), nenhum modelo misto é estimável: o piloto serve para estimar parâmetros e conferir o pipeline, não para concluir.
- O poder com um modo e 10 cadeias (issue #122): com as máquinas A e C (após o D6), o poder de H1 é 0,71 (0,51 no pior caso do Holm), porque a regressão é rara (1 evento em 60 passos). Ver `docs/s02/simulacao-de-poder.md`; refazer quando a máquina B subir os dados.
- Tratamento de outliers e dos dados censurados na S02, registrados como desvio se mudarem o protocolo.

## 7. Suposições que viram risco

| Suposição | Risco | Como o pipeline reage |
|---|---|---|
| Os testes de uma mesma cadeia são independentes dado o efeito da cadeia | **Falsa nos dados:** testes do mesmo passo falham juntos (mesma causa) e o GLMM subestima muito a variância | O p de H1 e H5 vem da permutação dentro da cadeia; GLMM e GEE só para o tamanho do efeito |
| Passo ≥ 1 sem falha de execução | Cadeias censuradas cedo reduzem o poder | Falha entra como censura no KM; passos faltantes saem dos modelos mistos |
| O desfecho varia entre passos e cadeias | Desfecho constante (ex.: `arch_violations` = 0 sempre) torna o modelo não estimável | O teste sai "não estimável" com o motivo e continua contando no Holm; a descritiva mostra o valor constante |
| Sem braço de controle, o passo mede erosão | O efeito do passo mistura erosão e crescimento esperado da aplicação | Efeito além da semente como contexto; ameaça à validade interna declarada |
| `flaky` perto de zero | Teste instável vira ruído no desfecho | Critério do piloto exige `flaky = 0`; qualquer valor > 0 é investigado |
