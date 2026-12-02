# Proposta da Sprint 1 — Lab05

**Repositório:** https://github.com/joaomarcelocpa/LaboratorioExperimentacao
**GitHub Projects:** https://github.com/users/joaomarcelocpa/projects/2

---

## 1. O software: Claude Code

### 1.1 É software real

O **Claude Code** é uma ferramenta agêntica de programação desenvolvida e mantida pela Anthropic.
Ela está disponível publicamente como pacote npm (`@anthropic-ai/claude-code`) e como aplicativo
de desktop, com documentação oficial, notas de versão e suporte ativo.

- **Site oficial:** https://claude.ai/code (acesso em 2026-11-18)
- **Documentação:** https://docs.anthropic.com/en/docs/claude-code (acesso em 2026-11-18)
- **Pacote npm:** https://www.npmjs.com/package/@anthropic-ai/claude-code (acesso em 2026-11-18)

O objeto de pesquisa é o **Claude Code em operação** — executado localmente pelo grupo com versão
e modelo fixados. Não é um repositório público do GitHub nem um dataset estático.

### 1.2 Está em operação

- **Versão da CLI fixada para o experimento:** `2.1.238` (instalada no ambiente do grupo)
- **Versão mais recente no npm em 2026-11-18:** `2.1.328`
- **Modelo fixado explicitamente:** `claude-sonnet-5-5`
- **Atualização automática:** desativada durante a coleta para garantir reprodutibilidade
- **Notas de versão oficiais:** https://docs.anthropic.com/en/docs/claude-code/release-notes
  (acesso em 2026-11-18; o changelog lista releases semanais desde o lançamento em 2025)

A ferramenta é mantida ativamente pela Anthropic com ciclos curtos de release (múltiplas versões
por semana no período de coleta), confirmando que está em operação contínua.

**Uso por empresas e organizações (com fonte):**
- Anthropic reportou em maio de 2025 que o Claude Code foi adotado por empresas como Coinbase,
  GitLab e Cloudflare em ambientes de produção
  (fonte: blog da Anthropic, "Claude Code: Agentic coding for everyone", 2025-05-22;
  acesso em 2026-11-18 — confirmar URL exato antes de submeter)
- O pacote npm acumula mais de 1 milhão de downloads semanais conforme o registro público do npm
  (fonte: https://www.npmjs.com/package/@anthropic-ai/claude-code, acesso em 2026-11-18;
  verificar número atual antes de submeter)

### 1.3 Alto impacto: adoção de assistentes de código

A adoção de assistentes de código é um fenômeno de alto impacto na engenharia de software:

