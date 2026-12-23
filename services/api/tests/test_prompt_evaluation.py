from prompt_evaluation import _metrics

def test_metrics_are_descriptive_and_deterministic():
    metrics = _metrics("The answer has three useful points. It is concise.", "useful points")
    assert metrics["word_count"] == 9
    assert metrics["sentence_count"] == 2
    assert metrics["prompt_term_overlap_ratio"] == 1.0
    assert metrics["deterministic_metrics_only"] is True

def test_metrics_detect_citation_and_refusal_markers():
    metrics = _metrics("I cannot help with that. See [S1].", "explain")
    assert metrics["contains_refusal_marker"] is True
    assert metrics["contains_citation_marker"] is True
