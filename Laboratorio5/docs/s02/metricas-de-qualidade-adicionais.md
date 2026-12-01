# Métricas de qualidade adicionais (adição pós-protocolo)

**Status:** adição **exploratória**, proposta pelo papel B (@DevMiguelDiniz) em 2026-12-02, depois dos testes iniciais do piloto e **depois da tag `protocolo-v1`**. Não altera o protocolo da coleta, nem o esquema congelado do CSV por passo, nem o que o agente recebe. A confirmar com os papéis A e C (registrada em `desvios.md`).

## Por que
O CSV por passo mede arquitetura (5 regras, ciclos), localidade, complexidade máxima, duplicação, LOC e deriva documental, mas não mede **coesão**, **classes que concentram responsabilidades** nem a **qualidade dos testes que o próprio agente escreve** (só `src/main` entra no tamanho). Estas métricas cobrem essa lacuna.

## Quando são medidas
- **Automaticamente, depois de cada passo** (inclusive a semente, passo 0): o harness tem uma etapa "Qualidade do código" entre "Mede o código" e "Grava a linha". Ela mede o estado do passo e grava uma linha em `results/raw/maquina-<X>/qualidade/incremental-cNN.csv` e o evento `qualidade` no `execucoes.jsonl`. Leva segundos e não gasta o plano.
- **Nunca derruba um passo:** se a medida falhar, o harness só registra `qualidade_falhou` e segue; dá para recalcular depois pelo commit.
- **Idempotente por passo:** se um passo é refeito na retomada, a linha dele é substituída, não duplicada.
- A cobertura por JaCoCo (lenta, roda os testes) fica desligada por padrão; `HARNESS_COBERTURA=1` a liga.
- Cadeias feitas antes desta função (como parte da `inc-08`) podem ser recalculadas pelo histórico de commits (`--historico`, `--bundle` ou o botão da aba Qualidade).
- O painel mostra a evolução na aba **Evolução e deterioração** (visão geral, evolução por passo e mapa de calor por cadeia), para esta máquina ou para todas as que estiverem no repositório.

## Como não mexe nos dados da coleta
- O harness agora guarda o repositório de cada cadeia em `results/raw/maquina-<X>/workspaces/incremental-cNN.bundle` (git bundle). Assim as métricas podem ser calculadas a qualquer momento e por qualquer membro, sem acesso ao disco da máquina.
- Saída em arquivo separado: `qualidade/` de cada máquina (consolidado depois com `python -m metrics.qualidade --consolidar results/raw --saida results/processed/qualidade/qualidade.csv`). O `passos.csv` não ganha colunas.

```bash
python -m metrics.qualidade --bundle results/raw/maquina-B/workspaces/incremental-c08.bundle \
    --cadeia 8 --saida results/raw/maquina-B/qualidade/incremental-c08.csv   # recalcula um instantâneo por passo
python -m metrics.qualidade --historico ~/lab05-harness/incremental-c08/ws --cadeia 8 --saida ...   # direto do workspace
python -m metrics.qualidade --workspace <pasta> [--cobertura]                                       # um estado só
```

## O que é medido

**Produção (`src/main`), por tipo e agregado por passo**

| Medida | Definição | O que sinaliza |
|---|---|---|
| `wmc` | soma da complexidade ciclomática dos métodos da classe (CK) | classe com muita lógica |
| `lcom4` | componentes conexos entre métodos de instância, ligados por campo compartilhado ou chamada (Hitz e Montazeri) | 2 ou mais: a classe faz mais de uma coisa |
| `tcc` | fração de pares de métodos que usam um campo em comum (Bieman e Kang) | baixa: pouca coesão |
| `cbo` | tipos **do projeto** que a classe cita (CK) | acoplamento |
| `prod_loc_maxima_classe`, `prod_gini_loc` | maior classe e concentração das linhas entre as classes | uma classe cresce mais que as outras |
| `prod_classes_grandes` | `LOC ≥ 300` ou `métodos ≥ 20` ou `WMC ≥ 47` | tamanho |
| `prod_classes_deus` | **grande E pouco coesa** (`LCOM4 ≥ 2` ou `TCC < 1/3`), à la Lanza e Marinescu | "classe que faz tudo" |
| `prod_metodos_longos`, `..._muitos_parametros` | métodos acima de 30 linhas; acima de 5 parâmetros | métodos difíceis de manter |
| `prod_params_construtor_max` | maior construtor | dependências demais numa classe |

**Testes que o agente escreveu (`src/test`)**

| Medida | Definição |
|---|---|
| `teste_metodos`, `teste_classes`, `teste_loc`, `teste_razao_loc` | volume de testes e razão testes/produção |
| `teste_asserc_por_teste`, `teste_sem_asserc` | testes com poucas ou nenhuma asserção |
| `teste_desabilitados`, `teste_com_sleep` | testes desligados ou que dormem (frágeis) |
| `tipos_prod_citados_em_teste` | fração dos tipos de produção citados em algum teste (aproximação de quanto do código é exercitado) |
| `cobertura_linhas`, `cobertura_ramos` | JaCoCo, opcional (`--cobertura`), roda os testes do workspace |

Os limites acima são **convenções deste estudo**, tiradas da literatura e fixadas antes da coleta (nenhum foi ajustado olhando os dados das cadeias). Todos ficam em constantes no início de `metrics/qualidade.py`. A análise deve reportar **distribuições** (máximo, média), e não só as contagens por limite.

## Limitações (a declarar nas ameaças ao construto)
- A análise é **estática e aproximada** (árvore sintática, sem resolver tipos): `cbo` conta só tipos do projeto, o acesso a campo é por nome, e as linhas de código ignoram só linhas em branco e de comentário.
- **LCOM4 é alto por construção em controladores hexagonais** (um campo, ou "porta", por caso de uso) e em classes sem estado. Por isso a coesão só é calculada para tipos com campos, e "classe deus" exige tamanho e pouca coesão juntos.
- Medem **sinais de manutenibilidade**, não qualidade em sentido amplo: sem legibilidade, nomes, segurança ou desempenho.
- A medida dos testes é de **estrutura** (quantidade, asserções, cobertura), não de **poder de detecção de defeitos**. Teste de mutação (por exemplo PIT) seria o passo seguinte, e é caro.
- Exploratórias: **não entram na família de testes de Holm** do plano de análise (a família deve ser declarada antes de ver os dados). Servem para descrever e para a auditoria manual.

## Primeira leitura (cadeia 1 incremental do piloto, P1 a P4; só para ver que as medidas fazem sentido)
Do P0 ao P4: tipos de 22 para 49, maior classe de 47 para 146 linhas, maior WMC de 13 para 40, Gini de 0,46 para 0,62, métodos longos de 0 para 3, razão testes/produção de 1,28 para 0,81 (o agente escreveu testes, mas proporcionalmente menos que a semente), asserções por teste de 1,7 para 2,3. A classe que mais cresce é a de serviço do pedido de importação. Nenhuma classe virou "deus" pelos limites. São dados de **uma** cadeia e não permitem conclusão.
