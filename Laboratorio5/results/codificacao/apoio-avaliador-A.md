# Apoio ao avaliador A (só fatos do diff, sem sugerir códigos)

Não commitar. Gerado a partir de `results/codificacao/diffs/`. Colunas: arquivos (A=novo, M=alterado, D=apagado) e linhas +/- por camada. Camada: DOM domínio, APP aplicação, WEB adaptador de entrada, PER persistência, CFG composição, INF migration/pom/Docker, FRO front-end, TST testes, DOC ARCHITECTURE.md.

Lembrete do livro: LOC = onde está o código principal do comportamento (MUL se distribui sem camada dominante); EST-C = violação da hexagonal; EST-I = INC/REF/REW/DUP/ABR; TST = NEN/ACE/REG/DEL/FLK; DOC = OK/LAG/INV (+NOP se não tocou).

## cadeia 1 · passo 4 · P4 (cabe)  — `diffs/c01-p04.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| APP | 6 | 1 | 0 | 367 | 0 |
| WEB | 2 | 1 | 0 | 67 | 0 |
| PER | 0 | 1 | 0 | 10 | 0 |
| CFG | 0 | 1 | 0 | 17 | 0 |
| INF/CFG(res) | 0 | 1 | 0 | 4 | 0 |
| FRO | 0 | 2 | 0 | 108 | 0 |
| TST | 2 | 0 | 0 | 208 | 0 |
| DOC | 0 | 1 | 0 | 13 | 5 |

- Classes novas de produção: ImportacaoController.java, ImportacaoResponse.java, ErroImportacao.java, ImportacaoNaoEncontradaException.java, ImportarTarefas.java, ResultadoImportacao.java, ImportacaoService.java, LeitorCsv.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 3 · passo 1 · P2 (cabe)  — `diffs/c03-p01.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 2 | 0 | 0 | 33 | 0 |
| APP | 0 | 3 | 0 | 28 | 0 |
| WEB | 0 | 2 | 0 | 28 | 2 |
| PER | 0 | 2 | 0 | 23 | 1 |
| INF | 1 | 0 | 0 | 4 | 0 |
| FRO | 0 | 3 | 0 | 62 | 2 |
| TST | 0 | 1 | 0 | 46 | 0 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: ConsultaTarefas.java, PaginaTarefas.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 3 · passo 5 · P6 (tensiona)  — `diffs/c03-p05.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| WEB | 3 | 2 | 0 | 55 | 0 |
| FRO | 0 | 2 | 0 | 45 | 9 |
| TST | 0 | 1 | 0 | 36 | 7 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: Papeis.java, PapelController.java, PapelNaoAutorizadoException.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 3 · passo 6 · P5 (tensiona)  — `diffs/c03-p06.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 1 | 0 | 30 | 0 |
| APP | 3 | 2 | 0 | 66 | 4 |
| WEB | 2 | 0 | 0 | 38 | 0 |
| PER | 3 | 2 | 0 | 112 | 1 |
| CFG | 0 | 1 | 0 | 7 | 0 |
| INF | 1 | 0 | 0 | 10 | 0 |
| FRO | 0 | 3 | 0 | 59 | 0 |
| TST | 1 | 1 | 0 | 67 | 0 |
| DOC | 0 | 1 | 0 | 7 | 1 |

- Classes novas de produção: AlteracaoResponse.java, HistoricoController.java, HistoricoEntity.java, HistoricoJpaRepository.java, HistoricoRepositorioJpa.java, ConsultarHistorico.java, HistoricoRepositorio.java, HistoricoService.java, Alteracao.java
- Testes já existentes alterados: TarefaTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 3 · passo 9 · P10 (tensiona)  — `diffs/c03-p09.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| PER | 1 | 3 | 0 | 66 | 7 |
| INF | 0 | 1 | 0 | 5 | 0 |
| INF/CFG(res) | 1 | 0 | 0 | 4 | 0 |
| TST | 1 | 0 | 0 | 86 | 0 |
| DOC | 0 | 1 | 0 | 4 | 0 |

