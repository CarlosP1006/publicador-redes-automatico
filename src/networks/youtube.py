from pathlib import Path

from src.environment import optional_env
from src.networks import buffer

DEFAULT_CATEGORY_ID = "20"


def post(video_path: Path, title: str, caption: str) -> None:
    metadata = {
        "title": title,
        "categoryId": optional_env("YOUTUBE_CATEGORY_ID", DEFAULT_CATEGORY_ID),
        "privacy": "public",
        "madeForKids": False,
    }
    buffer.publish_video("youtube", "youtube", video_path, caption, metadata)
