"""Script and code-mixed span language detection for en, hi, bn, ta, te, mr, Hinglish, Tanglish, Tenglish."""

from __future__ import annotations

import re

_HINGLISH_MARKERS = {
    "ka",
    "ki",
    "ke",
    "se",
    "tak",
    "kitna",
    "kitni",
    "badha",
    "batao",
    "mein",
    "me",
    "kya",
    "tha",
    "hai",
    "aur",
    "nahi",
    "rajswa",
}
_TANGLISH_MARKERS = {"varuvai", "evvalavu", "enru", "aandu", "kuraivu", "athigam", "illai", "sollu", "ulla"}
_TENGLISH_MARKERS = {
    "aadayam",
    "entha",
    "ela",
    "perigindi",
    "thagindi",
    "lo",
    "cheppu",
    "ledhu",
    "samvatsaram",
}
_MARATHI_WORDS = {"पंजाबचा", "पंजाबची", "पंजाबचे", "महसूल", "किती", "वाढला", "आहे", "नाही", "मध्ये"}


def _script_of_char(ch: str) -> str:
    cp = ord(ch)
    if 0x0900 <= cp <= 0x097F:
        return "devanagari"
    if 0x0980 <= cp <= 0x09FF:
        return "bengali"
    if 0x0B80 <= cp <= 0x0BFF:
        return "tamil"
    if 0x0C00 <= cp <= 0x0C7F:
        return "telugu"
    if ch.isascii() and ch.isalpha():
        return "latin"
    return "other"


def detect_span_languages(text: str) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for m in re.finditer(r"\S+", text):
        tok = m.group(0)
        scripts = {_script_of_char(c) for c in tok} - {"other"}
        if "bengali" in scripts:
            lang = "bn"
        elif "tamil" in scripts:
            lang = "ta"
        elif "telugu" in scripts:
            lang = "te"
        elif "devanagari" in scripts:
            lang = "mr" if tok in _MARATHI_WORDS or tok.endswith(("चा", "ची", "चे")) else "hi"
        elif scripts == {"latin"}:
            low = re.sub(r"[^\w]", "", tok.casefold())
            if low in _HINGLISH_MARKERS:
                lang = "hi-Latn"
            elif low in _TANGLISH_MARKERS:
                lang = "ta-Latn"
            elif low in _TENGLISH_MARKERS:
                lang = "te-Latn"
            else:
                lang = "en"
        else:
            lang = "und"
        results.append({"token": tok, "start": m.start(), "end": m.end(), "lang": lang})
    return results


def detect_language(text: str) -> str:
    """Return canonical language tag: en, hi, bn, ta, te, mr, hi-Latn, ta-Latn, te-Latn."""
    spans = detect_span_languages(text)
    langs = [str(s["lang"]) for s in spans if s["lang"] != "und"]
    if not langs:
        return "en"
    for target in ("bn", "ta", "te", "mr", "hi", "ta-Latn", "te-Latn", "hi-Latn"):
        if target in langs:
            return target
    return "en"
