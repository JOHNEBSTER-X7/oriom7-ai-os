from technology_intelligence import _openalex_profile, _crossref_profile


def test_openalex_affiliations_are_candidates_not_ownership_claims():
    profile = _openalex_profile({
        "title": "Advanced materials",
        "authorships": [{
            "author": {"display_name": "Researcher"},
            "institutions": [{"id": "https://openalex.org/I9", "display_name": "Example University"}],
        }],
    })
    assert profile["institutions"] == [
        {"id": "https://openalex.org/I9", "name": "Example University", "country_code": None}
    ]


def test_crossref_author_affiliations_are_preserved_as_reported():
    profile = _crossref_profile({
        "title": ["New technology"],
        "author": [{"given": "A", "family": "B", "affiliation": [{"name": "Research Centre"}]}],
    })
    assert profile["authors"][0]["affiliation"] == [{"name": "Research Centre"}]
