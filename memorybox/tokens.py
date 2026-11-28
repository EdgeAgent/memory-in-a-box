"""Deterministic token estimation.

v1 has no tokenizer dependency. We estimate tokens at 4 characters per
token (the common English-text heuristic) and use the SAME estimator for
both the packed context and the naive full dump, so the savings ratio we
report is internally consistent. Absolute counts are estimates; the
comparison is the point.
"""

import math

CHARS_PER_TOKEN = 4


def count_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, math.ceil(len(text) / CHARS_PER_TOKEN))
