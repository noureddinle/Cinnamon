from __future__ import annotations

import re

from app.src.core.exceptions import InvalidAudioError

_LANGUAGE_PATTERN = re.compile(r"^[a-zA-Z]{2,3}(?:[-_][a-zA-Z]{2,4})?$")


_LANGUAGE_ALIASES = {
    "english": "en",
    "french": "fr",
    "arabic": "ar",
    "spanish": "es",
    "german": "de",
    "italian": "it",
    "portuguese": "pt",
}


def normalize_language(
    language: str | None,
) -> str | None:
    """
    Normalize application/user language input to the base language
    code expected by Whisper.

    Examples:
        EN       -> en
        en-US    -> en
        fr_FR    -> fr
        Arabic   -> ar

    None means: let Whisper detect the language.
    """

    if language is None:
        return None

    value = language.strip().lower()

    if not value:
        return None

    alias = _LANGUAGE_ALIASES.get(value)

    if alias:
        return alias

    if not _LANGUAGE_PATTERN.fullmatch(value):
        raise InvalidAudioError(f"Invalid language value: {language}")

    return value.replace("_", "-").split("-", maxsplit=1)[0]
