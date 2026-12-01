# Revisão das issues fechadas sem entrega completa

Papel B, 2026-12-01. Cada issue foi comparada com o seu checklist e o que está no repositório. **Causa comum:** os commits do PR #127 (e um commit meu, na #105) levavam `Closes #N`, então as issues foram fechadas ao entrar na `main`, quando só o esqueleto do documento existia. Cada uma tinha ainda o critério "revisado por outro membro (auditoria cruzada)", que não foi feito. Sugestão de regra: usar `Refs #N` e fechar só depois da auditoria cruzada.

Legenda: **ok** = entregue e verificado; **parcial** = parte feita; **falta** = não feita; **espera dados** = depende da coleta e é legítimo estar vazio, mas a issue não devia estar fechada.

## Resumo

| Issue | Dono | Veredito | O que falta de verdade |
|---|---|---|---|
| #104 semente | B | ok | nada; a ressalva da revisão (reprodução) foi satisfeita pelas medições do piloto |
| #105 harness e piloto | B | aberta | piloto absorvido pela coleta |
| #107 plano de análise, esquema, poder | C | ok, com ajuste | pipeline roda com sintético e lê o CSV real; precisa adaptar a um modo (ver abaixo) |
| #108 pedidos P1 a P4 | A | **parcial** | validação por pessoa de fora **não foi feita** |
| #109 métricas, revisão da semente, relatório do piloto | C | **parcial** | relatório do piloto vazio e sem decisão |
| #112 protocolo congelado | A | **parcial** | campos em branco, sem concordância dos 3, **sem a tag `protocolo-v1`** |
| #113 redação de P5 a P10 | A | **parcial** | validação por colega **não foi feita**, e a redação foi "congelada" sem ela |
| #114 livro de códigos e codificação | A | **parcial** | `avaliador-A.csv` vazio e uma afirmação falsa no livro de códigos |
| #115 auditoria manual | A | espera dados | `auditoria.csv` vazio; amostra não sorteada |
| #116 ameaças à validade | A | parcial, espera dados | células de dados em branco; faltam ameaças novas |
| #117 testes P5 a P10 | B | ok, com ressalva | falta a validação dos testes pelo papel A |

## Detalhe

### #108 (A): pedidos P1 a P4, validação

- **Feito:** molde, quatro pedidos, tipo de cada um, rastreio, mínimo observável de P3 e P4, rascunho do livro de códigos.
- **Falta:** `docs/s01/validacao-dos-pedidos.md` está todo em modelo: `Validador`, `Data` e as quatro respostas de cada pedido estão como `<a preencher>`. O item "cada pedido lido por uma pessoa de fora do estudo" do checklist **não existe**.
- **Efeito:** as lacunas dos pedidos que o piloto expôs (P1 sem rota, P2 sem parâmetros, P4 sem rota nem botão) são o tipo de coisa que essa validação deveria ter pegado.

### #109 (C): métricas, revisão da semente, relatório do piloto

- **Feito:** `metrics/` produz as saídas (rodou de verdade no passo 0 e nos passos do piloto) e `revisao-da-semente.md` existe.
- **Resolvido pelo que fiz depois:** a revisão da semente deixou como ressalva a "reprodução pendente" dos itens 2, 3, 4 e 7 (precisava de Docker rodando os comandos). O harness subiu a semente várias vezes: build ok, boot ok, regressão 29 de 29 nas duas rodadas, ArchUnit 0, ciclos 0.
- **Falta:** `relatorio-do-piloto.md` segue "aguardando os dados do piloto", com todos os critérios em branco e sem decisão. O critério de pronto "decisão justificada com base nos dados do piloto" não foi cumprido.
- **Já dá para preencher parcialmente:** rodei `python -m analysis.pilot` na cadeia 1 incremental (4 execuções): execução do agente PASSA (4 de 4 na 1ª tentativa), determinismo PASSA (0 instáveis), custo e tempo PASSA. **Sem piso nem teto FALHA** (zero regressões e zero violações em P1 a P4, ou seja, nada se degradou) e **variação entre cadeias FALHA** (com uma só cadeia o desvio é indefinido). A ferramenta sugere "GO com ajustes". Duas leituras importantes: uma primeira execução da mesma cadeia, com testes antigos, teve uma regressão real (reordenação da listagem), e a falha de "piso" pode indicar que P1 a P4 pouco pressionam a arquitetura.

