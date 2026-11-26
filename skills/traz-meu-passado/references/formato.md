# Os arquivos de `passado/`

O coração são três: `pessoas.csv` (quem), `mensagens.csv` (as conversas importadas, cruas) e
`fatos.csv` (o que importa, um por linha, com a fonte). O dossiê de cada pessoa
(`pessoas/<nome>.md`) é gerado deles pelo comando `dossie`, junto com o dinheiro e os
documentos ligados à pessoa. Não edite o dossiê à mão: corrija os CSV e gere de novo.

Todos são CSV com ponto e vírgula, em UTF-8, e abrem direto no Excel em português. Valor com
vírgula decimal (`1234,56`, negativo para saída: `-89,90`); data como `AAAA-MM-DD`. Coluna sem
informação fica vazia.

## documentos.csv

| Coluna | O que é |
|---|---|
| `id` | `doc-0001`, dado pelo `inventario` |
| `arquivo` | caminho a partir da pasta de trabalho |
| `sha256` | impressão digital do arquivo; vazio quando `faltando` ou `perdido` |
| `tipo` | extrato, contrato, aditivo, nota, recibo, boleto, informe, escritura, outro |
| `data` | o dia do documento |
| `inicio`, `fim` | o período, para extrato e informe |
| `origem` | quem emitiu |
| `resumo` | uma ou duas frases, para achar depois |
| `sobre` | a conta, o bem, o acordo ou a pessoa; vários separados por vírgula |
| `situacao` | `a ler`, `lido`, `faltando` ou `perdido` |

## contas.csv

`conta` (o nome que você dá, e que se repete nas outras tabelas), `instituicao`, `titular`,
`moeda` (BRL, USD...), `abertura_em`.

## lancamentos.csv

| Coluna | O que é |
|---|---|
| `id_externo` | nome fixo da linha: banco, conta, dia e o id do banco ou a ordem no dia (ex.: `itau-1234-2023-05-02-3`) |
| `conta` | como em `contas.csv` |
| `data` | o dia da linha no extrato |
| `descricao` | como o extrato escreve |
| `valor` | entrada positiva, saída negativa |
| `ativo`, `quantidade` | só em compra e venda de bem: o bem e as unidades (+ entrou, - saiu) |
| `tipo` | `abertura` (saldo inicial do primeiro extrato) ou `normal` |
| `pessoa` | id da pessoa (de `pessoas.csv`) que pagou ou recebeu, quando houver |
| `documento` | id do documento de onde saiu |

## fechamentos.csv

O saldo final que cada extrato mostra: `conta`, `data`, `saldo`, `documento`. O `conferir`
compara com a soma das linhas até aquele dia.

## acordos.csv e parcelas.csv

`acordos.csv`: `acordo` (um nome curto: `financiamento-carro-2021`), `tipo` (contrato,
financiamento, empréstimo, aluguel, renegociação), `partes` (ids de `pessoas.csv`, separados por vírgula), `assinado_em`, `inicio`,
`substitui` (o acordo que esta renegociação trocou), `resumo`, `documento`.

`parcelas.csv`: `acordo`, `numero`, `vencimento`, `valor`, `cancelada_em`, `documento`.

## pagamentos.csv

Liga a linha do extrato à parcela que ela pagou: `id_externo`, `acordo`, `numero`. Uma vez
só por par; o `conferir` reprova a segunda.

## valores.csv

Quanto algo valia num dia: `item`, `data`, `valor`, `moeda`, `fonte` (`documento` ou
`estimativa`) e `documento` (obrigatório quando a fonte é documento).

## pessoas.csv

| Coluna | O que é |
|---|---|
| `pessoa` | id curto, sem espaço: `ana-souza`, `padaria-central` |
| `nome` | como a pessoa dona da pasta chama |
| `apelidos` | todo jeito como aparece nas conversas, separado por barra vertical: nome no celular, e-mail, número, nome do grupo |
| `relacao` | cliente, fornecedor, sócio, família, amigo, ex-colega... |
| `empresa` | onde trabalha ou de quem é |
| `resumo` | três a cinco frases: quem é, como se conheceram, o que fizeram juntos, como está hoje |

## mensagens.csv

Preenchida pelos comandos `importar-whatsapp` e `importar-email`: `id` (fixo, para não
duplicar), `canal`, `conversa`, `data` (`AAAA-MM-DD HH:MM:SS`), `autor`, `para`, `assunto`,
`texto`, `documento`.

## fatos.csv

| Coluna | O que é |
|---|---|
| `data` | o dia em que aconteceu (`AAAA-MM-DD`) |
| `pessoa` | id de `pessoas.csv` |
| `tipo` | `conheceu`, `conversa`, `encontro`, `acordo`, `promessa-minha`, `promessa-dela`, `pedido-meu`, `pedido-dela`, `pagamento`, `recebimento`, `problema`, `documento`, `marco`, `outro` |
| `resumo` | uma frase |
| `situacao` | para promessa e pedido: `aberta`, `cumprida`, `cancelada`, `resolvida` |
| `fonte` | onde está: `whatsapp Ana 2024-03-02 14:10`, `email "Proposta" 2024-03-05`, `contado por mim em 2026-11-26` |
| `documento` | id do documento, quando a fonte é um documento |
