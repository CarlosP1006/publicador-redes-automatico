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

| Network | Through | Posted as |
|---|---|---|
| Facebook | Meta Graph API | Reel on the Page |
| Instagram | Instagram API | Reel, also shown in the feed |
| Threads | Threads API | Video post |
| TikTok | Buffer | Video |
| YouTube | Buffer | Public Short |
| Twitter/X | Buffer | Video post |
| Bluesky | Bluesky API | Video post, with clickable links and hashtags |

Instagram, Threads and the Buffer networks download the video from a public link. To make that link,
the video is uploaded temporarily to a folder in your Google Drive and deleted as soon as that
network finishes. Facebook and Bluesky receive the file straight from your computer.

## What you need

You only need to set up the networks you'll use. Leave the others out of `--networks`.

### Google Drive (for Instagram, Threads, TikTok, YouTube and Twitter/X)

- A **Google Cloud** project with the **Google Drive API** enabled.
- An **OAuth consent screen** with publishing status **"In production"**. In "Testing", Google
  revokes the token after 7 days. The `drive.file` scope doesn't need Google's verification.
- An **OAuth client of type "Desktop app"**. Its JSON goes in `credentials/google-oauth-client.json`.
- Run `python -m src.scripts.authorize_drive` once. You log in, the token is saved, and the folder
  for the temporary copies is created. The folder id it prints goes into the `.env`.

### Facebook (Page)

- A Facebook **Page** you admin.
- An **app on Meta for Developers** (the same app is used for Instagram and Threads).
- An **extended Page token** (one that doesn't expire) with `pages_show_list`, `pages_manage_posts` and
  `pages_read_engagement`. You can generate it in the Graph API Explorer.
- In the `.env`: `FACEBOOK_PAGE_ID` and `FACEBOOK_PAGE_TOKEN`.

### Instagram

- A **professional account** (creator or business).
- In the Meta app, the use case **"Manage messages and content on Instagram"** with
  `instagram_business_basic` and `instagram_business_content_publish`. While the app is in development
  mode, add your account as an **Instagram tester** and accept the invite at
  `instagram.com/accounts/manage_access/`.
- In the `.env`: `INSTAGRAM_APP_ID`.
- Save the token with `python -m src.scripts.save_instagram_token` and paste the token from the
  use case's "Generate token" button.
- The token lasts 60 days and renews itself on each post. If you go 60 days without posting, generate a
  new one.

### Threads

- In the Meta app, the use case **"Access the Threads API"** with `threads_basic` and
  `threads_content_publish`. While the app is in development mode, add your account as a
  **Threads tester** and accept the invite in Threads: Settings → More settings → Website permissions → Invites.
- Save the token with `python -m src.scripts.save_threads_token` and paste the token from the use case's
  "User Token Generator".
- Same 60-day rule as Instagram.

### TikTok, YouTube Shorts and Twitter/X (through Buffer)

- A **Buffer account** with the channels connected. The free plan allows 3 channels, which is exactly
  TikTok + YouTube + Twitter/X.
- An **app** at `publish.buffer.com/settings/api` with the scopes `account:read`, `posts:read` and
  `posts:write`.
- A **redirect URI**: any `https` address of yours, registered in the Buffer app and put in
  `OAUTH_REDIRECT_URI`. Nothing needs to run there: after logging in, the browser goes to that address
  with `?code=...` in it, and you copy it.
- In the `.env`: `BUFFER_CLIENT_ID`, `BUFFER_CLIENT_SECRET` and `OAUTH_REDIRECT_URI`.
- Save the token with `python -m src.scripts.save_buffer_token`, in two runs. With no argument it prints
  the login link. Then run it again passing the address with `?code=`, in quotes. The token renews itself.
- Buffer's refresh token can only be used once, so don't use the same `buffer-token.json` on two computers.
- Optional: `YOUTUBE_CATEGORY_ID` (default `20`, Gaming).

### Bluesky

- An account with a **confirmed email** and an **app password** (bsky.app → Settings → Privacy and
  security → App passwords).
- In the `.env`: `BLUESKY_HANDLE` and `BLUESKY_APP_PASSWORD`. There's no script: it logs in by itself on
  the first post.
- Optional: `BLUESKY_LANGUAGE` (default `pt`; e.g. `en`).

## Where each thing goes

| Where | What |
|---|---|
| `.env` | copy `.env.example` and fill in the empty fields of the networks you'll use |
| `credentials/` | the Google OAuth client JSON. The scripts generate the rest (list in `credentials/README.md`) |
| `clips/` | the `.mp4` videos and the `.txt` captions |

`.env`, `credentials/` and `clips/` are in `.gitignore`, so secrets and videos never go to git.

## Install

```bash
python -m venv .venv
```

Activate the venv: `.venv\Scripts\Activate.ps1` (Windows PowerShell), `source .venv/Scripts/activate`
(Git Bash) or `source .venv/bin/activate` (Linux/macOS). Then:

```bash
pip install -r requirements.txt
```

`requirements-dev.txt` (ruff) is only needed if you're going to change the code. Every command runs from
the project root, with the venv active.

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

Each Buffer network waits 3 minutes after creating the post, so Buffer has time to download the video
before the Drive copy is deleted. A run with all 7 networks takes a while.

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
| `ENVIADO` | TikTok, YouTube or Twitter/X: the post was created in Buffer, which publishes it by itself. Check the profile and **don't repost**: Buffer's status can stay on "sending" long after the video is live |
| `INCERTO` | **it may have been posted**. Check the network before trying again |
| `FALHOU` | not posted. You can run that network again on its own |
| `LOGIN` | a token or credential has to be redone (or the channel isn't connected in Buffer) |

If any network ends up as something other than `PUBLICADO` or `ENVIADO`, the command exits with code 1.

If the log shows `copia publica ... ficou no drive, apagar na mao`, a temporary copy couldn't be
deleted. Delete that file from the copies folder in your Drive.

## Using it with Claude Code

`CLAUDE.md` tells Claude Code how to post with you: you say which video it is, you agree on the caption,
you give the go-ahead, and it posts one network at a time and reports each result. Preferences that are
only yours (venv path, language, fixed hashtags, networks you don't use) go in a `CLAUDE.local.md`,
which stays out of git.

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
├── networks/          one file per network, plus meta_graph (shared by the Meta networks) and buffer
└── scripts/           authorize_drive, save_instagram_token, save_threads_token, save_buffer_token
```

## License

[MIT](LICENSE)
