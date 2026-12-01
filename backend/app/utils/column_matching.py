from __future__ import annotations

from difflib import SequenceMatcher
from dataclasses import dataclass
from .text_normalizer import normalize_text, normalized_tokens


@dataclass(frozen=True)
class ColumnMatch:
    column: str
    score: float


class ColumnResolver:
    """Conservative normalized-token and fuzzy column matching."""

    def __init__(self, columns: list[str]):
        self.columns = columns

    def candidates(self, phrase: str, minimum: float = 0.52) -> list[ColumnMatch]:
        phrase_norm = normalize_text(phrase)
        phrase_tokens = normalized_tokens(phrase)
        results: list[ColumnMatch] = []
        for column in self.columns:
            normalized = normalize_text(column)
            tokens = normalized_tokens(column)
            sequence = SequenceMatcher(None, phrase_norm, normalized).ratio()
            overlap = len(phrase_tokens & tokens) / max(1, len(phrase_tokens | tokens))
            containment = 1.0 if phrase_norm and (phrase_norm in normalized or normalized in phrase_norm) else 0.0
            score = max(sequence * 0.72 + overlap * 0.28, containment * 0.92 + overlap * 0.08)
            if score >= minimum:
                results.append(ColumnMatch(column, round(score, 3)))
        return sorted(results, key=lambda item: item.score, reverse=True)

    def resolve(self, phrase: str, minimum: float = 0.62, ambiguity_gap: float = 0.08) -> str | None:
        matches = self.candidates(phrase, minimum)
        if not matches:
            return None
        if len(matches) > 1 and matches[0].score - matches[1].score < ambiguity_gap:
            return None
        return matches[0].column

