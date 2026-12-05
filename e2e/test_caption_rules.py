"""Rules for Top text and Bottom text (F1) against the running server, over HTTP and on the page."""

from pathlib import Path

import httpx
from playwright.sync_api import Page, expect


def post_meme(client: httpx.Client, jpeg: bytes, **caption: str) -> httpx.Response:
    return client.post("/memes", files={"image": ("a.jpg", jpeg, "image/jpeg")}, data=caption)


def test_an_emoji_in_the_top_text_is_422_and_named(client: httpx.Client, jpeg: bytes) -> None:
    response = post_meme(client, jpeg, top_text="hello 😀")
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "caption_unsupported_characters"
    assert "Top text" in body["message"]
    assert "😀" in body["message"]


def test_a_control_character_in_the_bottom_text_is_400(client: httpx.Client, jpeg: bytes) -> None:
    response = post_meme(client, jpeg, top_text="hello", bottom_text="tab\there")
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "caption_control_characters"
    assert "Bottom text" in body["message"]


def test_201_characters_are_400(client: httpx.Client, jpeg: bytes) -> None:
    response = post_meme(client, jpeg, top_text="a" * 201)
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "caption_too_many_characters"
    assert "Top text" in body["message"]


def test_200_characters_that_grow_in_upper_case_return_a_meme(
    client: httpx.Client, jpeg: bytes
) -> None:
    # "ß" becomes "SS": 200 characters as typed, 400 as drawn.
    response = post_meme(client, jpeg, bottom_text="ß" * 200)
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"


def test_a_line_break_returns_a_meme(client: httpx.Client, jpeg: bytes) -> None:
    response = post_meme(client, jpeg, top_text="hello\nworld")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"


def test_a_line_break_sent_as_crlf_like_a_browser_form_returns_the_same_meme(
    client: httpx.Client, jpeg: bytes
) -> None:
    with_lf = post_meme(client, jpeg, top_text="hello\nworld")
    with_crlf = post_meme(client, jpeg, top_text="hello\r\nworld")
    assert with_crlf.status_code == 200
    assert with_crlf.content == with_lf.content


# The page (browser seam): one sample per kind of rejection, plus a line break typed with Enter.


def submit(page: Page, jpeg_path: Path, top_text: str) -> None:
    page.goto("/")
    page.get_by_label("Image").set_input_files(jpeg_path)
    page.get_by_label("Top text").fill(top_text)
    page.get_by_role("button", name="Create meme").click()


def test_the_page_shows_which_emoji_the_font_cannot_draw(page: Page, jpeg_path: Path) -> None:
    submit(page, jpeg_path, "hello 😀")

    error = page.locator("#error")
    expect(error).to_be_visible()
    expect(error).to_contain_text("Error 422")
    expect(error).to_contain_text("Top text contains characters the font cannot draw: 😀")
    expect(page.get_by_role("img", name="Meme")).to_be_hidden()


def test_the_page_shows_that_control_characters_are_not_allowed(
    page: Page, jpeg_path: Path
) -> None:
    submit(page, jpeg_path, "tab\there")

    error = page.locator("#error")
    expect(error).to_be_visible()
    expect(error).to_contain_text("Error 400")
    expect(error).to_contain_text("Top text contains control characters (U+0009)")
    expect(page.get_by_role("img", name="Meme")).to_be_hidden()


def test_the_page_shows_that_the_text_has_too_many_characters(page: Page, jpeg_path: Path) -> None:
    submit(page, jpeg_path, "a" * 201)

    error = page.locator("#error")
    expect(error).to_be_visible()
    expect(error).to_contain_text("Error 400")
    expect(error).to_contain_text("Top text has 201 characters; at most 200 are allowed.")
    expect(page.get_by_role("img", name="Meme")).to_be_hidden()


def test_a_line_break_typed_with_enter_reaches_the_meme(
    page: Page, jpeg_path: Path, client: httpx.Client, jpeg: bytes
) -> None:
    page.goto("/")
    page.get_by_label("Image").set_input_files(jpeg_path)
    top_text = page.get_by_label("Top text")
    top_text.press_sequentially("hello")
    top_text.press("Enter")
    top_text.press_sequentially("world")
    expect(top_text).to_have_value("hello\nworld")
    page.get_by_role("button", name="Create meme").click()

    meme = page.get_by_role("img", name="Meme")
    expect(meme).to_be_visible()
    shown: list[int] = page.evaluate(
        "async (img) => [...new Uint8Array(await (await fetch(img.src)).arrayBuffer())]",
        meme.element_handle(),
    )
    # The page shows the same meme as the API draws for a forced line break.
    assert bytes(shown) == post_meme(client, jpeg, top_text="hello\nworld").content
