import json
import logging
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from src import drive
from src.environment import env, resolve_path
from src.networks import LoginExpiredError
from src.networks.meta_graph import graph_request
from src.token_file import write_private_file

LABEL = "threads"
THREADS_URL = "https://graph.threads.net"
THREADS_GRAPH_URL = f"{THREADS_URL}/v1.0"
CONTAINER_POLL_SECONDS = 10
CONTAINER_TIMEOUT_SECONDS = 10 * 60
CONTAINER_FAILED_STATUSES = ("ERROR", "EXPIRED")
TOKEN_REFRESH_INTERVAL = timedelta(days=7)
TOKEN_ALERT_AGE = timedelta(days=50)

logger = logging.getLogger(__name__)


def token_path() -> Path:
    return resolve_path(env("THREADS_TOKEN_PATH"))


def save_token(path: Path, token: str) -> None:
    write_private_file(
        path,
        json.dumps({"access_token": token, "refreshed_at": datetime.now(UTC).isoformat()}),
    )


def account_username(token: str) -> str:
    account = graph_request(
        LABEL,
        "GET",
        f"{THREADS_GRAPH_URL}/me",
        params={"fields": "username", "access_token": token},
    )

    return account["username"]


def _get_valid_token() -> str:
    path = token_path()

    if not path.exists():
        raise LoginExpiredError(f"{LABEL}: {path.name} nao existe, rodar save_threads_token")

    saved = json.loads(path.read_text(encoding="utf-8"))
    token = saved["access_token"]

    token_age = datetime.now(UTC) - datetime.fromisoformat(saved["refreshed_at"])

    if token_age < TOKEN_REFRESH_INTERVAL:
        return token

    try:
        refreshed = graph_request(
            LABEL,
            "GET",
            f"{THREADS_URL}/refresh_access_token",
            params={"grant_type": "th_refresh_token", "access_token": token},
        )
    except Exception:
        if token_age > TOKEN_ALERT_AGE:
            raise

        logger.warning("[threads] renovacao do token falhou, segue com o atual", exc_info=True)
        return token

    save_token(path, refreshed["access_token"])
    logger.info("[threads] token renovado")

    return refreshed["access_token"]


def _wait_until_ready(container_id: str, token: str) -> None:
    deadline = time.monotonic() + CONTAINER_TIMEOUT_SECONDS

    while True:
        container = graph_request(
            LABEL,
            "GET",
            f"{THREADS_GRAPH_URL}/{container_id}",
            params={"fields": "status,error_message", "access_token": token},
        )
        status = container.get("status")

        if status == "FINISHED":
            return

        if status in CONTAINER_FAILED_STATUSES:
            raise RuntimeError(f"{LABEL}: container {status} ({container.get('error_message')})")

        if time.monotonic() > deadline:
            raise RuntimeError(f"{LABEL}: container nao ficou pronto em {CONTAINER_TIMEOUT_SECONDS // 60} min")

        time.sleep(CONTAINER_POLL_SECONDS)


def post(video_path: Path, caption: str) -> None:
    token = _get_valid_token()
    file_id, url = drive.upload_public_video(video_path)

    try:
        container = graph_request(
            LABEL,
            "POST",
            f"{THREADS_GRAPH_URL}/me/threads",
            data={"media_type": "VIDEO", "video_url": url, "text": caption, "access_token": token},
        )
        _wait_until_ready(container["id"], token)
        graph_request(
            LABEL,
            "POST",
            f"{THREADS_GRAPH_URL}/me/threads_publish",
            publishes=True,
            data={"creation_id": container["id"], "access_token": token},
        )
    finally:
        drive.delete_public_copy(file_id)
