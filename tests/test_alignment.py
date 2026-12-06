from verbatim.alignment import jaccard, tokenize, best_support, DEFAULT_THRESHOLD
from verbatim.transcripts import Utterance


def test_tokenize_lowercases_and_drops_stopwords():
    toks = tokenize("The Patient has a Fever and a Cough.")
    assert "the" not in toks
    assert "fever" in toks
    assert "cough" in toks


def test_jaccard_identical_sets_is_one():
    a = tokenize("fever and cough")
    assert jaccard(a, a) == 1.0


def test_jaccard_disjoint_sets_is_zero():
    a = tokenize("fever and cough")
    b = tokenize("back pain for two weeks")
    assert jaccard(a, b) == 0.0


def test_best_support_picks_highest_overlap_utterance():
    utts = [
        Utterance(0, "Doctor", "How is your back pain today?", 0, 2),
        Utterance(1, "Patient", "I have had a fever and a cough for three days.", 2, 5),
    ]
    result = best_support("Patient reports fever and cough.", utts)
    assert result.best_utterance_idx == 1
    assert result.supported is True


def test_best_support_flags_unrelated_sentence():
    utts = [Utterance(0, "Doctor", "How is your back pain today?", 0, 2)]
    result = best_support("Patient was started on lisinopril 10 milligrams daily.", utts)
    assert result.supported is False
    assert result.score < DEFAULT_THRESHOLD + 0.05
