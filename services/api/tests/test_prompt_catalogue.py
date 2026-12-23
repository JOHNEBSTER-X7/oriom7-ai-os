from prompt_catalogue import quality_signals

def test_quality_signals_are_transparent_and_not_certification():
    result = quality_signals(
        "Code reviewer", "Reviews code for defects.",
        "You are a senior reviewer. Task: inspect the supplied code and explain risks.",
        ["coding", "review"],
    )
    assert result["score"] == 100
    assert result["label"] == "metadata_completeness_only"
    assert result["safety_or_effectiveness_certified"] is False

def test_quality_signals_penalise_missing_metadata():
    result = quality_signals("", "", "short", [])
    assert result["score"] < 50
    assert not result["checks"]["has_title"]
