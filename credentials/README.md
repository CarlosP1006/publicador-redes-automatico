# credentials/

Fica tudo fora do git, menos este arquivo. / Everything here stays out of git, except this file.

| Arquivo / File | Quem coloca / Who puts it here |
|---|---|
| `google-oauth-client.json` | **Você coloca aqui / You put it here**: JSON do OAuth client "Desktop app" do Google Cloud / Google Cloud "Desktop app" OAuth client JSON |
| `google-drive-token.json` | `python -m src.scripts.authorize_drive` |
| `instagram-token.json` | `python -m src.scripts.save_instagram_token` |
| `threads-token.json` | `python -m src.scripts.save_threads_token` |
| `buffer-token.json` | `python -m src.scripts.save_buffer_token` |
| `buffer-pending-login.json` | temporário entre as 2 rodadas do `save_buffer_token` / temporary, between the 2 runs of `save_buffer_token` |
| `bluesky-session.json` | gravado sozinho no 1º post / saved automatically on the first post |

Os nomes são os do `.env.example`. Se mudar no `.env`, vale o que está lá.
The names are the ones in `.env.example`. If you change them in `.env`, those win.
