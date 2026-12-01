# Plano de entrega do Laboratório 5

Elaborado pelo papel B em 2026-12-01, a partir da revisão das issues, do repositório e do que foi construído e medido. **Prazo assumido: 2 dias** (dia 1 = hoje, dia 2 = amanhã). Se o prazo real for mais longo, as folgas aparecem nos blocos finais. Escopo da coleta: `docs/s02/escopo-da-coleta.md`; alterações em relação ao planejamento: `docs/s02/alteracoes-para-o-planejamento.md`.

## 1. Situação real das issues

O que o GitHub mostra não é o que está pronto. Resumo, por papel:

| Issue | Dono | GitHub | Real |
|---|---|---|---|
| #105 harness, aceitação e piloto | B | aberta | harness, testes P1 a P10 e referência prontos; falta o piloto, que será absorvido pela coleta |
| #109 relatório do piloto | C | **fechada** | `relatorio-do-piloto.md` sem dados e sem decisão |
| #112 protocolo congelado | A | **fechada** | texto com campos em branco e **sem a tag `protocolo-v1`**; escopo mudou |
| #113 a #116 (pedidos, livro de códigos, auditoria, ameaças) | A | fechadas | texto pronto; `avaliador-A.csv` e `auditoria.csv` **vazios** (dependem dos transcripts reais) |
| #117 testes P5 a P10 | B | fechada | de fato entregue |
| #118 ambiente e plano | B | aberta | feito, exceto ajustes pós-piloto (agora sem sentido) e conferência nas 3 máquinas |
| #119 coleta | B | aberta | escopo reduzido (10 cadeias incrementais); não iniciada |
| #120 versionamento e validação dos dados | B | aberta | não iniciada |
| #121 segunda codificação | B | aberta | depende dos transcripts |
| #122 poder | C | aberta | refazer com um modo e 10 cadeias |
| #123 a #125 descritiva, modelos, sobrevivência | C | abertas | pipeline pronto para dois modos com dados sintéticos; adaptar a um modo |
| #126 relatório de análise | C | aberta | esqueleto sem números |

**Caminho crítico:** a coleta (100 execuções do agente, 8 a 10 horas por máquina) → validação dos dados → análise → relatório. Tudo que depende de dado real só começa depois que as cadeias saírem, então o trabalho que dá para adiantar sem dados precisa acontecer **durante** a coleta.

## 2. Divisão entre os três integrantes

A coleta é dividida pelas três máquinas do plano. As letras do plano são só rótulos; sugestão de quem fica com cada uma, para que a máquina com 4 cadeias comece primeiro:

| Rótulo no plano | Cadeias | Quem | Por quê |
|---|---|---|---|
| **B** | inc-08, inc-02, inc-03, inc-01 (4) | **@DevMiguelDiniz** | ambiente já montado e imagem construída: começa agora |
| **A** | inc-07, inc-09, inc-04 (3) | **@bernardordm** | menos trabalho de análise depois |
| **C** | inc-10, inc-05, inc-06 (3) | **@joaomarcelocpa** | precisa de tempo livre para adaptar a análise |

Cada um roda, na própria máquina: `python -m harness.executar colecao --maquina <rótulo> --resultados results/raw/maquina-<rótulo> --executar`. As cadeias são independentes, então os três rodam sem coordenação.

### @DevMiguelDiniz (papel B)

| Quando | Tarefa | Issue |
|---|---|---|
| Já | iniciar as 4 cadeias da máquina B | #119 |
| Já | ajudar A e C a montar o ambiente e conferir o `check-env` | #118 |
| Durante a coleta | script de consolidação: junta os `passos.csv` das três máquinas em `results/processed/passos.csv`, mantendo os brutos separados | #120 |
| Durante a coleta | script de validação: colunas do esquema, `run_ok`, retentativas, censura, `flaky`, outliers de custo e duração, checksums dos brutos, `metadados.json` | #120 |
| Quando houver 2 ou 3 cadeias por máquina | rodar a validação nos dados parciais e corrigir o script | #120 |
| Fim da coleta | `validacao-dos-dados.md`, e a segunda codificação da mesma amostra do A | #120, #121 |
| Fim | fechar #118, #119 e #105 com o que foi entregue | |

### @bernardordm (papel A)

| Quando | Tarefa | Issue |
|---|---|---|
| Já | montar o ambiente (guia na seção 3) e iniciar as 3 cadeias da máquina A | #119 |
| Hoje | **decidir com C o escopo novo** (só incremental, 10 cadeias) e atualizar o protocolo: modos, número de cadeias, versão, limites de turnos e tempo; **criar a tag `protocolo-v1`** e reabrir a #112 até lá | #112 |
| Dia 1 | atualizar o planejamento e a proposta: desenho sem regenerado, H4, controle (lista em `alteracoes-para-o-planejamento.md`) | #106 |
| Dia 1 | decidir o que fazer com as lacunas dos pedidos P1, P2, P4, P5, P6, P9: **não mudar o texto** depois da tag; registrar como limitação | #113 |
| Quando houver transcripts | auditoria manual de cerca de 20 saídas e primeira codificação das decisões | #115, #114 |
| Fim | `ameacas-a-validade.md` atualizada (defeitos de teste descobertos pelo piloto), revisão cruzada do relatório | #116 |

### @joaomarcelocpa (papel C)

