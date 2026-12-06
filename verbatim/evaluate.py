"""Held-out accuracy check for the evidence-linking verifier: across every
sample case, with and without injected hallucinations, and across a range
of support thresholds, how well does flagging "unsupported" sentences
track the ground truth (which sentences were actually fabricated)?
"""
from dataclasses import dataclass

from .alignment import best_support
from .note_generator import generate_note
from .transcripts import CASES_BY_ID

THRESHOLDS = (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5)
N_HALLUCINATIONS = (0, 1, 2, 3)
N_SEEDS = 6


@dataclass
class ThresholdResult:
    threshold: float
    tp: int
    fp: int
    fn: int
    tn: int

    @property
    def precision(self):
        return self.tp / (self.tp + self.fp) if (self.tp + self.fp) else None

    @property
    def recall(self):
        return self.tp / (self.tp + self.fn) if (self.tp + self.fn) else None

    @property
    def f1(self):
        p, r = self.precision, self.recall
        if not p or not r or (p + r) == 0:
            return None
        return 2 * p * r / (p + r)


def sweep():
    results = {t: ThresholdResult(t, 0, 0, 0, 0) for t in THRESHOLDS}
    faithful_fp_by_threshold = {t: 0 for t in THRESHOLDS}
    faithful_total = 0

    for case_id, transcript in CASES_BY_ID.items():
        for n_hall in N_HALLUCINATIONS:
            for seed in range(N_SEEDS):
                note = generate_note(case_id, n_hallucinations=n_hall, seed=seed)
                for sentence in note.sentences:
                    support = {t: best_support(sentence.text, transcript.utterances, threshold=t) for t in THRESHOLDS}
                    actual_hallucination = not sentence.is_faithful
                    if n_hall == 0:
                        faithful_total += 1
                    for t in THRESHOLDS:
                        predicted_hallucination = not support[t].supported
                        r = results[t]
                        if predicted_hallucination and actual_hallucination:
                            r.tp += 1
                        elif predicted_hallucination and not actual_hallucination:
                            r.fp += 1
                            if n_hall == 0:
                                faithful_fp_by_threshold[t] += 1
                        elif not predicted_hallucination and actual_hallucination:
                            r.fn += 1
                        else:
                            r.tn += 1

    table = []
    for t in THRESHOLDS:
        r = results[t]
        table.append({
            "threshold": t,
            "tp": r.tp, "fp": r.fp, "fn": r.fn, "tn": r.tn,
            "precision": round(r.precision, 3) if r.precision is not None else None,
            "recall": round(r.recall, 3) if r.recall is not None else None,
            "f1": round(r.f1, 3) if r.f1 is not None else None,
            "faithful_false_positive_rate": round(faithful_fp_by_threshold[t] / faithful_total, 3) if faithful_total else None,
        })
    best = max((row for row in table if row["f1"] is not None), key=lambda row: row["f1"])
    return {"thresholds": table, "best_threshold": best["threshold"], "faithful_sentences_checked": faithful_total}