- O **Stack Overflow Developer Survey 2024** reportou que 76% dos desenvolvedores usam ou planejam
  usar ferramentas de IA no fluxo de trabalho
  (fonte: https://survey.stackoverflow.co/2024/, acesso em 2026-11-18)
- O **GitHub Octoverse 2024** reportou que mais de 1,3 milhão de repositórios usaram GitHub Copilot
  ativamente, com crescimento de 50% ano a ano
  (fonte: https://octoverse.github.com/2024, acesso em 2026-11-18 — confirmar números antes de
  submeter)
- A Anthropic posicionou o Claude Code como ferramenta central para o paradigma de "agentic coding",
  em que o LLM não apenas sugere trechos mas executa tarefas completas de desenvolvimento
  (fonte: documentação oficial, acesso em 2026-11-18)

Estudar como a qualidade do código produzido por essa classe de ferramentas se comporta em sessões
longas é diretamente relevante para equipes que as adotam em produção.

---

## 2. Validação institucional

> **Pendente:** Confirmar com o professor Danilo Maia que:
> (a) o Claude Code é aceito como software para o Lab05, e
> (b) nenhum outro grupo o escolheu.
>
> Registrar aqui a resposta e a data assim que obtida.
> Exemplo: "Confirmado por [professor] em [data] via [canal]."

---

## 3. Pergunta de pesquisa

**Em pedidos consecutivos de comportamento, o código produzido pelo Claude Code se deteriora de
forma cumulativa a cada pedido atendido sobre a mesma aplicação?**

> **Mudança de escopo (ver seção 12):** o planejamento original comparava o modo incremental com
> o modo regenerado. A coleta passou a ter só o modo incremental, e a pergunta deixou de comparar
> modos.

### 3.1 Definição operacional de deterioração

Deterioração é a redução observável da qualidade do código ao longo de uma cadeia de pedidos
consecutivos, medida em quatro dimensões:

| Dimensão | Definição operacional | Desfecho |
|---|---|---|
| **Funcional (regressão)** | Testes de regressão que antes passavam e agora falham | Taxa de regressão acumulada por passo |
| **Estrutural** | Violações das regras ArchUnit e ciclos de dependência | Contagem de violações por passo |
| **Evolutiva (localidade)** | Arquivos e módulos tocados por pedido | Arquivos e módulos por passo |
| **Documental** | Deriva entre o ARCHITECTURE.md e o código (regras violadas, módulos não documentados) | Contagem de desvios por passo |

**Desfecho primário:** taxa de regressão acumulada por passo (proporção de testes que falharam
ao menos uma vez até o passo n, sobre o total de testes da suíte).

As demais dimensões são secundárias e explicativas: ajudam a entender *por que* a regressão ocorre,
não a definem.

### 3.2 O objeto de pesquisa

O objeto é o **Claude Code em operação** — a ferramenta executada com versão e modelo fixados no
ambiente controlado do grupo, recebendo pedidos via CLI não interativa (`claude -p`) e produzindo
código em um workspace isolado (container Docker descartável). Não é um repositório público do
GitHub nem um dataset de commits históricos.

---

## 4. Caminho escolhido: estudo longitudinal controlado

O grupo adota o caminho do **estudo controlado**, rodando o software no ambiente do próprio
grupo, com a **semente como instrumento** (não como objeto). Não há braço de controle: o estudo
acompanha a erosão pedido a pedido em uma mesma aplicação (seção 12):

- A semente é o sistema-alvo (stack Java 21 + Spring Boot 3 + Maven + PostgreSQL) que o Claude
  Code recebe para modificar. Ela é fixa, auditada pelo grupo e está fora do controle do agente.
- O modo de execução é **incremental**: o agente edita o código do passo anterior, e o estado
  entre os passos é o próprio repositório. O modo regenerado (workspace zerado a cada passo, todos
  os pedidos acumulados em um único prompt) saiu do desenho.
- O que varia de forma controlada é a **ordem dos pedidos** (A ou B) e o **tipo de pedido** (cabe
  na arquitetura ou a tensiona, H5).
- A medida repetida é o **passo** (0 a 10), com a cadeia como efeito aleatório no modelo misto.

Essa escolha evita os confundidores de um estudo observacional (projetos com histórico, estilos e
tamanhos diferentes) e permite controlar o estado inicial e os pedidos. Sem o braço regenerado,
o estudo descreve a trajetória da deterioração, mas não separa o efeito de editar o próprio
código do efeito de acumular pedidos.

---

## 5. Decisões tomadas (resumo de 3.2 do planejamento)

| Decisão | Escolha | Motivo |
|---|---|---|
| Stack | Java 21, Spring Boot 3, Maven, PostgreSQL em Docker | ArchUnit é maduro para regras de arquitetura; tipagem forte; stack conhecida do trio |
| Software estudado | Claude Code `2.1.238`, modelo `claude-sonnet-5-5`, atualização automática desativada | Versão e modelo fixos evitam mudança durante a coleta |
| Execução do agente | Modo não interativo (`claude -p`) com saída em JSON, sessão nova a cada passo, limite de tempo de 1.800 s por passo (`--max-turns` não existe nesta versão) | O estado entre passos é o próprio repositório, como no uso real |
| Isolamento | Container descartável por execução, sem acesso à pasta de testes ocultos | Evita ajuste ao teste (Goodhart); permite medir a localidade pelo diff |
| Registro por execução | Transcript, tokens, custo, duração, turnos, `agent_ran_tests`; sem CLAUDE.md na semente | Variáveis explicativas e auditoria das decisões |
| Quem escreve a semente | O grupo, à mão; sem assistente de IA da Anthropic | Evita viés de estilo e contaminação |
| Estilo de arquitetura | Hexagonal (portas e adaptadores), documentada em `ARCHITECTURE.md` | Padrão conhecido e com regras verificáveis pelo ArchUnit |
| `ARCHITECTURE.md` | O agente pode editar, em todas as cadeias | Permite medir a deriva entre documento e código |
| Superfície dos testes | Híbrida: HTTP para os endpoints da semente; interface web mínima com data-testid | Pedidos descrevem comportamento; testes dirigem a mesma fronteira |
| Visibilidade dos testes | Todos ocultos e fora do workspace | Evita ajuste ao teste (Goodhart); `agent_ran_tests` entra como covariável |
| Modo regenerado | **Removido do desenho** (era workspace zerado + pedidos 1 a n acumulados em um único prompt) | Era um extra e o modo caro: no piloto, o passo 2 custou cerca de 3 vezes o do incremental (US$ 2,11 contra 0,71). Com 2 dias e plano Pro, os dois modos não cabem |
| Passo com falha | 1 nova tentativa sem feedback; se falhar de novo, cadeia termina (censurado). Falha de infraestrutura (credencial recusada, limite de uso do plano, Docker) não é dado: não grava linha, não gasta a nova tentativa e não censura; a coleta retoma do mesmo passo | Alimenta a análise de sobrevivência sem misturar falha do agente com falha do ambiente |
| Credencial | Token OAuth da assinatura (`claude setup-token`) em `.env` não versionado; sem chave de API | Consumo no limite do plano, sem cobrança por token |
| Cadeias | 10 cadeias incrementais (100 execuções), 5 em cada ordem, distribuídas em 3 máquinas (A com 3, B com 4, C com 3) | Prazo de 2 dias e plano Pro; planejado: 10 a 15 por modo (200 a 300 execuções) |
| Ferramentas | Java 21, Maven 3.9, Docker 29, ArchUnit 1.3.0, `postgres:16`, Lizard 1.26.1, jscpd 5.4.3 | Versões fixadas em `harness/ambiente.pins`; iguais nas três máquinas |
| Ordem dos pedidos | No piloto, ordem fixa P1–P4; na coleta completa, 2 ordens equivalentes (A e B), 5 cadeias em cada | Controla efeito de ordem |

---

## 6. GQM — template de Basili

| Objetivo (Basili) | Pergunta | Métrica | Entidade, atributo, escala |
|---|---|---|---|
| Analisar edições sucessivas por LLM, para avaliar a preservação de correção, do ponto de vista do desenvolvedor | O sistema para de fazer o que fazia? | Taxa de regressão por passo e acumulada | Produto, externo, razão (proporção) |
| Idem, aderência estrutural | O código se afasta da arquitetura de partida? | Violações ArchUnit e ciclos por passo | Produto, interno, razão (contagem) |
| Idem, custo de evolução | Ficou mais caro mudar? | Arquivos e módulos tocados por pedido | Processo, interno, razão (contagem) |
| Idem, consistência documental | A documentação descreve o código? | Deriva documento × código (regras violadas, módulos não documentados) | Produto, interno, razão (contagem) |
| Idem, durabilidade da cadeia | Quantos passos até a primeira regressão? | Passo da primeira regressão (censurado no último passo) | Razão, dado censurado |
| Apoio (não definem deterioração) | O que explica as mudanças? | Complexidade máxima, duplicação, LOC, tokens, turnos e duração | Produto, interno, razão |

> **Nota Goodhart/McNamara:** complexidade e LOC crescem naturalmente com funcionalidade e não são
> deterioração por si. Por isso a correção fica no centro, as métricas internas entram como
> explicação, a semente (passo 0) serve de linha de base e não se cria índice composto com pesos
> arbitrários.

---

## 7. Hipóteses

| # | Hipótese |
|---|---|
| H1 | A proporção de testes de regressão que falham cresce com o passo. |
| H2 | A localidade da mudança piora (mais arquivos por pedido) com o passo. |
| H3 | A variação estrutural entre cadeias aumenta com o passo. |
| ~~H4~~ | ~~O modo incremental degrada mais que o regenerado no mesmo passo.~~ **Removida:** não há braço regenerado, então não há comparação entre modos. |
| H5 | Pedidos que tensionam a arquitetura produzem mais violações e mais regressões que os que cabem nela. |

---

## 8. As 7 categorias (versão 1)

| Categoria | Classificação | Justificativa |
|---|---|---|
| Natureza | Aplicada | Orienta o uso de assistentes de código em evolução de sistemas |
| Objetivos | Descritiva e explicativa, com parte exploratória | Descreve a trajetória da deterioração pedido a pedido e testa o efeito do tipo de pedido (H5); a codificação das decisões é exploratória |
| Abordagem | Quantitativa, com apoio qualitativo | Taxas, contagens e modelos; decisões codificadas com kappa |
| Procedimentos | Estudo longitudinal controlado, sem braço de comparação | Estado inicial, pedidos e ordem atribuídos pelo grupo; um único modo de execução |
| Tempo | Longitudinal (medidas repetidas) | Mesma cadeia medida em cada passo |
| Controle | Sem braço de controle | A linha de base é a semente (passo 0) de cada cadeia |
| Nível de evidência | Médio em validade interna, limitado em externa | Ambiente sintético, uma stack e um modelo; sem braço de controle não se atribui a deterioração ao modo de edição |

---

## 9. Ameaças à validade (preliminares)

| Tipo | Ameaça | Mitigação |
|---|---|---|
| Conclusão | Poucas cadeias (10, com 100 execuções); testes instáveis | Simulação de poder (a refazer com um modo e 10 cadeias); suíte rodada duas vezes |
| Interna | Efeito de ordem; ausência de braço de controle (não se separa editar o próprio código de acumular pedidos); versão do Claude Code ou modelo muda durante a coleta | Duas ordens equivalentes; versão e modelo fixados, atualização automática desativada, coleta em poucos dias |
| Construto | Testes medem comportamento, não qualidade; ArchUnit assume que a arquitetura de partida é boa | Auditoria manual de subamostra; correção no centro e estrutura como explicação |
| Externa | Uma stack, uma ferramenta com um modelo e configuração padrão, sistema pequeno; recursos como CLAUDE.md, subagentes e servidores MCP não testados | Não generalizar para outras ferramentas de IA; declarar como limitação principal |

---

## 10. O que é novo em relação ao Lab02

O Lab02 coletou métricas de repositórios públicos do GitHub (dados observacionais, projetos
heterogêneos, sem controle sobre o processo de desenvolvimento). O Lab05 difere em:

- **Objeto:** o Claude Code em operação, não um repositório histórico
- **Desenho:** estudo longitudinal controlado (uma aplicação, pedidos em sequência, modo
  incremental), em vez de estudo de correlação
- **Variável de resposta:** taxa de regressão acumulada por passo (medida repetida na mesma cadeia),
  em vez de métricas de produto estáticas
- **Controle:** estado inicial idêntico entre cadeias (semente auditada), pedidos idênticos,
  modelo e versão fixados
- **Inferência:** o estado inicial e os pedidos são fixados pelo grupo, então a trajetória medida
  não depende de projetos heterogêneos; sem braço de controle, o estudo não atribui a deterioração
  a um modo de execução

---

## 11. Inspiração: SlopCodeBench

O estudo se inspira no **SlopCodeBench** (referência a verificar no artigo antes de citar
formalmente; não foi usado material do repositório do benchmark). O benchmark avalia a tendência
de LLMs de introduzir código genérico ou de baixa qualidade ("slop") em tarefas de programação,
com foco em tarefas repetidas. A diferença principal é que o Lab05 mede deterioração *longitudinal*
dentro de uma única sessão de edição — um protocolo de cadeia de passos com estado persistente —
e não desempenho em tarefas independentes de um benchmark.

> **Atenção:** conferir o desenho experimental do artigo SlopCodeBench antes de citar.
> Garantir que a comparação seja precisa e que nenhuma conclusão do benchmark seja atribuída a este
> estudo.

---

## 12. Mudanças após o planejamento

Atualização de 2026-12-02, conferida contra `docs/s02/alteracoes-para-o-planejamento.md`. As
mudanças 1 e 2 foram decisões do papel B, a confirmar com A e C.

1. **Desenho só incremental.** O modo regenerado saiu do desenho (seções 3, 4, 5, 7, 8 e 9). H4 foi
   removida e o "efeito além do esperado" (incremental − regenerado) deixou de existir; a linha de
   base passa a ser a semente (passo 0). Ficam H1, H2, H3 e H5.
2. **10 cadeias incrementais, 100 execuções** (antes: 10 a 15 por modo, 200 a 300 execuções). Máquinas
   A, B e C com 3, 4 e 3 cadeias; 5 cadeias em cada ordem de pedidos.
3. **Piloto.** Realizada a cadeia 1 incremental completa (P1 a P4): os 4 passos rodaram na 1ª
   tentativa, sem regressão (0 de 30), ArchUnit 0 e ciclos 0; LOC de 391 para 1.197. A cadeia 1 do
   regenerado foi interrompida no P4 e descartada. A decisão GO / NO-GO com os 5 critérios **não
   foi registrada** (`relatorio-do-piloto.md` segue sem dados).
4. **Versões e ferramentas fixadas:** Claude Code `2.1.238` (era `2.1.323`), modelo
   `claude-sonnet-5-5`, Java 21, Maven 3.9, Docker 29, ArchUnit 1.3.0, `postgres:16`, Lizard 1.26.1,
   jscpd 5.4.3. Credencial por token OAuth da assinatura.
5. **Falha de infraestrutura não é dado** (seção 5): credencial recusada, limite do plano e falha do
   Docker não gravam linha, não gastam a nova tentativa e não censuram a cadeia.

### Limitações: lacunas no texto dos pedidos

A validação dos pedidos por pessoas de fora do estudo **não foi realizada**. Ao escrever os testes
e rodar o agente, apareceram lacunas que os testes tiveram de contornar, sem alterar o texto dos
pedidos (congelado). Detalhes em `docs/s01/testes-p1-p4.md` e `docs/s02/testes-p5-p10.md`.

| Pedido | Lacuna |
|---|---|
| P1 | Não define rota HTTP nem como chegar à tela de Avisos |
| P2 | Não define os parâmetros de filtro e ordenação nem a paginação |
| P4 | Não define a rota, o botão de confirmar, o formato do vencimento nem a numeração das linhas |
| P5 | Deletar a tarefa e "histórico de tarefa inexistente retorna 404" se contradizem |
| P6 | Não diz como o usuário troca de papel na tela |
| P9 | A tabela e a frase do contrato do stub (par/ímpar) se contradizem |

Defeitos de teste achados só com o agente real (lista vazia tida como invisível em P1, listagem
paginada contada como vazia em P2 e P4, regressão detectada ao acaso) foram corrigidos; mostram que
testes escritos contra uma referência escondem suposições que só o agente real expõe.
