# Painel local do Laboratório 5

Interface web para preparar o ambiente, rodar o harness e ler os resultados sem decorar comandos. Roda só na sua máquina.

```bash
cd Laboratorio5
source .venv/bin/activate
python -m painel          # abre o navegador em http://127.0.0.1:8765/?t=<token da sessão>
```

Use sempre o Python do `.venv` (ele tem pandas e Lizard). O endereço completo, com o `?t=`, aparece no terminal; sem o token a página recusa.

## Abas

| Aba | Para quê |
|---|---|
| 1. Preparar | lista guiada: Docker, dependências, `.env`, token (campo para colar, aceita quebras de linha), aviso se houver chave de API, versões das ferramentas (`check-env`), imagem do agente, porta 8080, arquivar resultados antigos |
| 2. Executar | um passo de teste (P1 na cadeia 1), uma cadeia à escolha, o piloto completo; toda ação que gasta o plano pede confirmação |
| 3. Resultados | andamento do piloto (cadeia × pedido), custo, tokens, duração, regressões, tentativas do agente e visualizador de transcript e de erros |
| Plano da coleta | `docs/s02/plano-de-execucao.csv` e geração de um novo plano |
| Testes | aceitação na referência, regressão, testes do harness |
| Ajuda | resumo do laboratório e das regras |

O painel de baixo mostra o registro do trabalho em andamento e tem o botão **Parar**.

## Segurança

- escuta só em `127.0.0.1`, recusa `Host` e `Origin` externos e exige o token da sessão (gerado a cada início);
- só executa uma lista fechada de ações, com argumentos validados; não aceita comando livre;
- nunca mostra nem devolve a credencial: grava o token em `.env` (fora do git, permissão 600) e só informa se está definido;
- ações que gastam o plano do Claude Code exigem confirmação explícita;
- só lê `results/pilot`; "Arquivar" move a pasta para `results/pilot-arquivo-<data>`, nunca apaga.

Um trabalho por vez. Sem `--executar` nada gasta o plano (a ação "Mostrar o plano" só imprime).
