from technology_intelligence import _openalex_profile, _crossref_profile


def test_openalex_profile_extracts_institutions_and_publication_metadata():
    profile = _openalex_profile({
        "id": "https://openalex.org/W123",
        "title": "Battery materials discovery",
        "doi": "https://doi.org/10.example/test",
        "publication_year": 2025,
        "authorships": [{
            "author": {"id": "https://openalex.org/A1", "display_name": "A Researcher"},
            "institutions": [{"id": "https://openalex.org/I1", "display_name": "Example University", "country_code": "GB"}],
        }],
    })
    assert profile["title"] == "Battery materials discovery"
    assert profile["institutions"][0]["name"] == "Example University"
    assert profile["authors"][0]["name"] == "A Researcher"


def test_crossref_profile_preserves_doi_publisher_and_affiliation():
    profile = _crossref_profile({
        "title": ["Quantum materials"],
        "DOI": "10.1234/example",
        "publisher": "Example Press",
        "author": [{"given": "Ada", "family": "Lovelace", "affiliation": [{"name": "Example Institute"}]}],
    })
    assert profile["doi"] == "10.1234/example"
    assert profile["publisher"] == "Example Press"
    assert profile["authors"][0]["affiliation"][0]["name"] == "Example Institute"
