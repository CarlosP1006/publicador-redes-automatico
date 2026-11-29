import time
from pathlib import Path

from src.environment import env
from src.networks import UncertainPostError
from src.networks.meta_graph import GRAPH_URL, GRAPH_VERSION, RUPLOAD_URL, graph_request, upload_binary

LABEL = "facebook"
REEL_POLL_SECONDS = 10
REEL_TIMEOUT_SECONDS = 10 * 60
REEL_PHASES = ("uploading_phase", "processing_phase", "publishing_phase")


def _wait_until_published(video_id: str, token: str) -> None:
    deadline = time.monotonic() + REEL_TIMEOUT_SECONDS

    while True:
        try:
            status = graph_request(
                LABEL,
                "GET",
                f"{GRAPH_URL}/{video_id}",
                params={"fields": "status"},
                headers={"Authorization": f"Bearer {token}"},
            )["status"]
        except UncertainPostError:
            raise
        except Exception as error:
            raise UncertainPostError(
                f"{LABEL}: conferencia do reel falhou depois de publicar ({type(error).__name__})"
            ) from None

        if status.get("publishing_phase", {}).get("status") == "complete":
            return

        if status.get("video_status") == "error" or any(
            status.get(phase, {}).get("status") == "error" for phase in REEL_PHASES
        ):
            raise RuntimeError(f"{LABEL}: reel falhou no processamento ({status})")

        if time.monotonic() > deadline:
            raise UncertainPostError(f"{LABEL}: reel nao terminou de publicar em {REEL_TIMEOUT_SECONDS // 60} min")

        time.sleep(REEL_POLL_SECONDS)


def post(video_path: Path, caption: str) -> None:
    page_id = env("FACEBOOK_PAGE_ID")
    token = env("FACEBOOK_PAGE_TOKEN")

    start = graph_request(
        LABEL,
        "POST",
        f"{GRAPH_URL}/{page_id}/video_reels",
        data={"upload_phase": "start", "access_token": token},
    )
    video_id = start["video_id"]

    upload_binary(LABEL, f"{RUPLOAD_URL}/video-upload/{GRAPH_VERSION}/{video_id}", token, video_path)

    finish = graph_request(
        LABEL,
        "POST",
        f"{GRAPH_URL}/{page_id}/video_reels",
        publishes=True,
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
            "access_token": token,
        },
    )

    if not finish.get("success"):
        raise UncertainPostError(f"{LABEL}: finish do reel sem success ({finish})")

    _wait_until_published(video_id, token)
