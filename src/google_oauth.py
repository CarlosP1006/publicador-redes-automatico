import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from src.environment import env, resolve_path

TOKEN_URI = "https://oauth2.googleapis.com/token"


def oauth_client_path() -> Path:
    return resolve_path(env("GOOGLE_OAUTH_CLIENT_PATH"))


def load_credentials(token_path: Path, scopes: list[str]) -> Credentials:
    client = json.loads(oauth_client_path().read_text(encoding="utf-8"))["installed"]
    refresh_token = json.loads(token_path.read_text(encoding="utf-8"))["refresh_token"]
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=TOKEN_URI,
        client_id=client["client_id"],
        client_secret=client["client_secret"],
        scopes=scopes,
    )
    credentials.refresh(Request())

    return credentials
