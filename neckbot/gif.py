"""Build the cumulative GIF from a list of drawings."""

from __future__ import annotations

import io
from typing import Sequence

from PIL import Image, ImageDraw, ImageFont, ImageOps

BACKGROUND = (255, 255, 255)


def _frame_duration_ms(count: int) -> int:
    # Keep the whole loop watchable (~15s) however long the series runs.
    return max(80, min(700, 15000 // max(count, 1)))


def _scaled(img: Image.Image, scale: float) -> Image.Image:
    if scale >= 1.0:
        return img
    return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)


def _label(canvas: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(canvas)
    size = max(14, canvas.width // 18)
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        font = ImageFont.load_default()
    pad = size // 3
    left, top, right, bottom = draw.textbbox((pad, pad), text, font=font)
    draw.rectangle((left - pad // 2, top - pad // 2, right + pad // 2, bottom + pad // 2), fill=(0, 0, 0))
    draw.text((pad, pad), text, font=font, fill=(255, 255, 255))


def build_gif(images: Sequence[bytes], max_side: int = 720, labels: Sequence[str] | None = None) -> bytes:
    """Return GIF bytes with one frame per drawing, oldest first.

    Every frame shares one canvas, big enough for the largest drawing, and each
    drawing sits on the canvas's bottom edge, so the neck visibly grows upward.
    All drawings are scaled by the same factor so their relative sizes survive.
    """
    if not images:
        raise ValueError("no images to animate")
    labels = list(labels) if labels is not None else [f"Day {i}" for i in range(1, len(images) + 1)]

    originals = [ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB") for data in images]
    scale = min(1.0, max_side / max(max(img.size) for img in originals))
    fitted = [_scaled(img, scale) for img in originals]
    width = max(f.width for f in fitted)
    height = max(f.height for f in fitted)

    frames = []
    for img, label in zip(fitted, labels):
        canvas = Image.new("RGB", (width, height), BACKGROUND)
        canvas.paste(img, ((width - img.width) // 2, height - img.height))
        _label(canvas, label)
        frames.append(canvas.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))

    step = _frame_duration_ms(len(frames))
    durations = [step] * len(frames)
    durations[-1] = 2500  # linger on today's drawing

    out = io.BytesIO()
    frames[0].save(
        out,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=1,
    )
    return out.getvalue()


def build_gif_under(images: Sequence[bytes], max_side: int, max_bytes: int, labels: Sequence[str] | None = None) -> bytes:
    """Build the GIF, shrinking frames until it fits within max_bytes."""
    side = max_side
    while True:
        data = build_gif(images, side, labels)
        if len(data) <= max_bytes or side <= 160:
            return data
        side = int(side * 0.8)
