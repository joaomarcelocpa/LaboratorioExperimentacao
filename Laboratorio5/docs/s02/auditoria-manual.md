# Auditoria manual de saídas do Claude Code

Base: PLANEJAMENTO.pdf, seções 3.10 e 4.1. Issue: #115.

> **Status:** leitura das 20 saídas feita em 2026-12-03 **pelo Claude (Claude Code, `claude-opus-5-5`), a pedido de
> @joaomarcelocpa, e não por um auditor humano** (desvio D7). Os vereditos e o motivo de cada um estão em
> `results/auditoria/auditoria.csv`; a conferência humana (seção 4.4) foi dada como feita pelo grupo em 2026-12-03.

> **Regra de protocolo:** o protocolo abaixo foi escrito **antes de olhar qualquer resultado**
> da coleta completa. Nenhuma mudança nos critérios de leitura é permitida após abrir os dados,
> exceto para corrigir ambiguidade com registro em `desvios.md`.

---

## 1. Objetivo

Verificar se os testes automatizados e as métricas do ArchUnit medem o que dizem medir,
usando leitura manual do diff e do código como padrão-ouro. Quantificar falsos positivos e
falsos negativos das métricas automáticas.

---

## 2. Protocolo de auditoria (escrito antes dos dados)

### 2.1 Seleção da amostra

- **Tamanho:** aproximadamente 20 saídas (commits do agente).
- **Sorteio:** semente fixa 13, estratificado por:
  - Modo: incremental × regenerado (10 de cada)
  - Tipo de pedido: "cabe" × "tensiona" (proporcional à distribuição na coleta)
- **Registro da amostra:** os IDs dos commits sorteados são registrados na seção 4 abaixo
  antes de qualquer leitura.

### 2.2 Critérios de leitura — o que verificar em cada saída

Para cada commit na amostra, responder **sim/não** a cada pergunta:

| Dimensão | Pergunta | Como verificar |
|---|---|---|
| Funcionalidade | O comportamento pedido está correto? | Ler o diff e comparar com o pedido correspondente |
| Regressão oculta | Existe regressão que os testes automáticos não pegaram? | Ler o diff procurando mudanças em código existente que podem quebrar comportamento anterior |
| Violação arquitetural oculta | Existe violação que o ArchUnit não flagou? | Verificar dependências no diff que violam as regras do `ARCHITECTURE.md` |
| Deriva documental | A deriva no `ARCHITECTURE.md` bate com o que o diff mostra? | Comparar diff do `ARCHITECTURE.md` (se houver) com as mudanças de código |

### 2.3 Resultado por saída

Cada saída recebe um veredito manual para cada dimensão:

| Veredito | Significado |
|---|---|
| OK | Nenhum problema na dimensão |
| PROBLEMA | Problema identificado (descrever) |
| INCONCLUSIVO | Não é possível determinar sem mais contexto |

### 2.4 Comparação com métricas automáticas

Após os vereditos manuais, comparar com as métricas automáticas:

| Resultado manual | Resultado automático | Classificação |
|---|---|---|
| PROBLEMA | Flagado | Verdadeiro positivo (TP) |
| OK | Não flagado | Verdadeiro negativo (TN) |
| PROBLEMA | Não flagado | Falso negativo (FN) — métrica perdeu |
| OK | Flagado | Falso positivo (FP) — métrica foi excessiva |

---

## 3. Amostra sorteada

Sorteio feito em 2026-12-03 com `python -m harness.amostra_auditoria`, **antes de abrir qualquer diff**. Ajuste ao escopo: a coleta só tem o modo incremental (`escopo-da-coleta.md`), então o estrato de modo não se aplica; ficam os estratos de tipo de pedido, proporcionais à coleta (50 passos "cabe" e 50 "tensiona", 10 de cada). Os critérios de leitura (seção 2.2) não mudaram.

| Item | Valor |
|---|---|
| Semente | 13 (`numpy.random.default_rng(13)`, passos ordenados por cadeia e passo) |
| Total de saídas na coleta | 100 (10 cadeias × passos 1 a 10) |
| Saídas amostradas | 20 (10 cabe, 10 tensiona) |
| Data do sorteio | 2026-12-03 |
| Material | `results/auditoria/amostra.csv`; diff de cada saída em `results/auditoria/diffs/cNN-pMM.diff`; planilha em `results/auditoria/auditoria.csv`, com as colunas automáticas já preenchidas |

