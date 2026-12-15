"""Helpers for cleaning up the messy text that comes out of PowerPoint files."""

import re
import unicodedata

# Characters that render as nothing but still sneak into slide text.
_INVISIBLE_CHARS = re.compile("[​‌‍⁠﻿­]")

# PowerPoint stores a soft line break (Shift+Enter) as a vertical tab (\x0b).
# Other odd separators (form feed, Unicode line/paragraph separators) are line breaks too.
_LINE_BREAK_CHARS = re.compile("[\x0b\x0c  ]|\r\n?")

# Any run of horizontal whitespace, including tabs and non-breaking spaces.
_HORIZONTAL_WHITESPACE = re.compile(r"[^\S\n]+")

# Leftover control characters that have no business in an LLM prompt.
_CONTROL_CHARS = re.compile("[\x00-\x08\x0e-\x1f\x7f]")


def sanitize_text(text: str) -> str:
    """Normalize whitespace and formatting quirks in a piece of slide text.

    - Unicode is normalized (NFKC), so e.g. non-breaking spaces become plain spaces.
    - Soft line breaks and other odd separators become regular newlines.
    - Invisible and control characters are removed.
    - Runs of spaces/tabs collapse to one space; each line is trimmed.
    - Empty lines are dropped.
    """
    if not text:
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE_CHARS.sub("", text)
    text = _LINE_BREAK_CHARS.sub("\n", text)
    text = _CONTROL_CHARS.sub("", text)
    text = _HORIZONTAL_WHITESPACE.sub(" ", text)

    lines = (line.strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)
