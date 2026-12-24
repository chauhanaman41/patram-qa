"""Safe answer localization preserving literal 'not found', slots, units, negation, and English fallback."""

from __future__ import annotations

from patram_qa.contracts.answer import MISSING_ANSWER_TEXT
from patram_qa.language.protect import validate_translation_integrity
from patram_qa.language.translate import GlossaryPivotTranslator


def localize_output(
    english_text: str,
    target_locale: str,
    *,
    translator: GlossaryPivotTranslator | None = None,
    candidate_override: str | None = None,
) -> tuple[str, str | None, bool]:
    """Return (final_text, localization_notice, used_english_fallback). Never translates 'not found'."""
    if english_text == MISSING_ANSWER_TEXT:
        return MISSING_ANSWER_TEXT, None, False
    if not target_locale or target_locale == "en":
        return english_text, None, False

    if candidate_override is not None:
        ok, errs = validate_translation_integrity(english_text, candidate_override)
        if not ok:
            return (
                english_text,
                f"Localization validation failed ({', '.join(errs)}); displaying verified English wording.",
                True,
            )
        return candidate_override, None, False

    tr = translator or GlossaryPivotTranslator()
    res = tr.localize_answer(english_text, target_locale)
    if res.used_english_fallback:
        return (
            english_text,
            f"Neural translator unavailable for locale '{target_locale}'; displaying verified English wording.",
            True,
        )
    ok, errs = validate_translation_integrity(english_text, res.text)
    if not ok:
        return (
            english_text,
            f"Localization validation failed ({', '.join(errs)}); displaying verified English wording.",
            True,
        )
    return res.text, None, False
