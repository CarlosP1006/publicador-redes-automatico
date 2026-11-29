from pathlib import Path

import requests

from src.networks import (
    ERROR_TEXT_CHARACTERS,
    LoginExpiredError,
    NetworkError,
    UncertainPostError,
    post_failure,
)

GRAPH_VERSION = "v26.0"
GRAPH_URL = f"https://graph.facebook.com/{GRAPH_VERSION}"
RUPLOAD_URL = "https://rupload.facebook.com"
INVALID_TOKEN_CODE = 190
REQUEST_TIMEOUT_SECONDS = 300


def _graph_error(response: requests.Response) -> dict:
    try:
        return response.json().get("error", {})
    except ValueError:
        return {}


def graph_request(label: str, method: str, url: str, publishes: bool = False, **kwargs) -> dict:
    try:
        response = requests.request(method, url, timeout=REQUEST_TIMEOUT_SECONDS, **kwargs)
    except requests.RequestException as error:
        problem = f"{label}: falha de rede ({type(error).__name__})"

        if publishes:
            raise UncertainPostError(problem) from None

        raise NetworkError(problem) from None

    if response.ok:
        try:
            return response.json()
        except ValueError:
            problem = f"{label}: {response.status_code} sem JSON valido"

            raise post_failure(problem, publishes) from None

    error = _graph_error(response)

    if error.get("code") == INVALID_TOKEN_CODE:
        raise LoginExpiredError(f"{label}: token invalido ({error.get('message')})")

    problem = f"{label}: {response.status_code} {str(error or response.text)[:ERROR_TEXT_CHARACTERS]}"

    if publishes and response.status_code >= 500:
        raise UncertainPostError(problem)

    raise RuntimeError(problem)


def upload_binary(label: str, url: str, token: str, file_path: Path) -> None:
    with file_path.open("rb") as file:
        result = graph_request(
            label,
            "POST",
            url,
            headers={
                "Authorization": f"OAuth {token}",
                "offset": "0",
                "file_size": str(file_path.stat().st_size),
            },
            data=file,
        )

    if not result.get("success"):
        raise RuntimeError(f"{label}: upload do video nao confirmou ({result})")
