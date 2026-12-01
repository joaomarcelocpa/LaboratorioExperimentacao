# Alterações do experimento em relação ao planejamento

Levantamento do papel B (@DevMiguelDiniz), em 2026-12-01, para atualizar o `PLANEJAMENTO.pdf` e os documentos do grupo. Cada item diz o que estava planejado, o que passou a valer, o motivo e onde atualizar. As seções do PDF são as citadas nas issues (3.2, 3.4, 3.5, 3.9, 3.12, 4.1); confira a numeração no PDF.

**Status:** as mudanças 1 e 2 são decisões do papel B ainda **a confirmar com A e C**. As demais são fatos do que foi construído e medido.

## 1. Desenho: só o modo incremental (mudança principal)

| | Planejado | Agora |
|---|---|---|
| Fator manipulado | modo incremental × regenerado | **só incremental** |
| Natureza | experimento controlado, regenerado como braço de controle | estudo da erosão pedido a pedido em uma mesma aplicação, sem braço de controle |

- **Motivo:** o regenerado era um extra e foge da ideia inicial (medir a sequência de pedidos). Também é o modo caro: no piloto, o passo 2 custou cerca de 3 vezes o do incremental (US$ 2,11 contra 0,71), e o passo 3, US$ 2,37 contra 1,10. Com 2 dias e plano Pro, os dois modos não cabem.
- **Consequências para o texto e a análise:**
  - H4 ("o incremental degrada mais que o regenerado no mesmo passo") perde o sentido e precisa ser removida ou reformulada.
  - O "efeito além do esperado" era a diferença incremental − regenerado no mesmo passo, com o regenerado como linha de base. Sem ele, a linha de base precisa ser redefinida (por exemplo, o estado da semente no passo 0) ou o conceito sai.
  - O termo `modo:passo` do GLMM, a análise pareada por `chain_id` (cadeia *i* incremental × cadeia *i* regenerada), o Kaplan-Meier e o log-rank comparando modos deixam de existir. Ficam H1, H2, H3 e H5.
  - A coluna `mode` do CSV continua, constante em `incremental`.
- **Onde atualizar:** `docs/s01/proposta.md` (linhas sobre o desenho, o braço regenerado, H4 e o controle), `docs/s01/plano-de-analise.md` (H4, efeito além do esperado, pareamento), `docs/s02/relatorio-de-analise.md` (seções 2.1 e 5.6, a linha do modo regenerado e o termo do GLMM), `docs/s02/ameacas-a-validade.md`, `docs/s02/auditoria-manual.md` e `docs/s02/codificacao-decisoes.md` (comparações incremental × regenerado), `docs/s01/esquema-de-dados.md` (`mode` e `request_id`).

## 2. Número de cadeias e execuções

| | Planejado (4.1) | Agora |
|---|---|---|
| Cadeias | 10 a 15 por modo (a simulação de poder indicava 15 a 20 para efeito médio) | **10**, só incremental |
| Passos por cadeia | 10 (P1 a P10) | igual |
| Execuções do agente | 200 a 300 | **100** |
| Ordens dos pedidos | A e B, metade em cada | igual: 5 cadeias em cada ordem |
| Máquinas | A, B e C em paralelo | igual: A com 3, B com 4, C com 3 |

- **Motivo:** prazo de 2 dias e plano Pro.
- **Onde atualizar:** `docs/s02/protocolo-congelado.md` (seção 3, número e distribuição das cadeias), `docs/s02/plano-de-execucao.csv` (já regerado), `docs/s01/simulacao-de-poder.md` e a #122 (o poder precisa ser refeito com um modo só e 10 cadeias: a decisão provisória de 15 por modo deixa de valer).

## 3. Piloto (3.12)

| | Planejado | Realizado |
|---|---|---|
| Escopo | 3 cadeias × 2 modos × P1 a P4 = 24 execuções | cadeia 1 incremental completa (P1 a P4); cadeia 1 regenerado interrompida no P4 e **descartada** |
| Decisão GO / NO-GO | relatório com os 5 critérios | **não feita**; `relatorio-do-piloto.md` segue sem dados |

Dados da cadeia 1 incremental (suíte final de testes): os 4 passos rodaram na 1ª tentativa, sem regressão (0 de 30), sem teste instável, ArchUnit 0 e ciclos 0. A aceitação passou em todos. Custo estimado de US$ 0,55 a 1,10 por passo, de 150 a 270 s de agente por passo, e LOC de 391 para 1.197.

- **Atenção:** uma execução anterior do mesmo cadeia 1, com uma versão antiga dos testes, mostrou regressão real (o agente passou a listar por vencimento e quebrou a ordem de criação). A variação entre as duas execuções é um dado sobre os critérios "variação entre cadeias" e "sem piso nem teto".
- **Proposta:** como a coleta cobre P1 a P10, fechar a decisão GO com a cadeia 1 e as primeiras cadeias da coleta, ou registrar que o piloto completo foi dispensado por prazo. Decisão do grupo.
- **Onde atualizar:** `docs/s01/relatorio-do-piloto.md`, #109 e #112 (ambas estão fechadas sem entrega: o relatório está vazio e a tag `protocolo-v1` não existe).

## 4. Ambiente e versões

