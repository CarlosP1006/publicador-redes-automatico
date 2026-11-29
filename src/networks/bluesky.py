import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path

import requests

from src.environment import env, optional_env, resolve_path
from src.networks import ERROR_TEXT_CHARACTERS, LoginExpiredError, UncertainPostError, post_failure
from src.token_file import write_private_file

LABEL = "bluesky"
ENTRYWAY_URL = "https://bsky.social"
VIDEO_SERVICE_URL = "https://video.bsky.app"
PDS_SERVICE_ID = "#atproto_pds"
REQUEST_TIMEOUT_SECONDS = 300
POLL_REQUEST_TIMEOUT_SECONDS = 30
SERVICE_TOKEN_SECONDS = 30 * 60
VIDEO_POLL_SECONDS = 3
VIDEO_TIMEOUT_SECONDS = 10 * 60
VIDEO_ALREADY_EXISTS_STATUS = 409
VIDEO_JOB_FAILED = "JOB_STATE_FAILED"
VIDEO_ASPECT_RATIO = {"width": 1080, "height": 1920}
EXPIRED_SESSION_ERRORS = ("ExpiredToken", "InvalidToken", "AuthenticationRequired")
DEFAULT_POST_LANGUAGE = "pt"
URL_PATTERN = re.compile(r"https?://\S+")
HASHTAG_PATTERN = re.compile(r"(?<!\S)#([^\s#]*[^\d\s#][^\s#]*)")


class SessionRejectedError(Exception):
    pass


def session_path() -> Path:
    return resolve_path(env("BLUESKY_SESSION_PATH"))


def _xrpc_error(response: requests.Response) -> dict:
    try:
        body = response.json()
    except ValueError:
        return {}

    return body if isinstance(body, dict) else {}


def _xrpc(
    method: str,
    url: str,
    publishes: bool = False,
    timeout: int = REQUEST_TIMEOUT_SECONDS,
    **kwargs,
) -> requests.Response:
    try:
        response = requests.request(method, url, timeout=timeout, **kwargs)
    except requests.RequestException as error:
        raise post_failure(f"{LABEL}: falha de rede ({type(error).__name__})", publishes) from None

    if response.ok:
        return response

    error = _xrpc_error(response)

    if response.status_code == 401 or error.get("error") in EXPIRED_SESSION_ERRORS:
        raise SessionRejectedError(f"{LABEL}: sessao recusada ({error.get('error')})")

    problem = f"{LABEL}: {response.status_code} {str(error or response.text)[:ERROR_TEXT_CHARACTERS]}"

    if publishes and response.status_code >= 500:
        raise UncertainPostError(problem)

    raise RuntimeError(problem)


def _json(response: requests.Response, publishes: bool = False) -> dict:
    try:
        return response.json()
    except ValueError:
        raise post_failure(f"{LABEL}: {response.status_code} sem JSON valido", publishes) from None


def _pds_url(session: dict, fallback: str) -> str:
    services = session.get("didDoc", {}).get("service", [])

    return next(
        (service["serviceEndpoint"] for service in services if service["id"].endswith(PDS_SERVICE_ID)),
        fallback,
    )


def _save_session(session: dict, pds_url: str) -> dict:
    saved = {
        "did": session["did"],
        "access_jwt": session["accessJwt"],
        "refresh_jwt": session["refreshJwt"],
        "pds_url": _pds_url(session, pds_url),
    }
    write_private_file(session_path(), json.dumps(saved))

    return saved


def _create_session() -> dict:
    try:
        response = _xrpc(
            "POST",
            f"{ENTRYWAY_URL}/xrpc/com.atproto.server.createSession",
            json={"identifier": env("BLUESKY_HANDLE"), "password": env("BLUESKY_APP_PASSWORD")},
        )
    except SessionRejectedError as error:
        raise LoginExpiredError(f"{error}, conferir handle e senha de app") from None

    return _save_session(_json(response), ENTRYWAY_URL)


def _session() -> dict:
    path = session_path()

    if not path.exists():
        return _create_session()

    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        refresh_url = f"{saved['pds_url']}/xrpc/com.atproto.server.refreshSession"
        refresh_jwt = saved["refresh_jwt"]
    except (ValueError, KeyError, TypeError):
        return _create_session()

    try:
        response = _xrpc("POST", refresh_url, headers={"Authorization": f"Bearer {refresh_jwt}"})
    except SessionRejectedError:
        return _create_session()

    return _save_session(_json(response), saved["pds_url"])


