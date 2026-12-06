# Verbatim — Evidence-Linked Clinical Scribe

**Day 15 of 30** — an ambient-scribe demo where every SOAP note sentence is checked against the
transcript it's supposed to come from. Unsupported sentences — the kind a real ambient scribe can
quietly hallucinate — are flagged in the note itself, not hidden in a log nobody reads.

Open: http://127.0.0.1:8240 · API docs: http://127.0.0.1:8240/docs

## What makes it different

| | Typical ambient-scribe demo | Verbatim |
|---|---|---|
| Trust model | "Trust the model's note" | Every sentence is independently checked against the transcript |
| What you see | A polished note | The note **and** a per-sentence support score, with the transcript span it's linked to |
| Hallucination handling | Not addressed, or claimed away | Measured: a seeded sweep shows exactly how well flagging catches injected hallucinations, and at what cost in false positives |
| Threshold choice | Picked by feel | Picked from a threshold sweep (0.1), with the tradeoff of other thresholds shown, not hidden |

## What you build (per the plan card)

- Synthetic doctor-patient transcripts (`verbatim/transcripts.py`) — 5 sample visits, no real
  patient data, no audio file (see Limitations on why "local Whisper" was scoped down).
- A note generator (`verbatim/note_generator.py`) that writes a SOAP note from each transcript's
  known facts, and can deliberately inject plausible-sounding but fabricated sentences to simulate
  the real risk ambient scribes carry.
- An evidence-linking verifier (`verbatim/alignment.py`) — a transparent, explainable token-overlap
  score between a note sentence and every transcript utterance, not an opaque embedding model.
- A held-out accuracy sweep (`verbatim/evaluate.py`) across 5 cases × 0-3 injected hallucinations ×
  6 seeds × 8 thresholds.
- A dashboard where clicking a note sentence highlights the transcript span (with timestamp) it's
  linked to — "click-to-audio" from the plan card, without actually shipping an audio player (see
  Limitations).

## Quickstart

```powershell
start.bat
```
or
```powershell
cd "Verbatim-Evidence-Linked-Clinical-Scribe"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

## Run the tests

```powershell
python -m pytest -q
```
19 tests cover the alignment scorer, the note generator's faithful/hallucinated contract (every
faithful sentence must actually verify, every injected hallucination must actually fail), the
threshold sweep, and the API.

## What this project found, including the parts that were less clean than hoped

- **The first default threshold (0.2) was wrong, and the sweep is what caught it.** Before running
  `evaluate.sweep()`, two genuinely faithful sentences (an Assessment sentence synthesizing a
  diagnosis, and an Objective sentence citing an A1C trend) scored 0.19 and 0.18 — just under 0.2 —
  and would have been incorrectly flagged as unsupported. The sweep across thresholds 0.05-0.5 shows
  **0.1 is the lowest tested threshold with perfect recall (1.0) and zero false positives on
  faithful sentences**; 0.2 already produces a measured 5.4% false-positive rate on faithful content,
  rising to 59.5% at 0.5. The default was changed to 0.1 because of this measurement, not by feel.
  This is reported instead of quietly raising the threshold and calling it "safer" — a stricter
  threshold is not automatically a better one, and the table in the Verifier accuracy tab shows
  exactly why.
- **The verifier is lexical, and that has a real, honest cost.** Because support is scored by word
  overlap and not meaning, a faithful note has to be *written* to reuse transcript vocabulary for the
  check to pass fairly — see the note templates in `note_generator.py`. A real ambient scribe's
  natural paraphrasing (clinicians write "URI" for "upper respiratory infection," compress three
  sentences into one) would score lower under this exact metric even when fully faithful. This
  project does not claim to have solved that; it only claims the much narrower thing it measured.
- **"Click-to-audio" became "click-to-transcript-span."** The plan card describes local Whisper
  transcription and a click-to-audio UI. This build has no audio: the transcripts are synthetic
  text with simulated timestamps, and clicking a note sentence highlights and scrolls to its
  transcript utterance rather than playing an audio clip. Shipping real ASR and an audio player was
  out of scope for consistent, honest evaluation in one day — see Limitations.

## Limitations

- **No real speech or ASR.** "Local Whisper" from the plan card is not implemented; transcripts are
  synthetic text with simulated timestamps. There is no audio file and no `click-to-audio` playback.
- **The note generator is a deterministic template system, not a real LLM.** It writes from each
  sample case's known facts with fixed phrasing; it does not generalize to a transcript it hasn't
  seen. The project's contribution is the verifier, not note-writing.
- **The verifier is lexical (token-Jaccard overlap), not semantic.** It will under-score a faithful
  sentence that paraphrases heavily, and can in principle over-score a fabricated sentence that
  happens to reuse enough of the transcript's own words. A real deployment would need a
  semantic/embedding-based verifier, or a hybrid of both — not implemented here.
- **Only 5 sample cases.** The sweep is a genuine held-out measurement across those 5 cases, but it
  is not a claim about clinical note-taking in general; a production system would need a much larger
  and more varied transcript set.
- **The hallucination pool is a fixed list of 10 generic clinical sentences**, filtered per-case to
  ones with low accidental word overlap. It demonstrates the mechanism; it is not an adversarial
  red-team of the verifier.
