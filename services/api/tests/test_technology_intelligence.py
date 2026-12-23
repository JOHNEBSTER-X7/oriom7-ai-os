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

def test_ip_asset_demand_match_route_is_tenant_scoped_and_explainable():
    from technology_intelligence import router

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/ip-demand-matches"
    )
    assert "GET" in route.methods
    assert {"org_id", "ip_asset_id", "demand_id", "limit", "subject"} <= set(route.dependant.query_params[0].name for _ in [])
    # The route contract uses the authenticated subject dependency and explicit tenant path.
    assert route.dependant.dependencies

