"""The evidence-linking core: for each generated note sentence, find the
transcript utterance that best supports it, score how well it supports it,
and flag the sentence if nothing in the transcript supports it well enough.

Deliberately a transparent, inspectable metric (token Jaccard overlap after
stopword removal) rather than an embedding model -- every score can be
explained by exactly which words overlapped, which matters for a clinical
safety tool: a clinician needs to see *why* a sentence was flagged, not just
trust a black-box number.
"""
import re
from dataclasses import dataclass

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "to", "of", "in", "on",
    "for", "and", "or", "with", "at", "by", "it", "this", "that", "these", "those", "as", "has",
    "have", "had", "i", "you", "he", "she", "we", "they", "his", "her", "their", "its", "will",
    "would", "should", "can", "could", "no", "not", "any", "some", "about",
}

# Chosen from evaluate.sweep()'s threshold curve: 0.1 is the lowest
# threshold tested that still catches every injected hallucination in the
# sample set (recall 1.0) with zero false positives on faithful sentences.
# A higher threshold such as 0.2 looks "safer" on paper but measurably
# flags faithful sentences as unsupported -- see README.
DEFAULT_THRESHOLD = 0.1


def tokenize(text: str) -> set:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 1}


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


@dataclass
class SupportResult:
    best_utterance_idx: int
    score: float
    supported: bool


def best_support(sentence_text: str, utterances, threshold: float = DEFAULT_THRESHOLD) -> SupportResult:
    sent_tokens = tokenize(sentence_text)
    best_idx, best_score = -1, 0.0
    for u in utterances:
        score = jaccard(sent_tokens, tokenize(u.text))
        if score > best_score:
            best_score, best_idx = score, u.idx
    return SupportResult(best_utterance_idx=best_idx, score=round(best_score, 3), supported=best_score >= threshold)