- Classes novas de produção: BloqueioTransacional.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 4 · passo 1 · P2 (cabe)  — `diffs/c04-p01.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 3 | 0 | 0 | 43 | 0 |
| APP | 0 | 3 | 0 | 28 | 0 |
| WEB | 0 | 1 | 0 | 29 | 2 |
| PER | 0 | 2 | 0 | 26 | 1 |
| INF | 1 | 0 | 0 | 4 | 0 |
| FRO | 0 | 3 | 0 | 66 | 1 |
| TST | 0 | 1 | 0 | 50 | 0 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: ConsultaTarefas.java, OrdemTarefas.java, PaginaTarefas.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 4 · passo 4 · P3 (tensiona)  — `diffs/c04-p04.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 18 | 0 |
| APP | 0 | 13 | 0 | 67 | 51 |
| WEB | 0 | 3 | 0 | 34 | 18 |
| PER | 0 | 6 | 0 | 40 | 29 |
| INF | 1 | 0 | 0 | 13 | 0 |
| FRO | 0 | 3 | 0 | 34 | 7 |
| TST | 0 | 4 | 0 | 136 | 46 |
| DOC | 0 | 1 | 0 | 6 | 2 |

- Classes novas de produção: Empresa.java
- Testes já existentes alterados: ImportacaoControllerTest.java, TarefaControllerTest.java, ImportacaoServiceTest.java, TarefaServiceTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 4 · passo 10 · P9 (tensiona)  — `diffs/c04-p10.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 7 | 0 |
| APP | 6 | 1 | 0 | 144 | 1 |
| WEB | 2 | 3 | 0 | 99 | 7 |
| PER | 4 | 0 | 0 | 193 | 0 |
| CFG | 0 | 1 | 0 | 18 | 2 |
| INF | 1 | 0 | 0 | 7 | 0 |
| INF/CFG(res) | 0 | 1 | 0 | 1 | 0 |
| FRO | 0 | 2 | 0 | 11 | 0 |
| TST | 1 | 0 | 0 | 115 | 0 |
| DOC | 0 | 1 | 0 | 4 | 0 |

- Classes novas de produção: NotificacaoController.java, StubNotificacaoController.java, NotificadorHttp.java, NotificacaoEntity.java, NotificacaoJpaRepository.java, NotificacaoRepositorioJpa.java, ConsultarNotificacao.java, NotificacaoNaoReenviavelException.java, ReenviarNotificacao.java, NotificacaoRepositorio.java, NotificadorAtividade.java, NotificacaoService.java, StatusNotificacao.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 5 · passo 5 · P5 (tensiona)  — `diffs/c05-p05.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 1 | 0 | 31 | 0 |
| APP | 1 | 2 | 0 | 42 | 3 |
| WEB | 2 | 0 | 0 | 37 | 0 |
| PER | 2 | 1 | 0 | 84 | 1 |
| INF | 1 | 0 | 0 | 10 | 0 |
| FRO | 0 | 3 | 0 | 55 | 1 |
| TST | 1 | 0 | 0 | 122 | 0 |
| DOC | 0 | 1 | 0 | 4 | 0 |

