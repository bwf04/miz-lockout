"""Find the drawing series on Reddit and download each drawing."""

from __future__ import annotations

import hashlib
import html
import os
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from .config import Config

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif")
HEADERS = {"User-Agent": "neckbot-image-fetcher/1.0"}


@dataclass
class Drawing:
    post_id: str
    created_utc: float
    title: str
    permalink: str
    image_url: str


def image_url_for(submission) -> str | None:
    """Return a direct URL to the post's (first) image, or None if it has none."""
    if getattr(submission, "is_self", False):
        return None

    # Gallery: use the first image in gallery order.
    if getattr(submission, "is_gallery", False):
        items = (getattr(submission, "gallery_data", None) or {}).get("items") or []
        metadata = getattr(submission, "media_metadata", None) or {}
        for item in items:
            meta = metadata.get(item.get("media_id"), {})
            source = meta.get("s") or {}
            url = source.get("u") or source.get("gif")
            if url:
                return html.unescape(url)
        return None

    url = getattr(submission, "url", "") or ""
    path = urlparse(url).path.lower()
    if path.endswith(IMAGE_EXTENSIONS):
        return url

    # Anything else Reddit rendered a preview for (e.g. an imgur page link).
    try:
        return html.unescape(submission.preview["images"][0]["source"]["url"])
    except (AttributeError, KeyError, IndexError, TypeError):
        return None


def belongs_to_series(submission, config: Config) -> bool:
    if config.subreddit and submission.subreddit.display_name.lower() != config.subreddit.lower():
        return False
    if config.title_regex and not config.title_regex.search(submission.title or ""):
        return False
    return True


def find_drawings(reddit, config: Config) -> list[Drawing]:
    """All of the target user's drawing posts, oldest first."""
    drawings = []
    for submission in reddit.redditor(config.target_user).submissions.new(limit=None):
        if getattr(submission, "removed_by_category", None):
            continue
        if not belongs_to_series(submission, config):
            continue
        url = image_url_for(submission)
        if not url:
            continue
        drawings.append(
            Drawing(
                post_id=submission.id,
                created_utc=submission.created_utc,
                title=submission.title,
                permalink=f"https://www.reddit.com{submission.permalink}",
                image_url=url,
            )
        )
    drawings.sort(key=lambda d: d.created_utc)
    return drawings


def download(drawing: Drawing, cache_dir: str) -> bytes:
    """Fetch a drawing's image, caching it on disk by post id."""
    os.makedirs(cache_dir, exist_ok=True)
    digest = hashlib.sha1(drawing.image_url.encode()).hexdigest()[:10]
    path = os.path.join(cache_dir, f"{drawing.post_id}-{digest}")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    response = requests.get(drawing.image_url, headers=HEADERS, timeout=60)
    response.raise_for_status()
    with open(path, "wb") as f:
        f.write(response.content)
    return response.content


def already_commented_post_ids(reddit, limit: int = 200) -> set[str]:
    """Ids of posts the bot account has recently commented on."""
    me = reddit.user.me()
    return {c.link_id.split("_", 1)[1] for c in me.comments.new(limit=limit)}
