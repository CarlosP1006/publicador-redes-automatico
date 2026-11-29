# Publicador de Redes Automático

**English** · [Português](README.pt-BR.md)

Posts one vertical video (`.mp4`, already edited) with a caption to up to 7 networks, with a single command:

**Facebook Page · Instagram · Threads · TikTok · YouTube Shorts · Twitter/X · Bluesky**

No scheduling, no database, no queue: you run the command and it posts right away, one network after
the other. If one network fails, the others keep going.

> The command's messages and logs are in Portuguese.

## Setup at a glance

1. Install Python 3.12+ and the dependencies ([Install](#install)).
2. Copy `.env.example` to `.env`.
3. For each network you want, get what's listed in [What you need](#what-you-need) and fill in the `.env`.
4. Put your video and a caption `.txt` in `clips/` and [post](#posting).

## How each network is posted

| Network | Through | Format |
|---|---|---|
| Facebook | Meta Graph API (`v26.0`) | Reel on the Page |
| Instagram | Instagram API with Instagram Login | Reel (also shown in the feed) |
| Threads | Threads API | Video post |
| TikTok | Buffer | Video |
| YouTube | Buffer | Short (public, not made for kids) |
| Twitter/X | Buffer | Video post |
| Bluesky | Bluesky API (AT Protocol) | Video post with clickable links and hashtags |

Instagram, Threads and the Buffer networks download the video from a public link. To make that link,
the video is uploaded temporarily to a folder in your Google Drive and deleted as soon as that
network finishes. Facebook and Bluesky receive the file straight from your computer.

## What you need

You only need to set up the networks you'll use. Leave the others out of `--networks`.

### Always

- **Python 3.12+**

### Google Drive (for Instagram, Threads, TikTok, YouTube and Twitter/X)

- A **Google Cloud** project with the **Google Drive API** enabled.
- An **OAuth consent screen** with publishing status **"In production"**. In "Testing", Google
  revokes the token after 7 days. The `drive.file` scope doesn't need Google's verification.
- An **OAuth client of type "Desktop app"**. Its JSON goes in `credentials/google-oauth-client.json`.
- Run `python -m src.scripts.authorize_drive` once. You log in, the token is saved, and the folder
  for the temporary copies is created. The folder id it prints goes into the `.env`.

### Redirect URI (for Instagram and Buffer)

- An `https` address of your choice, registered the same way in the Meta app and in the Buffer app.
  Nothing needs to run there: you just copy the address with `?code=` from the browser bar.

### Facebook (Page)

- A Facebook **Page** you admin.
- An **app on Meta for Developers**.
- An **extended Page token** (one that doesn't expire) with `pages_show_list`, `pages_manage_posts` and
  `pages_read_engagement`. You can generate it in the Graph API Explorer.
- In the `.env`: `FACEBOOK_PAGE_ID` and `FACEBOOK_PAGE_TOKEN`.

### Instagram

- A **professional account** (creator or business).
- In the same Meta app, the use case **"Manage messages and content on Instagram"** (API with Instagram
  Login) with `instagram_business_basic` and `instagram_business_content_publish`. Add your account as an
  **Instagram tester** and accept the invite at `instagram.com/accounts/manage_access/`.
- In the `.env`: `INSTAGRAM_APP_ID`.
- Save the token with `python -m src.scripts.save_instagram_token`. It accepts either the token from the
  dashboard's "Generate token" button or the address with `?code=`. With the address, it asks for the
  app secret.
- The token lasts 60 days and renews itself on each post. If you go 60 days without posting, you have to
  generate a new one.

### Threads

- In the same Meta app, the use case **"Access the Threads API"** with `threads_basic` and
  `threads_content_publish`. Add your account as a **Threads tester** and accept the invite in Threads:
  Settings → More settings → Website permissions → Invites.
- A token from the use case's **"User Token Generator"**, saved with `python -m src.scripts.save_threads_token`.
- Same 60-day rule as Instagram.

### TikTok, YouTube Shorts and Twitter/X (through Buffer)

- A **Buffer account** with the channels connected. The free plan allows 3 channels, which is exactly
  TikTok + YouTube + Twitter/X.
- An **app** at `publish.buffer.com/settings/api` with the scopes `account:read`, `posts:read` and
  `posts:write`, and a redirect equal to `OAUTH_REDIRECT_URI`.
- In the `.env`: `BUFFER_CLIENT_ID` and `BUFFER_CLIENT_SECRET`.
- Save the token with `python -m src.scripts.save_buffer_token`, in two runs. Run it with no argument
  and it prints the login link. Then run it again with the address that has `?code=`, in quotes.
  The token renews itself.
- Buffer's refresh token can only be used once, so don't use the same `buffer-token.json` on two computers.
- Optional: `YOUTUBE_CATEGORY_ID` (default `20`, Gaming).

### Bluesky

- An account with a **confirmed email** and an **app password** (bsky.app → Settings → Privacy and
  security → App passwords).
- In the `.env`: `BLUESKY_HANDLE` and `BLUESKY_APP_PASSWORD`. There's no script: it logs in by itself on
  the first post.
- Optional: `BLUESKY_LANGUAGE` (default `pt`; e.g. `en`).

## Where each thing goes

Every place you need to fill already exists in the project and says what goes there:

| Where | What |
|---|---|
| `.env` | copy `.env.example` and fill in the empty fields of the networks you'll use |
| `credentials/` | the Google OAuth client JSON. The scripts generate the rest (list in `credentials/README.md`) |
| `clips/` | the `.mp4` videos and the `.txt` captions |

`.env`, `credentials/` and `clips/` are in `.gitignore`, so secrets and videos never go to git.

## Install

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
```

On Linux/macOS, activate with `source .venv/bin/activate`. `requirements-dev.txt` (ruff) is only needed
if you're going to change the code. Every command runs from the project root, with the venv active.

## Posting

```bash
python -m src.publish "my-video.mp4" --caption-file "clips/my-video.txt" --title "Short title"
```

| Argument | What |
|---|---|
| `clip` | video name in `clips/` (with or without `.mp4`) or a full path |
| `--caption-file` | `.txt` (UTF-8) with the caption, the same on every network in that run |
| `--title` | YouTube title (required when YouTube is in the list) |
| `--networks` | comma-separated networks. Default: `facebook,instagram,threads,tiktok,youtube,twitter,bluesky` |

For a different caption on one network, run that network alone with another `.txt`
(e.g. `--networks bluesky --caption-file clips/my-video-bluesky.txt`).

### Limits checked before sending

| Network | Limit |
|---|---|
| Threads | caption up to 500 characters |
| Twitter/X | caption up to 280 (an emoji counts as 2, a link as 23) |
| Bluesky | caption up to 300 characters |
| YouTube | title up to 100 characters; no `<` or `>` in the title or caption |

### Result

At the end there's a summary with one line per network:

| Status | Meaning |
|---|---|
| `PUBLICADO` | posted |
| `ENVIADO` | TikTok, YouTube or Twitter/X: the post was created in Buffer, which publishes it by itself. Check the profile and **don't repost**. Buffer's status lags, sometimes 40+ min in "sending" |
| `INCERTO` | **it may have been posted**. Check the network before trying again |
| `FALHOU` | not posted. You can run that network again on its own |
| `LOGIN` | a token or credential has to be redone (or the channel isn't connected in Buffer) |

If any network ends up as something other than `PUBLICADO` or `ENVIADO`, the command exits with code 1.

If the log shows `copia publica ... ficou no drive, apagar na mao`, a temporary copy couldn't be
deleted. Delete that file from the copies folder in your Drive.

## Using it with Claude Code

`CLAUDE.md` describes a conversation flow: you say which video it is, you settle the caption together,
you say "posta", and Claude posts one network at a time and reports each result. Preferences that are only
yours (venv path, fixed hashtags, networks you don't use) go in a `CLAUDE.local.md`, which stays out of git.

## Structure

```
clips/                 videos and captions (out of git)
credentials/           tokens and the Google OAuth client (out of git)
src/
├── publish.py         the posting command
├── environment.py     reads the .env
├── drive.py           temporary public copy on Google Drive
├── google_oauth.py    Google credential from the refresh token
├── token_file.py      writes tokens atomically
├── networks/          facebook, instagram, threads, meta_graph, buffer, tiktok, youtube, twitter, bluesky
└── scripts/           authorize_drive, save_instagram_token, save_threads_token, save_buffer_token
```
