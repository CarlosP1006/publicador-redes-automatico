import logging
from pathlib import Path

from googleapiclient.discovery import Resource, build
from googleapiclient.http import MediaFileUpload

from src.environment import env, resolve_path
from src.google_oauth import load_credentials

DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file"
PUBLIC_COPY_PREFIX = "publicador-redes-copia-publica-"
TRANSFER_CHUNK_BYTES = 8 * 1024 * 1024

logger = logging.getLogger(__name__)

_service: Resource | None = None


def drive_token_path() -> Path:
    return resolve_path(env("GOOGLE_DRIVE_TOKEN_PATH"))


def _drive() -> Resource:
    global _service

    if _service is None:
        credentials = load_credentials(drive_token_path(), [DRIVE_SCOPE])
        _service = build("drive", "v3", credentials=credentials, cache_discovery=False)

    return _service


def upload_public_video(video_path: Path) -> tuple[str, str]:
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=TRANSFER_CHUNK_BYTES)
    body = {
        "name": f"{PUBLIC_COPY_PREFIX}{video_path.name}",
        "parents": [env("GOOGLE_DRIVE_PUBLIC_COPIES_FOLDER_ID")],
    }
    file = _drive().files().create(body=body, media_body=media, fields="id").execute()

    try:
        _drive().permissions().create(fileId=file["id"], body={"type": "anyone", "role": "reader"}).execute()
    except Exception:
        delete_public_copy(file["id"])
        raise

    download_url = f"https://drive.usercontent.google.com/download?id={file['id']}&export=download&confirm=t"

    return file["id"], download_url


def delete_public_copy(file_id: str) -> None:
    try:
        _drive().files().delete(fileId=file_id).execute()
    except Exception:
        logger.warning("[drive] copia publica %s ficou no drive, apagar na mao", file_id, exc_info=True)
