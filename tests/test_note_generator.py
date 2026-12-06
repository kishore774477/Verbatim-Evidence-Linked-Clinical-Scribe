from verbatim.note_generator import generate_note, _safe_hallucinations
from verbatim.transcripts import CASES_BY_ID
from verbatim.alignment import best_support, DEFAULT_THRESHOLD


def test_faithful_note_has_no_hallucinations_by_default():
    note = generate_note("flu", n_hallucinations=0)
    assert all(s.is_faithful for s in note.sentences)
    assert len(note.sentences) > 0


def test_every_faithful_sentence_passes_the_default_verifier():
    # This is the project's core contract: every sentence the generator
    # writes as faithful must actually verify as supported, for every case.
    for case_id, transcript in CASES_BY_ID.items():
        note = generate_note(case_id, n_hallucinations=0)
        for s in note.sentences:
            result = best_support(s.text, transcript.utterances, threshold=DEFAULT_THRESHOLD)
            assert result.supported, f"{case_id}: faithful sentence flagged unsupported: {s.text!r} (score={result.score})"


def test_injected_hallucinations_are_marked_unfaithful():
    note = generate_note("flu", n_hallucinations=2, seed=1)
    hallucinated = [s for s in note.sentences if not s.is_faithful]
    assert len(hallucinated) == 2
    for s in hallucinated:
        assert s.source_idxs == []


def test_injected_hallucinations_fail_verification():
    transcript = CASES_BY_ID["flu"]
    note = generate_note("flu", n_hallucinations=3, seed=2)
    for s in note.sentences:
        if not s.is_faithful:
            result = best_support(s.text, transcript.utterances, threshold=DEFAULT_THRESHOLD)
            assert not result.supported, f"hallucination slipped past the verifier: {s.text!r}"


def test_hallucination_count_is_capped_by_safe_pool_size():
    for case_id, transcript in CASES_BY_ID.items():
        safe = _safe_hallucinations(transcript)
        note = generate_note(case_id, n_hallucinations=100, seed=0)
        injected = [s for s in note.sentences if not s.is_faithful]
        assert len(injected) == len(safe)


def test_seed_is_deterministic():
    a = generate_note("ear", n_hallucinations=2, seed=5)
    b = generate_note("ear", n_hallucinations=2, seed=5)
    assert [s.text for s in a.sentences] == [s.text for s in b.sentences]
