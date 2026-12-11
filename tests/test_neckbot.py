import io
import re
from types import SimpleNamespace

from PIL import Image

from neckbot.config import Config
from neckbot.gif import build_gif, build_gif_under
from neckbot.reddit import belongs_to_series, image_url_for


def _png(width, height, color):
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, format="PNG")
    return buf.getvalue()


def _config(**kw):
    return Config(client_id="", client_secret="", username="", password="", user_agent="", imgur_client_id="", **kw)


def test_gif_has_one_frame_per_drawing_on_a_shared_canvas():
    images = [_png(200, 200 + 60 * i, (40 * i, 100, 150)) for i in range(5)]
    gif = Image.open(io.BytesIO(build_gif(images, max_side=300)))
    assert gif.n_frames == 5
    # One shared scale (300/440) keeps relative sizes: canvas is 200x440 scaled.
    assert gif.size == (136, 300)


def test_gif_shrinks_to_fit_budget():
    import random

    random.seed(0)
    noisy = []
    for _ in range(3):
        img = Image.effect_noise((600, 600), 100).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        noisy.append(buf.getvalue())
    big = build_gif(noisy, max_side=600)
    small = build_gif_under(noisy, max_side=600, max_bytes=len(big) // 3)
    assert len(small) <= len(big) // 3


def test_image_url_direct_gallery_preview_and_self():
    assert image_url_for(SimpleNamespace(is_self=False, url="https://i.redd.it/abc.png")) == "https://i.redd.it/abc.png"
    gallery = SimpleNamespace(
        is_self=False,
        is_gallery=True,
        gallery_data={"items": [{"media_id": "m1"}, {"media_id": "m2"}]},
        media_metadata={"m1": {"s": {"u": "https://preview.redd.it/m1.jpg?a=1&amp;b=2"}}},
    )
    assert image_url_for(gallery) == "https://preview.redd.it/m1.jpg?a=1&b=2"
    preview = SimpleNamespace(
        is_self=False,
        url="https://imgur.com/xyz",
        preview={"images": [{"source": {"url": "https://external-preview.redd.it/x.jpg?s=1&amp;t=2"}}]},
    )
    assert image_url_for(preview) == "https://external-preview.redd.it/x.jpg?s=1&t=2"
    assert image_url_for(SimpleNamespace(is_self=True)) is None


def test_only_rbaseball_by_default():
    assert _config().subreddit == "baseball"
    assert belongs_to_series(SimpleNamespace(subreddit=SimpleNamespace(display_name="baseball"), title="x"), _config())
    assert not belongs_to_series(SimpleNamespace(subreddit=SimpleNamespace(display_name="Brewers"), title="x"), _config())


def test_series_filters():
    post = SimpleNamespace(subreddit=SimpleNamespace(display_name="Brewers"), title="Misiorowski neck day 12")
    assert belongs_to_series(post, _config(subreddit=None))
    assert belongs_to_series(post, _config(subreddit="brewers"))
    assert not belongs_to_series(post, _config(subreddit="baseball"))
    assert belongs_to_series(post, _config(subreddit=None, title_regex=re.compile("neck", re.I)))
    assert not belongs_to_series(post, _config(subreddit=None, title_regex=re.compile("^unrelated", re.I)))
