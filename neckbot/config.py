"""Configuration, read from environment variables."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field


def _env(name: str, default: str | None = None, required: bool = False) -> str | None:
    value = os.environ.get(name, default)
    if required and not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


@dataclass
class Config:
    # Reddit "script" app credentials for the bot account.
    client_id: str
    client_secret: str
    username: str
    password: str
    user_agent: str

    # Imgur client id, used to host the GIF (Reddit's API can't attach media to comments).
    imgur_client_id: str

    # Whose posts to follow.
    target_user: str = "heanbangerfacerip2"
    # Only count posts in this subreddit (case-insensitive). Empty means any subreddit.
    subreddit: str | None = "baseball"
    # Optional: only count posts whose title matches this regex (case-insensitive).
    title_regex: re.Pattern | None = None

    # Only comment on posts newer than this, so a first run doesn't reply to months of history.
    max_post_age_hours: float = 36.0
    # Longest side of each frame in the GIF, in pixels.
    max_side: int = 720
    # Upper bound on the GIF's size; frames shrink until it fits.
    max_gif_bytes: int = 19 * 1024 * 1024
    # Where downloaded drawings are cached between runs.
    cache_dir: str = "cache"
    # Log what would happen without uploading or commenting.
    dry_run: bool = False

    comment_template: str = field(
        default=(
            "**The neck so far: Day 1 → Day {day}**\n\n"
            "[▶ Watch the neck grow ({count} drawings)]({gif_url})\n\n"
            "^(I'm a bot that stitches every one of u/{user}'s daily drawings into a GIF.)"
        )
    )

    @classmethod
    def from_env(cls, dry_run: bool = False) -> "Config":
        title_regex = _env("NECKBOT_TITLE_REGEX")
        return cls(
            client_id=_env("REDDIT_CLIENT_ID", required=True),
            client_secret=_env("REDDIT_CLIENT_SECRET", required=True),
            username=_env("REDDIT_USERNAME", required=True),
            password=_env("REDDIT_PASSWORD", required=True),
            user_agent=_env(
                "REDDIT_USER_AGENT",
                f"script:neckbot:v1.0 (by u/{os.environ.get('REDDIT_USERNAME', 'unknown')})",
            ),
            imgur_client_id=_env("IMGUR_CLIENT_ID", required=not dry_run) or "",
            target_user=_env("NECKBOT_TARGET_USER", "heanbangerfacerip2"),
            subreddit=_env("NECKBOT_SUBREDDIT") or "baseball",
            title_regex=re.compile(title_regex, re.IGNORECASE) if title_regex else None,
            max_post_age_hours=float(_env("NECKBOT_MAX_POST_AGE_HOURS", "36")),
            max_side=int(_env("NECKBOT_MAX_SIDE", "720")),
            cache_dir=_env("NECKBOT_CACHE_DIR", "cache"),
            dry_run=dry_run,
        )