def _service_token(session: dict) -> str:
    pds_host = session["pds_url"].split("://", 1)[1].rstrip("/")
    response = _xrpc(
        "GET",
        f"{session['pds_url']}/xrpc/com.atproto.server.getServiceAuth",
        headers={"Authorization": f"Bearer {session['access_jwt']}"},
        params={
            "aud": f"did:web:{pds_host}",
            "lxm": "com.atproto.repo.uploadBlob",
            "exp": int(time.time()) + SERVICE_TOKEN_SECONDS,
        },
    )

    return _json(response)["token"]


def _start_video_job(session: dict, video_path: Path) -> dict:
    service_token = _service_token(session)

    try:
        with video_path.open("rb") as video:
            response = requests.post(
                f"{VIDEO_SERVICE_URL}/xrpc/app.bsky.video.uploadVideo",
                params={"did": session["did"], "name": video_path.name},
                headers={"Authorization": f"Bearer {service_token}", "Content-Type": "video/mp4"},
                data=video,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
    except requests.RequestException as error:
        raise RuntimeError(f"{LABEL}: falha de rede no envio do video ({type(error).__name__})") from None

    body = _xrpc_error(response)
    job = body.get("jobStatus", body)

    if response.ok or (response.status_code == VIDEO_ALREADY_EXISTS_STATUS and job.get("jobId")):
        return job

    if response.status_code == 401:
        raise SessionRejectedError(f"{LABEL}: token do servico de video recusado ({body.get('error')})")

    raise RuntimeError(f"{LABEL}: envio do video {response.status_code} {str(body)[:ERROR_TEXT_CHARACTERS]}")


def _upload_video(session: dict, video_path: Path) -> dict:
    job = _start_video_job(session, video_path)
    deadline = time.monotonic() + VIDEO_TIMEOUT_SECONDS

    while not job.get("blob"):
        if job.get("state") == VIDEO_JOB_FAILED:
            raise RuntimeError(f"{LABEL}: video recusado ({job.get('error')}: {job.get('message')})")

        if time.monotonic() > deadline:
            raise RuntimeError(f"{LABEL}: video nao processou em {VIDEO_TIMEOUT_SECONDS // 60} min")

        time.sleep(VIDEO_POLL_SECONDS)
        response = _xrpc(
            "GET",
            f"{VIDEO_SERVICE_URL}/xrpc/app.bsky.video.getJobStatus",
            params={"jobId": job["jobId"]},
            timeout=POLL_REQUEST_TIMEOUT_SECONDS,
        )
        job = _json(response)["jobStatus"]

    return job["blob"]


def _byte_range(text: str, start: int, end: int) -> dict:
    byte_start = len(text[:start].encode("utf-8"))

    return {"byteStart": byte_start, "byteEnd": byte_start + len(text[start:end].encode("utf-8"))}


def _facets(text: str) -> list[dict]:
    links = [
        {
            "index": _byte_range(text, match.start(), match.end()),
            "features": [{"$type": "app.bsky.richtext.facet#link", "uri": match.group()}],
        }
        for match in URL_PATTERN.finditer(text)
    ]
    tags = [
        {
            "index": _byte_range(text, match.start(), match.end()),
            "features": [{"$type": "app.bsky.richtext.facet#tag", "tag": match.group(1)}],
        }
        for match in HASHTAG_PATTERN.finditer(text)
    ]

    return links + tags


def post(video_path: Path, caption: str) -> None:
    try:
        _publish(video_path, caption)
    except SessionRejectedError as error:
        session_path().unlink(missing_ok=True)
        raise RuntimeError(f"{error}, a proxima tentativa loga de novo") from None


def _publish(video_path: Path, caption: str) -> None:
    session = _session()
    video = _upload_video(session, video_path)

    response = _xrpc(
        "POST",
        f"{session['pds_url']}/xrpc/com.atproto.repo.createRecord",
        publishes=True,
        headers={"Authorization": f"Bearer {session['access_jwt']}"},
        json={
            "repo": session["did"],
            "collection": "app.bsky.feed.post",
            "record": {
                "$type": "app.bsky.feed.post",
                "text": caption,
                "facets": _facets(caption),
                "langs": [optional_env("BLUESKY_LANGUAGE", DEFAULT_POST_LANGUAGE)],
                "createdAt": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                "embed": {
                    "$type": "app.bsky.embed.video",
                    "video": video,
                    "aspectRatio": VIDEO_ASPECT_RATIO,
                },
            },
        },
    )
    _json(response, publishes=True)
