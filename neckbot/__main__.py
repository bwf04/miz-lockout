"""Entry point: python -m neckbot [--dry-run] [--loop MINUTES]."""

from __future__ import annotations

import argparse
import logging
import os
import time

import praw

from .config import Config
from .gif import build_gif_under
from .imgur import upload_gif
from .reddit import already_commented_post_ids, download, find_drawings

log = logging.getLogger("neckbot")


def run_once(reddit, config: Config) -> None:
    drawings = find_drawings(reddit, config)
    if not drawings:
        log.info("No drawings found for u/%s", config.target_user)
        return
    log.info("Found %d drawings by u/%s", len(drawings), config.target_user)

    done = set() if config.dry_run else already_commented_post_ids(reddit)
    cutoff = time.time() - config.max_post_age_hours * 3600
    images: list[bytes] = []

    for day, drawing in enumerate(drawings, start=1):
        images.append(download(drawing, config.cache_dir))

        if drawing.created_utc < cutoff or drawing.post_id in done:
            continue

        submission = reddit.submission(drawing.post_id)
        if submission.locked or submission.archived:
            log.info("Skipping %s: locked or archived", drawing.post_id)
            continue

        log.info("Building GIF for day %d (%s)", day, drawing.permalink)
        gif = build_gif_under(images, config.max_side, config.max_gif_bytes)

        if config.dry_run:
            os.makedirs("out", exist_ok=True)
            path = os.path.join("out", f"day-{day:03d}-{drawing.post_id}.gif")
            with open(path, "wb") as f:
                f.write(gif)
            log.info("[dry run] Wrote %s (%d KB); would comment on %s", path, len(gif) // 1024, drawing.permalink)
            continue

        gif_url = upload_gif(gif, config.imgur_client_id, title=f"The neck, day 1 to day {day}")
        body = config.comment_template.format(day=day, count=len(images), gif_url=gif_url, user=config.target_user)
        comment = submission.reply(body)
        log.info("Commented on %s: https://www.reddit.com%s", drawing.post_id, comment.permalink)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="write GIFs to ./out instead of uploading and commenting")
    parser.add_argument("--loop", type=float, metavar="MINUTES", help="keep running, checking every MINUTES")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.from_env(dry_run=args.dry_run)
    reddit = praw.Reddit(
        client_id=config.client_id,
        client_secret=config.client_secret,
        username=config.username,
        password=config.password,
        user_agent=config.user_agent,
    )

    while True:
        try:
            run_once(reddit, config)
        except Exception:
            if not args.loop:
                raise
            log.exception("Run failed; will retry")
        if not args.loop:
            break
        time.sleep(args.loop * 60)


if __name__ == "__main__":
    main()
