---
name: traz-meu-passado
description: Monta um dossiê de cada pessoa e empresa da sua vida a partir do seu passado - conversas exportadas do WhatsApp, e-mails, contratos, extratos, notas e recibos - do mais antigo para o mais novo, cada fato no dia em que aconteceu e com a fonte. O dossiê diz quem é a pessoa, a história de vocês, o que cada um prometeu e está em aberto, o dinheiro entre vocês e os documentos. Também responde como as coisas estavam num dia do passado e diz o que falta. Use quando disserem "monta o dossiê de fulano", "quem é essa pessoa", "o que eu combinei com...", "traz meu passado", "organiza minhas conversas e documentos", "o que está em aberto com...", "quanto eu tinha ou devia em...", ou trouxerem conversas, e-mails e documentos antigos.
allowed-tools: Bash(*) Read(*) Write(*) Edit(*)
---

# Traz meu passado

Você não começou a viver no dia em que abriu esta pasta. As pessoas da sua vida têm uma
história: quando vocês se conheceram, o que conversaram, o que um prometeu ao outro, que
dinheiro passou entre vocês, que papel foi assinado. Essa história está espalhada em
conversas de WhatsApp, e-mails, contratos e extratos. Esta skill junta tudo num **dossiê por
pessoa**, do fato mais antigo ao mais novo, cada um no dia em que aconteceu e com a fonte.

Tudo fica em `passado/`, na pasta de trabalho: os dados em CSV (abre no Excel) e um dossiê em
`passado/pessoas/<nome>.md` para cada pessoa ou empresa. A ferramenta `scripts/passado.py`
(na pasta desta skill) faz a parte mecânica; ler, entender e resumir é com você. O formato de
cada arquivo está em [references/formato.md](references/formato.md), e como a pessoa tira as
conversas e os e-mails do celular e do computador está em
[references/exportar.md](references/exportar.md).

```bash
P="$HOME/.claude/skills/traz-meu-passado/scripts/passado.py"   # ajuste se estiver em outro lugar
python3 "$P" iniciar                                  # cria passado/ com os CSV vazios
python3 "$P" inventario material/                     # registra cada arquivo novo, marcado "a ler"
python3 "$P" importar-whatsapp "material/Conversa do WhatsApp com Ana.txt" --documento doc-0004
python3 "$P" importar-email material/gmail.mbox --documento doc-0005
python3 "$P" quem --eu "Meu Nome|meu@email.com"       # quem aparece nas conversas e ainda não tem dossiê
python3 "$P" conversa --pessoa ana --de 2023-01-01     # as mensagens dela, em ordem, para ler
python3 "$P" dossie                                   # gera passado/pessoas/*.md (ou --pessoa ana)
python3 "$P" importar-ofx extrato.ofx --conta "Banco X" --documento doc-0003
python3 "$P" conferir                                 # fonte, duplicidade, saldos e buracos
python3 "$P" saldo --em 2024-12-31                    # como estava o dinheiro naquele dia
python3 "$P" linha-do-tempo                           # passado/linha-do-tempo.md
```

Ao escrever nos CSV, ponha entre aspas o texto que tiver ponto e vírgula (ou escreva pelo
módulo `csv` do Python). Precisa só de Python 3.9 ou mais novo, sem instalar nada. PDF, foto e planilha você mesmo
lê (abra o arquivo); áudio, só se houver uma ferramenta de transcrição à mão.

## As regras de ouro

1. **O original nunca é mexido.** Não renomeie, não mova, não apague. Nada sai da pasta: não
   envie conversa, documento ou dossiê para lugar nenhum, nem responda a ninguém.
2. **Todo fato tem fonte.** Cada fato do dossiê aponta para a mensagem (canal, conversa, dia e
   hora) ou o documento de onde saiu. Sem fonte, não entra. Nunca escreva o que você deduziu
   como se estivesse escrito: impressão sua vai marcada como impressão, e o que a pessoa dona
   da pasta contar de boca entra com a fonte `contado por mim em <dia>`.
3. **Só marca "lido" quem abriu o arquivo.** Um documento é `lido` quando você leu o arquivo
   de verdade; `faltando` quando se sabe que existe e não chegou; `perdido` só quando a pessoa
   diz que perdeu.
4. **Dossiê é sobre a relação, não fofoca.** Registre o que importa para a vida e os negócios
   de quem é dono da pasta: quem é, como se conheceram, o que fizeram juntos, o que foi
   combinado, pedido e prometido, dinheiro e papéis. Saúde, religião, vida íntima e opinião
   política de terceiros ficam de fora, a menos que a pessoa dona da pasta peça.

## Passo a passo

1. **Inventário.** `iniciar`, depois `inventario` na pasta do material. Conte à pessoa o que
   achou: quantas conversas, e-mails, contratos, extratos, e o período.
