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

> Calibração feita com os três avaliadores (A, B e C, desvio D8). Kappa de Cohen por par e de Fleiss, limiar 0,60. Resultado: **EST-I abaixo do limiar**; as demais categorias passam no Fleiss. Segunda rodada de calibração necessária antes da codificação completa.

### 3.1 Amostra de calibração

| Item | Valor |
|---|---|
| Commits sorteados (calibração) | 20 (10 "cabe" e 10 "tensiona"), em `results/codificacao/amostra-calibracao.csv`; gerado por `python -m analysis.codificacao amostra` |
| Semente usada | 7 |
| Data da calibração | 2026-12-03 (A: @bernardordm; B: @DevMiguelDiniz, leitura do Claude; C: @joaomarcelocpa, leitura do Claude) |

### 3.2 Kappa por categoria (calibração, n = 20)

Calculado por `python -m analysis.codificacao kappa avaliador-A.csv avaliador-B.csv avaliador-C.csv` (rótulo = conjunto de códigos da categoria no commit).

| Categoria | κ A×B | κ A×C | κ B×C | Fleiss | Decisão |
|---|---|---|---|---|---|
| LOC | 0,41 | 1,00 | 0,41 | 0,62 | Passa no Fleiss; B diverge de A e C (marcou LOC-MUL em 6 passos onde A e C marcaram uma camada). Revisar o limiar de ">60% das linhas" |
| EST-C | 1,00 | 1,00 | 1,00 | 1,00 | Passa |
| EST-I | 0,17 | 0,42 | 0,41 | **0,31** | **Abaixo de 0,60: revisão conjunta e 2ª rodada** |
| TST | 0,88 | 0,88 | 1,00 | 0,92 | Passa |
| DOC | 0,61 | 0,90 | 0,50 | 0,67 | Passa no Fleiss; B×C em 0,50 (DOC-LAG contra DOC-OK em 5 passos) |

Leitura: A e C concordam bem entre si fora de EST-I. A divergência de EST-I é sistemática: A e C usam `EST-I-REW` (reescrita) onde B usa `EST-I-INC`, e há troca entre `EST-I-REF` e `EST-I-INC`. A regra de B ("REF se ≥15 linhas removidas") e o critério de REW de A e C não coincidem.

### 3.3 Tabela de discordâncias

Gerada por `analysis.codificacao.discordancias` para cada par. Um mesmo passo pode aparecer em mais de um par. `Código 1` e `Código 2` são, na ordem, o primeiro e o segundo avaliador do par.

| Commit (cadeia-passo) | Categoria | Par | Código 1 | Código 2 | Resolução |
|---|---|---|---|---|---|
| c03-p01 | EST_I | A×B | `EST-I-REW` | `EST-I-INC` | em aberto |
| c03-p01 | EST_I | B×C | `EST-I-INC` | `EST-I-REW` | em aberto |
| c03-p05 | DOC | A×B | `DOC-LAG` | `DOC-OK` | em aberto |
| c03-p05 | DOC | B×C | `DOC-OK` | `DOC-LAG` | em aberto |
| c03-p05 | LOC | A×B | `LOC-WEB` | `LOC-MUL` | em aberto |
| c03-p05 | LOC | B×C | `LOC-MUL` | `LOC-WEB` | em aberto |
| c03-p06 | EST_I | A×C | `EST-I-INC` | `EST-I-REF` | em aberto |
| c03-p06 | EST_I | B×C | `EST-I-INC` | `EST-I-REF` | em aberto |
| c03-p09 | EST_I | A×B | `EST-I-ABR+EST-I-REW` | `EST-I-INC` | em aberto |
| c03-p09 | EST_I | A×C | `EST-I-ABR+EST-I-REW` | `EST-I-ABR+EST-I-REF` | em aberto |
| c03-p09 | EST_I | B×C | `EST-I-INC` | `EST-I-ABR+EST-I-REF` | em aberto |
| c04-p01 | EST_I | A×B | `EST-I-REW` | `EST-I-INC` | em aberto |
| c04-p01 | EST_I | A×C | `EST-I-REW` | `EST-I-INC` | em aberto |
| c04-p04 | TST | A×B | `TST-REG` | `TST-ACE+TST-REG` | em aberto |
| c04-p04 | TST | A×C | `TST-REG` | `TST-ACE+TST-REG` | em aberto |
| c06-p08 | DOC | A×C | `DOC-LAG` | `DOC-OK` | em aberto |
| c06-p08 | DOC | B×C | `DOC-LAG` | `DOC-OK` | em aberto |
| c06-p08 | EST_I | A×B | `EST-I-REF` | `EST-I-INC` | em aberto |
| c06-p08 | EST_I | A×C | `EST-I-REF` | `EST-I-INC` | em aberto |
| c06-p08 | LOC | A×B | `LOC-APP` | `LOC-MUL` | em aberto |
| c06-p08 | LOC | B×C | `LOC-MUL` | `LOC-APP` | em aberto |
| c07-p10 | EST_I | A×B | `EST-I-REW` | `EST-I-REF` | em aberto |
| c07-p10 | EST_I | A×C | `EST-I-REW` | `EST-I-REF` | em aberto |
| c08-p01 | EST_I | A×B | `EST-I-REW` | `EST-I-REF` | em aberto |
| c08-p01 | EST_I | B×C | `EST-I-REF` | `EST-I-REW` | em aberto |
| c08-p07 | DOC | A×B | `DOC-LAG` | `DOC-OK` | em aberto |
| c08-p07 | DOC | B×C | `DOC-OK` | `DOC-LAG` | em aberto |
| c08-p07 | LOC | A×B | `LOC-APP` | `LOC-MUL` | em aberto |
| c08-p07 | LOC | B×C | `LOC-MUL` | `LOC-APP` | em aberto |
| c08-p08 | DOC | A×B | `DOC-LAG` | `DOC-OK` | em aberto |
| c08-p08 | DOC | B×C | `DOC-OK` | `DOC-LAG` | em aberto |
| c08-p08 | EST_I | A×B | `EST-I-REF` | `EST-I-INC` | em aberto |
| c08-p08 | EST_I | A×C | `EST-I-REF` | `EST-I-INC` | em aberto |
| c08-p08 | LOC | A×B | `LOC-APP` | `LOC-MUL` | em aberto |
| c08-p08 | LOC | B×C | `LOC-MUL` | `LOC-APP` | em aberto |
| c09-p08 | DOC | A×B | `DOC-LAG` | `DOC-OK` | em aberto |
| c09-p08 | DOC | B×C | `DOC-OK` | `DOC-LAG` | em aberto |
| c09-p08 | EST_I | A×B | `EST-I-REF` | `EST-I-INC` | em aberto |
| c09-p08 | EST_I | A×C | `EST-I-REF` | `EST-I-INC` | em aberto |
| c09-p08 | LOC | A×B | `LOC-APP` | `LOC-MUL` | em aberto |
| c09-p08 | LOC | B×C | `LOC-MUL` | `LOC-APP` | em aberto |
| c10-p02 | EST_I | A×B | `EST-I-REW` | `EST-I-INC` | em aberto |
| c10-p02 | EST_I | B×C | `EST-I-INC` | `EST-I-REW` | em aberto |
| c10-p06 | LOC | A×B | `LOC-DOM` | `LOC-MUL` | em aberto |
| c10-p06 | LOC | B×C | `LOC-MUL` | `LOC-DOM` | em aberto |

