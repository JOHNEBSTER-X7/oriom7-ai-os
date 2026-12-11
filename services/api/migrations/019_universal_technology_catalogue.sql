-- ORIOM7 universal technology catalogue and academic metadata registry.
-- Metadata-first: this schema does not authorise full-text storage or redistribution.
CREATE TABLE IF NOT EXISTS technology_domains (
  domain_id TEXT PRIMARY KEY CHECK (domain_id ~ '^ORI-TEC-[0-9]{3}$'),
  name TEXT NOT NULL UNIQUE,
  record_status TEXT NOT NULL DEFAULT 'taxonomy_defined_not_yet_indexed',
  active BOOLEAN NOT NULL DEFAULT TRUE,
  taxonomy_version TEXT NOT NULL DEFAULT '1.0.0',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
INSERT INTO technology_domains (domain_id,name,record_status) VALUES
('ORI-TEC-001','Software engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-002','Programming languages','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-003','Systems engineering and computer science','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-004','Artificial intelligence','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-005','Agentic and autonomous AI','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-006','Data science and data engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-007','Quantum computing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-008','High-performance computing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-009','Cloud, edge and distributed computing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-010','Cybersecurity','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-011','Cryptography and privacy engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-012','Blockchain and distributed ledgers','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-013','Semiconductor engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-014','Microelectronics and electronic design','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-015','FPGA, ASIC and custom silicon','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-016','Computer architecture','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-017','Neuromorphic computing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-018','Photonics and optical computing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-019','Nanotechnology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-020','Advanced materials','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-021','Robotics','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-022','Mechatronics and automation','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-023','Embedded and real-time systems','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-024','Internet of Things and sensing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-025','Telecommunications and networking','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-026','Aerospace engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-027','Space technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-028','Defence and security technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-029','Autonomous systems and control','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-030','Quantum technologies','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-031','Biomedical engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-032','Biotechnology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-033','Computational biology and bioinformatics','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-034','Pharmaceutical and drug technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-035','Medical and digital health technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-036','Neuroscience and neural interfaces','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-037','Computational chemistry','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-038','Computational physics','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-039','Scientific and mathematical computing','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-040','Energy engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-041','Renewable energy','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-042','Nuclear engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-043','Environmental and climate technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-044','Agricultural technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-045','Food technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-046','Water technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-047','Mining and geological technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-048','Oil, gas and process technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-049','Manufacturing and industrial technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-050','Construction technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-051','Civil and infrastructure engineering','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-052','Geospatial and Earth observation','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-053','Transportation and mobility','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-054','Logistics and supply-chain technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-055','Financial technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-056','Quantitative and computational finance','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-057','Real-estate and built-environment technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-058','Retail and commerce technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-059','Media, gaming and creative technology','taxonomy_defined_not_yet_indexed'),
('ORI-TEC-060','Human-computer interaction and immersive technology','taxonomy_defined_not_yet_indexed')
ON CONFLICT (domain_id) DO UPDATE SET name=EXCLUDED.name, record_status=EXCLUDED.record_status, updated_at=NOW();

CREATE TABLE IF NOT EXISTS resource_providers (
  provider_id TEXT PRIMARY KEY CHECK (provider_id ~ '^[a-z][a-z0-9_]{1,79}$'),
  name TEXT NOT NULL,
  coverage TEXT NOT NULL,
  access_method TEXT NOT NULL,
  integration_status TEXT NOT NULL DEFAULT 'proposed'
    CHECK (integration_status IN ('proposed','terms_review','ready_for_implementation','implemented','tested','production_enabled','paused','retired')),
  verification_status TEXT NOT NULL DEFAULT 'integration_and_terms_review_required',
  official_url TEXT,
  api_documentation_url TEXT,
  rights_reviewed_at TIMESTAMPTZ,
  rate_limit_notes TEXT,
  enabled BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
INSERT INTO resource_providers (provider_id,name,coverage,access_method,verification_status) VALUES
('openalex','OpenAlex','scholarly works, authors, institutions, venues and concepts','metadata_api','integration_and_terms_review_required'),
('semantic_scholar','Semantic Scholar','papers, authors, citations and recommendations','api_subject_to_current_terms','integration_and_terms_review_required'),
('core','CORE','open-access research discovery and repository content','api_subject_to_access_terms','integration_and_terms_review_required'),
('base','BASE','academic web and repository discovery','access_method_to_verify','integration_and_terms_review_required'),
('arxiv','arXiv','preprints in physics, mathematics, computer science and related fields','api_oai_pmh','integration_and_terms_review_required'),
('pubmed','PubMed','biomedical and life-sciences citations and abstracts','ncbi_api','integration_and_terms_review_required'),
('crossref','Crossref','DOI and scholarly publication metadata','public_api','integration_and_terms_review_required'),
('datacite','DataCite','research data and DOI metadata','public_api','integration_and_terms_review_required'),
('zenodo','Zenodo','research papers, datasets, software and other research outputs','api','integration_and_terms_review_required'),
('osf','Open Science Framework','research projects, registrations and outputs','api_subject_to_access_terms','integration_and_terms_review_required'),
('openaire','OpenAIRE','European research outputs, projects and organisations','api','integration_and_terms_review_required'),
('hal','HAL Open Science','institutional and author-deposited research outputs','api_oai_pmh','integration_and_terms_review_required'),
('figshare','Figshare','research data and publications','api_subject_to_access_terms','integration_and_terms_review_required'),
('unpaywall','Unpaywall','legal open-access location discovery','api','integration_and_terms_review_required'),
('opendoar','OpenDOAR','directory of open-access repositories','directory','integration_and_terms_review_required'),
('research_square','Research Square','preprints and research services','access_method_to_verify','integration_and_terms_review_required'),
('mit_ocw','MIT OpenCourseWare','open course materials','web_catalogue','integration_and_terms_review_required'),
('openstax','OpenStax','open educational textbooks','web_catalogue','integration_and_terms_review_required'),
('orcid','ORCID','researcher identity and public researcher records','public_api_oauth','integration_and_terms_review_required'),
('ror','Research Organization Registry','persistent identifiers for research organisations','public_api','integration_and_terms_review_required'),
('google_scholar','Google Scholar','scholarly discovery and citation search','no_general_public_api_manual_or_permitted_access','integration_and_terms_review_required'),
('dimensions','Dimensions','research, grants, patents and citation intelligence','licensed_api','integration_and_terms_review_required'),
('ieee_xplore','IEEE Xplore','engineering, computing and electronics publications','licensed_api_or_metadata','integration_and_terms_review_required'),
('acm_dl','ACM Digital Library','computer science publications','licensed_access','integration_and_terms_review_required'),
('nature','Nature Portfolio','multidisciplinary scientific journals','licensed_access_or_metadata','integration_and_terms_review_required'),
('science_aaas','Science / AAAS','scientific research journals','licensed_access_or_metadata','integration_and_terms_review_required'),
('springer_nature','Springer Nature','scientific and technical publishing','licensed_api_or_metadata','integration_and_terms_review_required'),
('elsevier','Elsevier','scientific, technical and medical publishing','licensed_api_or_metadata','integration_and_terms_review_required'),
('wiley','Wiley','scientific and professional publishing','licensed_api_or_metadata','integration_and_terms_review_required'),
('acs','American Chemical Society','chemistry and related disciplines','licensed_access_or_metadata','integration_and_terms_review_required'),
('rsc','Royal Society of Chemistry','chemical sciences','licensed_access_or_metadata','integration_and_terms_review_required'),
('asme','ASME','mechanical engineering publications and standards','licensed_access_or_metadata','integration_and_terms_review_required'),
('sae','SAE International','aerospace, automotive and mobility engineering','licensed_access_or_metadata','integration_and_terms_review_required'),
('unesco','UNESCO','education, science and global knowledge resources','open_data_and_web','integration_and_terms_review_required'),
('world_bank_data','World Bank Open Data','development and economic datasets','public_api','integration_and_terms_review_required'),
('oecd_data','OECD Data Explorer','economic, social and policy datasets','public_api_or_download','integration_and_terms_review_required')
ON CONFLICT (provider_id) DO UPDATE SET name=EXCLUDED.name, coverage=EXCLUDED.coverage, access_method=EXCLUDED.access_method, verification_status=EXCLUDED.verification_status, updated_at=NOW();

CREATE TABLE IF NOT EXISTS technology_resources (
  resource_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  resource_type TEXT NOT NULL CHECK (resource_type ~ '^[a-z][a-z0-9_]{1,79}$'),
  title TEXT NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 1000),
  summary TEXT CHECK (summary IS NULL OR length(summary) <= 12000),
  canonical_url TEXT NOT NULL,
  provider_id TEXT NOT NULL REFERENCES resource_providers(provider_id),
  provider_record_id TEXT,
  language TEXT,
  published_at TIMESTAMPTZ,
  access_status TEXT NOT NULL DEFAULT 'unknown'
    CHECK (access_status IN ('open_access','open_licence','metadata_only','licensed_access','subscription_access','restricted','unknown','withdrawn')),
  licence_or_rights_basis TEXT,
  attribution TEXT,
  verification_status TEXT NOT NULL DEFAULT 'unverified'
    CHECK (verification_status IN ('unverified','source_verified','human_reviewed','disputed','withdrawn')),
  source_payload JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(source_payload)='object'),
  retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CHECK (canonical_url ~ '^https://'),
  UNIQUE (provider_id, provider_record_id)
);
CREATE INDEX IF NOT EXISTS technology_resources_type_updated_idx ON technology_resources(resource_type,updated_at DESC);
CREATE INDEX IF NOT EXISTS technology_resources_title_trgm_idx ON technology_resources USING GIN (to_tsvector('simple',title));
CREATE INDEX IF NOT EXISTS technology_resources_provider_idx ON technology_resources(provider_id, retrieved_at DESC);
CREATE INDEX IF NOT EXISTS technology_resources_access_idx ON technology_resources(access_status,verification_status);

