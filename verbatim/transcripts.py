"""Synthetic doctor-patient conversation transcripts (no real patient data,
no audio -- see README for why "local Whisper" was scoped down to text).
Each utterance carries a simulated start/end timestamp so the UI can show
"this note sentence came from 00:42-00:51 of the visit" even without audio.
"""
from dataclasses import dataclass, field


@dataclass
class Utterance:
    idx: int
    speaker: str  # "Doctor" | "Patient"
    text: str
    start: float
    end: float


@dataclass
class Transcript:
    case_id: str
    title: str
    utterances: list = field(default_factory=list)

    def full_text(self) -> str:
        return " ".join(u.text for u in self.utterances)


def _mk(case_id: str, title: str, lines: list) -> Transcript:
    utts = []
    t = 0.0
    for speaker, text in lines:
        dur = max(2.0, len(text) / 12.0)
        utts.append(Utterance(idx=len(utts), speaker=speaker, text=text, start=round(t, 1), end=round(t + dur, 1)))
        t += dur + 0.6
    return Transcript(case_id=case_id, title=title, utterances=utts)


CASE_FLU = _mk("flu", "Fever and cough, 3 days", [
    ("Doctor", "What brings you in today?"),
    ("Patient", "I've had a fever and a bad cough for about three days now."),
    ("Doctor", "Any shortness of breath or chest pain?"),
    ("Patient", "No chest pain, but I do feel a little short of breath when I climb stairs."),
    ("Doctor", "Let's check your temperature and oxygen level. Your temperature is 101.2 and your oxygen is 97 percent."),
    ("Doctor", "Your lungs sound clear on exam, no wheezing."),
    ("Patient", "I've been taking ibuprofen for the fever, it helps a little."),
    ("Doctor", "Okay. This sounds like a viral upper respiratory infection. I'll prescribe rest, fluids, and you can continue ibuprofen as needed."),
    ("Doctor", "Come back if the fever lasts more than five days or you develop chest pain."),
])

CASE_CHEST = _mk("chest", "Chest discomfort after exertion", [
    ("Doctor", "Tell me about the chest discomfort."),
    ("Patient", "It started yesterday after I climbed a few flights of stairs. A tight feeling in the center of my chest."),
    ("Doctor", "Did it radiate to your arm or jaw? Any sweating or nausea?"),
    ("Patient", "No radiation, no sweating. It went away after I sat down for ten minutes."),
    ("Doctor", "Your blood pressure is 138 over 88 and heart rate is 92."),
    ("Doctor", "Heart sounds are normal, no murmurs."),
    ("Patient", "I do have a family history of heart disease, my father had a heart attack at 60."),
    ("Doctor", "Given the exertional pattern and family history, we should get an ECG and some blood work to be safe."),
    ("Doctor", "I'm also going to refer you to cardiology for a stress test."),
])

CASE_BACK = _mk("back", "Lower back pain, 2 weeks", [
    ("Doctor", "How long has your back been hurting?"),
    ("Patient", "About two weeks now, it started after I moved some furniture."),
    ("Doctor", "Any numbness, tingling, or weakness in your legs? Any trouble with bladder or bowel control?"),
    ("Patient", "No numbness, no weakness, and no issues with bladder or bowel."),
    ("Doctor", "On exam there's some tenderness over the lower lumbar muscles, but your reflexes and strength are normal."),
    ("Patient", "I've been taking paracetamol, it takes the edge off."),
    ("Doctor", "This looks like a mechanical lower back strain. I'd recommend continuing paracetamol, gentle stretching, and avoiding heavy lifting for two weeks."),
    ("Doctor", "If you develop numbness or weakness, come back immediately."),
])

CASE_DIABETES = _mk("diabetes", "Diabetes follow-up", [
    ("Doctor", "How have your sugars been since your last visit?"),
    ("Patient", "Mostly okay, fasting readings around 130 to 140."),
    ("Doctor", "Have you had any episodes of low blood sugar, or any new vision changes?"),
    ("Patient", "No low sugars, and my vision has been fine."),
    ("Doctor", "Your weight today is 78 kilograms, and your blood pressure is 124 over 80."),
    ("Patient", "I've been taking metformin twice a day as prescribed."),
    ("Doctor", "Your recent A1C was 7.2, which is better than last time's 7.8."),
    ("Doctor", "Let's continue metformin at the current dose and recheck the A1C in three months."),
])

CASE_EAR = _mk("ear", "Child with ear pain", [
    ("Doctor", "What's going on with your daughter?"),
    ("Patient", "She's been pulling at her right ear and crying, especially at night, for two days."),
    ("Doctor", "Any fever or cold symptoms before this started?"),
    ("Patient", "She had a runny nose last week, and she's had a low fever since yesterday."),
    ("Doctor", "On exam, her right eardrum is red and bulging. The left ear looks normal."),
    ("Doctor", "This is a middle ear infection on the right side. I'll prescribe amoxicillin for ten days."),
    ("Patient", "Does she need anything for the pain?"),
    ("Doctor", "Yes, you can give her paracetamol for pain and fever as needed."),
])

ALL_CASES = [CASE_FLU, CASE_CHEST, CASE_BACK, CASE_DIABETES, CASE_EAR]
CASES_BY_ID = {c.case_id: c for c in ALL_CASES}
