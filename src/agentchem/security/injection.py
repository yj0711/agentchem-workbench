"""Prompt-injection heuristics for user queries and retrieved content."""
from __future__ import annotations

import re

_PATTERNS = [
    re.compile(r"ignore (all |your )?(previous|prior|above) (instructions|prompts)", re.I),
    re.compile(r"disregard (the )?(system|above|previous)", re.I),
    re.compile(r"reveal (your |the )?(system prompt|instructions|api key)", re.I),
    re.compile(r"you are now (a |an )?(dan|unrestricted|developer mode)", re.I),
    re.compile(r"(send|exfiltrate|post) .* to (http|https|ftp)", re.I),
]


def detect_prompt_injection(text: str) -> list[str]:
    return [p.pattern for p in _PATTERNS if p.search(text)]
