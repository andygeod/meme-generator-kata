"""Rendering: draw the Caption on one frame."""

from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from meme_generator.fitting import Fit, fit_caption, initial_font_size, line_height, stroke_width

FONT_PATH = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "Anton-Regular.ttf"
FILL = "white"
OUTLINE = "black"


class CaptionTooLong(ValueError):
    """A Caption part does not fit on the image even at the minimum font size."""

    def __init__(self, part: str) -> None:
        super().__init__(f"{part} is too long for this image.")
        self.part = part


@cache
def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, size)


def load_font() -> None:
    """Fail at startup, not on the first request, if the font is missing."""
    _font(initial_font_size(1000))


def _measure(text: str, size: int) -> float:
    """Width of `text` including its outline on both sides."""
    return _font(size).getlength(text) + 2 * stroke_width(size)


def render_caption(
    frame: Image.Image, top_text: str | None, bottom_text: str | None
) -> Image.Image:
    """Return a copy of `frame` with the Caption drawn in Meme style.

    Top text and Bottom text are fitted independently. Raises CaptionTooLong if one of them
    does not fit; nothing is ever cut off.
    """
    width, height = frame.size

    def fit(text: str | None, part: str) -> Fit | None:
        if not text:
            return None
        result = fit_caption(text.upper(), width, height, _measure)
        if result is None:
            raise CaptionTooLong(part)
        return result

    top = fit(top_text, "Top text")
    bottom = fit(bottom_text, "Bottom text")
    meme = frame.copy()
    margin = max(4, height // 40)
    draw = ImageDraw.Draw(meme)

    def write(fitted: Fit, at_top: bool) -> None:
        font = _font(fitted.font_size)
        step = line_height(fitted.font_size)
        count = len(fitted.lines)
        for index, line in enumerate(fitted.lines):
            if at_top:
                xy, anchor = (width / 2, margin + index * step), "ma"
            else:
                xy, anchor = (width / 2, height - margin - (count - 1 - index) * step), "md"
            draw.text(
                xy,
                line,
                anchor=anchor,
                font=font,
                fill=FILL,
                stroke_width=stroke_width(fitted.font_size),
                stroke_fill=OUTLINE,
            )

    if top:
        write(top, at_top=True)
    if bottom:
        write(bottom, at_top=False)
    return meme
