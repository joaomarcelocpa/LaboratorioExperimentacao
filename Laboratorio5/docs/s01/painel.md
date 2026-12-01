# Painel do Laboratório 5

Interface web local para **executar o laboratório de ponta a ponta**: preparar a máquina, escolher quem está executando, rodar e acompanhar a coleta passo a passo, pausar, parar, retomar e versionar os dados. Roda só na sua máquina.

```bash
cd Laboratorio5
source .venv/bin/activate
python -m painel          # abre o navegador em http://127.0.0.1:8765/?t=<token da sessão>
```

Use sempre o Python do `.venv`. O endereço completo, com o `?t=`, aparece no terminal; sem o token a página recusa.

## Fluxo, em ordem

1. **Guia de setup**: nove passos com os comandos para copiar e o estado de cada um (Docker, Python e ferramentas, **token do Claude Code**, sem chave de API, modelo, teste da credencial, `check-env`, imagem do agente, porta 8080). O campo do token junta as linhas coladas e grava em `.env` (fora do git, permissão 600).
2. **Executar**: você **escolhe a máquina (A, B ou C) e informa seu nome antes de iniciar**. Os dados de cada pesquisador ficam separados em `results/raw/maquina-<X>/` e a escolha só pode ser trocada com a coleta parada. A tela mostra a fila de cadeias da máquina (do plano de execução), o **diagnóstico** do que existe no disco e os controles.
3. **Acompanhar**: o passo em andamento ao vivo (etapas, tempo de cada uma, o que o agente está fazendo, texto do pedido) e as variações em relação ao passo anterior.
4. **Evolução e deterioração**: a visão geral (início × último passo, e quantas cadeias pioraram, por métrica), a evolução passo a passo de cada métrica com a média entre cadeias e um **mapa de calor por cadeia** (vermelho = piorou, verde = melhorou, em relação à semente ou ao passo anterior). Vale para esta máquina ou para todas as que estiverem no repositório. Não há índice composto: cada métrica é mostrada separadamente, como manda o protocolo.
5. **Passos e métricas**: para cada cadeia, gráficos por passo (comportamento, arquitetura, localidade, complexidade, tamanho, esforço, custo) e o detalhe de cada passo, com tempos, testes que falharam, violações, tentativas do agente e o que o agente fez no transcript.
6. **Qualidade do código**: coesão, acoplamento, classes grandes e testes do agente (`docs/s02/metricas-de-qualidade-adicionais.md`), **medidas e registradas automaticamente depois de cada passo**; o botão recalcula pelo histórico de commits.
7. **Dados e versionamento**: arquivos da máquina e o commit local de `results/raw/maquina-<X>/`.
8. **Glossário**: o que cada medida quer dizer, em linguagem simples, e o que significa "subir é pior".

## Controles da coleta

| Botão | O que faz |
|---|---|
| **Iniciar / Retomar** | confere o ambiente, limpa containers que sobraram e roda as cadeias da máquina, uma depois da outra |
| **Pausar** | termina o passo atual e espera, com o processo vivo, até você continuar. Nada se perde |
| **Continuar** | tira a pausa |
| **Parar ao fim do passo** | termina o passo atual e encerra |
| **Parar agora** | interrompe na hora. O passo em andamento fica incompleto e é refeito na retomada |

A coleta roda **destacada do painel** (processo próprio, saída em `colecao.log`, sem deixar o computador suspender): fechar o painel não a interrompe e ele volta a enxergá-la.

### Retomada
Antes de iniciar ou retomar, o **diagnóstico** (também `python -m harness.executar diagnostico --maquina X`) mostra, por cadeia, o que foi gravado e o que está incompleto, e diz o que será feito:

| Situação encontrada | O que a retomada faz |
|---|---|
| passo commitado, mas sem linha no CSV | descarta esse commit, arquiva o transcript da tentativa interrompida e refaz o passo |
| alterações soltas no workspace (parada no meio do passo) | descarta as alterações e reinicia do último commit |
| pasta de trabalho antiga sem nenhuma linha no CSV | move para o lado (nada é apagado) e começa do zero |
| containers `lab05-*` e volumes de uma execução interrompida | removidos antes de começar |
| linhas no CSV, mas o workspace sumiu ou não confere | **não retoma sozinho**: bloqueia e pede para registrar como desvio |
| porta 8080 ocupada, CSV inválido | bloqueia, com a explicação |

## Dados por pesquisador (`results/raw/maquina-<X>/`)
`passos.csv`, `execucoes.jsonl`, `transcripts/`, `workspaces/*.bundle`, `qualidade/*.csv`, `ambiente-*.json` e `pesquisador.json` são versionados (botão "Fazer commit local"; o push é seu). `progresso.json`, `coleta.pid`, `PAUSAR`, `PARAR` e `colecao.log` são de controle e ficam de fora (`results/raw/.gitignore`).

## Segurança

- escuta só em `127.0.0.1`, recusa `Host` e `Origin` externos e exige o token da sessão;
- só executa uma lista fechada de ações, com argumentos validados; nunca recebe comando livre;
- nunca mostra nem devolve a credencial: grava o token em `.env` e só informa se está definido;
- ações que gastam o plano (iniciar a coleta, testar credencial), pararem na hora e versionarem exigem confirmação explícita.
