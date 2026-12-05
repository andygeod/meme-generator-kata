"""Rules for a Caption part (Top text or Bottom text), checked before anything is drawn."""

import unicodedata
from functools import cache
from typing import ClassVar, Literal, cast

from fontTools.ttLib import TTFont  # pyright: ignore[reportMissingTypeStubs]

from meme_generator.limits import MAX_TEXT_CHARS
from meme_generator.rendering import FONT_PATH

CaptionPart = Literal["Top text", "Bottom text"]


class CaptionRejected(ValueError):
    """A Caption part breaks one of the rules.

    `status` and `code` are the HTTP status and error code the API answers with.
    """

    status: ClassVar[int]
    code: ClassVar[str]

    def __init__(self, part: CaptionPart, message: str) -> None:
        super().__init__(message)
        self.part = part


class MissingCharacters(CaptionRejected):
    """The font has no glyph for these characters (e.g. Emoji)."""

    status = 422
    code = "caption_unsupported_characters"

    def __init__(self, part: CaptionPart, characters: tuple[str, ...]) -> None:
        listed = ", ".join(f"{char} (U+{ord(char):04X})" for char in characters)
        super().__init__(
            part, f"{part} contains characters the font cannot draw: {listed}. Remove them."
        )
        self.characters = characters


class ControlCharacters(CaptionRejected):
    """Control characters other than the line break (e.g. tab, NUL, ESC)."""

    status = 400
    code = "caption_control_characters"

    def __init__(self, part: CaptionPart, characters: tuple[str, ...]) -> None:
        listed = ", ".join(f"U+{ord(char):04X}" for char in characters)
        super().__init__(
            part,
            f"{part} contains control characters ({listed}). Only line breaks are allowed.",
        )
        self.characters = characters


class TooManyCharacters(CaptionRejected):
    """More than MAX_TEXT_CHARS characters, counted as typed (before upper case)."""

    status = 400
    code = "caption_too_many_characters"

    def __init__(self, part: CaptionPart, count: int) -> None:
        super().__init__(
            part,
            f"{part} has {count} characters; at most {MAX_TEXT_CHARS} are allowed.",
        )
        self.count = count


@cache
def _font_characters() -> frozenset[str]:
    cmap = cast(dict[int, str], TTFont(FONT_PATH).getBestCmap())  # pyright: ignore[reportUnknownMemberType]
    return frozenset(chr(code) for code in cmap)


def _drawable(char: str) -> bool:
    if char == "\n":
        return True
    return all(upper in _font_characters() for upper in char.upper())


def check_caption(text: str, part: CaptionPart) -> None:
    """Raise a CaptionRejected subclass if `text` breaks a rule for Captions."""
    controls = tuple(
        dict.fromkeys(char for char in text if char != "\n" and unicodedata.category(char) == "Cc")
    )
    if controls:
        raise ControlCharacters(part, controls)
    if len(text) > MAX_TEXT_CHARS:
        raise TooManyCharacters(part, len(text))
    missing = tuple(dict.fromkeys(char for char in text if not _drawable(char)))
    if missing:
        raise MissingCharacters(part, missing)
