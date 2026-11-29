from pathlib import Path

from src.networks import buffer


def post(video_path: Path, caption: str) -> None:
    buffer.publish_video("tiktok", "tiktok", video_path, caption)
