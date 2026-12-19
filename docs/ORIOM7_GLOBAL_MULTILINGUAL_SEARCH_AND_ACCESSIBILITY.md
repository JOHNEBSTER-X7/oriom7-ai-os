# ORIOM7 Global Multilingual Search and Universal Access

## Product commitment

ORIOM7 is designed to make useful information discoverable across languages, countries,
scripts, literacy levels, devices and connectivity conditions. Universal access is a
core product requirement, not a translation feature added at the end.

## What ORIOM7 must build and own

1. **Multilingual query intelligence:** language identification, script detection,
   Unicode normalization, spelling and transliteration support, dialect-aware parsing,
   multilingual query expansion and cross-lingual intent representation.
2. **Cross-lingual retrieval:** retrieve relevant documents even when the query and
   document use different languages; combine lexical, dense-vector, entity and graph
   retrieval without discarding original-language evidence.
3. **Proprietary ranking:** train and evaluate ranking models using relevance,
   freshness, authority, locality, diversity, source quality and user intent signals.
4. **Global knowledge graph:** multilingual entities, aliases, local names, geographic
   context, temporal facts and evidence provenance.
5. **Accessible interaction:** speech input/output, visual search, icon-led navigation,
   read-aloud, plain-language explanations, guided questions and low-bandwidth modes.
6. **Independent model capability:** build owned models and specialist components over
   time while supporting external providers through replaceable adapters.

## Literacy-inclusive search journeys

- **Speak:** user asks a question in a supported spoken language.
- **Show:** user submits a photo, screenshot, object or document.
- **Point and choose:** user navigates categories with clear icons and audio labels.
- **Listen:** answers can be read aloud at adjustable speed.
- **Understand:** responses can be simplified, translated or expanded on request.
- **Act:** where appropriate, the user can follow a verified link or an approved workflow.

Low-literacy support must not assume that a user cannot read, and must never expose a
user to infantilizing or stigmatizing interfaces. Let people choose their interaction
mode. Provide confirmation before consequential actions.

## Language coverage model

A language is not simply marked "supported" because its script can be detected. ORIOM7
must maintain a language capability matrix across:
- search query understanding;
- lexical indexing and stemming/tokenization;
- semantic retrieval and reranking;
- translation and transliteration;
- speech recognition and speech synthesis;
- OCR and visual text understanding;
- answer generation and factuality;
- accessibility and interface localization.

Track dialect, region, script variants, code-switching, low-resource status, benchmark
coverage and known limitations. Publish support tiers only after evaluation.

## Proprietary data and model flywheel

Use lawfully acquired, rights-aware and provenance-tracked sources. Collect opt-in,
privacy-preserving relevance feedback. Build curated multilingual evaluation sets with
native-speaker review. Use hard negatives, query-document relevance judgements and
cross-language pairs to improve retrieval and ranking. Keep personal data out of
training unless a valid legal basis and appropriate consent or other authorization exist.

## Competitive differentiation

ORIOM7 should compete on:
- cross-language discovery rather than merely translating a query;
- source-grounded answers with visible provenance;
- local and regional knowledge, including underrepresented languages;
- voice, image and icon-first access for people who cannot or prefer not to type;
- transparent ranking controls and source diversity;
- a modular model ecosystem with a proprietary search and knowledge core.

Do not claim "all languages" or "every country" as a current capability. Treat worldwide
coverage as a measurable programme, with language-by-language and country-by-country
quality gates. Script detection is not language identification, and language coverage
must be demonstrated by task-specific evaluation.

## Current implementation increment

The API performs Unicode NFKC normalization, validates explicit BCP 47-style language
tags and reports writing-system evidence without guessing a language from a shared script.
An optional local fastText adapter can identify a language and return a confidence score
when an operator supplies a compatible model file. Neither feature translates queries or
proves multilingual retrieval quality.


## Optional local language identification

The API can use an operator-supplied fastText language-identification model without
sending query text to a remote detection service. Install the optional runtime package
`fasttext-wheel` in the API environment and set `ORIOM7_LANGUAGE_MODEL_PATH` to the
local model file path (for example, a vetted lid.176 model file). Keep model files out
of Git unless their licence explicitly permits redistribution. Verify model provenance,
licence, supported labels and deployment resource requirements before use.

When configured, the detector returns a predicted language tag and confidence alongside
the script profile. An explicit user-supplied language takes precedence. The predicted
tag is metadata only: it does not silently force same-language filtering, so cross-language
semantic retrieval remains possible. Very short text and code-switched text can be
ambiguous; confidence must be evaluated against representative local-language data.
Without a configured model, the API reports writing-system evidence only and does not
pretend to identify a language.


## Cross-language retrieval implementation

The current hybrid retrieval service combines PostgreSQL lexical results and optional
pgvector semantic results with reciprocal-rank fusion. Semantic search does not apply
a language restriction by default. The lexical index now follows the same policy:
language filtering is opt-in through `ORIOM7_LEXICAL_LANGUAGE_FILTER=true`, and
semantic filtering remains opt-in through `ORIOM7_SEMANTIC_LANGUAGE_FILTER=true`.
Keep both false for cross-language discovery.

When an explicit or high-confidence detected language is available, retrieval applies
a small ranking preference to documents in that language (and a smaller preference to
the same base language with a different region tag). This is a tie-breaker, not an
exclusion rule. A query in one language can therefore still return useful material
indexed in another language. The source language remains visible in result metadata.

This is not query translation or a guarantee of cross-lingual relevance. Dense retrieval
depends on the configured embedding model actually supporting the languages involved.
The current pgvector schema uses 1536 dimensions, so the configured embedding model must
produce exactly that dimension. Before public language-support claims, build a reviewed
query-document benchmark for each language pair, measure recall and ranking quality,
and assess dialect, code-switching, spelling, transliteration and local-name coverage.
