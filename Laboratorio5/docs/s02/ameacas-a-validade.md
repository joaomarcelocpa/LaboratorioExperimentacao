# Ameaças à validade — versão final (S02)

Base: PLANEJAMENTO.pdf, seções 3.10 e 4.1. Issue: #116.

Evolução das ameaças preliminares da S01 (`docs/s01/proposta.md`, seção 9) para uma versão final, com os quatro tipos, a mitigação e o que de fato aconteceu na coleta. Preenchida em 2026-12-03 com as 10 cadeias (`docs/s02/relatorio-de-analise.md`, `docs/s02/validacao-dos-dados.md`). Mudança de desenho que afeta todas as seções: **só o modo incremental foi coletado** (`escopo-da-coleta.md`); onde o texto original falava de dois modos, vale um.

> **Ainda pendente:** a conferência humana da auditoria manual (seção 3.3, desvio D7).

---

## 1. Ameaças à validade de conclusão

Dizem respeito à relação entre os dados e as conclusões estatísticas: erro do tipo I e II, poder e replicabilidade.

### 1.1 Número de cadeias e poder estatístico

**Ameaça:** o número de cadeias pode ser insuficiente para detectar efeitos pequenos com o poder desejado de 80%.

**Mitigação:** simulação de poder (`docs/s02/simulacao-de-poder.md`, `results/power/`), refeita com os dados da coleta. O número de cadeias foi fixado em 10 pelo prazo e pelo limite do plano (`escopo-da-coleta.md`), e não pela simulação.

**O que aconteceu na coleta:**
- Cadeias coletadas: **10 de 10**, todas completas (P0 a P10).
- Poder de H1 com 10 cadeias e o risco observado (2 regressões em 100 passos): **0,78** (0,61 no pior caso do Holm). Em 11% das repetições simuladas nenhuma cadeia teria regressão. Para 80% no pior caso do Holm seriam precisas 15 cadeias.
- **Consequência:** H1 deu p = 0,20, e isso **não** mostra ausência de erosão. O relatório classifica H1 como inconclusiva.

---

### 1.2 Testes instáveis (flaky)

**Ameaça:** um teste que oscila entre passar e falhar no mesmo código contamina a medida de regressão.

**Mitigação:** a suíte roda duas vezes no mesmo código por passo; um passo com resultados divergentes recebe `flaky > 0`.

**O que aconteceu na coleta:**
- Passos com `flaky > 0`: **0 de 110** (0%, abaixo dos 5% esperados).
- Passos excluídos por flaky: nenhum.
- Os únicos testes instáveis do log (20, na inc-03, passo 5) são de uma execução descartada (D4; `results/processed/validacao/testes_instaveis.csv`).

---

### 1.3 Poucos dados em passos avançados

**Ameaça:** cadeias censuradas reduzem a amostra nos passos finais.

**Mitigação:** Kaplan-Meier para o passo da primeira regressão; a análise por passo usa só as cadeias ainda ativas.

**O que aconteceu na coleta:**
- Censura: **0 de 10** cadeias. As 10 chegaram ao passo 10, e `cadeias_ok` vale 10 em todos os passos.
- Passo médio de censura: não se aplica.

---

### 1.4 Testes que quebram em bloco (nova)

**Ameaça:** os testes de regressão não falham de forma independente: um passo quebra 1 ou 2 testes de uma vez, pela mesma causa, e eles continuam quebrados. Modelos que tratam cada teste como uma observação independente (GLMM binomial, GEE) subestimam a incerteza.

**Mitigação:** a simulação mostrou o GLMM rejeitando H0 verdadeira de 43% a 55% das vezes. O p de H1 e de H5 passou a vir de um teste de permutação dentro da cadeia (nível de 4,1% a 4,6% sob H0). A troca foi decidida antes dos dados das máquinas A e B (`docs/s01/plano-de-analise.md`, seção 3).

**Residual:** o odds ratio do GLMM continua no relatório como tamanho de efeito, com a ressalva de que o intervalo dele é estreito demais.

---

## 2. Ameaças à validade interna

Dizem respeito a confundidores que podem explicar o resultado sem ser o tratamento.

### 2.1 Efeito de ordem dos pedidos

**Ameaça:** a posição de um pedido na sequência pode influenciar o resultado, independentemente do conteúdo dele.

**Mitigação:** duas ordens (A e B, no protocolo congelado), com metade das cadeias em cada; a ordem é covariável no GLMM de sensibilidade.