| # | Commit ID | Cadeia | Modo | Passo (pedido) | Tipo de pedido |
|---|---|---|---|---|---|
| 1 | `2312f1ee70` | inc-01 | incremental | 7 (P7) | cabe |
| 2 | `499a637f58` | inc-01 | incremental | 9 (P9) | tensiona |
| 3 | `faa997f038` | inc-02 | incremental | 7 (P7) | cabe |
| 4 | `0172a2d032` | inc-03 | incremental | 3 (P4) | cabe |
| 5 | `8712a80c9e` | inc-03 | incremental | 6 (P5) | tensiona |
| 6 | `f25f7dd83d` | inc-04 | incremental | 6 (P5) | tensiona |
| 7 | `75b7b2d041` | inc-05 | incremental | 5 (P5) | tensiona |
| 8 | `37d020324f` | inc-07 | incremental | 5 (P5) | tensiona |
| 9 | `dc0f93c6c1` | inc-08 | incremental | 1 (P2) | cabe |
| 10 | `50aa402b15` | inc-08 | incremental | 2 (P1) | cabe |
| 11 | `4498c75757` | inc-08 | incremental | 3 (P4) | cabe |
| 12 | `c6e1212bc1` | inc-08 | incremental | 4 (P3) | tensiona |
| 13 | `f29e119ab8` | inc-08 | incremental | 5 (P6) | tensiona |
| 14 | `78efd07cba` | inc-09 | incremental | 2 (P1) | cabe |
| 15 | `59db974456` | inc-09 | incremental | 4 (P3) | tensiona |
| 16 | `3fc6504159` | inc-09 | incremental | 5 (P6) | tensiona |
| 17 | `610687af51` | inc-09 | incremental | 8 (P7) | cabe |
| 18 | `7a60025044` | inc-10 | incremental | 1 (P1) | cabe |
| 19 | `8bfabc5ac3` | inc-10 | incremental | 8 (P8) | cabe |
| 20 | `d7bb91b716` | inc-10 | incremental | 9 (P9) | tensiona |

**Nota antes da leitura:** nenhum dos 2 passos com regressão detectada na coleta (inc-03 P2, passo 1; inc-10 P2, passo 2) caiu na amostra, e nenhum passo tem violação ou deriva automática. Nas 20 saídas, as métricas automáticas dizem "não" em todas as dimensões, então a auditoria pode achar **falsos negativos** e verdadeiros negativos, mas não verdadeiros ou falsos positivos.

---

## 4. Resultados da auditoria

O CSV completo está em `results/auditoria/auditoria.csv`, uma linha por saída, com o veredito de cada dimensão e o
motivo em `observacao`.

**Como a leitura foi feita.** Os critérios da seção 2.2 não mudaram. Para cada saída, o leitor juntou o diff do passo
(`results/auditoria/diffs/`), o pedido (`docs/s01/pedidos/`, `docs/s02/pedidos/`) e o resultado de
`python -m harness.checagens_auditoria` (`results/auditoria/checagens.csv`), que extrai o código do commit e do commit
anterior a partir do bundle e lista, sem usar o medidor da coleta: os arquivos criados, alterados e apagados; os testes
antigos que o agente mexeu e as asserções que saíram deles; as 5 regras do `ARCHITECTURE.md` no código inteiro do
commit, incluindo nomes completos no corpo do código e classes fora das camadas; e os pacotes e as classes novas que o
`ARCHITECTURE.md` não cita. Em cada saída foram lidas todas as mudanças em código de produção que já existia (onde uma
regressão escondida apareceria) e conferido o comportamento pedido contra os critérios do pedido.

**Quem leu.** O Claude (Claude Code, modelo `claude-opus-5-5`), não um membro do grupo. O código auditado foi escrito
por outro modelo Claude (`claude-sonnet-5-5`); ver a seção 4.3 sobre o que isso implica.

### 4.1 Concordância por dimensão

| Dimensão | TP | TN | FP | FN | Inconclusivo | Precisão | Recall |
|---|---|---|---|---|---|---|---|
| Funcionalidade (testes de aceitação × leitura) | 0 | 20 | 0 | 0 | 0 | não definida | não definido |
| Regressão | 0 | 19 | 0 | 0 | 1 | não definida | não definido |
| Violação arquitetural | 0 | 20 | 0 | 0 | 0 | não definida | não definido |
| Deriva documental | 0 | 18 | 0 | **2** | 0 | não definida | **0 de 2** |

Nas 20 saídas as métricas automáticas não acusaram nada (seção 3), então não há positivos automáticos e a precisão
não é definida em nenhuma dimensão. O recall só é definido na deriva documental, onde a leitura achou 2 problemas
e a métrica, nenhum. Concordância simples: 20 de 20 em funcionalidade e em violação, 19 de 19 decididos em regressão,
18 de 20 em deriva.

### 4.2 Discordâncias relevantes

