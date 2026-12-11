import pytest
from datetime import datetime, timezone

from catalog import ResourceInput, normalise_crossref_item, parse_arxiv_feed


def test_resource_requires_https_url():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="research_paper",title="Paper",canonical_url="http://example.org/paper",provider_id="openalex")


def test_resource_rejects_full_text_payload():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="research_paper",title="Paper",canonical_url="https://example.org/paper",provider_id="openalex",source_payload={"nested":{"document_content":"not allowed"}})


def test_resource_rejects_unknown_resource_type():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="made_up",title="Item",canonical_url="https://example.org/item",provider_id="openalex")


def test_resource_validates_access_status():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="dataset",title="Dataset",canonical_url="https://example.org/data",provider_id="zenodo",access_status="free_everything")


def test_arxiv_atom_metadata_is_normalised_without_full_text():
    feed='''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2601.00001v1</id><title>  Example AI paper </title><summary>A short abstract.</summary><published>2026-01-01T00:00:00Z</published><author><name>Jane Researcher</name></author><category term="cs.AI"/></entry></feed>'''
    result=parse_arxiv_feed(feed)
    assert len(result)==1
    assert result[0]["canonical_url"]=="https://arxiv.org/abs/2601.00001v1"
    assert result[0]["source_payload"]["authors"]==["Jane Researcher"]
    assert "full_text" not in result[0]["source_payload"]


def test_crossref_record_normalises_doi_and_authors():
    result=normalise_crossref_item({"DOI":"10.1234/ABC","title":["Example publication"],"author":[{"given":"Ada","family":"Lovelace"}],"published":{"date-parts":[[2025,4,2]]},"container-title":["Example Journal"]})
    assert result["canonical_url"]=="https://doi.org/10.1234/ABC"
    assert result["source_payload"]["authors"]==["Ada Lovelace"]
    assert result["published_at"].startswith("2025-04-02")


def test_crossref_record_without_doi_is_skipped():
    assert normalise_crossref_item({"title":["No DOI"]}) is None


def test_openalex_work_normalises_doi_and_authors():
    from catalog import normalise_openalex_work
    result = normalise_openalex_work({
        "id": "https://openalex.org/W123",
        "doi": "https://doi.org/10.1234/example",
        "title": "Open science paper",
        "publication_date": "2026-05-01",
        "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
        "open_access": {"is_oa": True, "oa_status": "gold"},
        "cited_by_count": 12,
    })
    assert result["provider_record_id"] == "W123"
    assert result["source_payload"]["doi"] == "10.1234/example"
    assert result["source_payload"]["authors"] == ["Ada Lovelace"]
    assert result["access_status"] == "metadata_only"


def test_semantic_scholar_normalises_external_identifiers():
    from catalog import normalise_semantic_scholar_paper
    result = normalise_semantic_scholar_paper({
        "paperId": "paper-123",
        "title": "Semantic retrieval",
        "year": 2025,
        "externalIds": {"DOI": "10.5555/paper", "ArXiv": "2501.00001"},
        "authors": [{"name": "Grace Hopper"}],
        "citationCount": 42,
    })
    assert result["canonical_url"].endswith("paper-123")
    assert result["source_payload"]["doi"] == "10.5555/paper"
    assert result["source_payload"]["authors"] == ["Grace Hopper"]


def test_pubmed_summary_normalises_doi_and_keeps_abstract_out():
    from catalog import normalise_pubmed_summary
    result = normalise_pubmed_summary("123456", {
        "title": "Biomedical research",
        "authors": [{"name": "Rosalind Franklin"}],
        "articleids": [{"idtype": "pubmed", "value": "123456"},
                       {"idtype": "doi", "value": "10.1000/pubmed"}],
        "fulljournalname": "Journal of Research",
        "pubdate": "2026 Jan",
        "abstract": "This abstract must not be copied",
    })
    assert result["canonical_url"] == "https://pubmed.ncbi.nlm.nih.gov/123456/"
    assert result["source_payload"]["doi"] == "10.1000/pubmed"
    assert result["summary"] is None
    assert "abstract" not in result["source_payload"]
