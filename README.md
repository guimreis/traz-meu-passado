# Traz meu passado (traz-meu-passado)

Uma skill para o Claude montar um dossiê de cada pessoa e empresa da sua vida a partir do que
você já tem guardado: conversas exportadas do WhatsApp, e-mails, contratos, extratos de banco,
notas e recibos. Ele lê do mais antigo para o mais novo e escreve, para cada pessoa:

- quem é e como vocês se conheceram;
- a linha do tempo da relação, cada fato no dia em que aconteceu e com a fonte (a mensagem ou
  o documento);
- o que está em aberto: o que você prometeu, o que prometeram a você, o que pediram;
- o dinheiro entre vocês e os papéis assinados.

Também responde como as coisas estavam num dia do passado ("quanto eu tinha no banco em
31/12/2023?", "quanto eu devia do financiamento?") e diz quais documentos faltam.

Tudo fica em arquivos na sua pasta (`passado/`, com um dossiê por pessoa em
`passado/pessoas/`). Os originais não são mexidos, nada sai do seu computador e nenhum fato
entra sem a fonte.

## Como instalar

Você precisa do Claude no computador (claude.ai/download), com o Claude Code.

Peça ao Claude:

```
Instale para mim a skill traz-meu-passado com o comando
npx skills add guimreis/traz-meu-passado -g -y
```

Se ele disser que falta o Node.js, deixe ele te guiar na instalação. Depois, abra uma conversa nova.

## Como usar

1. Junte o material numa pasta: as conversas que importam (no WhatsApp, "Exportar conversa",
   sem mídia), e-mails, contratos e extratos. Não sabe como tirar? Pergunte ao Claude:
   "como eu exporto minhas conversas e e-mails para a skill traz-meu-passado?"
2. Abra o Claude nessa pasta e diga: "traz meu passado: monta o dossiê de cada pessoa".
3. Depois pergunte, por exemplo: "o que está em aberto com a Marina?", "quem me indicou para
   a Padaria?", "quanto eu tinha no banco em 31/03/2023?".

## Licença

MIT. Feita por Guilherme Reis.
