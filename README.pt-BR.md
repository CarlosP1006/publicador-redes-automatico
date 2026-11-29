# Publicador de Redes Automático

[English](README.md) · **Português**

Publica um vídeo vertical (`.mp4`, já editado) com uma legenda em até 7 redes, com um comando só:

**Página do Facebook · Instagram · Threads · TikTok · YouTube Shorts · Twitter/X · Bluesky**

Não tem agendamento, banco de dados nem fila: você roda o comando e ele publica na hora, uma rede
depois da outra. Se uma rede falhar, as outras continuam.

## Visão geral

1. Instale o Python 3.12+ e as dependências ([Instalar](#instalar)).
2. Copie o `.env.example` para `.env`.
3. Pra cada rede que quiser, providencie o que está em [O que você precisa](#o-que-você-precisa) e preencha o `.env`.
4. Coloque o vídeo e um `.txt` com a legenda em `clips/` e [publique](#publicar).

## Como cada rede é publicada

| Rede | Por onde | Sai como |
|---|---|---|
| Facebook | Graph API da Meta | reel na Página |
| Instagram | API do Instagram | reel, que também aparece no feed |
| Threads | API do Threads | post com vídeo |
| TikTok | Buffer | vídeo |
| YouTube | Buffer | Short público |
| Twitter/X | Buffer | post com vídeo |
| Bluesky | API do Bluesky | post com vídeo, com links e hashtags clicáveis |

Instagram, Threads e as redes do Buffer baixam o vídeo de um link público. Pra isso o vídeo sobe
temporariamente numa pasta do seu Google Drive e é apagado assim que a rede termina. Facebook e
Bluesky recebem o arquivo direto do seu PC.

## O que você precisa

Você só precisa configurar as redes que for usar. As outras é só deixar de fora do `--networks`.

### Google Drive (pra Instagram, Threads, TikTok, YouTube e Twitter/X)

- Um projeto no **Google Cloud** com a **Google Drive API** ligada.
- **Tela de consentimento OAuth** com status de publicação **"Em produção"**. Em "Teste", o Google
  derruba o token em 7 dias. O escopo `drive.file` não precisa de verificação do Google.
- Um **OAuth client do tipo "Desktop app"**. O JSON dele vai em `credentials/google-oauth-client.json`.
- Rodar uma vez `python -m src.scripts.authorize_drive`. Você loga, o token é salvo e a pasta das cópias
  temporárias é criada. O id da pasta, que ele imprime, vai pro `.env`.

### Facebook (Página)

- Uma **Página** do Facebook da qual você é admin.
- Um **app na Meta for Developers** (o mesmo app serve pro Instagram e pro Threads).
- Um **token de Página estendido** (que não vence) com `pages_show_list`, `pages_manage_posts` e
  `pages_read_engagement`. Dá pra gerar no Graph API Explorer.
- No `.env`: `FACEBOOK_PAGE_ID` e `FACEBOOK_PAGE_TOKEN`.

### Instagram

- **Conta profissional** (criador de conteúdo ou empresa).
- No app da Meta, o caso de uso **"Gerenciar mensagens e conteúdo no Instagram"**, com
  `instagram_business_basic` e `instagram_business_content_publish`. Enquanto o app estiver em modo de
  desenvolvimento, adicione a sua conta como **testadora do Instagram** e aceite o convite em
  `instagram.com/accounts/manage_access/`.
- No `.env`: `INSTAGRAM_APP_ID`.
- Salve o token com `python -m src.scripts.save_instagram_token`, colando o token do botão "Gerar token"
  do caso de uso.
- O token dura 60 dias e se renova sozinho a cada post. Se você passar 60 dias sem postar, gere outro.

### Threads

- No app da Meta, o caso de uso **"Acessar a API do Threads"**, com `threads_basic` e
  `threads_content_publish`. Enquanto o app estiver em modo de desenvolvimento, adicione a sua conta como
  **testadora do Threads** e aceite o convite no Threads: Configurações → Mais configurações →
  Permissões do site → Convites.
- Salve o token com `python -m src.scripts.save_threads_token`, colando o token do "Gerador de token do
  usuário" do caso de uso.
- Mesma regra dos 60 dias do Instagram.

### TikTok, YouTube Shorts e Twitter/X (pelo Buffer)

- Uma **conta no Buffer** com os canais conectados. No plano grátis cabem 3 canais, que é exatamente
  TikTok + YouTube + Twitter/X.
- Um **app** em `publish.buffer.com/settings/api` com os escopos `account:read`, `posts:read` e
  `posts:write`.
- Um **endereço de retorno (redirect URI)**: qualquer endereço `https` seu, cadastrado no app do Buffer e
  posto no `OAUTH_REDIRECT_URI`. Não precisa ter nada rodando nele: depois do login, o navegador vai pra
  esse endereço com `?code=...` e você copia.
- No `.env`: `BUFFER_CLIENT_ID`, `BUFFER_CLIENT_SECRET` e `OAUTH_REDIRECT_URI`.
- Salve o token com `python -m src.scripts.save_buffer_token`, em duas rodadas. Sem argumento, ele
  imprime o link de login. Depois rode de novo passando, entre aspas, o endereço com `?code=`. O token
  se renova sozinho.
- O refresh token do Buffer só pode ser usado uma vez. Por isso não use o mesmo `buffer-token.json`
  em dois PCs.
- Opcional: `YOUTUBE_CATEGORY_ID` (o padrão é `20`, Jogos).

### Bluesky

- Uma conta com **e-mail confirmado** e uma **senha de app** (bsky.app → Configurações → Privacidade e
  segurança → Senhas de app).
- No `.env`: `BLUESKY_HANDLE` e `BLUESKY_APP_PASSWORD`. Não tem script: ele loga sozinho no 1º post.
- Opcional: `BLUESKY_LANGUAGE` (o padrão é `pt`; ex: `en`).

## Onde colocar cada coisa

| Onde | O quê |
|---|---|
| `.env` | copie o `.env.example` e preencha os campos vazios das redes que for usar |
| `credentials/` | o JSON do OAuth client do Google. O resto os scripts geram (lista em `credentials/README.md`) |
| `clips/` | os vídeos `.mp4` e as legendas `.txt` |

`.env`, `credentials/` e `clips/` estão no `.gitignore`: segredos e vídeos nunca sobem pro git.

## Instalar

```bash
python -m venv .venv
```

Ative a venv: `.venv\Scripts\Activate.ps1` (PowerShell no Windows), `source .venv/Scripts/activate`
(Git Bash) ou `source .venv/bin/activate` (Linux/macOS). Depois:

```bash
pip install -r requirements.txt
```

O `requirements-dev.txt` (ruff) só é preciso pra quem for mexer no código. Todos os comandos rodam a
partir da raiz do projeto, com a venv ativa.

## Publicar

```bash
python -m src.publish "meu-video.mp4" --caption-file "clips/meu-video.txt" --title "Título do Short"
```

| Argumento | O quê |
|---|---|
| `clip` | nome do vídeo em `clips/` (com ou sem `.mp4`) ou caminho completo |
| `--caption-file` | `.txt` (UTF-8) com a legenda, a mesma em todas as redes daquela rodada |
| `--title` | título do YouTube (obrigatório quando o YouTube está na lista) |
| `--networks` | redes separadas por vírgula. O padrão é `facebook,instagram,threads,tiktok,youtube,twitter,bluesky` |

Pra legenda diferente numa rede, rode essa rede sozinha com outro `.txt`
(ex: `--networks bluesky --caption-file clips/meu-video-bluesky.txt`).

Cada rede do Buffer espera 3 minutos depois de criar o post, pro Buffer ter tempo de baixar o vídeo
antes da cópia do Drive ser apagada. Uma rodada com as 7 redes demora um pouco.

### Limites que o comando confere antes de enviar

| Rede | Limite |
|---|---|
| Threads | legenda até 500 caracteres |
| Twitter/X | legenda até 280 (emoji conta 2, link conta 23) |
| Bluesky | legenda até 300 caracteres |
| YouTube | título até 100 caracteres; título e legenda sem `<` nem `>` |

### Resultado

No fim sai um resumo com uma linha por rede:

| Status | Significado |
|---|---|
| `PUBLICADO` | saiu |
| `ENVIADO` | TikTok, YouTube ou Twitter/X: post criado no Buffer, que publica sozinho. Confira no perfil e **não reposte**: o status do Buffer pode ficar em "sending" muito depois do vídeo já estar no ar |
| `INCERTO` | **pode ter saído**. Confira na rede antes de tentar de novo |
| `FALHOU` | não saiu. Dá pra rodar de novo só naquela rede |
| `LOGIN` | token ou credencial precisa ser refeito (ou o canal não está conectado no Buffer) |

Se alguma rede terminar diferente de `PUBLICADO` ou `ENVIADO`, o comando sai com código 1.

Se aparecer no log `copia publica ... ficou no drive, apagar na mao`, uma cópia temporária não conseguiu
ser apagada. Apague esse arquivo na pasta de cópias do seu Drive.

## Usar com o Claude Code

O `CLAUDE.md` ensina o Claude Code a publicar junto com você: você fala qual é o vídeo, vocês fecham a
legenda, você dá o ok e ele publica uma rede por vez, avisando o resultado de cada uma. Preferências só
suas (caminho da venv, idioma, hashtags fixas, redes que você não usa) vão num `CLAUDE.local.md`, que
fica fora do git.

## Estrutura

```
clips/                 vídeos e legendas (fora do git)
credentials/           tokens e OAuth client do Google (fora do git)
src/
├── publish.py         o comando de publicar
├── environment.py     lê o .env
├── drive.py           cópia pública temporária no Google Drive
├── google_oauth.py    credencial do Google a partir do refresh token
├── token_file.py      grava os tokens de forma atômica
├── networks/          um arquivo por rede, mais o meta_graph (comum às redes da Meta) e o buffer
└── scripts/           authorize_drive, save_instagram_token, save_threads_token, save_buffer_token
```

## Licença

[MIT](LICENSE)
