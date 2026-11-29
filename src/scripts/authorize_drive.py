import json

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.drive import DRIVE_SCOPE, drive_token_path
from src.google_oauth import oauth_client_path
from src.token_file import write_private_file

PUBLIC_COPIES_FOLDER_NAME = "publicador-redes-copias-publicas"


def main() -> None:
    flow = InstalledAppFlow.from_client_secrets_file(str(oauth_client_path()), scopes=[DRIVE_SCOPE])
    credentials = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    if not credentials.refresh_token:
        raise SystemExit("Google nao devolveu refresh_token, rode de novo")

    path = drive_token_path()
    write_private_file(path, json.dumps({"refresh_token": credentials.refresh_token}))
    print(f"token do drive salvo em {path}")

    service = build("drive", "v3", credentials=credentials, cache_discovery=False)
    folder = (
        service.files()
        .create(
            body={"name": PUBLIC_COPIES_FOLDER_NAME, "mimeType": "application/vnd.google-apps.folder"},
            fields="id",
        )
        .execute()
    )
    print(f"pasta {PUBLIC_COPIES_FOLDER_NAME} criada no drive, por no .env:")
    print(f"GOOGLE_DRIVE_PUBLIC_COPIES_FOLDER_ID = '{folder['id']}'")


if __name__ == "__main__":
    main()
