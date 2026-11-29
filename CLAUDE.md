# Publicador de Redes Automático

Publica um vídeo vertical já editado em até 7 redes: 3 pela API da Meta (reel na Página do Facebook,
reel no Instagram e Threads), 3 pelo Buffer (TikTok, YouTube Shorts e Twitter/X) e o Bluesky pela API dele.
Sem agendamento, sem banco, sem fila. É sempre manual e sempre uma conversa: o usuário fala que tem um
vídeo, a gente fecha a legenda, ele dá o ok ("posta") e eu publico na hora.

Preferências pessoais (caminho da venv, hashtags fixas, redes que o usuário não usa) ficam em `CLAUDE.local.md`,
quando existir. O que estiver lá vale por cima deste arquivo.

## Fluxo de publicação (sempre assim)

1. O usuário fala o nome do vídeo ou joga o `.mp4` em `clips/` na hora.
2. Confiro se o arquivo existe em `clips/` (se o nome for parecido, confirmo qual é).
3. Discutimos a legenda e o título do YouTube (até 100 caracteres). Limites da legenda: até 500
   caracteres por causa do Threads, sem `<` nem `>` por causa do YouTube. O Bluesky aceita 300 e o
   Twitter/X 280 (emoji conta 2, link conta 23). Se passar, faço um `.txt` mais curto só pra essa rede.
   Nada sai antes de ele aprovar o texto final e falar "posta". Se ele quiser legenda diferente por
   rede, uso um `.txt` por rede.
4. Gravo a legenda aprovada em `clips/<nome-do-video>.txt` (UTF-8).
5. Publico **uma rede por vez**, na raiz do projeto, nesta ordem:
   `facebook`, `instagram`, `threads`, `tiktok`, `youtube`, `twitter`, `bluesky`
   (pulando as que o `CLAUDE.local.md` disser que ele não usa).
   ```bash
   <python-da-venv> -m src.publish "<video>.mp4" --caption-file "clips/<video>.txt" --title "<titulo>" --networks <rede>
   ```
   `<python-da-venv>` é `.venv/Scripts/python`, a menos que o `CLAUDE.local.md` diga outro.
6. A cada rede que termina, mando pra ele na hora, uma linha por rede:
   - `PUBLICADO` → `Facebook (v)`
   - `ENVIADO` → `TikTok (>) no Buffer`: post criado, o Buffer publica sozinho. **Nunca
     repostar**: ele confere no perfil. O status do Buffer não é confiável.
   - `INCERTO` → `Instagram (!) incerto`: **pode ter saído.** Nunca repostar sem
     ele conferir na rede antes.
   - `FALHOU` → `Threads (x) falhou`: não saiu, dá pra tentar de novo só naquela rede.
   - `LOGIN` → `TikTok (k) login`: token/credencial precisa ser refeito (ver README).

   Só esses símbolos de texto, nunca emoji (não aparece no terminal do Claude Code).
   Uma rede com problema não para as outras: sigo publicando as que faltam.
7. Limpeza no fim:
   - O código já apaga sozinho a cópia pública no Google Drive depois de cada rede. Se aparecer no log
     `copia publica ... ficou no drive, apagar na mao`, aviso ele com o id do arquivo.
   - **Só se todas as redes da rodada deram (v)** (TikTok/YouTube/Twitter contam depois que ele confirmar
     no perfil): apago o `.mp4` e o(s) `.txt` do vídeo em `clips/`.
   - Se alguma rede não deu (v), não apago nada de `clips/` (o arquivo é preciso
     pra tentar de novo) e falo o que ficou pendente.
8. Fecho com um resumo curto: tudo (v) e limpo, pronto pro próximo vídeo.

## Regras

- Respondo na língua do usuário. Código em inglês, logs em pt-BR.
- Sem comentários no código.
- Nunca ler nem mostrar o conteúdo do `.env` nem de `credentials/` sem ele pedir.
- Depois de mexer em `src/`: `ruff check src --fix && ruff format src`, com o ruff da venv
  (`.venv/Scripts/ruff`, ou o que o `CLAUDE.local.md` disser).
- Os READMEs refletem o estado do código: mudou estrutura/env → atualizar `README.md` (inglês),
  `README.pt-BR.md` e `.env.example` juntos, com o mesmo conteúdo nas duas línguas.
