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
**Aprovado por:** @DevMiguelDiniz (proposta), @joaomarcelocpa; demais membros (@bernardordm e o outro proponente) em aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03

### D2 — Limite do plano censurou a cadeia inc-06 por engano (correção do harness)

**Data:** 2026-12-02
**Descoberto por:** @joaomarcelocpa
**Passo afetado:** passo 7 (P8) da cadeia inc-06 (máquina C)
**Descrição:** às 05:29 UTC o limite de sessão do plano acabou durante o P8. O Claude Code respondeu `You've hit your session limit · resets 8:20am (UTC)` (HTTP 429), texto que a regra de `harness/agente.py` não reconhecia; o passo foi classificado como `erro_do_agente`, as duas tentativas falharam e a cadeia foi gravada como censurada. Pelo protocolo, limite do plano **não** censura: o passo deve ser refeito na retomada. Correções: (1) `classificar_mensagem` passa a reconhecer `session limit`, `weekly limit` e `hit your ... limit`, e todo resultado com `api_error_status` 429 conta como `limite_de_uso` (teste em `tests/test_harness.py`); (2) a linha `falha` do passo 7 da cadeia 6 foi retirada de `results/raw/maquina-C/passos.csv`, os transcripts das duas tentativas foram movidos para `transcripts/interrompidos/` (nada apagado) e o evento `censura_desfeita` foi acrescentado a `execucoes.jsonl`; (3) a cadeia é retomada do P8 a partir do último commit (passo 6), como em qualquer interrupção por limite.
**Impacto estimado:** só o P8 da inc-06; as tentativas interrompidas não chegaram a gerar código commitado (`commit` nulo). Nenhuma outra cadeia foi afetada (inc-10 e inc-05 completas, sem limite atingido).
**Decisão:** sem impacto nos dados, já que o passo é refeito do mesmo ponto, como prevê a regra de interrupção. Registrado por ter sido edição de um arquivo bruto.
**Aprovado por:** @joaomarcelocpa; demais membros (@bernardordm e o outro proponente) em aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03

### D3 — Auxiliar de papel dos testes generalizado (arquivos protegidos)

**Data:** 2026-12-02
**Descoberto por:** @DevMiguelDiniz
**Passo afetado:** passos 5 e 6 (P6) da cadeia inc-03 (máquina B); antes da coleta das demais
**Descrição:** `PapelNaTela.java` (aceitação e regressão) só sabia trocar de papel por `?papel=`, campo editável ou lista; uma solução correta cujo `papel-usuario` é só um texto e o seletor é outro controle (ou botão/aba) fazia 8 testes de interface esperarem 30 s cada e reprovarem. O auxiliar agora também tenta qualquer `<select>` que ofereça gestor e botões, abas, rádios ou links com o nome do papel. Nenhum teste de comportamento mudou, só o auxiliar; compila nos dois módulos.
**Impacto estimado:** só a inc-03 dependia do novo caminho (descartada, D4). inc-08, inc-02 e inc-01 funcionaram com o auxiliar antigo e o novo se comporta igual nesses casos; nenhuma foi refeita.
**Decisão:** sem impacto nos dados já coletados; as cadeias seguintes usam o auxiliar novo.
**Aprovado por:** @DevMiguelDiniz (proposta), @joaomarcelocpa; demais membros (@bernardordm e o outro proponente) em aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03

### D4 — Cadeia inc-03 descartada e refeita; harness resiliente a rede instável

**Data:** 2026-12-02
**Descoberto por:** @DevMiguelDiniz
**Passo afetado:** cadeia inc-03 (máquina B), passos 1 a 7
**Descrição:** a cadeia teve dois problemas: o do auxiliar (D3) e uma queda de rede no passo 7 (Maven sem resolver o POM pai, agente encerrado sem resultado), que a censurou. Como infraestrutura não deve censurar, a cadeia foi descartada com `harness.executar descartar` (8 linhas guardadas em `results/raw/maquina-B/descartadas/`, nada apagado) e foi refeita do zero. A primeira tentativa de refazê-la foi censurada por engano no passo 2: o limite de sessão do plano (HTTP 429) chegou com o processo do Claude Code saindo com código 1, caso que a correção do D2 não cobria (a classificação só rodava com código 0). `harness/agente.py` agora classifica também nesse caso (teste com saída 1 em `tests/test_harness.py`) e a execução foi descartada de novo (guardada em `descartadas/`). O harness ganhou: reintento automático quando o agente termina sem resultado (esperas de 1, 2, 4, 8 e 15 min, sem gastar a retentativa) e repetição só da medição quando o resultado parece ambiente doente (até 3 vezes, sem chamar o agente).
**Impacto estimado:** só a inc-03. As demais cadeias da máquina B (inc-08, inc-02, inc-01) estão completas e sem passos suspeitos.
**Decisão:** descartar a execução antiga; a refeita é a que conta.
**Aprovado por:** @DevMiguelDiniz (proposta), @joaomarcelocpa; demais membros (@bernardordm e o outro proponente) em aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03

