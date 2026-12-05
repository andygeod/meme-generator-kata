from PIL import Image, ImageChops

from captions import CAPTION_150
from meme_generator.rendering import render_caption


def changed_rows(before: Image.Image, after: Image.Image) -> tuple[int, int]:
    bbox = ImageChops.difference(before, after).getbbox()
    assert bbox is not None
    return bbox[1], bbox[3]


def test_top_text_only_changes_top_band() -> None:
    source = Image.new("RGB", (400, 300), (60, 120, 160))
    top, bottom = changed_rows(source, render_caption(source, "hello", None))
    assert top < 20
    assert bottom < source.height // 4 + 10


def test_bottom_text_only_changes_bottom_band() -> None:
    source = Image.new("RGB", (400, 300), (60, 120, 160))
    top, bottom = changed_rows(source, render_caption(source, None, "hello"))
    assert top > source.height * 3 // 4 - 10
    assert bottom > source.height - 20


def test_render_does_not_modify_source() -> None:
    source = Image.new("RGB", (200, 100), "black")
    render_caption(source, "x", None)
    assert source.getbbox() is None or source.getextrema() == ((0, 0), (0, 0), (0, 0))


def test_150_characters_stay_inside_the_image() -> None:
    source = Image.new("RGB", (400, 400), (60, 120, 160))
    bbox = ImageChops.difference(source, render_caption(source, CAPTION_150, None)).getbbox()
    assert bbox is not None
    left, top, right, bottom = bbox
    assert left > 0 and right < source.width
    assert top > 0 and bottom < source.height // 2


def test_a_long_top_text_does_not_shrink_the_bottom_text() -> None:
    source = Image.new("RGB", (400, 400), (60, 120, 160))
    alone = render_caption(source, None, "hello")
    with_long_top = render_caption(source, CAPTION_150, "hello")
    lower_half = (0, source.height // 2, source.width, source.height)
    assert with_long_top.crop(lower_half).tobytes() == alone.crop(lower_half).tobytes()
    assert with_long_top.crop(lower_half).tobytes() != source.crop(lower_half).tobytes()


def test_a_line_break_puts_the_rest_of_the_text_on_a_second_line() -> None:
    source = Image.new("RGB", (400, 400), (60, 120, 160))
    _, one_line_bottom = changed_rows(source, render_caption(source, "hello world", None))
    _, two_lines_bottom = changed_rows(source, render_caption(source, "hello\nworld", None))
    # The second line starts one baseline distance (48 px at 40 px) lower.
    assert two_lines_bottom > one_line_bottom + 30
