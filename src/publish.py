import argparse
import logging
import re
import sys
from pathlib import Path

from src.environment import ROOT_PATH
from src.networks import (
    LoginExpiredError,
    UncertainPostError,
    bluesky,
    facebook,
    instagram,
    threads,
    tiktok,
    twitter,
    youtube,
)

CLIPS_PATH = ROOT_PATH / "clips"
NETWORKS = ("facebook", "instagram", "threads", "tiktok", "youtube", "twitter", "bluesky")
BUFFER_NETWORKS = ("tiktok", "youtube", "twitter")
THREADS_TEXT_MAX_CHARACTERS = 500
BLUESKY_TEXT_MAX_CHARACTERS = 300
TWITTER_TEXT_MAX_CHARACTERS = 280
TWITTER_URL_CHARACTERS = 23
TWITTER_SINGLE_WEIGHT_RANGES = ((0, 4351), (8192, 8205), (8208, 8223), (8242, 8247))
TWITTER_ZERO_WEIGHT_CODEPOINTS = (0x200D, 0xFE0F)
URL_PATTERN = re.compile(r"https?://\S+")
YOUTUBE_TITLE_MAX_CHARACTERS = 100
YOUTUBE_FORBIDDEN_CHARACTERS = ("<", ">")

logger = logging.getLogger("publicador-redes-automatico")


def _find_clip(name: str) -> Path:
    for candidate in (Path(name), CLIPS_PATH / name, CLIPS_PATH / f"{name}.mp4"):
        if candidate.is_file():
            return candidate.resolve()

    raise SystemExit(f"clip nao encontrado: {name} (procurei tambem em {CLIPS_PATH})")


def _parse_networks(value: str) -> list[str]:
    networks = [network.strip() for network in value.split(",") if network.strip()]
    unknown = [network for network in networks if network not in NETWORKS]

    if unknown or not networks:
        raise SystemExit(f"rede invalida: {', '.join(unknown) or value} (opcoes: {', '.join(NETWORKS)})")

    return networks


def _twitter_length(text: str) -> int:
    without_urls = URL_PATTERN.sub("", text)
    urls = len(URL_PATTERN.findall(text))
    weights = (
        0
        if ord(char) in TWITTER_ZERO_WEIGHT_CODEPOINTS
        else 1
        if any(start <= ord(char) <= end for start, end in TWITTER_SINGLE_WEIGHT_RANGES)
        else 2
        for char in without_urls
    )

    return sum(weights) + urls * TWITTER_URL_CHARACTERS


def _publish_on(network: str, clip: Path, caption: str, title: str) -> None:
    if network == "youtube":
        youtube.post(clip, title, caption)
        return

    posters = {
        "facebook": facebook.post,
        "instagram": instagram.post,
        "threads": threads.post,
        "tiktok": tiktok.post,
        "twitter": twitter.post,
        "bluesky": bluesky.post,
    }
    posters[network](clip, caption)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    parser = argparse.ArgumentParser(prog="python -m src.publish")
    parser.add_argument("clip", help="nome do .mp4 dentro de clips/ ou caminho completo")
    parser.add_argument("--caption-file", required=True, help="arquivo .txt com a legenda")
    parser.add_argument("--title", default="", help="titulo do YouTube Shorts (obrigatorio com youtube)")
    parser.add_argument("--networks", default=",".join(NETWORKS), help="redes separadas por virgula")
    args = parser.parse_args()

    clip = _find_clip(args.clip)
    networks = _parse_networks(args.networks)
    caption = Path(args.caption_file).read_text(encoding="utf-8").strip()

    if clip.suffix.lower() != ".mp4":
        raise SystemExit(f"o clip precisa ser .mp4: {clip.name}")

    if not caption:
        raise SystemExit("legenda vazia")

    if "youtube" in networks and not args.title.strip():
        raise SystemExit("youtube precisa de --title")

    if len(args.title) > YOUTUBE_TITLE_MAX_CHARACTERS:
        raise SystemExit(f"titulo do youtube passa de {YOUTUBE_TITLE_MAX_CHARACTERS} caracteres")

    if "youtube" in networks and any(char in args.title + caption for char in YOUTUBE_FORBIDDEN_CHARACTERS):
        raise SystemExit("youtube nao aceita < nem > no titulo nem na legenda")

    if "threads" in networks and len(caption) > THREADS_TEXT_MAX_CHARACTERS:
        raise SystemExit(f"threads aceita ate {THREADS_TEXT_MAX_CHARACTERS} caracteres, a legenda tem {len(caption)}")

    if "bluesky" in networks and len(caption) > BLUESKY_TEXT_MAX_CHARACTERS:
        raise SystemExit(f"bluesky aceita ate {BLUESKY_TEXT_MAX_CHARACTERS} caracteres, a legenda tem {len(caption)}")

    if "twitter" in networks and _twitter_length(caption) > TWITTER_TEXT_MAX_CHARACTERS:
        raise SystemExit(
            f"twitter aceita ate {TWITTER_TEXT_MAX_CHARACTERS} caracteres (emoji conta 2, link conta 23), "
            f"a legenda conta {_twitter_length(caption)}"
        )

    logger.info("publicando %s em: %s", clip.name, ", ".join(networks))
    results: dict[str, str] = {}

    for network in networks:
        logger.info("[%s] enviando...", network)

        try:
            _publish_on(network, clip, caption, args.title.strip())
            queued = network in BUFFER_NETWORKS
            results[network] = "ENVIADO (Buffer publica sozinho, conferir no perfil)" if queued else "PUBLICADO"
        except UncertainPostError as error:
            results[network] = f"INCERTO (conferir na rede antes de tentar de novo): {error}"
        except LoginExpiredError as error:
            results[network] = f"LOGIN (token/credencial precisa ser refeito): {error}"
        except Exception as error:
            results[network] = f"FALHOU (nao publicou): {type(error).__name__}: {error}"

        logger.info("[%s] %s", network, results[network])

    print("\n===== resumo =====")

    for network, result in results.items():
        print(f"{network}: {result}")

    if any(not result.startswith(("PUBLICADO", "ENVIADO")) for result in results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
