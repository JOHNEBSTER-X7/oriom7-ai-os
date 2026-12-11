# ORIOM7 Academic, Researcher and Journal Intelligence v1

## Purpose

Integrate scholarly discovery into every ORIOM7 technology domain. Academic intelligence is a first-class platform capability, not an isolated search tab.

## Connected registries

1. **Works registry:** articles, preprints, conference papers, books, theses, reports and datasets.
2. **Journal and venue registry:** journal title, ISSN/eISSN, publisher, subject scope, publication model and indexing claims.
3. **Researcher registry:** public researcher profiles and persistent identifiers.
4. **Institution registry:** universities, laboratories, research centres and funders.
5. **Project and grant registry:** funded projects, grant calls and research programmes.
6. **Citation and reference registry:** DOI links, references, citations and related works.
7. **Research output registry:** datasets, software, protocols, code and supplementary materials.

## Researcher identity and profile model

Use ORCID where available and ROR for institutions. Store public profile facts with source URLs and retrieval timestamps. Suggested fields: researcher_id; orcid; display_name; name_variants; affiliations; research_topics; works; datasets; software; patents; public_profile_url; source; last_verified_at.

Do not infer personal attributes, private contact details, employment status or expertise from weak signals. Distinguish author identity matches from confirmed identity. Support merge suggestions with human review rather than automatic merges.

## Publication and journal metadata

Suggested fields: work_id; DOI; title; abstract; authors; venue_id; publication_date; version; work_type; subject_domains; keywords; references; citations; open_access_status; licence; full_text_url; source_provider; source_record_id; retrieved_at; content_hash; retraction_or_correction_status.

For journals, capture ISSN, publisher, scope, peer-review policy as stated by publisher, access model, indexing sources, publication ethics links and current verification date. Do not describe a journal as reputable, indexed, peer-reviewed or high-impact without dated, verifiable evidence. Do not treat impact factor as a complete quality measure.

## Research quality and evidence handling

- Clearly label preprints as not necessarily peer reviewed.
- Preserve corrections, expressions of concern and retraction notices.
- Distinguish publisher metadata, repository copies and author manuscripts.
- Retain provenance at field level where practical.
- Separate citation counts from quality judgements.
- Display publication date and latest metadata verification date.
- Provide human review for identity resolution, conflicting metadata and high-impact claims.

## Domain integration

Every work, author, venue, institution, dataset and project can be linked to one or more ORIOM7 taxonomy IDs. Search results should allow filters by domain, subdomain, work type, date, author, institution, venue, access status, language and evidence status.

## Learning and academic progression

Connect research outputs to the learning hierarchy:
Discipline → Subject → Qualification → Course → Module → Unit → Lesson → Microtopic → Knowledge Unit.

A learning item may link to prerequisite concepts, recommended readings, lecture materials, research papers and audio playback. Do not imply that ORIOM7 grants qualifications or that content is an accredited course unless formally authorised.

## Initial source pool

The source registry in `data/registries/academic-research-sources.v1.json` includes OpenAlex, Semantic Scholar, CORE, BASE, arXiv, PubMed, Crossref, DataCite, Zenodo, OSF, OpenAIRE, HAL, Figshare, Unpaywall, OpenDOAR, Research Square, MIT OpenCourseWare, OpenStax, ORCID, ROR, Google Scholar, Dimensions, IEEE Xplore, ACM Digital Library, Nature Portfolio, Science/AAAS, Springer Nature, Elsevier, Wiley, ACS, RSC, ASME, SAE, UNESCO, World Bank Open Data and OECD Data Explorer.

This is a discovery-source catalogue, not evidence that all providers have live API integrations. Review current API availability, terms, licensing, rate limits and commercial reuse rights before enabling each connector.

## DRAGO X TECHNOLOGY relationship

ORIOM7 provides discovery, metadata, evidence mapping and research opportunity intelligence. DRAGO X TECHNOLOGY may use these outputs to conduct separately governed feasibility studies, research partnerships, prototyping and commercial engineering. Publication discovery does not confer rights to use patented inventions, proprietary datasets, software or copyrighted full text.
