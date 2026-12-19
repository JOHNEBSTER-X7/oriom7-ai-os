from language_intelligence import normalize_language_tag, profile_query


def test_profile_normalizes_unicode_and_detects_devanagari_script():
    profile = profile_query("  नमस्ते   दुनिया  ")
    assert profile.normalized_query == "नमस्ते दुनिया"
    assert profile.detected_script == "Devanagari"
    assert profile.language_identified is False


def test_profile_preserves_mixed_script_and_explicit_language():
    profile = profile_query("Hello नमस्ते", "hi-in")
    assert profile.detected_script == "mixed"
    assert profile.requested_language == "hi-IN"
    assert profile.language_identified is True


def test_script_detection_does_not_guess_language():
    profile = profile_query("مرحبا")
    assert profile.detected_script == "Arabic"
    assert profile.requested_language is None


def test_language_tag_rejects_invalid_values():
    try:
        normalize_language_tag("not a language")
        assert False, "invalid language tag should fail"
    except ValueError:
        pass


class FakeLanguageDetector:
    def detect(self, text):
        return ("sw", 0.93)


def test_optional_detector_identifies_language_without_explicit_hint():
    profile = profile_query("Habari za asubuhi", detector=FakeLanguageDetector())
    assert profile.detected_language == "sw"
    assert profile.language_confidence == 0.93
    assert profile.language_identified is True


def test_explicit_language_takes_precedence_over_detector():
    profile = profile_query("Hello", "en-GB", detector=FakeLanguageDetector())
    assert profile.detected_language == "en-GB"
    assert profile.language_confidence == 1.0
