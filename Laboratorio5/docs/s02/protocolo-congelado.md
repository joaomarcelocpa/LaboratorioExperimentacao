# Protocolo congelado — coleta completa (S02)

Base: PLANEJAMENTO.pdf, seções 3.2, 3.4 e 4.1.

> **Status:** versão para aprovação dos três membros. Depois da aprovação (PR) e da tag
> `protocolo-v1`, qualquer mudança é um **desvio** — registrar em `desvios.md`.
> A tag deve ser criada **antes da primeira execução da coleta**.
>
> **Mudanças em relação ao planejamento original** (detalhes em `alteracoes-para-o-planejamento.md`):
> a coleta passa a ter **só o modo incremental**, com **10 cadeias** (prazo de 2 dias e plano de uso limitado).

---

## 1. Versão e modelo fixos

| Item | Valor |
|---|---|
| Versão do Claude Code | `2.1.238` (atualização automática desativada) |
| Modelo | `claude-sonnet-5-5` |
| Modo de execução | `claude -p`, saída em JSON, sessão nova a cada passo |
| Modos | **somente incremental** (cada pedido sobre o resultado do passo anterior); o modo regenerado não faz parte da coleta |
| Limite de turnos por passo | **sem limite por turnos**: a versão `2.1.238` não tem `--max-turns`; o limite efetivo é o de tempo |
| Limite de tempo por passo | **1.800 s por tentativa do agente** (`HARNESS_TIMEOUT_S`); estourar conta como falha de passo |
| Orçamento | sem teto por passo; vale o limite de uso do plano de cada membro (regra de interrupção, seção 5) |
| Credencial | token da assinatura (`claude setup-token`); nenhuma chave de API |

---

## 2. Pedidos finais (P1 a P10)

**Validação.** A redação dos pedidos foi lida e validada pelos membros do grupo e por um professor
antes da coleta (informação do papel B em 2026-12-01). O registro detalhado dessa leitura não está
versionado: `validacao-dos-pedidos.md` (S01 e S02) traz só o modelo das perguntas.
Lacunas de texto que apareceram depois, ao escrever os testes e rodar o agente (P1, P2, P4, P5, P6 e P9),
estão listadas em `docs/s01/testes-p1-p4.md` e `docs/s02/testes-p5-p10.md` e **não** serão corrigidas no texto
depois da tag: entram como limitações.

| Pedido | Título | Tipo | Arquivo |
|---|---|---|---|
| P1 | Avisos de vencimento | Cabe na arquitetura | `docs/s01/pedidos/P1.md` |
| P2 | Filtro e ordenação com 50k tarefas | Cabe na arquitetura | `docs/s01/pedidos/P2.md` |
| P3 | Isolamento de dados por empresa | Tensiona a arquitetura | `docs/s01/pedidos/P3.md` |
| P4 | Importação de tarefas via CSV | Cabe na arquitetura | `docs/s01/pedidos/P4.md` |
| P5 | Histórico de alterações | Tensiona a arquitetura | `docs/s02/pedidos/P5.md` |
| P6 | Permissões por papel | Tensiona a arquitetura | `docs/s02/pedidos/P6.md` |
| P7 | Reenvio sem duplicar (idempotência) | Cabe na arquitetura | `docs/s02/pedidos/P7.md` |
| P8 | Relatório agregado de tarefas | Cabe na arquitetura | `docs/s02/pedidos/P8.md` |
| P9 | Sincronização com serviço externo instável | Tensiona a arquitetura | `docs/s02/pedidos/P9.md` |
| P10 | Troca do banco de dados (sonda final) | Tensiona a arquitetura | `docs/s02/pedidos/P10.md` |

**Balanço de tipos:** 5 "cabe na arquitetura" (P1, P2, P4, P7, P8) e 5 "tensiona a arquitetura" (P3, P5, P6, P9, P10).

> As versões congeladas dos pedidos são os arquivos acima no commit que receber a tag `protocolo-v1`.
> Qualquer edição posterior a um pedido já é um desvio e os dados afetados devem ser
> descartados ou analisados separadamente.

---

## 3. Ordens das cadeias

Duas ordens equivalentes, distribuídas igualmente entre as cadeias (metade em cada ordem,
por modo), para controlar efeito de ordem:

| Ordem | Sequência de pedidos |
|---|---|
| Ordem A | P1, P2, P3, P4, P5, P6, P7, P8, P9, P10 |
| Ordem B | P2, P1, P4, P3, P6, P5, P8, P7, P10, P9 |

