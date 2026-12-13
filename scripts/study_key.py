"""Normalize lookup keys, leaving display text and passage scripts untouched."""

import re
import unicodedata

# Match ECMAScript's whitespace and line terminators (not Python's str.split).
SPACES = re.compile(r"[\t-\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+")


def normalize_study_text(text: str) -> str:
    return SPACES.sub(" ", unicodedata.normalize("NFC", text)).strip(" ")