| Quando | Tarefa | Issue |
|---|---|---|
| Já | montar o ambiente e iniciar as 3 cadeias da máquina C | #119 |
| Hoje | refazer a simulação de poder com um modo e 10 cadeias, e registrar o poder resultante, que é limitação | #122 |
| Dia 1 | adaptar o pipeline `analysis/` a um modo: GLMM sem o termo `modo:passo`, Kaplan-Meier sem log-rank entre modos, remover a diferença pareada e redefinir a família de testes de Holm **antes de ver os dados**; testar com os dados sintéticos | #123, #124, #125 |
| Dia 1 | decidir a linha de base do "efeito além do esperado" sem o regenerado | #124 |
| Quando houver dados validados | rodar o pipeline com um comando e escrever o relatório com números reais | #123 a #126 |
| Fim | relatório de análise (kappa, auditoria, ameaças), reaberta a #109 com os dados do piloto | #126, #109 |

## 3. Preparar o ambiente de cada máquina (cerca de 1 hora, uma vez)

Para A e C. O B já está pronto. Guias: `docs/s01/painel.md` e `docs/s02/ambiente-de-coleta.md`.

1. Docker ativo. Python com `.venv` (`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`), `npm install -g jscpd@5.4.3`, Java 21 e Maven 3.9.
2. `cp .env.example .env` e `chmod 600 .env`. Gerar o token com `claude setup-token` **depois de um `/login` recente** (sessão expirada gera token inválido) e salvar no `.env`. Não definir `ANTHROPIC_API_KEY`.
3. Garantir que nada no terminal sobrepõe o `.env` (`unset CLAUDE_CODE_OAUTH_TOKEN`) e testar a credencial: `python -m harness.credencial` deve responder `ACEITA`.
4. `harness/container/construir-imagem.sh` e `verificar-imagem.sh`; depois `harness/check-env --maquina <rótulo>` deve terminar com "ambiente conforme".
5. Não deixar o computador entrar em suspensão e manter a porta 8080 livre.

O painel local (`python -m painel`) faz todos esses passos com botões.

## 4. Cronograma (horas relativas ao início da coleta)

| Quando | Todos | Entregas |
|---|---|---|
| **H0 a H1** | montar o ambiente (A e C), iniciar a primeira cadeia de cada máquina | credencial aceita, `check-env` conforme |
| **H1 a H11** | cadeias rodando sozinhas (3 a 4 por máquina, de 2 a 2,5 h cada). Em paralelo: B faz os scripts de consolidação e validação, A fecha o protocolo e a tag, C adapta a análise a um modo | protocolo-v1, pipeline de um modo testado nos dados sintéticos |
| **H4 a H6** | **leitura de uso do plano** em cada máquina depois da primeira cadeia: se uma cadeia consome demais, aplicar o plano B (seção 5) | estimativa de consumo real |
| **H11 a H14** | cada um sobe seus brutos (`results/raw/maquina-X`); B consolida e valida; C roda a análise nos dados consolidados | `processed/passos.csv`, `validacao-dos-dados.md` |
| **H14 a H20** | A faz a auditoria manual e a primeira codificação; B a segunda; C produz tabelas, modelos e figuras | `avaliador-A.csv`, `avaliador-B.csv`, `results/` |
| **H20 a H24** | relatório de análise, kappa, ameaças, atualização do planejamento, revisão cruzada, fechar issues | relatório final |

Se o dia terminar antes da coleta, as cadeias que ficaram para o fim da fila são cortadas (seção 5).

## 5. Riscos e plano B

- **Limite do plano Pro estoura.** O harness para sem gravar dado censurado e retoma do mesmo passo quando a janela renova. Se um membro não conseguir completar suas cadeias, as cadeias do **fim da fila** da máquina são abandonadas e registradas em `desvios.md`; a análise usa as cadeias completas. Uma cadeia incompleta no meio **não** é censura: só é censura a cadeia que o próprio agente falhou duas vezes.
- **Menos de 10 cadeias.** A análise segue com o que existir, e o poder menor entra como limitação. Não regerar o plano com semente nova depois de começar (quebra a distribuição por ordem).
- **Defeito em teste durante a coleta.** O mesmo que aconteceu no piloto (lista vazia, paginação): confira os nomes dos testes que falham (`execucoes.jsonl`, campo `testes`) antes de contar como dado. Mudar teste depois da tag é desvio: registrar e remedir pelos workspaces guardados, sem chamar o agente de novo.
- **Máquina cai no meio da cadeia.** Rodar `colecao` de novo continua do próximo passo. Não apagar `~/lab05-harness`.
- **Dados de máquinas diferentes.** Mesma versão do Claude Code e mesmo modelo nas três (`check-env`); `metadados.json` por máquina entra na validação.

## 6. Ações no GitHub

1. **Reabrir #109 e #112** com comentário: foram fechadas sem entrega (relatório vazio; sem tag `protocolo-v1`).
2. **Atualizar a #119** com o escopo reduzido e a divisão por máquina; **#122** com o escopo de um modo; **#123 a #125** com a adaptação a um modo.
3. **Comentar na #105** que o piloto foi absorvido pela coleta (as cadeias de P1 a P10 já cobrem os passos de P1 a P4).
4. Abrir uma issue "Consolidação dos dados das três máquinas" para o script de consolidação, se o grupo quiser rastrear à parte.

## 7. Critérios de entrega

- Pelo menos 8 das 10 cadeias completas (ideal: 10), com `passos.csv` validado e brutos versionados.
- Protocolo com a tag `protocolo-v1` e `desvios.md` atualizado.
- `relatorio-de-analise.md` com H1, H2, H3 e H5 respondidas, evidência e incerteza; kappa; auditoria; ameaças.
- Planejamento atualizado com as alterações de `alteracoes-para-o-planejamento.md`.
- Todo número do relatório reproduzível por um comando a partir de `results/`.
