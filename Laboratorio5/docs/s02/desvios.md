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

### D3 — Auxiliar de papel dos testes generalizado (arquivos protegidos)

**Data:** 2026-12-02
**Descoberto por:** @DevMiguelDiniz
**Passo afetado:** passos 5 e 6 (P6) da cadeia inc-03 (máquina B); antes da coleta das demais
**Descrição:** `PapelNaTela.java` (aceitação e regressão) só sabia trocar de papel por `?papel=`, campo editável ou lista; uma solução correta cujo `papel-usuario` é só um texto e o seletor é outro controle (ou botão/aba) fazia 8 testes de interface esperarem 30 s cada e reprovarem. O auxiliar agora também tenta qualquer `<select>` que ofereça gestor e botões, abas, rádios ou links com o nome do papel. Nenhum teste de comportamento mudou, só o auxiliar; compila nos dois módulos.
**Impacto estimado:** só a inc-03 dependia do novo caminho (descartada, D4). inc-08, inc-02 e inc-01 funcionaram com o auxiliar antigo e o novo se comporta igual nesses casos; nenhuma foi refeita.
**Decisão:** sem impacto nos dados já coletados; as cadeias seguintes usam o auxiliar novo.
**Aprovado por:** @DevMiguelDiniz (proposta); `_pendente_` @bernardordm e @joaomarcelocpa

### D4 — Cadeia inc-03 descartada e refeita; harness resiliente a rede instável

**Data:** 2026-12-02
**Descoberto por:** @DevMiguelDiniz
**Passo afetado:** cadeia inc-03 (máquina B), passos 1 a 7
**Descrição:** a cadeia teve dois problemas: o do auxiliar (D3) e uma queda de rede no passo 7 (Maven sem resolver o POM pai, agente encerrado sem resultado), que a censurou. Como infraestrutura não deve censurar, a cadeia foi descartada com `harness.executar descartar` (8 linhas guardadas em `results/raw/maquina-B/descartadas/`, nada apagado) e foi refeita do zero. A primeira tentativa de refazê-la foi censurada por engano no passo 2: o limite de sessão do plano (HTTP 429) chegou com o processo do Claude Code saindo com código 1, caso que a correção do D2 não cobria (a classificação só rodava com código 0). `harness/agente.py` agora classifica também nesse caso (teste com saída 1 em `tests/test_harness.py`) e a execução foi descartada de novo (guardada em `descartadas/`). O harness ganhou: reintento automático quando o agente termina sem resultado (esperas de 1, 2, 4, 8 e 15 min, sem gastar a retentativa) e repetição só da medição quando o resultado parece ambiente doente (até 3 vezes, sem chamar o agente).
**Impacto estimado:** só a inc-03. As demais cadeias da máquina B (inc-08, inc-02, inc-01) estão completas e sem passos suspeitos.
**Decisão:** descartar a execução antiga; a refeita é a que conta.
**Aprovado por:** @DevMiguelDiniz (proposta); `_pendente_` @bernardordm e @joaomarcelocpa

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
