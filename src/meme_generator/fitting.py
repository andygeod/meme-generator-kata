"""Caption fitting: line wrapping, font size and outline width."""

from collections.abc import Callable
from dataclasses import dataclass

LINE_WIDTH_SHARE = 0.9  # a line is at most this share of the image width
BLOCK_HEIGHT_SHARE = 0.25  # a Top or Bottom text block is at most this share of the height
LINE_SPACING = 1.2  # baseline distance as a multiple of the font size

# Width in px of `text` set at font size `size`.
Measure = Callable[[str, int], float]


@dataclass(frozen=True)
class Fit:
    lines: tuple[str, ...]
    font_size: int


def initial_font_size(image_height: int) -> int:
    return max(14, image_height // 10)


def minimum_font_size(image_height: int) -> int:
    return max(14, image_height // 30)


def stroke_width(font_size: int) -> int:
    return max(1, font_size // 15)


def line_height(font_size: int) -> int:
    """Distance between baselines of two Caption lines."""
    return round(font_size * LINE_SPACING)


def _wrap(words: list[str], size: int, max_width: float, measure: Measure) -> list[str] | None:
    """Greedy wrap at word boundaries; None if a single word is wider than a line."""
    lines: list[str] = []
    for word in words:
        if lines and measure(f"{lines[-1]} {word}", size) <= max_width:
            lines[-1] = f"{lines[-1]} {word}"
        elif measure(word, size) <= max_width:
            lines.append(word)
        else:
            return None
    return lines


def _break_word(word: str, size: int, max_width: float, measure: Measure) -> list[str]:
    """Split `word` between characters into pieces that each fit `max_width`.

    A piece has at least one character, so a single character wider than a line stays whole.
    """
    pieces: list[str] = []
    while len(word) > 1 and measure(word, size) > max_width:
        cut = 1
        while cut < len(word) and measure(word[: cut + 1], size) <= max_width:
            cut += 1
        pieces.append(word[:cut])
        word = word[cut:]
    pieces.append(word)
    return pieces


def fit_caption(text: str, width: int, height: int, measure: Measure) -> Fit | None:
    """Wrap and shrink `text` until it fits; None if it does not fit at the minimum font size.

    A line break (`\n`) in `text` always starts a new line, an empty line between two of them
    is kept. Within a line, text wraps at word boundaries and the font shrinks from the initial
    to the minimum size.
    A word that is wider than a line even at the minimum size is broken between characters
    rather than rejected (decided in Human Review of F3, finding R3): None, and with it the
    422, only comes from a text block that is too high at the minimum size. Text is never
    dropped: the returned lines hold every non-space character of `text` in order.
    """
    floor = minimum_font_size(height)
    max_width = width * LINE_WIDTH_SHARE
    paragraphs = [paragraph.split() for paragraph in text.split("\n")]
    for size in range(initial_font_size(height), floor - 1, -1):
        if size == floor:
            paragraphs = [
                [piece for word in words for piece in _break_word(word, size, max_width, measure)]
                for words in paragraphs
            ]
        lines: list[str] = []
        for words in paragraphs:
            wrapped = _wrap(words, size, max_width, measure)
            if wrapped is None:
                break
            lines.extend(wrapped or [""])
        else:
            max_lines = int(height * BLOCK_HEIGHT_SHARE // line_height(size))
            if len(lines) <= max_lines:
                return Fit(tuple(lines), size)
    return None