**O que aconteceu na coleta:**
- Cadeias por ordem: **5 na A** (inc-01, 02, 05, 07, 10) e **5 na B** (inc-03, 04, 06, 08, 09), conferido contra o plano de execução (`harness.consolidar`).
- Efeito de ordem: cada ordem teve 1 cadeia com regressão (inc-10, A, 2 testes; inc-03, B, 1 teste), as duas no mesmo pedido (P2). O termo `ordem_b` do GLMM (odds ratio 0,23) vem só da diferença entre 2 e 1 teste quebrado e de um modelo que subestima a incerteza (1.4): **não interpretável**. Não há indício de efeito de ordem.

---

### 2.2 Mudança de versão ou modelo durante a coleta

**Ameaça:** cadeias coletadas com versões ou modelos diferentes não são comparáveis.

**Mitigação:** versão 2.1.238 fixada, com atualização automática desativada; modelo `claude-sonnet-5-5` fixado no comando. Os dois são registrados em cada linha do CSV.

**O que aconteceu na coleta:**
- Versão e modelo em todas as 110 linhas: **2.1.238 e `claude-sonnet-5-5`**. Os 4 `check-env` das máquinas deram "conforme" (`results/metadados.json`).
- Mudança detectada: nenhuma. `analysis.schema.validar` recusaria o CSV se houvesse.

---

### 2.3 Falhas de passo e dados censurados

**Ameaça:** cadeias que terminam cedo por falha do agente não são uma amostra aleatória (viés de sobrevivência).

**Mitigação:** regra uniforme (uma nova tentativa sem feedback; falha dupla censura a cadeia); limite do plano, credencial e infraestrutura não censuram.

**O que aconteceu na coleta:**
- Cadeias censuradas por falha do agente: **0**. Nos dados válidos, 100 de 100 execuções passaram na primeira tentativa.
- As 6 tentativas que falharam no log foram todas de infraestrutura (limite do plano, rede), classificadas por engano como erro do agente. Os casos foram corrigidos e registrados: D2 (inc-06, censura desfeita) e D4 (inc-03, refeita duas vezes). O harness foi corrigido para reconhecer o limite do plano também quando o processo sai com código 1.
- Desvios em `docs/s02/desvios.md`: D1 a D7 (D1 a D6 resumidos em `validacao-dos-dados.md`, seção 6; D7 é da auditoria manual).
- **Residual:** refazer a inc-03 do zero significa que a cadeia que conta é a terceira execução daquela posição do plano. Como o agente não guarda memória entre execuções e a semente é a mesma, isso não deve enviesar o resultado, mas fica registrado.

---

### 2.4 Sem grupo de controle (nova)

**Ameaça:** sem o modo regenerado, o estudo não tem com o que comparar o incremental. "Cresce com o passo" mistura a erosão causada pelo agente com o crescimento natural de uma aplicação que ganha funcionalidades: mais classes, mais LOC, um parser de CSV complexo no P4.

**Mitigação:** a semente da própria cadeia (passo 0) é a linha de base descritiva (`relatorio-de-analise.md`, 2.3), e o texto separa o que é esperado (LOC, número de classes) do que é sinal de erosão (regressão, violações, coesão).

**Residual:** alto para as métricas estruturais. O CCN máximo subiu de 4 para 18,9 e o TCC médio caiu de 0,75 para 0,57 em todas as cadeias, mas sem controle não dá para dizer quanto disso um desenvolvedor humano também produziria com os mesmos pedidos.

---

## 3. Ameaças à validade de construto

Dizem respeito a se as métricas medem o que se pretende medir.

### 3.1 Testes medem comportamento, não qualidade interna

**Ameaça:** os testes verificam se o sistema faz o que os pedidos pedem, e não se o código está bem estruturado.

**Mitigação:** a estrutura é medida à parte (violações das 5 regras, ciclos, localidade, complexidade, duplicação) e pelas métricas de qualidade adicionais (D1: coesão, acoplamento, classes grandes, testes do agente).

**O que aconteceu na coleta:**
- Correlação entre violações e taxa de regressão: **não calculável**, porque as violações foram 0 em todos os passos.
- A ameaça se confirmou na direção prevista: com regressão em só 2 cadeias, a estrutura mudou em todas. O CCN máximo e o WMC máximo saltaram no P4 em todas as cadeias (a classe de importação de CSV virou a mais complexa em 8 de 10), o CBO máximo foi de 10 para 18,3 e as classes com LCOM4 ≥ 2 foram de 1 para 4,5 em média. Nada disso aparece nos testes nem nas regras de arquitetura.

---

### 3.2 As regras de arquitetura assumem que a semente é boa

**Ameaça:** as 5 regras verificam conformidade com o `ARCHITECTURE.md` da semente. Se a semente já tiver decisões ruins, elas não são detectadas. As regras também só pegam o que foi escrito como regra.

