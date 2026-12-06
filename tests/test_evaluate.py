from verbatim.evaluate import sweep, THRESHOLDS


def test_sweep_covers_all_thresholds():
    result = sweep()
    assert len(result["thresholds"]) == len(THRESHOLDS)
    assert result["faithful_sentences_checked"] > 0


def test_best_threshold_has_perfect_recall():
    result = sweep()
    best_row = next(r for r in result["thresholds"] if r["threshold"] == result["best_threshold"])
    assert best_row["recall"] == 1.0


def test_higher_thresholds_increase_faithful_false_positive_rate():
    result = sweep()
    rates = [r["faithful_false_positive_rate"] for r in result["thresholds"]]
    # Not strictly monotonic is fine, but the max should be at a higher
    # threshold than the min, i.e. stricter is not simply "safer".
    assert rates[-1] >= rates[0]
