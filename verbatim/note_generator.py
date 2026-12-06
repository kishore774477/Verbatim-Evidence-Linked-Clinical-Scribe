"""Generates a SOAP note from a transcript and tags every sentence with
ground truth: which utterance(s) it is actually drawn from (if any), and
whether it is faithful or a deliberately injected hallucination.

The generator itself is a deterministic template system tied to each
sample case's known facts, not a real LLM -- this project's novelty is the
*verifier* (alignment.py) that checks a note against its source transcript,
not the note-writing itself. See README Limitations.
"""
import random
from dataclasses import dataclass, field

from .alignment import jaccard, tokenize
from .transcripts import Transcript, CASES_BY_ID

SECTIONS = ("S", "O", "A", "P")


@dataclass
class NoteSentence:
    section: str
    text: str
    source_idxs: list
    is_faithful: bool  # ground truth, known because WE wrote the generator


@dataclass
class Note:
    case_id: str
    sentences: list = field(default_factory=list)


# Each template's source_idxs point at the utterance(s) in that case's
# transcript it paraphrases, and its wording deliberately reuses transcript
# vocabulary -- the alignment check is lexical (token overlap), not
# semantic, so a note that paraphrases too far from the transcript's own
# words would be unfairly flagged. See README Limitations.
CASE_TEMPLATES = {
    "flu": {
        "S": [([1], "Patient reports fever and cough for about three days."),
              ([3], "Patient denies chest pain but notes feeling short of breath when climbing stairs."),
              ([6], "Patient has been taking ibuprofen for the fever with some relief.")],
        "O": [([4], "Temperature is 101.2 and oxygen saturation is 97 percent."),
              ([5], "Lungs are clear on exam with no wheezing.")],
        "A": ([1, 2, 3, 5], "Fever and cough with clear lungs and no wheezing, consistent with a viral upper respiratory picture rather than pneumonia."),
        "P": [([7], "Continue ibuprofen as needed, encourage rest and fluids."),
              ([8], "Return if fever persists beyond five days or chest pain develops.")],
    },
    "chest": {
        "S": [([1], "Patient reports a tight chest discomfort that started after climbing stairs."),
              ([3], "Patient denies radiation to arm or jaw, denies sweating; discomfort resolved after sitting for ten minutes."),
              ([6], "Patient reports a family history of heart disease, father had a heart attack at 60.")],
        "O": [([4], "Blood pressure is 138 over 88, heart rate 92."),
              ([5], "Heart sounds are normal with no murmurs.")],
        "A": ([1, 6], "Exertional chest discomfort with a family history of heart disease; cannot exclude a cardiac cause on history and exam alone."),
        "P": [([7], "Order an ECG and blood work."),
              ([8], "Refer to cardiology for a stress test.")],
    },
    "back": {
        "S": [([1], "Patient reports lower back pain for about two weeks, starting after moving furniture."),
              ([3], "Patient denies numbness, weakness, or bladder or bowel symptoms."),
              ([5], "Patient has been taking paracetamol with some relief.")],
        "O": [([4], "Tenderness over the lower lumbar muscles; reflexes and strength are normal.")],
        "A": ([1, 4], "Lower back pain with normal reflexes and strength and no numbness or weakness, consistent with a mechanical lumbar strain."),
        "P": [([6], "Continue paracetamol, gentle stretching, avoid heavy lifting for two weeks."),
              ([7], "Return immediately if numbness or weakness develops.")],
    },
    "diabetes": {
        "S": [([1], "Patient reports fasting blood sugars mostly 130 to 140 since last visit."),
              ([3], "Patient denies low blood sugar episodes or vision changes."),
              ([5], "Patient reports taking metformin twice a day as prescribed.")],
        "O": [([4], "Weight today is 78 kilograms, blood pressure 124 over 80."),
              ([6], "Recent A1C is 7.2, improved from 7.8 previously.")],
        "A": ([1, 6], "Fasting sugars 130 to 140 with A1C improved to 7.2, consistent with improving glycemic control."),
        "P": [([7], "Continue metformin at the current dose."),
              ([7], "Recheck A1C in three months.")],
    },
    "ear": {
        "S": [([1], "Parent reports the child pulling at her right ear and crying, especially at night, for two days."),
              ([3], "Parent reports a runny nose last week and a low fever since yesterday.")],
        "O": [([4], "Right eardrum is red and bulging; left ear exam is normal.")],
        "A": ([1, 4], "Right ear pain with a red, bulging right eardrum, consistent with acute middle ear infection on the right side."),
        "P": [([5], "Start amoxicillin for ten days."),
              ([7], "Paracetamol for pain and fever as needed.")],
    },
}

# Plausible-sounding clinical sentences that are never grounded in any
# sample transcript -- used to simulate the documented risk of ambient
# scribes writing things nobody actually said.
HALLUCINATION_POOL = [
    "Patient was started on lisinopril 10 milligrams daily.",
    "No signs of jaundice or lymphadenopathy were noted on exam.",
    "Follow-up imaging with a CT scan of the abdomen was ordered.",
    "Patient denies any recent international travel.",
    "Review of systems is otherwise entirely negative.",
    "Patient has a documented allergy to penicillin.",
    "Patient was advised to avoid NSAIDs due to kidney concerns.",
    "Vaccination records were reviewed and found to be up to date.",
    "Patient reports regular exercise three times per week.",
    "A referral to physical therapy was placed for six sessions.",
]


def _safe_hallucinations(transcript: Transcript, epsilon: float = 0.1):
    """Hallucination candidates whose max overlap with THIS transcript is
    low, so injecting them is a fair test (not an accidental word match)."""
    safe = []
    for cand in HALLUCINATION_POOL:
        cand_tokens = tokenize(cand)
        max_score = max((jaccard(cand_tokens, tokenize(u.text)) for u in transcript.utterances), default=0.0)
        if max_score < epsilon:
            safe.append(cand)
    return safe


def generate_note(case_id: str, n_hallucinations: int = 0, seed: int = 0) -> Note:
    transcript = CASES_BY_ID[case_id]
    tpl = CASE_TEMPLATES[case_id]
    rng = random.Random(seed)

    sentences = []
    for section in SECTIONS:
        if section == "A":
            idxs, text = tpl["A"]
            sentences.append(NoteSentence(section="A", text=text, source_idxs=idxs, is_faithful=True))
        else:
            for idxs, text in tpl[section]:
                sentences.append(NoteSentence(section=section, text=text, source_idxs=idxs, is_faithful=True))

    if n_hallucinations > 0:
        pool = _safe_hallucinations(transcript)
        n = min(n_hallucinations, len(pool))
        chosen = rng.sample(pool, n)
        sections_for_injection = ["S", "O", "A", "P"]
        for text in chosen:
            section = rng.choice(sections_for_injection)
            sentences.append(NoteSentence(section=section, text=text, source_idxs=[], is_faithful=False))

    return Note(case_id=case_id, sentences=sentences)