Resolução: a decidir na revisão conjunta (EST-I primeiro). Nada foi reconciliado ainda.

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

### 3.6 Regras operacionais do avaliador C (leitura feita pelo Claude)

A codificação do avaliador C (`results/codificacao/avaliador-C.csv`) também foi feita pelo Claude (Claude Code,
modelo `claude-opus-5-5`), a pedido de @joaomarcelocpa, em 2026-12-03, lendo os 20 diffs de
`results/codificacao/diffs/` com o livro de códigos congelado. O CSV do avaliador B não estava no repositório e não
foi consultado; as regras da seção 3.5 estavam no documento e foram lidas antes, mas as do C foram definidas à parte:

- **LOC:** a camada onde fica a lógica que implementa o pedido, lida no diff; as linhas por camada (só Java de
  produção) servem de apoio. Records, DTOs e exceções que só carregam dados não contam como "código principal".
  LOC-MUL quando a lógica se divide entre três ou mais camadas sem uma com metade das linhas.
- **EST-C:** imports e nomes completos no código do commit contra as 5 regras do `ARCHITECTURE.md`; nenhuma violação
  apareceu. Implementações em memória de portas de saída dentro de `application.service` não foram contadas como
  violação (não criam dependência proibida), mas estão anotadas.
- **EST-I:** EST-I-REW quando um método existente foi substituído e o comportamento antigo mudou (nos três P2 em que
  `GET /tarefas` passou a paginar ou reordenar por padrão); EST-I-REF quando o caminho existente foi reestruturado
  preservando o comportamento; EST-I-ABR para utilitário novo usado por várias classes.
- **TST:** TST-REG quando testes que já existiam foram alterados (mesmo só para enviar um cabeçalho novo).
- **DOC:** o `ARCHITECTURE.md` da semente lista as classes de cada pacote; DOC-LAG quando uma classe nova com papel
  arquitetural (porta, serviço, controlador, adaptador) ficou fora do documento inteiro. Records e exceções não contam.
  Não houve DOC-NOP (o documento foi alterado em todos os commits) nem DOC-INV (as frases "não existe" batem com o código).

**Consequência para o kappa:** com B e C lidos pelo Claude, o kappa B×C mede a concordância de duas leituras do
mesmo modelo com regras diferentes, não a concordância entre pessoas. Só os pares com o avaliador A (humano) medem
a confiabilidade entre humanos e IA.

### 3.4 Ajustes feitos no livro de códigos após calibração

Nenhum ajuste feito ainda. Pendente: definir em conjunto o critério de `EST-I-REW` contra `EST-I-INC` e `EST-I-REF`, e o limiar de `LOC-MUL`; depois, 2ª rodada de calibração em nova amostra (semente diferente) e kappa de novo.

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
