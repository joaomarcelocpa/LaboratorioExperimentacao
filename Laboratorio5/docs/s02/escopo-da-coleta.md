# Escopo da coleta: só cadeias incrementais, número reduzido

**Decisão do papel B (@DevMiguelDiniz), registrada em 2026-12-01, a confirmar com os papéis A e C.** Motivo: prazo de 2 dias e plano Pro, cujo limite de uso não comporta a coleta com os dois modos. O modo regenerado entrou como um extra e se afasta da ideia inicial do laboratório, que é medir a erosão arquitetural pedido a pedido numa mesma aplicação. A coleta fica só no modo **incremental**.

## O que muda

| Item | Antes | Agora |
|---|---|---|
| Modos | incremental e regenerado | só incremental |
| Cadeias | 10 a 15 por modo (poder indicava 15 a 20) | **10** |
| Execuções do agente | 200 a 300 | **100** (10 cadeias × 10 pedidos) |
| Ordens dos pedidos | A e B, metade em cada | igual: 5 cadeias em cada ordem |
| Máquinas | A, B, C | igual: A com 3 cadeias, B com 4, C com 3 |

O plano está em `docs/s02/plano-de-execucao.csv`, gerado com semente fixa:

```bash
python -m harness.plano_execucao --cadeias-por-modo 10 --modos incremental --semente 118
```

## Como rodar em cada máquina

```bash
source .venv/bin/activate
python -m harness.executar colecao --maquina A            # mostra a fila, não executa
python -m harness.executar colecao --maquina A --so-uma --executar   # a primeira cadeia pendente
python -m harness.executar colecao --maquina A --executar # todas as cadeias da máquina
```

Também há os botões "Coleta desta máquina" na aba Executar do painel (`docs/s01/painel.md`). Cada cadeia usa a ordem A ou B de pedidos que o plano lhe atribui. Retomar depois de parar continua do próximo passo, sem sobrescrever dados. Se o limite do plano estourar, o harness para sem gravar dado censurado.

## Estimativas (a partir das execuções do piloto; não são garantias)

- **Tempo (medido na cadeia `inc-08`, máquina B):** de 3,5 a 8,5 minutos por passo, a maioria entre 4 e 6 (o agente leva de 2 a 5 minutos e a medição, cerca de 2; os pedidos P2 e P4, com 50 mil tarefas e 20 mil linhas, levam mais). Uma cadeia leva cerca de **1 hora**, e a máquina B (4 cadeias) cerca de 4 a 5 horas. A estimativa inicial (2 a 2,5 horas por cadeia) estava pessimista.
- **Consumo (medido):** US$ 0,46 a 1,35 por passo em equivalente de token, em média cerca de US$ 0,85; US$ 6,79 nos 8 primeiros passos da `inc-08`. Uma cadeia de 10 passos fica em torno de **US$ 8 a 10** e as 10 cadeias em US$ 80 a 100, ou US$ 25 a 35 por máquina. É o limite do plano, não dinheiro. **Se cabe no plano Pro de cada pessoa ainda não está medido** (a leitura de uso no claude.ai depois da primeira cadeia responde).

## Pontos que dependem dos outros papéis

Esta decisão toca texto que não é do papel B. Nada disso foi alterado aqui:

- `docs/s02/protocolo-congelado.md` (A): seções de modos, número de cadeias e distribuição. A tag `protocolo-v1` precisa sair com o escopo novo.
- `docs/s01/proposta.md` e `docs/s01/plano-de-analise.md` (A e C): hipótese H4 e o texto do desenho que citam o braço regenerado como controle.
- `docs/s02/simulacao-de-poder.md` e a #122 (C): o poder precisa ser refeito com um modo só e 10 cadeias.
- `analysis/`: o esquema do CSV mantém a coluna `mode`, que passa a ser constante (`incremental`); as análises pareadas por modo não se aplicam.

## Dados que ficam de fora

- Cadeia 1 no modo regenerado (P1 a P3 medidos, interrompida no P4): descartada. Está só no disco, em `results/pilot`, e não entra em nenhuma análise.
- O código do modo regenerado continua no harness, sem uso. Não foi removido.
