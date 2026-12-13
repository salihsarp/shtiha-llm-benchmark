"""Extract the chosen option letter from a model answer."""
from __future__ import annotations

import json
import re

_JSON = re.compile(r"\{\s*\"?cevap\"?\s*:\s*\"?\s*([A-Fa-f])\s*\"?\s*\}")
_LOOSE = re.compile(r"(?i)\bcevap\b\W{0,6}([A-F])\b")
_FINAL = re.compile(r"(?i)(?:doğru|dogru)\s+(?:seçenek|secenek|cevap|yanıt|yanit)\s*(?:şudur|:|=)?\s*\**\(?([A-F])\)")


def extract_letter(text: str, valid: str = "ABCDEF") -> str | None:
    """Last {"cevap": "X"} in the text; else a loose 'cevap: X'; else 'doğru seçenek: X)'. None if nothing parses."""
    if not text:
        return None
    for rx in (_JSON, _LOOSE, _FINAL):
        hits = rx.findall(text)
        for h in reversed(hits):
            h = h.upper()
            if h in valid:
                return h
    # a final line that is only a letter, e.g. "B" or "**B)**"
    for line in reversed([l.strip() for l in text.strip().splitlines() if l.strip()][-2:]):
        m = re.fullmatch(r"[\*\(\s]*([A-F])[\)\.\*\s]*", line)
        if m and m.group(1) in valid:
            return m.group(1)
    return None


def answer_json(letter: str) -> str:
    return json.dumps({"cevap": letter})
