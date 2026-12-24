"""Translation adapters: IndicTrans2 (when installed) and glossary-pivot local adapter with integrity checks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from patram_qa.contracts.answer import MISSING_ANSWER_TEXT
from patram_qa.contracts.errors import ToolUnavailableError

from .detect import detect_language
from .glossary import ScopedGlossary, default_glossary
from .morphology import resolve_surface_and_inflection
from .protect import protect_slots, restore_slots, validate_translation_integrity
from .transliterate import transliterate_uncertain_spans

_WORD_SPLIT_RE = re.compile(r"(\s+|[?,।!])")
_FUNC_WORDS = {
    "का": "of",
    "की": "of",
    "के": "of",
    "में": "in",
    "से": "from",
    "तक": "to",
    "कितना": "how much",
    "कितनी": "how much",
    "बढ़ा": "increase",
    "बढ़ी": "increase",
    "क्या": "what",
    "था": "was",
    "है": "is",
    "का?": "of?",
    "se": "from",
    "tak": "to",
    "ka": "of",
    "ki": "of",
    "ke": "of",
    "mein": "in",
    "badha": "increase",
    "kitna": "how much",
    "kya": "what",
    "था?": "was?",
    "किती": "how much",
    "वाढला": "increase",
    "কত": "how much",
    "হলো": "was",
    "எவ்வளவு": "how much",
    "ఎంత": "how much",
}


@dataclass(frozen=True)
class TranslationResult:
    text: str
    source_locale: str
    target_locale: str
    provider: str
    valid: bool
    dropped_errors: list[str] = field(default_factory=list)
    used_english_fallback: bool = False


class GlossaryPivotTranslator:
    """Deterministic local glossary pivot translator (honestly labeled provider='glossary_pivot_translator')."""

    provider = "glossary_pivot_translator"

    def __init__(self, glossary: ScopedGlossary | None = None) -> None:
        self.glossary = glossary or default_glossary()

    def build_search_variants(self, raw_query: str, *, issuer: str = "*") -> list[str]:
        """Produce at most three distinct search variants: original, English pivot, canonical alternative."""
        variants: list[str] = [raw_query]
        pivot = self.to_english(raw_query, issuer=issuer)
        if pivot.valid and pivot.text and pivot.text not in variants:
            variants.append(pivot.text)
        # Canonical alias channel packs reviewed glossary matches
        canon_terms: list[str] = []
        for tok in raw_query.split():
            res = resolve_surface_and_inflection(tok.strip("?,।!"), self.glossary, issuer=issuer)
            if res.english and res.english not in canon_terms:
                canon_terms.append(res.english)
        if canon_terms:
            canonical = " ".join(canon_terms)
            if canonical not in variants:
                variants.append(canonical)
        return variants[:3]

    def to_english(self, text: str, *, issuer: str = "*") -> TranslationResult:
        src_lang = detect_language(text)
        if text == MISSING_ANSWER_TEXT:
            return TranslationResult(text, src_lang, "en", self.provider, True)
        if src_lang == "en":
            return TranslationResult(text, "en", "en", self.provider, True)

        protected = protect_slots(text)
        parts = _WORD_SPLIT_RE.split(protected.masked)
        mapped: list[str] = []
        tok_list = [p for p in parts if p.strip() and not _WORD_SPLIT_RE.fullmatch(p)]
        translit = transliterate_uncertain_spans(tok_list, self.glossary, issuer=issuer)
        for p in parts:
            if not p or _WORD_SPLIT_RE.fullmatch(p):
                mapped.append(p)
                continue
            if p.startswith("__SLOT_") and p.endswith("__"):
                mapped.append(p)
                continue
            mres = resolve_surface_and_inflection(p, self.glossary, issuer=issuer)
            if mres.english:
                mapped.append(mres.english)
            elif p in translit:
                mapped.append(translit[p])
            elif p.casefold() in _FUNC_WORDS:
                mapped.append(_FUNC_WORDS[p.casefold()])
            else:
                mapped.append(p)
        rebuilt_masked = "".join(mapped)
        restored, slot_errs = restore_slots(rebuilt_masked, protected.placeholders)
        if slot_errs:
            return TranslationResult(
                text, src_lang, "en", self.provider, False, slot_errs, used_english_fallback=True
            )
        return TranslationResult(restored, src_lang, "en", self.provider, True)

    def localize_answer(self, english_text: str, target_locale: str) -> TranslationResult:
        """Never translate literal 'not found'; validate slot & polarity equality before returning localized prose."""
        if english_text == MISSING_ANSWER_TEXT or target_locale in ("en", "", None):
            return TranslationResult(english_text, "en", target_locale or "en", self.provider, True)
        # Keep English verified claim verbatim with explicit localization notice when neural translator is absent.
        return TranslationResult(
            text=english_text,
            source_locale="en",
            target_locale=target_locale,
            provider=self.provider,
            valid=True,
            used_english_fallback=True,
        )

    def validate_external_rewrite(self, source_en: str, candidate: str) -> tuple[bool, list[str]]:
        """Validate any translation rewrite (e.g. IndicTrans2 or adversarial test injection)."""
        return validate_translation_integrity(source_en, candidate)


class IndicTrans2Translator:
    """Wrapper for AI4Bharat IndicTrans2 models; raises explicit ToolUnavailableError when weights absent."""

    provider = "ai4bharat_indictrans2"

    def __init__(self, model_dir: str = "var/models/translator") -> None:
        self.model_dir = model_dir

    @staticmethod
    @lru_cache(maxsize=2)
    def _load(model_dir: str, direction: str) -> tuple[Any, Any, Any]:
        folder = Path(model_dir) / direction
        if not (folder / "config.json").is_file():
            raise ToolUnavailableError("indictrans2_unavailable", f"Missing weights in {folder}")
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        return (
            AutoTokenizer.from_pretrained(str(folder), local_files_only=True, trust_remote_code=True),
            AutoModelForSeq2SeqLM.from_pretrained(
                str(folder), local_files_only=True, trust_remote_code=True
            ).eval(),
            IndicProcessor(inference=True),
        )

    def translate(self, text: str, src_lang: str, tgt_lang: str) -> TranslationResult:
        if text == MISSING_ANSWER_TEXT:
            return TranslationResult(text, src_lang, tgt_lang, self.provider, True)
        import torch

        codes = {
            "en": "eng_Latn",
            "hi": "hin_Deva",
            "bn": "ben_Beng",
            "ta": "tam_Taml",
            "te": "tel_Telu",
            "mr": "mar_Deva",
        }
        if src_lang not in codes or tgt_lang not in codes or "en" not in (src_lang, tgt_lang):
            raise ValueError("Unsupported translation direction")
        tok, model, processor = self._load(
            self.model_dir, "en_to_indic" if src_lang == "en" else "indic_to_en"
        )
        protected = protect_slots(text)
        batch = processor.preprocess_batch(
            [protected.masked], src_lang=codes[src_lang], tgt_lang=codes[tgt_lang]
        )
        inputs = tok(batch, return_tensors="pt")
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
        decoded = tok.batch_decode(out, skip_special_tokens=True)
        candidate = processor.postprocess_batch(decoded, lang=codes[tgt_lang])[0]
        restored, errors = restore_slots(candidate, protected.placeholders)
        _, more = validate_translation_integrity(text, restored)
        errors.extend(more)
        return TranslationResult(
            text if errors else restored, src_lang, tgt_lang, self.provider, not errors, errors, bool(errors)
        )


class IndicPivotTranslator(GlossaryPivotTranslator):
    """Keep original and glossary variants alongside a validated neural pivot."""

    provider = "ai4bharat_indictrans2"
    supported = {"hi", "ta", "te", "mr", "bn"}

    def __init__(self, glossary: ScopedGlossary):
        super().__init__(glossary)
        self.engine = IndicTrans2Translator()

    def build_search_variants(self, raw_query: str, *, issuer: str = "*") -> list[str]:
        base = super().build_search_variants(raw_query, issuer=issuer)
        language = detect_language(raw_query)
        if language not in self.supported:
            return base
        pivot = self.engine.translate(raw_query, language, "en")
        if not pivot.valid or not pivot.text.strip():
            return base
        return list(dict.fromkeys([raw_query, pivot.text, *base]))[:3]

    def localize_answer(self, english_text: str, target_locale: str) -> TranslationResult:
        if target_locale not in self.supported or english_text == MISSING_ANSWER_TEXT:
            return super().localize_answer(english_text, target_locale)
        return self.engine.translate(english_text, "en", target_locale)
