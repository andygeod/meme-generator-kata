import io
from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageChops

from captions import CAPTION_150, WORD_60
from meme_generator.app import create_app


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    with TestClient(create_app()) as test_client:
        yield test_client


def jpeg_bytes(size: tuple[int, int] = (200, 100)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, "teal").save(out, format="JPEG")
    return out.getvalue()


def test_health(client: httpx.Client) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_root_serves_the_meme_page(client: httpx.Client) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "/memes" in response.text


def test_meme_without_caption_is_400(client: httpx.Client) -> None:
    response = client.post("/memes", files={"image": ("a.jpg", jpeg_bytes())})
    assert response.status_code == 400
    assert response.json()["error"] == "caption_missing"


@pytest.fixture
def docs_off_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[httpx.Client]:
    monkeypatch.setenv("MEME_DOCS_ENABLED", "false")
    with TestClient(create_app()) as test_client:
        yield test_client


def test_docs_can_be_disabled(docs_off_client: httpx.Client) -> None:
    assert docs_off_client.get("/docs").status_code == 404
    assert docs_off_client.get("/openapi.json").status_code == 404


def test_150_characters_on_400_px_return_a_meme(client: httpx.Client) -> None:
    response = client.post(
        "/memes",
        files={"image": ("a.jpg", jpeg_bytes((400, 400)))},
        data={"top_text": CAPTION_150, "bottom_text": CAPTION_150},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"


def test_caption_that_does_not_fit_at_the_minimum_font_size_is_422(client: httpx.Client) -> None:
    # 195 characters, within the limit of 200, but 14 forced lines; 400 px hold at most 5.
    too_long = "\n".join(["WHEN THE CODE"] * 14)
    response = client.post(
        "/memes",
        files={"image": ("a.jpg", jpeg_bytes((400, 400)))},
        data={"bottom_text": too_long},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "caption_too_long"
    assert "Bottom text" in body["message"]


def test_a_60_character_word_on_400_px_returns_a_meme_with_nothing_cut_off(
    client: httpx.Client,
) -> None:
    source = jpeg_bytes((400, 400))
    response = client.post(
        "/memes",
        files={"image": ("a.jpg", source)},
        data={"top_text": WORD_60},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    meme = Image.open(io.BytesIO(response.content)).convert("RGB")
    background = Image.open(io.BytesIO(source)).convert("RGB")
    difference = ImageChops.difference(background, meme).convert("L")
    # Drop JPEG noise: only differences above 40 count as ink.
    ink = ImageChops.subtract(difference, Image.new("L", difference.size, 40))
    bbox = ink.getbbox()
    assert bbox is not None
    left, top, right, bottom = bbox
    # The word stays clear of every image edge, so no character runs off the image.
    assert 0 < left and right < meme.width
    assert 0 < top and bottom < meme.height // 2
