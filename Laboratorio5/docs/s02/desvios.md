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

### D2 — Limite do plano censurou a cadeia inc-06 por engano (correção do harness)

**Data:** 2026-12-02
**Descoberto por:** @joaomarcelocpa
**Passo afetado:** passo 7 (P8) da cadeia inc-06 (máquina C)
**Descrição:** às 05:29 UTC o limite de sessão do plano acabou durante o P8. O Claude Code respondeu `You've hit your session limit · resets 8:20am (UTC)` (HTTP 429), texto que a regra de `harness/agente.py` não reconhecia; o passo foi classificado como `erro_do_agente`, as duas tentativas falharam e a cadeia foi gravada como censurada. Pelo protocolo, limite do plano **não** censura: o passo deve ser refeito na retomada. Correções: (1) `classificar_mensagem` passa a reconhecer `session limit`, `weekly limit` e `hit your ... limit`, e todo resultado com `api_error_status` 429 conta como `limite_de_uso` (teste em `tests/test_harness.py`); (2) a linha `falha` do passo 7 da cadeia 6 foi retirada de `results/raw/maquina-C/passos.csv`, os transcripts das duas tentativas foram movidos para `transcripts/interrompidos/` (nada apagado) e o evento `censura_desfeita` foi acrescentado a `execucoes.jsonl`; (3) a cadeia é retomada do P8 a partir do último commit (passo 6), como em qualquer interrupção por limite.
**Impacto estimado:** só o P8 da inc-06; as tentativas interrompidas não chegaram a gerar código commitado (`commit` nulo). Nenhuma outra cadeia foi afetada (inc-10 e inc-05 completas, sem limite atingido).
**Decisão:** sem impacto nos dados, já que o passo é refeito do mesmo ponto, como prevê a regra de interrupção. Registrado por ter sido edição de um arquivo bruto.
**Aprovado por:** @joaomarcelocpa; `_pendente_` @DevMiguelDiniz e @bernardordm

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
