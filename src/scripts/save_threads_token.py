from getpass import getpass

from src.networks.threads import account_username, save_token, token_path


def main() -> None:
    token = getpass("cole o token do threads gerado no painel da Meta (nao aparece): ").strip()
    username = account_username(token)
    path = token_path()

    save_token(path, token)
    print(f"token do threads (@{username}) salvo em {path}")


if __name__ == "__main__":
    main()