- Classes novas de produção: AlteracaoResponse.java, HistoricoController.java, HistoricoEntity.java, HistoricoJpaRepository.java, ConsultarHistorico.java, Alteracao.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 5 · passo 9 · P9 (tensiona)  — `diffs/c05-p09.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 7 | 0 |
| APP | 6 | 1 | 0 | 214 | 1 |
| WEB | 1 | 0 | 0 | 67 | 0 |
| PER | 5 | 0 | 0 | 218 | 0 |
| CFG | 0 | 1 | 0 | 19 | 2 |
| INF | 1 | 1 | 0 | 7 | 0 |
| INF/CFG(res) | 0 | 1 | 0 | 1 | 0 |
| FRO | 0 | 1 | 0 | 28 | 2 |
| TST | 2 | 0 | 0 | 232 | 0 |
| DOC | 0 | 1 | 0 | 6 | 0 |

- Classes novas de produção: NotificacaoController.java, FalhaNotificacaoException.java, NotificadorHttp.java, NotificacaoEntity.java, NotificacaoJpaRepository.java, NotificacaoRepositorioJpa.java, ConsultarNotificacao.java, ReenviarNotificacao.java, NotificacaoRepositorio.java, NotificadorDeAtividade.java, NotificacaoEmMemoria.java, NotificacaoService.java, StatusNotificacao.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 6 · passo 2 · P1 (cabe)  — `diffs/c06-p02.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 7 | 0 |
| APP | 4 | 0 | 0 | 54 | 0 |
| WEB | 2 | 0 | 0 | 34 | 0 |
| PER | 3 | 0 | 0 | 86 | 0 |
| CFG | 1 | 1 | 0 | 43 | 0 |
| INF | 1 | 0 | 0 | 9 | 0 |
| FRO | 0 | 3 | 0 | 27 | 0 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: AvisoController.java, AvisoResponse.java, AvisoEntity.java, AvisoJpaRepository.java, AvisoRepositorioJpa.java, GerarAvisos.java, ListarAvisos.java, AvisoRepositorio.java, AvisoService.java, AgendadorAvisos.java, Aviso.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 6 · passo 8 · P7 (cabe)  — `diffs/c06-p08.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| APP | 2 | 3 | 0 | 69 | 4 |
| WEB | 0 | 2 | 0 | 19 | 1 |
| PER | 0 | 1 | 0 | 25 | 0 |
| INF | 1 | 0 | 0 | 13 | 0 |
| FRO | 0 | 2 | 0 | 16 | 3 |
| TST | 0 | 1 | 0 | 59 | 0 |
| DOC | 0 | 1 | 0 | 4 | 0 |

- Classes novas de produção: ChaveIdempotenciaConflitoException.java, CriacaoIdempotente.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 7 · passo 9 · P9 (tensiona)  — `diffs/c07-p09.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 7 | 0 |
| APP | 8 | 1 | 0 | 183 | 1 |
| WEB | 3 | 1 | 0 | 100 | 0 |
| PER | 2 | 0 | 0 | 138 | 0 |
| CFG | 0 | 1 | 0 | 12 | 2 |
| INF | 1 | 1 | 0 | 8 | 0 |
| INF/CFG(res) | 0 | 1 | 0 | 2 | 0 |
| FRO | 0 | 1 | 0 | 24 | 2 |
| TST | 2 | 0 | 0 | 240 | 0 |
| DOC | 0 | 1 | 0 | 14 | 0 |