2. **Conversas.** Importe cada conversa de WhatsApp (`importar-whatsapp`, uma por arquivo; o
   nome da conversa sai do nome do arquivo) e cada caixa de e-mail (`importar-email`, `.mbox`
   ou `.eml`). Importar duas vezes não duplica nada.
3. **Quem é quem.** Rode `quem --eu "..."` para ver quem aparece. Uma pessoa costuma aparecer
   com vários nomes (o nome salvo no celular, o e-mail, o número): crie uma linha só em
   `pessoas.csv` e ponha todos em `apelidos`, separados por `|`. Empresa também é pessoa aqui.
   Comece pelas que têm mais mensagens e pergunte à pessoa por quais ela quer começar quando
   forem muitas.
4. **Ler e registrar fatos, do mais antigo para o mais novo.** Para cada pessoa, leia as
   mensagens dela em ordem (`conversa --pessoa`, um ano de cada vez se for muita coisa) e os
   documentos que falam dela. A cada coisa que importa, uma linha em `fatos.csv`: o dia em
   que aconteceu (nunca hoje), o `tipo`, um resumo de uma frase e a fonte. Os tipos:
   `conheceu`, `conversa`, `encontro`, `acordo`, `promessa-minha`, `promessa-dela`, `pedido-meu`, `pedido-dela`,
   `pagamento`, `recebimento`, `problema`, `documento`, `marco`, `outro`. Promessa e pedido
   levam `situacao`: `aberta`, `cumprida`, `cancelada` ou `resolvida`, conferida nas mensagens
   seguintes. Não registre "bom dia": registre o que alguém precisaria saber para retomar a
   relação amanhã.
5. **Quem é.** Escreva em `pessoas.csv` a `relacao` (cliente, fornecedor, sócio, família,
   amigo, ex-colega...), a `empresa` e um `resumo` de três a cinco frases: quem é, como vocês
   se conheceram, o que fizeram juntos, como está hoje. Só com o que os fatos sustentam.
6. **Dinheiro e papéis.** Contratos, extratos e recibos seguem as regras de dinheiro abaixo,
   e cada lançamento, acordo ou documento que envolve alguém leva o id da pessoa (`pessoa` no
   lançamento, `partes` no acordo, `sobre` no documento).
7. **Gerar e conferir.** `dossie` monta os arquivos; `conferir` reprova fato sem fonte, pessoa
   que não existe e saldo que não bate. Abra pelo menos um dossiê e leia como a pessoa dona da
   pasta vai ler.
8. **Contar.** No fim, mostre a lista de dossiês, o que está em aberto com cada pessoa (as
   promessas suas primeiro) e o que falta (conversas não exportadas, documentos citados que
   não chegaram, meses sem extrato).

## As regras do dinheiro

1. **Ordem do tempo.** A conta antes das linhas, a compra antes da venda, o contrato antes das
   parcelas, o pagamento depois da parcela. Um período de cada vez, sem pular para o recente.
2. **Extrato começa de um saldo.** A primeira linha de cada conta é o saldo inicial do
   primeiro extrato, com `tipo` `abertura`. Se o extrato não mostra (o OFX costuma não mostrar),
   calcule: saldo final menos a soma das linhas, e escreva na descrição que foi calculado.
3. **Cada linha de extrato tem um nome fixo** (`id_externo`: banco, conta, dia e o id do banco
   ou a ordem no dia), para ler o mesmo extrato de novo sem contar em dobro.
4. **Compra e venda de bem** é linha da conta com `ativo` e `quantidade` (+ entrou, - saiu).
5. **Pagamento é a linha mais o que ela quita**, ligada uma vez em `pagamentos.csv`.
6. **Renegociação é um acordo novo**, que `substitui` o antigo.
7. **Confira cada período antes do próximo**: saldo final de cada extrato em
   `fechamentos.csv`, e `conferir`. Se não bater, pare e diga por quanto.
8. **Mês sem extrato é buraco, não zero.** Diga quais faltam antes de comparar datas.
9. **Quanto algo vale** sai de documento; o palpite da pessoa entra como `estimativa` em
   `valores.csv`, ao lado e nunca no lugar.

## Responder sobre o passado

- "Quem é fulano?", "o que eu combinei com ele?": leia o dossiê dele (rode `dossie --pessoa`
  antes, para estar em dia) e responda com os fatos e as fontes.
- "Quanto eu tinha ou devia em tal dia?": `saldo --em AAAA-MM-DD`, dizendo de quais documentos
  vêm os números, que meses faltam e o que é estimativa.

## Como falar com a pessoa

Em português simples, sem sigla sem explicar. Antes de começar, diga em uma frase o que vai
fazer e onde os arquivos vão ficar. Material grande (anos de conversa) vai por partes: uma
pessoa ou um ano de cada vez, mostrando o que entrou. Pergunta, quando precisar, uma de cada
vez e com opções.

## O que ela não faz

Não manda mensagem, não paga, não transfere, não preenche declaração e não dá conselho de
investimento. Não inventa fato nem número. Não apaga nada.
