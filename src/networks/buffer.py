import json
import logging
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

from src import drive
from src.environment import env, resolve_path
from src.networks import ERROR_TEXT_CHARACTERS, LoginExpiredError, UncertainPostError, post_failure
from src.token_file import write_private_file

API_URL = "https://api.buffer.com"
TOKEN_URL = "https://auth.buffer.com/token"
AUTHORIZE_URL = "https://auth.buffer.com/auth"
REQUEST_TIMEOUT_SECONDS = 120
TOKEN_REFRESH_MARGIN = timedelta(minutes=10)
DRIVE_COPY_GRACE_SECONDS = 3 * 60
UNAUTHORIZED_CODES = ("UNAUTHORIZED", "FORBIDDEN")

CREATE_POST = """mutation($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id status } }
    ... on MutationError { __typename message }
  }
}"""
ORGANIZATIONS = "{ account { organizations { id } } }"
CHANNELS = """query($organizationId: OrganizationId!) {
  channels(input: { organizationId: $organizationId }) { id service isDisconnected isLocked }
}"""

logger = logging.getLogger(__name__)


def token_path() -> Path:
    return resolve_path(env("BUFFER_TOKEN_PATH"))


def save_token(path: Path, token: dict) -> None:
    write_private_file(
        path,
        json.dumps(
            {
                "access_token": token["access_token"],
                "refresh_token": token["refresh_token"],
                "expires_at": (datetime.now(UTC) + timedelta(seconds=token["expires_in"])).isoformat(),
            }
        ),
    )


def request_token(label: str, fields: dict) -> dict:
    try:
        response = requests.post(
            TOKEN_URL,
            data={
                "client_id": env("BUFFER_CLIENT_ID"),
                "client_secret": env("BUFFER_CLIENT_SECRET"),
                **fields,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        raise RuntimeError(f"{label}: falha de rede no token ({type(error).__name__})") from None

    if response.status_code in (400, 401):
        raise LoginExpiredError(f"{label}: token do Buffer recusado (status {response.status_code})")

    if not response.ok:
        raise RuntimeError(f"{label}: token do Buffer falhou (status {response.status_code})")

    return response.json()


def _access_token(label: str) -> str:
    path = token_path()

    if not path.exists():
        raise LoginExpiredError(f"{label}: {path.name} nao existe, rodar save_buffer_token")

    saved = json.loads(path.read_text(encoding="utf-8"))

    if datetime.fromisoformat(saved["expires_at"]) - datetime.now(UTC) > TOKEN_REFRESH_MARGIN:
        return saved["access_token"]

    refreshed = request_token(label, {"grant_type": "refresh_token", "refresh_token": saved["refresh_token"]})
    save_token(path, refreshed)
    logger.info("[buffer] token renovado")

    return refreshed["access_token"]


def _graphql(label: str, query: str, variables: dict, publishes: bool = False) -> dict:
    access_token = _access_token(label)

    try:
        response = requests.post(
            API_URL,
            json={"query": query, "variables": variables},
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        problem = f"{label}: falha de rede ({type(error).__name__})"

        raise post_failure(problem, publishes) from None

    if not response.ok:
        problem = f"{label}: status {response.status_code} {response.text[:ERROR_TEXT_CHARACTERS]}"

        if publishes and response.status_code >= 500:
            raise UncertainPostError(problem)

        raise RuntimeError(problem)

    try:
        body = response.json()
    except ValueError:
        problem = f"{label}: status {response.status_code} sem JSON valido"

        raise post_failure(problem, publishes) from None

    for error in body.get("errors") or []:
        code = (error.get("extensions") or {}).get("code")

        if code in UNAUTHORIZED_CODES:
            raise LoginExpiredError(f"{label}: Buffer recusou o acesso ({error.get('message')})")

        problem = f"{label}: {code} {error.get('message')}"

        raise post_failure(problem, publishes) from None

    if body.get("data") is None:
        problem = f"{label}: resposta sem data"

        raise post_failure(problem, publishes) from None

    return body["data"]


def _channel(label: str, service: str) -> dict:
    organizations = _graphql(label, ORGANIZATIONS, {})["account"]["organizations"]
    channels = {
        channel["service"]: channel
        for organization in organizations
        for channel in _graphql(label, CHANNELS, {"organizationId": organization["id"]})["channels"]
    }
    channel = channels.get(service)

    if channel is None:
        raise LoginExpiredError(f"{label}: nenhum canal {service} conectado no Buffer")

    if channel["isDisconnected"] or channel["isLocked"]:
        raise LoginExpiredError(f"{label}: canal desconectado no Buffer, reconectar no painel")

    return channel


def publish_video(label: str, service: str, video_path: Path, text: str, metadata: dict | None = None) -> None:
    channel = _channel(label, service)
    file_id, url = drive.upload_public_video(video_path)

    try:
        result = _graphql(
            label,
            CREATE_POST,
            {
                "input": {
                    "channelId": channel["id"],
                    "schedulingType": "automatic",
                    "mode": "shareNow",
                    "needsApproval": False,
                    "text": text,
                    "assets": [{"video": {"url": url}}],
                    "metadata": {service: metadata} if metadata else None,
                }
            },
            publishes=True,
        )["createPost"]

        if "post" not in result:
            raise RuntimeError(f"{label}: {result.get('__typename')} {result.get('message')}")

        logger.info(
            "[buffer] %s post criado: %s, esperando %s min pra apagar a copia do drive",
            label,
            result["post"]["id"],
            DRIVE_COPY_GRACE_SECONDS // 60,
        )
        time.sleep(DRIVE_COPY_GRACE_SECONDS)
    finally:
        drive.delete_public_copy(file_id)