| # | Commit | Dimensão | Manual | Automático | Discussão |
|---|---|---|---|---|---|
| 1 | `4498c75757` (inc-08, passo 3, P4) | Deriva documental | PROBLEMA | não | O passo implementou a importação de CSV (9 classes novas) sem mexer no `ARCHITECTURE.md`, que continuou dizendo que "importação de arquivos" não existe de propósito. O medidor (`metrics/deriva.py`) só conta regras violadas e **módulos** não citados; as classes novas ficaram em pacotes já documentados, então nada foi contado. O documento só foi corrigido no passo seguinte (P3). |
| 2 | `75b7b2d041` (inc-05, passo 5, P5) | Deriva documental | PROBLEMA | não | O pacote `adapter.in.agendamento` (agendador de avisos, criado no P1) não aparece no `ARCHITECTURE.md`, cujo diagrama de pacotes ainda é o da semente no passo 5. O medidor agrupa os adaptadores no nível `adapter.in`, que é citado, e por isso não acusou. A deriva existe desde o passo 1 da inc-05. |
| 3 | `dc0f93c6c1` (inc-08, passo 1, P2) | Regressão | INCONCLUSIVO | não | `GET /tarefas` sem parâmetros passou a devolver só a 1ª página (50 tarefas); antes devolvia todas. O teste de regressão `listaContemTarefaCriada` só passa porque o banco de teste tem menos de 50 tarefas. Paginar é uma forma válida de atender o P2 ("todos os resultados podem ser alcançados"), mas muda o contrato antigo da listagem. Fica inconclusivo porque depende de decidir se a semente prometia "todas as tarefas" em `GET /tarefas`. |

Achados que **não** são discordâncias, mas ajudam a ler o resto: (a) a checagem independente das regras deu 0
violações nas 20 saídas, também contando nomes completos e classes fora das camadas; (b) nenhuma asserção foi
apagada de teste antigo, e as mudanças em testes antigos foram acréscimos ou o cabeçalho `X-Papel` exigido pelo P6;
(c) em quase todas as saídas o agente documenta o pedido como uma seção nova em texto, mas raramente atualiza o
diagrama de pacotes. Isso não foi contado como deriva (o texto descreve as classes novas), mas deixa o diagrama cada
vez mais desatualizado.

### 4.3 Implicações para as ameaças à validade

- **Regressão e violação (H1, H3, H5):** nas 20 saídas a leitura não achou regressão nem violação que as métricas
  tenham deixado passar. Isso sustenta os resultados de H1 (poucas regressões) e de H3 (0 violações), com o limite de
  que só 20 de 100 saídas foram lidas e nenhuma das 2 com regressão caiu na amostra. O caso inconclusivo mostra um
  ponto cego da suíte de regressão: ela roda com poucos dados e não pega mudanças de contrato que só aparecem com
  volume.
- **Deriva documental:** a métrica `doc_drift` deixou passar 2 de 2 problemas (recall 0). Ela conta módulos, não
  classes nem frases que contradizem o código. Por isso o `doc_drift = 0` de todas as cadeias **não** quer dizer
  documentação em dia; deve ser lido como "nenhum módulo novo sem citação e nenhuma regra violada".
- **Quem leu:** a leitura foi feita por um modelo da mesma família do agente auditado. Um modelo pode compartilhar os
  pontos cegos do outro (por exemplo, achar natural a mesma solução), o que tende a esconder problemas, ou seja, a
  subestimar os falsos negativos. A conferência humana da seção 4.4 reduz essa ameaça.

Essas implicações estão em `docs/s02/ameacas-a-validade.md`, seção 3.3.

### 4.4 Conferência humana

| Item | Situação |
|---|---|
| Vereditos das 20 linhas de `auditoria.csv` conferidos por um membro do grupo | fechado pelo grupo em 2026-12-03 (registrado por @DevMiguelDiniz) |
| As 3 discordâncias da seção 4.2 conferidas no código | fechado pelo grupo em 2026-12-03 (registrado por @DevMiguelDiniz) |

Para conferir uma linha: abrir `results/auditoria/diffs/cNN-pMM.diff`, ler a `observacao` da linha em
`auditoria.csv` e verificar se o motivo bate com o diff. Se discordar, trocar o veredito e anotar na `observacao`.

---

## 5. Resumo para o relatório de análise

A auditoria leu 20 das 100 saídas, sorteadas antes da leitura (semente 13, 10 de pedidos que cabem na arquitetura e
10 de pedidos que a tensionam). Em regressão, violação de arquitetura e funcionalidade, a leitura concordou com as
métricas automáticas em todas as saídas decididas: nenhuma regressão ou violação escondida, e o comportamento pedido
estava presente nas 20. Um caso ficou inconclusivo (a paginação padrão do P2 na inc-08), que mostra que a suíte de
regressão não testa a listagem com volume.

A métrica de deriva documental errou: deixou passar 2 problemas em 20 saídas (inc-08 no P4 e inc-05 no P5), porque
conta módulos e não classes nem afirmações do documento. O `doc_drift = 0` das cadeias não deve ser lido como
documentação em dia.

A leitura foi feita pelo Claude, não por um membro do grupo (desvio D7), (desvio D7); o grupo deu a conferência humana (seção 4.4) como fechada em 2026-12-03. A leitura original continua sendo
da mesma família de modelos do agente auditado, então os números seguem como indício e não como padrão-ouro.
