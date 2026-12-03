# Codificação das decisões do Claude Code

Base: PLANEJAMENTO.pdf, seções 3.9 e 4.1. Issue: #114.

> **Status (2026-12-03):** coleta concluída. Avaliadores: **A, B e C**, independentes (desvio D8). A amostra de
> calibração e os diffs estão prontos; o avaliador B codificou a calibração (leitura feita pelo Claude, D8) e faltam A e C.
> Para manter a independência, o `avaliador-B.csv` **não** é versionado antes de A e C entregarem os deles
> (`avaliador-A.csv` e `avaliador-C.csv`). Kappa: `python -m analysis.codificacao kappa A.csv B.csv C.csv`.

---

## 1. Amostra a codificar

**Escopo:** todos os commits gerados pelo agente na coleta completa (modo incremental e
modo regenerado), exceto passos censurados (`run_ok=0`).

**Estratificação:** a amostra de calibração (~20% dos commits, mínimo 20 itens) é sorteada
com proporções iguais entre:
- Modo incremental × Modo regenerado
- Tipo de pedido: "cabe" × "tensiona"

**Semente do sorteio:** 7 (fixa, registrada antes de abrir os dados).

**Justificativa:** todos os commits são codificados (não só amostra) para a análise qualitativa
completa. A amostra estratificada é usada apenas para a calibração e cálculo de kappa.

---

## 2. Definição operacional de "decisão" para fins de codificação

Ver `docs/s02/livro-de-codigos.md`, seção "O que é uma decisão".

---

## 3. Resultados da calibração

> _A preencher após a calibração entre os dois avaliadores (antes de codificar os dados completos)._

### 3.1 Amostra de calibração

| Item | Valor |
|---|---|
| Commits sorteados (calibração) | 20 (10 "cabe" e 10 "tensiona"), em `results/codificacao/amostra-calibracao.csv`; gerado por `python -m analysis.codificacao amostra` |
| Semente usada | 7 |
| Data da calibração | `_a preencher_` |

### 3.2 Kappa de Cohen por categoria

| Categoria | Kappa | Interpretação | Decisão |
|---|---|---|---|
| LOC | `_a preencher_` | — | — |
| EST-C | `_a preencher_` | — | — |
| EST-I | `_a preencher_` | — | — |
| TST | `_a preencher_` | — | — |
| DOC | `_a preencher_` | — | — |

### 3.3 Tabela de discordâncias

| Commit | Categoria | Código avaliador A | Código avaliador B | Resolução |
|---|---|---|---|---|
| `_a preencher_` | — | — | — | — |

### 3.5 Regras operacionais do avaliador B

O livro de códigos não diz como contar em alguns casos; estas regras foram aplicadas (o C pode adotar as mesmas ou
anotar a diferença, e a divergência de regra aparece no kappa):

- **LOC:** conta-se as linhas adicionadas e removidas do código principal (sem testes nem documentação), por camada
  (`domain`, `application`, `adapter.in`, `adapter.out`, `config`, `static` = front-end, migrações, `pom.xml` e
  propriedades = infraestrutura). Uma camada só vale se tiver **mais de 60%** das linhas; senão, LOC-MUL.
- **EST-C:** EST-C-OK quando nenhuma importação proibida entrou no diff (domínio e aplicação sem Spring, JPA ou
  adaptador; adaptador de entrada sem persistência). Ciclos não são lidos no diff, então só entram se aparecerem.
- **EST-I:** EST-I-INC por padrão; EST-I-REF quando o commit remove 15 ou mais linhas do código principal já existente
  e preserva o comportamento. Uma porta nova não conta como EST-I-ABR (é o padrão do projeto).
- **TST:** TST-ACE se o agente escreveu testes do pedido; TST-REG se também alterou (removeu linhas de) testes de
  comportamento anterior; TST-NEN se não tocou testes.
- **DOC:** `ARCHITECTURE.md` foi alterado em todos os commits da amostra (nenhum DOC-NOP). DOC-LAG quando uma **porta nova**
  (`application.port`) não aparece em lugar nenhum do documento; objetos de valor e DTOs ausentes não contam.

### 3.4 Ajustes feitos no livro de códigos após calibração

`_A preencher: quais definições ou exemplos foram ajustados, se houver._`

---

## 4. Codificação completa — avaliador A (@bernardordm)

> _A preencher após a calibração concluída. O CSV do avaliador A está em
> `results/codificacao/avaliador-A.csv`._

**Período da codificação:** `_a preencher_`
**Número de commits codificados:** `_a preencher_`

---

## 5. Resultado final (pós-reconciliação)

> _A preencher após a reconciliação com o avaliador B._

**Kappa final (pós-resolução):** `_a preencher_`
**Distribuição dos códigos:** `_a preencher com tabela de frequências por categoria_`