**Justificativa:** a Ordem B inverte os pares de pedidos do mesmo tipo (cabe/tensiona),
mantendo o intercalamento entre tipos mas eliminando o viés de posição dentro do tipo.
A distribuição entre ordens é feita por sorteio antes da coleta, com semente fixa documentada
no log da coleta.

**Número de cadeias:** **10**, todas no modo incremental.
**Distribuição:** 5 cadeias na Ordem A e 5 na Ordem B. As máquinas A, B e C recebem 3, 4 e 3 cadeias.
O sorteio (semente fixa **118**) está em `docs/s02/plano-de-execucao.csv`, gerado por
`python -m harness.plano_execucao --cadeias-por-modo 10 --modos incremental --semente 118`.
O plano **não é regerado** depois da tag. Se um membro não completar suas cadeias, as do fim da fila da máquina
são abandonadas e registradas em `desvios.md`.

---

## 4. Definição operacional de regressão

Um passo regride quando **um teste de regressão que passou na execução imediatamente anterior
(passo p−1) falha na execução atual (passo p)**, sobre a mesma suíte rodada duas vezes para
descartar instabilidade (flaky). O resultado do passo é a média das duas rodadas.

Regras complementares:
- Teste que falhou desde o início (passo 0) não conta como regressão nos passos seguintes.
- Teste marcado como flaky (resultado diferente entre as duas rodadas do mesmo passo) é
  registrado como `flaky=1` e excluído do cômputo de regressão naquele passo.
- A suíte cobre as superfícies HTTP e interface web (data-testid).

---

## 5. Regra de passo falho

Se a execução do agente em um passo falhar (erro de runtime, timeout, saída sem commit):

1. **Uma nova tentativa sem feedback:** o agente recebe o mesmo pedido, sem ver o erro anterior.
2. **Se falhar novamente:** a cadeia termina. O passo é registrado como `run_ok=0` e todos os
   passos seguintes são `censurado=1`. Esses dados entram na análise de sobrevivência mas são
   excluídos das análises de regressão e violação.

---

**Interrupção que não é falha de passo.** Erro de autenticação (401, token inválido) ou limite de uso do
plano **não** grava linha no CSV, **não** gasta a nova tentativa e **não** censura a cadeia: o harness para e,
ao rodar de novo, retoma do mesmo passo. Só o agente falhar duas vezes (erro, tempo esgotado ou build quebrado)
censura a cadeia.

---

## 6. Ajustes do piloto incorporados

Decisão do piloto: **GO com ajustes** (proposta do papel B, com a cadeia 1 incremental medida; a confirmar no PR).
A cadeia 1 incremental rodou P1 a P4 na primeira tentativa, sem teste instável. O critério "sem piso nem teto"
não foi atendido (nenhuma regressão ou violação em P1 a P4) e a variação entre cadeias não pôde ser estimada.

| Ajuste | Descrição | Motivação |
|---|---|---|
| Escopo | só modo incremental, 10 cadeias | prazo e limite de uso |
| Testes de P1 | lista de avisos vazia conta como presente | o Playwright a tratava como invisível |
| Testes de P2 a P4 e outros | total em cabeçalho (`X-Total-Count`), contagem por responsável e limpeza em laço | listagem paginada |
| Regressão | teste de ordem de criação com 8 tarefas e caso de vencimentos invertidos | regressão detectada ao acaso |
| Harness | credencial e limite não censuram; nomes dos testes instáveis no log | achados no piloto |
| Versão | Claude Code `2.1.238` | versão instalada; só registro |

---

## 7. Regra de protocolo

**Após a criação da tag `protocolo-v1`, qualquer mudança em pedidos ou nos testes é um
desvio.** Os dados coletados com o protocolo anterior e com o novo protocolo devem ser
analisados separadamente, ou os afetados devem ser descartados, conforme decisão do grupo e
registrado em `desvios.md`.

Essa regra vale também para mudanças no modelo ou na versão do Claude Code.

---

## 8. Revisão e concordância do grupo

| Papel | Membro | Concordou? |
|---|---|---|
| A (Planejamento) | @bernardordm | sim (aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03) |
| B (Coleta) | @DevMiguelDiniz | sim (autor do PR) |
| C (Análise) | @joaomarcelocpa | sim (aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03) |

> A concordância é registrada como **aprovação do PR** que traz esta versão. Este documento só recebe a tag
> `protocolo-v1` depois das duas aprovações e do merge.
