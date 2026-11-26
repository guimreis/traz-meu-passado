# Como tirar o seu passado do celular e do computador

Ponha tudo numa pasta só (por exemplo `material/`), com subpastas se quiser. Explique à
pessoa um caminho de cada vez, só o que ela for usar.

## WhatsApp, uma conversa por vez

No celular, abra a conversa e:

- **iPhone:** toque no nome da pessoa no topo, role até o fim, "Exportar conversa", "Sem
  mídia" (ou "Anexar mídia", se quiser as fotos e os documentos), e salve em Arquivos ou mande
  para o próprio e-mail.
- **Android:** os três pontinhos, "Mais", "Exportar conversa", "Sem mídia".

Sai um arquivo `.zip` ou `.txt` (às vezes `_chat.txt` dentro do zip). Descompacte e guarde o
`.txt` com o nome da pessoa: `Conversa do WhatsApp com Ana.txt`. O `importar-whatsapp` tira o
nome da conversa do nome do arquivo; se for `_chat.txt`, use `--conversa "Ana"`.

Celular em inglês dos EUA escreve a data como mês/dia: use `--formato-eua`. Em dúvida, olhe
uma linha: se aparecer `13/...` no primeiro número, é dia/mês.

## E-mail

- **Gmail:** takeout.google.com, desmarque tudo, marque só "E-mail" (dá para escolher
  marcadores), exporte. Sai um `.mbox`. Caixa grande demora horas para chegar: comece por um
  marcador ou pela pessoa.
- **Um e-mail só:** no Gmail, os três pontinhos da mensagem, "Fazer o download da mensagem"
  (`.eml`). No Outlook e no Mail do Mac, arraste a mensagem para a pasta.

## Documentos

Contratos, recibos, notas, escrituras: PDF ou foto, do jeito que estiverem.

## Extratos de banco

No internet banking, "Extrato", escolha o período e baixe em **OFX** quando houver (é o mais
fácil de importar sem erro); senão, PDF. Um arquivo por mês ou por ano, de cada conta.