**Mitigação:** semente revisada por quem não a escreveu (`docs/s01/revisao-da-semente.md`).

**Resultado da revisão da semente:**
- Violações na semente: **0** (5 regras) e 0 ciclos.
- Avaliação: **aprovada com ressalva**. A estrutura, o contrato e a arquitetura conferem; a reprodução do build e dos testes com Docker ficou para o piloto, e a coleta a cumpriu (a semente passou nos 30 testes de regressão no passo 0 das 10 cadeias).

**O que aconteceu na coleta:**
- **Violações sempre 0** nos 110 passos. H3 e a parte de violações de H5 ficaram não estimáveis.
- As 119 medidas de `arch_violations` registradas no log vieram da **verificação estática** das 5 regras (`fonte_arch_violations = estatica`), e não da execução do `ArquiteturaTest`. A verificação estática foi testada para detectar cada uma das 5 regras (`tests/test_semente_real.py`), mas é uma aproximação. Junto com o fato de as regras serem poucas, isso quer dizer que "0 violações" significa "nenhuma quebra das 5 regras escritas", e não "arquitetura preservada" em sentido amplo.

---

### 3.3 Resultado da auditoria manual

**Ameaça:** falsos negativos das métricas automáticas (problemas introduzidos pelo agente que os testes e as regras não pegaram) subestimam a deterioração real.

**Mitigação:** auditoria manual de cerca de 20 saídas como padrão-ouro (`docs/s02/auditoria-manual.md`).

**O que aconteceu na auditoria:** 20 saídas lidas (`auditoria-manual.md`, seção 4). Regressão: 0 falsos negativos em 19 saídas decididas e 1 inconclusiva (paginação padrão do P2 na inc-08, que a suíte de regressão não pega por rodar com poucos dados). Violação de arquitetura: 0 falsos negativos em 20. Deriva documental: 2 falsos negativos em 20 (recall 0 de 2), porque `doc_drift` conta módulos e não classes nem frases que contradizem o código; o `doc_drift = 0` das cadeias não quer dizer documentação em dia. Não houve falso positivo, porque as métricas não acusaram nada nas 20 saídas.

**Residual:** a leitura foi feita pelo Claude e não por um membro do grupo (desvio D7). Um modelo da mesma família do agente pode ter os mesmos pontos cegos, o que subestima os falsos negativos. Falta a conferência humana (`auditoria-manual.md`, seção 4.4). E só 20 de 100 saídas foram lidas, nenhuma com regressão.

---

### 3.4 O instrumento de medida errou (nova)

**Ameaça:** os testes de aceitação e de regressão foram escritos contra uma implementação de referência e fazem suposições sobre a interface que uma solução correta pode não seguir. Um teste defeituoso conta como regressão o que não é.

**O que aconteceu:**
- No piloto, o agente real expôs três defeitos de teste: a lista vazia tida como invisível (P1), a listagem paginada contada como vazia (P2 e P4) e a limpeza só da primeira página. Todos foram corrigidos antes da tag `protocolo-v1`.
- Na coleta, o auxiliar que coloca a tela no papel de gestor não achava todos os seletores. Na inc-05, isso gerou **8 falsas regressões** do passo 6 ao 10, que sozinhas teriam mudado a leitura de H1. O auxiliar foi corrigido (D3) e os passos foram medidos de novo a partir do bundle, sem chamar o agente (D6).
- `flaky = 0` não pega esse tipo de erro, porque o teste falha sempre do mesmo jeito.

**Mitigação adotada:** antes da análise, toda regressão foi conferida pelo nome do teste e pelo que ele verifica. As 2 regressões que ficaram são testes de API sobre a ordem padrão da listagem, sem relação com a interface.

**Residual:** outros defeitos do mesmo tipo podem ter passado sem ser notados nos testes de aceitação (4 falhas em 380 execuções). A auditoria manual (3.3) é a conferência que falta.

---

### 3.5 Métricas de qualidade adicionais são aproximadas (nova)

**Ameaça:** as métricas do D1 são estáticas e aproximadas: árvore sintática sem resolver tipos, CBO só com tipos do projeto e LCOM4 alto por construção em controladores hexagonais. Elas medem sinais de manutenibilidade, não qualidade em sentido amplo, e os limites (classe grande, classe deus) são convenções deste estudo.

**Mitigação:** a definição e os limites foram fixados antes da coleta (`metricas-de-qualidade-adicionais.md`). A análise reporta distribuições, e não só contagens. A medida foi refeita a partir do bundle da inc-07 e deu idêntica à do harness. As métricas ficam fora da família de Holm.

---

## 4. Ameaças à validade externa

Dizem respeito à generalização dos resultados para outros contextos.

### 4.1 Uma única stack tecnológica