### D5 — Tentativas iniciais da máquina A descartadas por falha de infraestrutura (Docker)

**Data:** 2026-12-02
**Descoberto por:** @bernardordm
**Passo afetado:** passo 1 (P1/P2) de inc-07, inc-09 e inc-04, em duas tentativas iniciais da máquina A
**Descrição:** as primeiras execuções falharam no passo 1 em menos de 1 s, com transcript vazio. As causas, reproduzidas à mão, foram de ambiente e não do agente: (a) o `docker` do snap, quando a saída vai para arquivo, termina com código 1 sem mensagem (afetou o shell em que o painel foi aberto); (b) `--security-opt no-new-privileges` impede o exec do entrypoint da imagem (`exec /usr/local/bin/mvn-entrypoint.sh: operation not permitted`) neste Docker. O harness registrou as falhas como `erro_do_agente` e censurou as cadeias. Os dados dessas tentativas foram movidos para `descarte/maquina-A/` e as três cadeias foram refeitas do passo 0, com pasta de trabalho e `results/raw/maquina-A/` novos. O código versionado do harness não foi alterado.
**Impacto estimado:** nenhum dado válido: as linhas descartadas não tinham medidas do produto nem dados sobre o agente. As cadeias inc-07, inc-09 e inc-04 estão completas (11 linhas cada) e partem da mesma semente.
**Decisão:** descartar as tentativas iniciais (falha de infraestrutura, não do agente); manter o registro em `descarte/` por transparência. As máquinas B e C com Docker via snap podem ter o mesmo problema: conferir `docker run --rm <imagem> echo ok > arquivo` e `no-new-privileges` antes de iniciar.
**Aprovado por:** @joaomarcelocpa; demais membros (@bernardordm e o outro proponente) em aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03

### D6 — Regressões da inc-05 eram do auxiliar de papel antigo (testes medidos de novo)

**Data:** 2026-12-02
**Descoberto por:** @joaomarcelocpa
**Passo afetado:** passos 6 a 10 da cadeia inc-05 (máquina C)
**Descrição:** a inc-05 rodou com o `PapelNaTela.java` antigo (commit 62a62ef), antes da correção do D3. A partir do P6, a solução do agente troca de papel por um controle que o auxiliar antigo não sabia usar. Com isso, 8 testes de `TarefasUiTest` (regressão) e 1 de aceitação do P6 reprovaram por tempo esgotado, e o CSV registrou `reg_failed = 8` do passo 6 ao 10. Os testes foram medidos de novo a partir de `workspaces/incremental-c05.bundle`, no commit de cada passo, **sem chamar o agente** (mesmo build, mesmo `docker compose`, com o override do P9 a partir do passo 9, e mesmo `medir_testes` do harness):

| Passo (pedido) | auxiliar antigo (coleta) | auxiliar antigo (nova medição) | auxiliar corrigido |
|---|---|---|---|
| 6 (P6) | reg 8, acc 1 | reg 8, acc 1 | **reg 0, acc 0** |
| 7 a 10 (P7 a P10) | reg 8, acc 0 | não medido | **reg 0, acc 0** |

