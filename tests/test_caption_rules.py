"""Rules for Top text and Bottom text (F1), checked before anything is drawn."""

import pytest

from meme_generator.caption_rules import (
    ControlCharacters,
    MissingCharacters,
    TooManyCharacters,
    check_caption,
)


def test_an_emoji_is_rejected_and_named() -> None:
    with pytest.raises(MissingCharacters) as rejected:
        check_caption("hello 😀", "Top text")
    assert rejected.value.part == "Top text"
    assert rejected.value.characters == ("😀",)
    assert "😀" in str(rejected.value)


def test_umlauts_sharp_s_punctuation_and_line_breaks_are_allowed() -> None:
    check_caption("Grüße aus Köln!\nÄRGER? ÖL & ÜBEL: 100 %", "Top text")


@pytest.mark.parametrize("control", ["\t", "\x00", "\r", "\x1b", "\x7f", "\x85"])
def test_control_characters_other_than_the_line_break_are_rejected(control: str) -> None:
    with pytest.raises(ControlCharacters) as rejected:
        check_caption(f"hello{control}world", "Bottom text")
    assert rejected.value.part == "Bottom text"
    assert "Bottom text" in str(rejected.value)


def test_200_characters_are_allowed_counted_before_upper_case() -> None:
    # "ß" becomes "SS" in upper case: 200 characters as typed, 400 as drawn.
    check_caption("ß" * 200, "Top text")


def test_201_characters_are_rejected() -> None:
    with pytest.raises(TooManyCharacters) as rejected:
        check_caption("a" * 201, "Top text")
    assert rejected.value.part == "Top text"
    assert "201" in str(rejected.value)
    assert "200" in str(rejected.value)