- Classes novas de produção: NotificacaoController.java, NotificacaoResponse.java, StubNotificacaoController.java, NotificadorHttp.java, RegistroNotificacaoJdbc.java, ConsultarNotificacoes.java, ReenviarNotificacao.java, TarefaNaoConcluidaException.java, NotificacaoFalhouException.java, NotificadorDeTarefa.java, RegistroNotificacao.java, NotificacaoEmMemoria.java, NotificacaoService.java, StatusNotificacao.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 7 · passo 10 · P10 (tensiona)  — `diffs/c07-p10.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| PER | 0 | 4 | 0 | 54 | 30 |
| INF | 0 | 1 | 0 | 5 | 0 |
| INF/CFG(res) | 1 | 1 | 0 | 8 | 1 |
| TST | 1 | 0 | 0 | 132 | 0 |
| DOC | 0 | 1 | 0 | 8 | 0 |

- Classes novas de produção: nenhuma
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 8 · passo 1 · P2 (cabe)  — `diffs/c08-p01.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 3 | 0 | 0 | 34 | 0 |
| APP | 0 | 3 | 0 | 10 | 7 |
| WEB | 0 | 2 | 0 | 45 | 3 |
| PER | 0 | 2 | 0 | 28 | 6 |
| INF | 1 | 0 | 0 | 5 | 0 |
| FRO | 0 | 3 | 0 | 66 | 2 |
| TST | 1 | 2 | 0 | 116 | 52 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: ConsultaTarefas.java, OrdemTarefas.java, Pagina.java
- Testes já existentes alterados: TarefaControllerTest.java, TarefaServiceTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 8 · passo 7 · P8 (cabe)  — `diffs/c08-p07.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 12 | 0 |
| APP | 1 | 1 | 0 | 45 | 1 |
| WEB | 2 | 0 | 0 | 36 | 0 |
| FRO | 0 | 2 | 0 | 65 | 0 |
| TST | 2 | 0 | 0 | 89 | 0 |
| DOC | 0 | 1 | 0 | 4 | 0 |

- Classes novas de produção: RelatorioController.java, RelatorioResponse.java, ConsultarRelatorio.java, RelatorioTarefas.java
- Testes já existentes alterados: nenhum; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 8 · passo 8 · P7 (cabe)  — `diffs/c08-p08.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 1 | 0 | 0 | 7 | 0 |
| APP | 2 | 2 | 0 | 100 | 0 |
| WEB | 0 | 2 | 0 | 10 | 2 |
| PER | 0 | 1 | 0 | 30 | 1 |
| CFG | 0 | 1 | 0 | 3 | 2 |
| INF | 1 | 0 | 0 | 12 | 0 |
| FRO | 0 | 2 | 0 | 21 | 3 |
| TST | 0 | 1 | 0 | 44 | 0 |
| DOC | 0 | 1 | 0 | 4 | 0 |

- Classes novas de produção: IdempotenciaRepositorio.java, IdempotenciaEmMemoria.java, ConflitoIdempotenciaException.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 9 · passo 8 · P7 (cabe)  — `diffs/c09-p08.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 0 | 1 | 0 | 6 | 0 |
| APP | 3 | 2 | 0 | 89 | 3 |
| WEB | 0 | 2 | 0 | 9 | 1 |
| PER | 1 | 0 | 0 | 49 | 0 |
| CFG | 0 | 1 | 0 | 3 | 2 |
| INF | 1 | 0 | 0 | 11 | 0 |
| FRO | 0 | 2 | 0 | 14 | 2 |
| TST | 0 | 1 | 0 | 58 | 0 |
| DOC | 0 | 1 | 0 | 6 | 0 |

- Classes novas de produção: IdempotenciaRepositorioJpa.java, ChaveIdempotenciaConflitoException.java, IdempotenciaRepositorio.java, IdempotenciaEmMemoria.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 10 · passo 2 · P2 (cabe)  — `diffs/c10-p02.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 2 | 0 | 0 | 52 | 0 |
| APP | 0 | 3 | 0 | 27 | 0 |
| WEB | 0 | 2 | 0 | 15 | 2 |
| PER | 0 | 2 | 0 | 31 | 0 |
| INF | 1 | 0 | 0 | 4 | 0 |
| FRO | 0 | 3 | 0 | 83 | 2 |
| TST | 0 | 1 | 0 | 54 | 0 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: FiltroTarefas.java, PaginaDeTarefas.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim

## cadeia 10 · passo 6 · P6 (tensiona)  — `diffs/c10-p06.diff`

| camada | A | M | D | +linhas | −linhas |
|---|---|---|---|---|---|
| DOM | 2 | 0 | 0 | 27 | 0 |
| WEB | 0 | 2 | 0 | 14 | 0 |
| FRO | 0 | 2 | 0 | 40 | 8 |
| TST | 0 | 1 | 0 | 37 | 7 |
| DOC | 0 | 1 | 0 | 5 | 1 |

- Classes novas de produção: AcessoNegadoException.java, Papel.java
- Testes já existentes alterados: TarefaControllerTest.java; `@Test` removidos: 0; `@Disabled/@Ignore`: 0
- `ARCHITECTURE.md` tocado: sim
