import base64
import hashlib
import json
import secrets
import sys
from urllib.parse import parse_qs, urlencode, urlparse

from src.environment import env
from src.networks.buffer import AUTHORIZE_URL, request_token, save_token, token_path
from src.token_file import write_private_file

OAUTH_SCOPES = "posts:write posts:read account:read offline_access"


def _pending_path():
    return token_path().with_name("buffer-pending-login.json")


def _start() -> None:
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    authorize_url = f"{AUTHORIZE_URL}?" + urlencode(
        {
            "client_id": env("BUFFER_CLIENT_ID"),
            "redirect_uri": env("OAUTH_REDIRECT_URI"),
            "response_type": "code",
            "scope": OAUTH_SCOPES,
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "prompt": "consent",
        }
    )
    write_private_file(_pending_path(), json.dumps({"verifier": verifier, "state": state}))

    print(f"abra no navegador logado na sua conta do Buffer:\n\n{authorize_url}\n")
    print('depois rode de novo passando o endereco com ?code= entre aspas: save_buffer_token "<endereco>"')


def _finish(redirect_url: str) -> None:
    pending_path = _pending_path()

    if not pending_path.exists():
        raise SystemExit("nenhum login em andamento, rode sem argumento primeiro")

    pending = json.loads(pending_path.read_text(encoding="utf-8"))
    query = parse_qs(urlparse(redirect_url.strip()).query)

    if query.get("state", [""])[0] != pending["state"]:
        raise SystemExit("state diferente, rode sem argumento de novo")

    token = request_token(
        "buffer",
        {
            "grant_type": "authorization_code",
            "code": query["code"][0],
            "redirect_uri": env("OAUTH_REDIRECT_URI"),
            "code_verifier": pending["verifier"],
        },
    )
    path = token_path()

    save_token(path, token)
    pending_path.unlink()
    print(f"token do buffer salvo em {path}")


def main() -> None:
    if len(sys.argv) > 1:
        _finish(sys.argv[1])
    else:
        _start()


if __name__ == "__main__":
    main()
