from __future__ import annotations

import re
from collections import Counter

from app.models.domain import DocumentChunk, RankedChunk


STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


class RetrievalService:
    def rank(self, question: str, chunks: list[DocumentChunk], top_k: int = 4) -> list[RankedChunk]:
        if top_k <= 0:
            return []

        query_terms = tokenize(question)
        if not query_terms:
            return [RankedChunk(chunk=chunk, score=0.0) for chunk in chunks[:top_k]]

        ranked = [RankedChunk(chunk=chunk, score=self._score_chunk(query_terms, chunk)) for chunk in chunks]
        ranked.sort(key=lambda item: (-item.score, item.chunk.index))

        return ranked[:top_k]

    @staticmethod
    def _score_chunk(query_terms: list[str], chunk: DocumentChunk) -> float:
        content_terms = Counter(tokenize(chunk.content))
        section_terms = Counter(tokenize(chunk.section_title or ""))
        score = 0.0

        for term in query_terms:
            score += content_terms.get(term, 0)
            score += section_terms.get(term, 0) * 1.5
            score += prefix_match_score(term, content_terms)
            score += prefix_match_score(term, section_terms) * 1.5

        unique_overlap = len(set(query_terms).intersection(content_terms))
        return score + unique_overlap * 0.25


def tokenize(text: str) -> list[str]:
    terms = re.findall(r"[a-zA-Z][a-zA-Z0-9_+-]{1,}", text.lower())
    return [term for term in terms if term not in STOP_WORDS]


def prefix_match_score(term: str, candidates: Counter[str]) -> float:
    score = 0.0
    for candidate, count in candidates.items():
        if candidate == term:
            continue
        if len(term) >= 4 and (candidate.startswith(term) or term.startswith(candidate)):
            score += min(count, 2) * 0.5
    return score
