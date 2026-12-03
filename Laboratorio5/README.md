# Laboratório de Medição e Experimentação de Software
## Laboratório 5: deterioração do código produzido pelo Claude Code

Experimento controlado com software real: o Claude Code (2.1.238, `claude-sonnet-5-5`, configuração padrão) implementa 10 pedidos consecutivos de comportamento (P1 a P10) sobre uma mesma aplicação Java (a semente), e o código é medido do passo 0 ao 10. Coleta: **10 cadeias, só o modo incremental**, em 3 máquinas, em 2026-12-01 e 02. O modo regenerado e a H4 saíram do desenho por prazo e limite do plano (`docs/s02/escopo-da-coleta.md`).

**Onde começar:** `dashboard.html` (abra com duplo clique; resultados em 8 abas, sem servidor e sem internet) e `docs/s02/relatorio-de-analise.md` (resultados e interpretação).

## Resultado em uma frase por hipótese

| Hipótese | Resposta | Onde |
|---|---|---|
| H1: a regressão cresce com o passo? | Inconclusiva, sem sinal de acúmulo: 2 de 10 cadeias quebraram testes antigos, as duas no P2, e nenhuma depois do passo 2 (p = 0,20; poder 0,78) | relatório, 5.2 |
| H2: localidade e duplicação pioram? | Não | relatório, 5.3 |
| H3: as cadeias divergem? | Não estimável: 0 violações de arquitetura em todos os passos | relatório, 5.4 |
| H5: pedidos que tensionam a arquitetura causam mais regressão? | Não; as 2 regressões vieram de um pedido que cabe | relatório, 5.5 |

Fora das hipóteses, a estrutura piorou em todas as cadeias sem que testes ou regras acusassem: complexidade máxima de 4 para 18,9 (salto no P4, importação de CSV), acoplamento máximo de 10 para 18,3 e coesão (TCC) de 0,75 para 0,57 (relatório, 5.7 e 5.11).

## Como reproduzir

Com Python 3 (testado com 3.15), na pasta `Laboratorio5/`:

```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

Da coleta ao relatório, nesta ordem (todas as simulações usam semente fixa):

| Comando | O que faz |
|---|---|
| `python -m harness.consolidar` | Junta e valida os brutos das 3 máquinas (`results/raw/`) em `results/processed/passos.csv`; grava `results/metadados.json` e as tabelas de validação |
| `python -m analysis.run --entrada results/processed/passos.csv --saida results` | Descritiva, modelos, permutação de H1 e H5, Kaplan-Meier, efeito além da semente, Holm e figuras em `results/` |
| `python -m analysis.power` | Simulação de poder de H1 com as 10 cadeias em `results/power/` (cerca de 7 minutos) |
| `python -m metrics.qualidade --consolidar results/raw --saida results/processed/qualidade/qualidade.csv` | Junta as métricas de qualidade adicionais das 3 máquinas |
| `python -m analysis.qualidade` | Resumo das métricas adicionais em `results/qualidade/` |
| `python -m analysis.pilot results/piloto/primeiras-cadeias-p1-p4.csv --orcamento-usd-cadeia 10 --limite-horas-cadeia 2.5` | Os 5 critérios do piloto |
| `python -m harness.amostra_auditoria` | Sorteia as 20 saídas da auditoria manual (semente 13) e grava os diffs em `results/auditoria/` |
| `python -m harness.checagens_auditoria` | Checagens de apoio à leitura da auditoria (regras, testes antigos, documentação) em `results/auditoria/checagens.csv` |
| `python -m analysis.dashboard` | Gera `dashboard.html` com os resultados acima embutidos (`--abrir` para abrir no navegador) |
| `python -m pytest` | Testes automatizados |

Para coletar (precisa de Docker, Maven, Node e uma credencial do Claude Code): `docs/s01/harness.md`, `docs/s01/painel.md` e `docs/s02/ambiente-de-coleta.md`.

## Estrutura

```
harness/    execução do agente, medição de cada passo, consolidação das máquinas
analysis/   esquema do CSV, descritiva, figuras, modelos, permutação, sobrevivência, poder, piloto, qualidade, dashboard
metrics/    métricas estruturais (regras de arquitetura, jdeps, Lizard, jscpd, localidade, deriva) e de qualidade (D1)
painel/     painel web local para preparar o ambiente e acompanhar a coleta
seed/       semente do experimento; reference/ é a implementação de referência de P1 a P10
tests/      testes do pipeline; tests/regression e tests/acceptance são as suítes usadas na coleta
docs/s01/   proposta, plano de análise, esquema de dados, harness, relatório do piloto
docs/s02/   pedidos, protocolo congelado, desvios, validação dos dados, ameaças, simulação de poder, relatório de análise
results/    raw/ (brutos por máquina, nunca editados), processed/ (consolidados), tabelas e figuras
```

## Documentos principais

| Documento | Conteúdo |
|---|---|
| `docs/s02/relatorio-de-analise.md` | resultados, interpretação e ligação com as ameaças |
| `docs/s02/desvios.md` | desvios de protocolo D1 a D7 |
| `docs/s02/validacao-dos-dados.md` | validação dos brutos, valores atípicos e dados afetados por desvio |
| `docs/s02/ameacas-a-validade.md` | ameaças à validade, com o que a coleta mostrou |
| `docs/s02/simulacao-de-poder.md` | poder de H1 com 10 cadeias e por que H1 e H5 usam permutação |
| `docs/s01/relatorio-do-piloto.md` | critérios do piloto e decisão |
| `docs/s01/plano-de-analise.md` | métodos fixados antes dos dados |

## Pendências

- Codificação das decisões do Claude Code por dois avaliadores e kappa (#121).
- Conferência humana da auditoria manual, que foi lida pelo Claude (`docs/s02/auditoria-manual.md`, seção 4.4; desvio D7).
- Revisão cruzada do relatório de análise e das issues abertas.