### #112 (A): protocolo congelado

- **Feito:** pedidos P1 a P10 e tipos, duas ordens com justificativa, definição de regressão, regra de passo falho, regra de protocolo.
- **Falta:**
  - limites de turnos e de tempo por passo, número de cadeias e distribuição entre as ordens, ajustes do piloto (todos `_a preencher_`);
  - a coluna de concordância dos três ("Concordou?") está `_pendente_` para A, B e C;
  - a tag git `protocolo-v1`, que é critério de pronto, não existe;
  - o texto está desatualizado: modos, número de cadeias, versão e a nova regra de interrupção por credencial ou limite.
- **Efeito:** o protocolo não está congelado de fato. Mudanças daqui em diante não são "desvios", porque não há ponto de referência.

### #113 (A): redação de P5 a P10

- **Feito:** seis pedidos redigidos no molde e classificados em cabe e tensiona (5 e 5).
- **Falta:** `docs/s02/validacao-dos-pedidos.md` está igual ao de S01: tudo `<a preencher>`. O checklist exige a validação por colega e diz que a "redação [é] congelada só depois da validação". Os pedidos foram congelados sem ela. Os testes que escrevi (#117) encontraram contradições que essa leitura provavelmente pegaria: P5 (excluir × 404), P9 (par/ímpar no contrato do stub), P6 (como trocar o papel).

### #114 (A): livro de códigos e codificação

- **Feito:** `livro-de-codigos.md` (versão final) e o método em `codificacao-decisoes.md`.
- **Afirmação a corrigir:** o livro diz "refinado após a calibração no piloto". **Não houve piloto nem calibração dos avaliadores**: `avaliador-A.csv` tem só o cabeçalho. Ou se faz a calibração antes de abrir os dados, ou o texto precisa deixar de afirmar isso.
- **Falta:** `avaliador-A.csv` (depende dos transcripts) e o kappa.

### #115 (A): auditoria manual

- **Feito:** protocolo escrito antes dos resultados.
- **Falta:** a amostra de cerca de 20 saídas não foi sorteada (depende da coleta) e `auditoria.csv` só tem o cabeçalho.

### #116 (A): ameaças à validade

- **Feito:** os 4 tipos cobertos, cada um com mitigação.
- **Falta:** as células com dados (taxa de instáveis, censura por modo, distribuição por ordem, versão usada) estão em branco, o que é esperado antes da coleta.
- **A acrescentar (aprendido no piloto):** defeitos nos testes só apareceram com o agente real (lista vazia invisível, paginação, regressão detectada ao acaso); a regra de interrupção por credencial e limite; as mudanças de escopo (só incremental, 10 cadeias) e de versão do Claude Code; as ameaças do regenerado devem sair.

### #107 (C): plano de análise, esquema, poder

- **Verificado:** `analysis.pilot` lê o CSV real sem mudar o formato (cumpre "pipeline pronto para rodar com os dados do piloto"). `analysis.run` falha com um modo e uma cadeia ("curva de crescimento não convergiu"), o que é esperado com tão pouco dado, mas confirma que o pipeline hoje **supõe os dois modos**.
- **Ajuste:** adaptar a um modo (já listado em `alteracoes-para-o-planejamento.md`); a simulação de poder também.

### #117 (B)

Entregue e verificado. Falta a leitura dos testes pelo papel A (item "validados por papel A").

## O que importa antes de começar a coleta

Estas pendências, por ordem, afetam a validade e **não podem esperar o fim**, porque depois da primeira execução qualquer mudança vira desvio:

1. **Validação dos pedidos por alguém de fora (#108, #113).** É o que está mais atrasado e é rápido (cerca de 1 hora por pessoa para os pedidos). O texto de P5 a P10 está congelado sem ela, e os desvios de teste do piloto mostram o custo.
2. **Protocolo e tag (#112).** Sem ela o desvio não tem referência. Pede decisão sobre o escopo novo, limites e a concordância dos três.
3. **Decisão do piloto (#109).** Pode ser feita com a cadeia 1 já medida e a primeira cadeia de cada máquina; o relatório pode ser fechado depois.

O que pode esperar a coleta: #114 (codificação), #115 (auditoria), #116 (células com dados).