| Item | Planejado | Agora |
|---|---|---|
| Claude Code | `2.1.323` fixada | **`2.1.238`**, só registro; o modelo é o que importa fixar |
| Modelo | `claude-sonnet-5-5` | igual |
| Lizard, jscpd | sem versão | `1.26.1` e `5.4.3` |
| Maven, Docker, Java, ArchUnit, PostgreSQL | sem pin | 3.9, 29, 21, 1.3.0, `postgres:16` |
| Credencial | não definida | token OAuth da assinatura (`claude setup-token`) em `.env` não versionado; sem chave de API, para não cobrar por token |
| Pasta de trabalho | `/tmp` | `~/lab05-harness` (o Docker Desktop não monta `/tmp`) |

- **Onde atualizar:** `docs/s02/protocolo-congelado.md` (seção 1) e `docs/s01/proposta.md` e `docs/s02/ameacas-a-validade.md`, em que já troquei o número da versão; `docs/s02/ambiente-de-coleta.md` e `harness/ambiente.pins` já refletem isso.
- **Limites ainda em branco no protocolo (seção 1):** turnos por passo, tempo por passo e orçamento por cadeia. O harness hoje usa 1.800 s por passo, e `--max-turns` não existe nessa versão do Claude Code.

## 5. Protocolo por passo e dados (3.5, 3.2)

- **Falha que não é dado:** erro de autenticação (401) e limite de uso do plano **não** gravam linha, **não** gastam a nova tentativa e **não** censuram a cadeia. O harness para e retoma do mesmo passo. O planejamento só previa erro de runtime, tempo esgotado e saída sem commit.
- **Instável (`flaky`):** além da contagem, o log bruto guarda o **nome** dos testes falhos e instáveis. Registro: uma regressão real pode aparecer como instável quando é detectada ao acaso (a de listagem aparecia em 1 de 6 casos com 3 tarefas); o teste foi reforçado.
- **Resultados do passo 0:** semente com 30 testes de regressão (29 + 1 novo de ordem de criação), medida uma vez por cadeia.
- **Dados descartados:** execução com falha de infraestrutura (Docker sem acesso a `/tmp`), execuções com 401 e a cadeia regenerado. Ficam no disco em `results/pilot-arquivo-*`, fora do git.
- **Onde atualizar:** `docs/s01/esquema-de-dados.md` (regra de falha de passo), `docs/s02/protocolo-congelado.md` (seção 5), `docs/s02/desvios.md` (registrar a regra de interrupção por credencial e limite).

## 6. Pedidos e testes de aceitação (3.4)

- Existem agora testes de aceitação ocultos e uma implementação de referência para P1 a P10 (`tests/acceptance/`, `reference/`), validados na referência e, para P2 a P4, em soluções reais do agente.
- **Lacunas no texto dos pedidos** que os testes tiveram de contornar, e que o papel A deve decidir se fecha (detalhes em `docs/s01/testes-p1-p4.md` e `docs/s02/testes-p5-p10.md`):
  - **P1:** não define rota HTTP nem como chegar à tela de Avisos.
  - **P2:** não define os parâmetros de filtro e ordenação nem a paginação.
  - **P4:** não define a rota, o botão de confirmar, o formato do vencimento nem a numeração das linhas.
  - **P5:** deletar a tarefa e "histórico de tarefa inexistente retorna 404" se contradizem.
  - **P6:** não diz como o usuário troca de papel na tela.
  - **P9:** a tabela e a frase do contrato do stub (par/ímpar) se contradizem; o stub dos testes escolhe o resultado por modo.
- **Rastreio critério ↔ teste:** os arquivos `P1.md` a `P10.md` ainda dizem "nomes sugeridos". Os nomes definitivos estão nos dois documentos de testes.

## 6. Defeitos de teste descobertos pelo piloto (para registrar como ameaça à validade)

Três defeitos dos testes foram achados rodando o agente de verdade, e não pela referência: lista vazia considerada invisível (P1), listagem paginada contada como vazia (P2 e P4) e regressão detectada ao acaso. Todos corrigidos. Vale citar em `ameacas-a-validade.md`: os testes foram escritos contra uma referência e só o agente real expõe suposições que eles fazem.

## 7. Prazo e recursos

2 dias, três máquinas, plano Pro por membro. Estimativa (não medida): de 2 a 2,5 horas por cadeia incremental completa, de US$ 10 a 14 em equivalente de token, o que dá de 8 a 10 horas na máquina B e algo como US$ 30 a 55 por máquina. **Se isso cabe no limite do Pro está em aberto.** Também vale refletir no texto da #119 (cronograma) e no cronograma do planejamento.

## 8. Quadro de documentos e issues a atualizar

| Documento ou issue | Dono | O que mudar |
|---|---|---|
| `PLANEJAMENTO.pdf` | A | desenho (só incremental), número de cadeias, execuções, piloto, versões |
| `proposta.md` | A | desenho, braço regenerado, H4, controle |
| `plano-de-analise.md` | C | H4, efeito além do esperado, pareamento, GLMM sem `modo` |
| `simulacao-de-poder.md` e #122 | C | refazer com um modo, 10 cadeias |
| `protocolo-congelado.md` e #112 | A | modos, número de cadeias, versão, regra de interrupção, limites; só então a tag `protocolo-v1` |
| `relatorio-do-piloto.md` e #109 | C | dados da cadeia 1 e decisão |
| `ameacas-a-validade.md`, `auditoria-manual.md`, `codificacao-decisoes.md`, `relatorio-de-analise.md` | A, C | remover as comparações incremental × regenerado |
| #105, #118, #119 | B | #105 reaberta (piloto incompleto); #118 segue parcial; #119 com o escopo novo |