A nova medição com o auxiliar antigo reproduz a coleta, o que confirma que a diferença vem só do auxiliar. Em `results/raw/maquina-C/passos.csv`, só `reg_failed`, `acc_failed` e `flaky` das 5 linhas foram trocados; as linhas originais estão em `results/raw/maquina-C/remedicao-d6/passos-originais-c05.csv`, junto dos JSONs de cada medição e do script (`remedir.py`). O evento `remedicao` foi acrescentado a `execucoes.jsonl`; nada foi apagado.
**Impacto estimado:** a inc-05 passa a não ter nenhuma regressão. Na máquina C sobra 1 evento de regressão (inc-10, P2, 2 testes) em 30 passos, e 1 em 60 com a máquina A. O risco por passo cai de 0,067 para cerca de 0,017, e a simulação de poder (`docs/s02/simulacao-de-poder.md`) foi refeita: o poder de H1 com 10 cadeias cai de 1,00 para 0,71 (0,51 no pior caso do Holm). As demais métricas (arquitetura, diff, duplicação, custo) não dependem do auxiliar e não mudam.
**Nota sobre o D3:** o impacto do D3 dizia que só a inc-03 dependia do novo caminho. A inc-05 (máquina C) também dependia; este desvio corrige os dados dela.
**Decisão:** corrigir os valores pela nova medição, porque a falha era do instrumento de medida e não do código do agente. Não é preciso refazer a cadeia, porque o código de cada passo está no bundle.
**Aprovado por:** @joaomarcelocpa; demais membros (@bernardordm e o outro proponente) em aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03

### D7 — Leitura da auditoria manual feita pelo Claude, e não por um auditor humano

**Data:** 2026-12-03
**Descoberto por:** @joaomarcelocpa
**Passo afetado:** auditoria manual (`auditoria-manual.md`, seção 4); nenhum dado da coleta
**Descrição:** o protocolo trata a leitura manual como padrão-ouro feito por um membro do grupo. Por prazo, a leitura das 20 saídas sorteadas foi feita pelo Claude (Claude Code, `claude-opus-5-5`), a pedido de @joaomarcelocpa, com os mesmos critérios (seção 2.2) e a mesma amostra (seção 3, sorteada antes). Para apoiar a leitura foi escrito `harness/checagens_auditoria.py`, que confere as regras e a documentação sem usar o medidor da coleta. O motivo de cada veredito ficou registrado em `results/auditoria/auditoria.csv`, para que um membro do grupo possa conferir linha a linha.
**Impacto estimado:** os vereditos podem ter os mesmos pontos cegos do agente auditado (outro modelo Claude), o que tende a subestimar os falsos negativos. Os resultados de H1 a H5 não mudam; muda só a força da evidência sobre a validade das métricas (ameaça 3.3).
**Decisão:** manter a leitura como indício, declarada como feita por IA em `auditoria-manual.md` e no relatório, até a conferência humana (`auditoria-manual.md`, seção 4.4).
**Aprovado por:** @joaomarcelocpa, @bernardordm e @DevMiguelDiniz (aprovação assíncrona, registrada por @DevMiguelDiniz em 2026-12-03)

### D8 — Codificação das decisões com os três avaliadores e a leitura do B feita pelo Claude

**Data:** 2026-12-03
**Descoberto por:** @DevMiguelDiniz
**Passo afetado:** nenhum dado da coleta; método da codificação (`codificacao-decisoes.md`, `livro-de-codigos.md`)
**Descrição:** o livro de códigos prevê dois avaliadores (A e B) e o C só para desempatar. Passam a codificar os **três** (A, B e C), cada um de forma independente. O kappa é calculado **por par** (A×B, A×C, B×C, de Cohen) e para os três juntos (de Fleiss); o desempate de uma discordância é por **maioria** (2 de 3). A codificação do avaliador B foi feita pelo Claude (Claude Code), a pedido de @DevMiguelDiniz, sobre os diffs de `results/codificacao/diffs/`, com o livro de códigos congelado e regras operacionais registradas em `codificacao-decisoes.md` (seção 3.5). A codificação do avaliador C também foi feita pelo Claude, a pedido de @joaomarcelocpa, sem consultar o CSV do B e com regras próprias (seção 3.6). O livro de códigos não mudou.
**Impacto estimado:** nenhum nos dados. Com a leitura do B vinda de um modelo da mesma família do agente codificado, o kappa de B com os humanos pode sair maior ou menor que o entre os humanos; por isso o relatório mostra os três pares. Como B e C são leituras do mesmo modelo, o kappa B×C não é concordância entre pessoas; só os pares com o A são.
**Decisão:** manter; registrar a limitação no relatório.
**Aprovado por:** `_pendente_` @bernardordm e @joaomarcelocpa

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