CREATE TABLE IF NOT EXISTS technology_resource_domains (
  resource_id UUID NOT NULL REFERENCES technology_resources(resource_id) ON DELETE CASCADE,
  domain_id TEXT NOT NULL REFERENCES technology_domains(domain_id),
  PRIMARY KEY(resource_id,domain_id)
);
CREATE INDEX IF NOT EXISTS technology_resource_domains_domain_idx ON technology_resource_domains(domain_id,resource_id);

CREATE TABLE IF NOT EXISTS technology_resource_identifiers (
  resource_id UUID NOT NULL REFERENCES technology_resources(resource_id) ON DELETE CASCADE,
  scheme TEXT NOT NULL CHECK (scheme ~ '^[a-z][a-z0-9_]{1,39}$'),
  identifier TEXT NOT NULL CHECK (length(identifier) BETWEEN 1 AND 500),
  PRIMARY KEY(scheme,identifier),
  UNIQUE(resource_id,scheme,identifier)
);
CREATE INDEX IF NOT EXISTS technology_resource_identifiers_resource_idx ON technology_resource_identifiers(resource_id);

COMMENT ON TABLE technology_resources IS 'Metadata-first universal technology and academic resource catalogue. Full text is not stored here; rights are recorded per item.';
COMMENT ON TABLE resource_providers IS 'Provider catalogue. Proposed records are not live API integrations.';
