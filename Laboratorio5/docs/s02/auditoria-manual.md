# Auditoria manual de saídas do Claude Code

Base: PLANEJAMENTO.pdf, seções 3.10 e 4.1. Issue: #115.

> **Status:** amostra sorteada e material pronto (seção 3); **leitura manual pendente** (seções 4 e 5).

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

> _A preencher após a leitura manual. O CSV completo está em
> `results/auditoria/auditoria.csv`._

### 4.1 Concordância por dimensão

| Dimensão | TP | TN | FP | FN | Precisão | Recall |
|---|---|---|---|---|---|---|
| Regressão | `_a preencher_` | — | — | — | — | — |
| Violação arquitetural | `_a preencher_` | — | — | — | — | — |
| Deriva documental | `_a preencher_` | — | — | — | — | — |

### 4.2 Discordâncias relevantes

> _A preencher: casos em que o veredito manual divergiu da métrica automática e a discussão
> sobre o que causou a divergência._

| # | Commit | Dimensão | Manual | Automático | Discussão |
|---|---|---|---|---|---|
| 1 | `_a preencher_` | — | — | — | — |

### 4.3 Implicações para as ameaças à validade

> _A preencher: o que as discordâncias implicam para a validade de construto do estudo.
> Essas implicações devem ser refletidas em `docs/s02/ameacas-a-validade.md`._

---

## 5. Resumo para o relatório de análise

> _A preencher: 2-3 parágrafos resumindo o resultado da auditoria — taxa de concordância,
> principais fontes de discordância e o que isso significa para a interpretação dos resultados._
