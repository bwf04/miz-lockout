"""Upload the GIF to Imgur so the comment can link to it."""

from __future__ import annotations

import requests


def upload_gif(data: bytes, client_id: str, title: str = "") -> str:
    response = requests.post(
        "https://api.imgur.com/3/image",
        headers={"Authorization": f"Client-ID {client_id}"},
        files={"image": ("neck.gif", data, "image/gif")},
        data={"type": "file", "title": title},
        timeout=180,
    )
    response.raise_for_status()
    body = response.json()
    if not body.get("success"):
        raise RuntimeError(f"Imgur upload failed: {body}")
    return body["data"]["link"]
