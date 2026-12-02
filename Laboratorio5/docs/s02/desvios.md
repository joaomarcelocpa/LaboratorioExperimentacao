# Registro de desvios de protocolo

**Regra:** qualquer mudança feita após a criação da tag `protocolo-v1` em pedidos, testes,
versão do modelo ou do Claude Code é um desvio e deve ser registrado aqui imediatamente.
Dados coletados antes e depois de um desvio são analisados separadamente ou os afetados
são descartados, conforme decisão do grupo.

---

## Desvios registrados

### D1 — Métricas de qualidade adicionais (adição pós-protocolo)

**Data:** 2026-12-02
**Descoberto por:** @DevMiguelDiniz
**Passo afetado:** nenhum (calculadas depois, a partir do commit de cada passo)
**Descrição:** adição de métricas exploratórias de coesão, classes grandes e qualidade dos testes escritos pelo agente (`metrics/qualidade.py`, `docs/s02/metricas-de-qualidade-adicionais.md`). O harness passa a guardar o repositório de cada cadeia em `results/raw/maquina-*/workspaces/*.bundle`, para medir depois.
**Impacto estimado:** nenhum dado coletado é alterado; o esquema do CSV, os pedidos, os testes e o plano de execução continuam como na tag. As métricas são exploratórias e fora da família de Holm.
**Decisão:** sem impacto nos dados; registrado por transparência, por ser anterior à análise e posterior à tag.
**Aprovado por:** @DevMiguelDiniz (proposta); `_pendente_` @bernardordm e @joaomarcelocpa

### D2 — Tentativas iniciais da máquina A descartadas por falha de infraestrutura (Docker)

**Data:** 2026-12-02
**Descoberto por:** @bernardordm
**Passo afetado:** passo 1 (P1/P2) de inc-07, inc-09 e inc-04, em duas tentativas iniciais da máquina A
**Descrição:** as primeiras execuções falharam no passo 1 em menos de 1 s, com transcript vazio. As causas, reproduzidas à mão, foram de ambiente e não do agente: (a) o `docker` do snap, quando a saída vai para arquivo, termina com código 1 sem mensagem (afetou o shell em que o painel foi aberto); (b) `--security-opt no-new-privileges` impede o exec do entrypoint da imagem (`exec /usr/local/bin/mvn-entrypoint.sh: operation not permitted`) neste Docker. O harness registrou as falhas como `erro_do_agente` e censurou as cadeias. Os dados dessas tentativas foram movidos para `descarte/maquina-A/` e as três cadeias foram refeitas do passo 0, com pasta de trabalho e `results/raw/maquina-A/` novos. O código versionado do harness não foi alterado.
**Impacto estimado:** nenhum dado válido: as linhas descartadas não tinham medidas do produto nem dados sobre o agente. As cadeias inc-07, inc-09 e inc-04 estão completas (11 linhas cada) e partem da mesma semente.
**Decisão:** descartar as tentativas iniciais (falha de infraestrutura, não do agente); manter o registro em `descarte/` por transparência. As máquinas B e C com Docker via snap podem ter o mesmo problema: conferir `docker run --rm <imagem> echo ok > arquivo` e `no-new-privileges` antes de iniciar.
**Aprovado por:** `_pendente_` @bernardordm, @DevMiguelDiniz e @joaomarcelocpa

---

## Formato de cada desvio

```
### D<n> — <título curto>

**Data:** YYYY-MM-DD
**Descoberto por:** @membro
**Passo afetado:** passo X da cadeia Y (ou "antes da coleta")
**Descrição:** o que mudou e por quê.
**Impacto estimado:** quais cadeias ou passos foram afetados.
**Decisão:** descartar / analisar separadamente / sem impacto (justificar).
**Aprovado por:** @A, @B, @C
```
