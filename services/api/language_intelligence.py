"""Language-neutral query profiling primitives for ORIOM7.

Script detection is not language identification. The profile deliberately avoids
guessing a language from a writing system where several languages share a script.
"""
from __future__ import annotations

import os
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Protocol
from dataclasses import dataclass

_LANGUAGE_TAG = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")

_SCRIPT_RANGES = (
    ("Latin", 0x0041, 0x024F), ("Greek", 0x0370, 0x03FF),
    ("Cyrillic", 0x0400, 0x052F), ("Hebrew", 0x0590, 0x05FF),
    ("Arabic", 0x0600, 0x06FF), ("Devanagari", 0x0900, 0x097F),
    ("Bengali", 0x0980, 0x09FF), ("Gurmukhi", 0x0A00, 0x0A7F),
    ("Gujarati", 0x0A80, 0x0AFF), ("Oriya", 0x0B00, 0x0B7F),
    ("Tamil", 0x0B80, 0x0BFF), ("Telugu", 0x0C00, 0x0C7F),
    ("Kannada", 0x0C80, 0x0CFF), ("Malayalam", 0x0D00, 0x0D7F),
    ("Thai", 0x0E00, 0x0E7F), ("Lao", 0x0E80, 0x0EFF),
    ("Tibetan", 0x0F00, 0x0FFF), ("Myanmar", 0x1000, 0x109F),
    ("Georgian", 0x10A0, 0x10FF), ("Ethiopic", 0x1200, 0x137F),
    ("Khmer", 0x1780, 0x17FF), ("Hiragana", 0x3040, 0x309F),
    ("Katakana", 0x30A0, 0x30FF), ("Hangul", 0xAC00, 0xD7AF),
    ("Han", 0x4E00, 0x9FFF),
)


@dataclass(frozen=True)
class QueryLanguageProfile:
    normalized_query: str
    requested_language: str | None
    detected_script: str
    script_distribution: dict[str, float]
    language_identified: bool
    detected_language: str | None = None
    language_confidence: float | None = None


class LanguageDetector(Protocol):
    def detect(self, text: str) -> tuple[str, float] | None: ...


class FastTextLanguageDetector:
    """Optional local fastText language ID model; model file is operator supplied."""

    def __init__(self, model_path: str):
        try:
            import fasttext
        except ImportError as exc:
            raise RuntimeError("Install fasttext-wheel to enable local language identification") from exc
        path = Path(model_path).expanduser()
        if not path.is_file():
            raise RuntimeError("Configured ORIOM7 language model file does not exist")
        self.model = fasttext.load_model(str(path))

    def detect(self, text: str) -> tuple[str, float] | None:
        sample = " ".join(text.split())
        if len(sample) < 3:
            return None
        labels, probabilities = self.model.predict(sample.replace("\n", " "), k=1)
        if not labels or not probabilities:
            return None
        label = labels[0].removeprefix("__label__")
        try:
            language = normalize_language_tag(label)
        except ValueError:
            return None
        return language, float(probabilities[0])


def build_language_detector_from_env() -> LanguageDetector | None:
    model_path = os.getenv("ORIOM7_LANGUAGE_MODEL_PATH")
    return FastTextLanguageDetector(model_path) if model_path else None


def normalize_language_tag(value: str | None) -> str | None:
    """Validate and canonicalize a basic BCP 47 language tag."""
    if value is None or not value.strip():
        return None
    tag = value.strip().replace("_", "-")
    if not _LANGUAGE_TAG.fullmatch(tag):
        raise ValueError("language must be a valid BCP 47-style language tag")
    parts = tag.split("-")
    return "-".join([parts[0].lower(), *[p.upper() if len(p) == 2 and p.isalpha()
                                       else p.title() if len(p) == 4 and p.isalpha()
                                       else p.lower() for p in parts[1:]]])


def _script_for(character: str) -> str | None:
    codepoint = ord(character)
    for name, start, end in _SCRIPT_RANGES:
        if start <= codepoint <= end:
            return name
    return None


def profile_query(query: str, requested_language: str | None = None, detector: LanguageDetector | None = None) -> QueryLanguageProfile:
    """Normalize Unicode and report script evidence without fabricating a language."""
    normalized = " ".join(unicodedata.normalize("NFKC", query).split())
    language = normalize_language_tag(requested_language)
    counts = Counter(script for char in normalized if (script := _script_for(char)))
    total = sum(counts.values())
    if not total:
        detected = "undetermined"
    elif len(counts) == 1:
        detected = next(iter(counts))
    else:
        detected = "mixed"
    distribution = {key: round(value / total, 4) for key, value in sorted(counts.items())} if total else {}
    detected_language = None
    confidence = None
    if language is None and detector is not None:
        prediction = detector.detect(normalized)
        if prediction is not None:
            detected_language, confidence = prediction
    return QueryLanguageProfile(
        normalized_query=normalized,
        requested_language=language,
        detected_script=detected,
        script_distribution=distribution,
        language_identified=language is not None or detected_language is not None,
        detected_language=language or detected_language,
        language_confidence=1.0 if language is not None else confidence,
    )
