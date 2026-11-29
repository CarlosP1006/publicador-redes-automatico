from getpass import getpass
from urllib.parse import parse_qs, urlparse

from src.environment import env
from src.networks.instagram import (
    INSTAGRAM_GRAPH_URL,
    INSTAGRAM_OAUTH_TOKEN_URL,
    INSTAGRAM_URL,
    LABEL,
    save_token,
    token_path,
)
from src.networks.meta_graph import graph_request


def _token_from_redirect(redirect_url: str) -> str:
    code = parse_qs(urlparse(redirect_url).query)["code"][0].removesuffix("#_")
    secret = getpass("cole a chave secreta do app do Instagram (nao aparece na tela): ").strip()
    short_lived = graph_request(
        LABEL,
        "POST",
        INSTAGRAM_OAUTH_TOKEN_URL,
        data={
            "client_id": env("INSTAGRAM_APP_ID"),
            "client_secret": secret,
            "grant_type": "authorization_code",
            "redirect_uri": env("OAUTH_REDIRECT_URI"),
            "code": code,
        },
    )
    long_lived = graph_request(
        LABEL,
        "GET",
        f"{INSTAGRAM_URL}/access_token",
        params={
            "grant_type": "ig_exchange_token",
            "client_secret": secret,
            "access_token": short_lived["access_token"],
        },
    )

    return long_lived["access_token"]


def main() -> None:
    pasted = getpass("cole o token ou o endereco com ?code= do instagram (nao aparece): ").strip()
    token = _token_from_redirect(pasted) if pasted.startswith("http") else pasted
    account = graph_request(
        LABEL,
        "GET",
        f"{INSTAGRAM_GRAPH_URL}/me",
        params={"fields": "username"},
        headers={"Authorization": f"Bearer {token}"},
    )
    path = token_path()

    save_token(path, token)
    print(f"token do instagram (@{account['username']}) salvo em {path}")


if __name__ == "__main__":
    main()
