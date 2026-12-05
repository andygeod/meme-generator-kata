"""Caption fitting with a fake, monospaced measure: every character is half the font size wide."""

from captions import CAPTION_150, WORD_60
from meme_generator.fitting import fit_caption


def half_em(text: str, size: int) -> float:
    return len(text) * size / 2


def test_short_text_is_one_line_at_a_tenth_of_the_image_height() -> None:
    fit = fit_caption("HELLO", 400, 400, half_em)
    assert fit is not None
    assert fit.lines == ("HELLO",)
    assert fit.font_size == 40


def test_text_wraps_at_word_boundaries_within_ninety_percent_of_the_width() -> None:
    # At 40 px a character is 20 px wide; 90 % of 400 px leaves room for 18 characters.
    fit = fit_caption("MEMES ARE FUN TO MAKE EVERY DAY", 400, 400, half_em)
    assert fit is not None
    assert fit.lines == ("MEMES ARE FUN TO", "MAKE EVERY DAY")
    assert fit.font_size == 40


def test_150_characters_on_400_px_shrink_until_the_block_fits_a_quarter_of_the_height() -> None:
    assert len(CAPTION_150) == 150
    fit = fit_caption(CAPTION_150, 400, 400, half_em)
    assert fit is not None
    assert 14 <= fit.font_size < 40
    assert len(fit.lines) * fit.font_size <= 100
    assert " ".join(fit.lines) == CAPTION_150
    assert all(half_em(line, fit.font_size) <= 360 for line in fit.lines)


def test_text_is_only_shrunk_as_far_as_needed() -> None:
    # Both are too high at 40 px; the shorter caption needs less shrinking.
    fit = fit_caption(" ".join(["ABCDEFGHI"] * 20), 400, 400, half_em)
    assert fit is not None
    bigger = fit_caption(" ".join(["ABCDEFGHI"] * 10), 400, 400, half_em)
    assert bigger is not None
    assert fit.font_size < bigger.font_size < 40


WORDS = "ABCDEFGHI"  # 9 characters, 10 with the space


def test_text_that_does_not_fit_at_a_thirtieth_of_the_height_does_not_fit() -> None:
    # 900 px: the floor is 30 px; 31 words need 7 lines there (block 252 px > 225 px).
    # At 25 px they would fit, but that is below the floor.
    assert fit_caption(" ".join([WORDS] * 31), 900, 900, half_em) is None


def test_font_size_never_drops_below_14_px() -> None:
    # 400 px: 400 / 30 is 13 px, the floor is 14 px; 26 words need 6 lines there (102 px > 100 px).
    # At 13 px they would fit, but that is below the floor.
    assert fit_caption(" ".join([WORDS] * 26), 400, 400, half_em) is None


def test_a_word_wider_than_the_line_shrinks_the_font_until_it_fits() -> None:
    # 800 px: 720 px per line; 60 characters fit at 24 px (60 * 12 px), not at 25 px.
    fit = fit_caption(WORD_60, 800, 600, half_em)
    assert fit is not None
    assert fit.lines == (WORD_60,)
    assert fit.font_size == 24


def test_a_too_wide_word_at_the_floor_is_broken_between_characters_not_rejected() -> None:
    # Decided in Human Review of F3 (R3): such a word is split between characters, no 422.
    # 400 px: at the 14 px floor a character is 7 px wide; 360 px hold 51 of the 60 characters.
    fit = fit_caption(WORD_60, 400, 400, half_em)
    assert fit is not None
    assert fit.font_size == 14
    assert fit.lines == (WORD_60[:51], WORD_60[51:])


def test_a_line_break_forces_a_new_line_even_if_both_parts_fit_on_one() -> None:
    fit = fit_caption("HELLO\nWORLD", 400, 400, half_em)
    assert fit is not None
    assert fit.lines == ("HELLO", "WORLD")
    assert fit.font_size == 40


def test_each_line_of_a_caption_with_line_breaks_wraps_on_its_own() -> None:
    # Three lines fit 100 px up to 27 px (3 * 32 px baseline distance). At 27 px a character
    # is 13.5 px wide, so 26 characters fit 360 px: the second line wraps after "MAKE".
    fit = fit_caption("ONE\nMEMES ARE FUN TO MAKE EVERY DAY", 400, 400, half_em)
    assert fit is not None
    assert fit.font_size == 27
    assert fit.lines == ("ONE", "MEMES ARE FUN TO MAKE", "EVERY DAY")


def test_an_empty_line_between_two_line_breaks_is_kept() -> None:
    fit = fit_caption("TOP\n\nEND", 400, 800, half_em)
    assert fit is not None
    assert fit.lines == ("TOP", "", "END")