**Ameaça:** o experimento usa Java 21, Spring Boot 3, Maven e PostgreSQL. Os resultados podem não se generalizar para outras linguagens, frameworks ou paradigmas.

**Mitigação:** não se aplica, porque a restrição é parte do desenho. Limitação principal: **os resultados descrevem o comportamento do Claude Code na stack usada e não devem ser generalizados para outras stacks sem replicação.**

---

### 4.2 Um único modelo de linguagem e uma configuração padrão

**Ameaça:** o experimento usa só `claude-sonnet-5-5` em modo padrão (sem CLAUDE.md, subagentes ou servidores MCP). Outros modelos, outros modos ou versões futuras podem se comportar de outro jeito.

**Mitigação:** não se aplica. Limitação: **os resultados descrevem uma versão específica do Claude Code com configuração padrão e não devem ser generalizados para outras ferramentas de IA.**

---

### 4.3 Sistema sintético e pequeno

**Ameaça:** a semente é um sistema simples de tarefas (391 LOC), feito para o estudo. Sistemas reais são maiores, têm mais dívida técnica e requisitos mais complexos.

**Mitigação:** o sistema pequeno é uma escolha deliberada para controlar o estado inicial e tornar a coleta viável. Limitação: **os resultados descrevem a deterioração num sistema pequeno e controlado; sistemas maiores podem ter padrões distintos.** Ao fim de 10 pedidos, as aplicações tinham cerca de 2.000 LOC.

---

### 4.4 Sem CLAUDE.md, subagentes ou MCP

**Ameaça:** usuários avançados podem guiar o agente com CLAUDE.md, subagentes ou MCP. O experimento usa a configuração padrão, o que pode subestimar o desempenho em uso real.

**Mitigação:** a configuração padrão mede o comportamento de base. Limitação e trabalho futuro: **testar se CLAUDE.md ou subagentes reduzem a deterioração.**

---

### 4.5 Dez pedidos (nova)

**Ameaça:** 10 pedidos podem ser poucos para a erosão aparecer. Nos dados, a regressão parou no passo 2, mas as métricas de acoplamento e coesão continuavam piorando no passo 10 (CBO máximo e classes com LCOM4 ≥ 2 subindo nos passos 9 e 10).

**Mitigação:** não se aplica nesta coleta. Limitação: **o resultado vale para sequências de até 10 pedidos**; sequências mais longas são trabalho futuro.

---

## 5. Resumo das ameaças

| Tipo | Ameaça | Mitigação | Residual |
|---|---|---|---|
| Conclusão | Poucas cadeias | Simulação de poder com os dados | Poder 0,78 para H1 (0,61 no pior caso do Holm): H1 inconclusiva |
| Conclusão | Testes instáveis | Suíte rodada duas vezes | Nenhum passo instável nos dados válidos |
| Conclusão | Censura nos passos avançados | Kaplan-Meier | Nenhuma cadeia censurada |
| Conclusão | Testes quebram em bloco (nova) | Permutação dentro da cadeia | Intervalos do GLMM estreitos demais (só tamanho de efeito) |
| Interna | Efeito de ordem | Duas ordens, 5 cadeias em cada | Sem indício de efeito |
| Interna | Mudança de versão ou modelo | Versão e modelo fixados | Nenhuma: confirmado nas 110 linhas |
| Interna | Falhas e censura | Regra uniforme; infraestrutura não censura | inc-03 refeita do zero (D4) |
| Interna | Sem grupo de controle (nova) | Semente como linha de base | Alto para as métricas estruturais |
| Construto | Testes medem comportamento | Métricas estruturais e adicionais | Estrutura piorou sem que os testes acusassem |
| Construto | Regras assumem semente boa | Revisão da semente | 5 regras, por verificação estática; violações sempre 0 |
| Construto | Falsos negativos das métricas | Auditoria manual (lida pelo Claude, D7) | regressão e violação: 0 FN em 20; deriva: 2 FN em 20; falta conferência humana |
| Construto | Instrumento de medida errou (nova) | Conferência pelo nome do teste; nova medição (D6) | Defeitos não notados nos testes de aceitação |
| Construto | Métricas adicionais aproximadas (nova) | Limites fixados antes; distribuições | Fora do Holm; só descritivas |
| Externa | Uma stack | Limitação declarada | Alta |
| Externa | Um modelo e configuração padrão | Limitação declarada | Alta |
| Externa | Sistema sintético e pequeno | Limitação declarada | Média |
| Externa | Sem CLAUDE.md, subagentes ou MCP | Limitação declarada | Média |
| Externa | Dez pedidos (nova) | Limitação declarada | Média: estrutura ainda piorando no passo 10 |
