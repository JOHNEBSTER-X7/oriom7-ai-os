"""Cross-source research, institution and patent technology discovery with provenance."""
from __future__ import annotations

import json
from datetime import date
import os
import re
from urllib.parse import quote
from difflib import SequenceMatcher
from typing import Any
from uuid import UUID

import httpx

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject
from public_data_sources import PublicDataQuery, _execute, _member, _get_json
from patent_intelligence import _search_uspto, _audit_patent_query

HTTP_TIMEOUT = 25.0
MAX_RESPONSE_BYTES = 5_000_000

router = APIRouter(prefix="/v1/technology-intelligence", tags=["Global Technology & Innovation Intelligence"])



class TechnologyReadinessProjectCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=10, max_length=12000)
    technology_keywords: list[str] = Field(default_factory=list, max_length=40)
    sector: str | None = Field(default=None, max_length=120)
    originating_institution: str | None = Field(default=None, max_length=240)
    lead_company: str | None = Field(default=None, max_length=240)
    jurisdiction: str | None = Field(default=None, max_length=120)
    target_market: str | None = Field(default=None, max_length=240)
    technology_readiness_level: int = Field(ge=1, le=9)
    market_readiness_level: int = Field(default=1, ge=1, le=9)
    development_stage: str = Field(default="research", pattern="^(research|validation|prototype|pilot|demonstration|commercial_launch|scaling)$")
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|independently_reviewed|institution_confirmed)$")
    workflow_status: str = Field(default="candidate", pattern="^(candidate|assessment|development|partner_search|commercialisation|paused|completed|withdrawn)$")
    evidence_notes: str | None = Field(default=None, max_length=5000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TechnologyReadinessAssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    technology_readiness_level: int = Field(ge=1, le=9)
    market_readiness_level: int = Field(ge=1, le=9)
    development_stage: str = Field(pattern="^(research|validation|prototype|pilot|demonstration|commercial_launch|scaling)$")
    evidence_status: str = Field(pattern="^(unverified|source_recorded|independently_reviewed|institution_confirmed)$")
    rationale: str = Field(min_length=10, max_length=5000)
    evidence_url: str | None = Field(default=None, max_length=2000)



class TechnologyAcquisitionScreenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opportunity_id: str | None = None
    demand_id: str | None = None
    deal_room_id: str | None = None
    ip_asset_id: str | None = None
    target_name: str = Field(min_length=2, max_length=240)
    target_type: str = Field(pattern="^(company|spinout|patent_portfolio|technology_asset|research_institution|other)$")
    strategic_fit: int = Field(ge=0, le=5)
    technology_maturity: int = Field(ge=0, le=5)
    ip_position: int = Field(ge=0, le=5)
    market_potential: int = Field(ge=0, le=5)
    commercial_evidence: int = Field(ge=0, le=5)
    team_and_execution: int = Field(ge=0, le=5)
    regulatory_and_compliance: int = Field(ge=0, le=5)
    integration_feasibility: int = Field(ge=0, le=5)
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    indicative_value: float | None = Field(default=None, ge=0, le=1_000_000_000_000)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|independently_reviewed|rights_holder_confirmed)$")
    rationale: str = Field(min_length=10, max_length=8000)
    key_risks: list[str] = Field(default_factory=list, max_length=40)
    source_url: str | None = Field(default=None, max_length=2000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TechnologyAcquisitionScreenStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    screening_status: str = Field(pattern="^(draft|under_review|diligence|shortlisted|rejected|paused|closed)$")
    evidence_status: str | None = Field(default=None, pattern="^(unverified|source_recorded|independently_reviewed|rights_holder_confirmed)$")
    rationale: str | None = Field(default=None, min_length=10, max_length=8000)


class TechnologyDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=3, max_length=300)
    patent_query: str | None = Field(default=None, min_length=3, max_length=500)
    limit_per_source: int = Field(default=10, ge=1, le=50)


class TechnologyOpportunityCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opportunity_type: str = Field(pattern="^(licensing|research_partnership|corporate_r_and_d_need|spinout|investment|acquisition)$")
    title: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=10, max_length=12000)
    sector: str | None = Field(default=None, max_length=120)
    technology_keywords: list[str] = Field(default_factory=list, max_length=30)
    geography: str | None = Field(default=None, max_length=160)
    counterparty_name: str | None = Field(default=None, max_length=240)
    counterparty_role: str | None = Field(default=None, max_length=120)
    source_url: str | None = Field(default=None, max_length=2000)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|institution_confirmed|rights_holder_confirmed)$")
    evidence_notes: str | None = Field(default=None, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TechnologyOpportunityStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workflow_status: str = Field(pattern="^(candidate|under_review|qualified|in_discussion|closed|withdrawn)$")
    evidence_status: str | None = Field(default=None, pattern="^(unverified|source_recorded|institution_confirmed|rights_holder_confirmed)$")
    evidence_notes: str | None = Field(default=None, max_length=4000)



class CorporateDemandCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    demand_type: str = Field(pattern="^(corporate_r_and_d|technology_acquisition|industrial_buyer|corporate_venture_capital|strategic_investor)$")
    organisation_name: str = Field(min_length=2, max_length=240)
    description: str = Field(min_length=10, max_length=12000)
    sector: str | None = Field(default=None, max_length=120)
    technology_keywords: list[str] = Field(default_factory=list, max_length=40)
    geography: str | None = Field(default=None, max_length=160)
    collaboration_models: list[str] = Field(default_factory=list, max_length=20)
    budget_band: str | None = Field(default=None, max_length=120)
    investment_stage: str | None = Field(default=None, max_length=120)
    source_url: str | None = Field(default=None, max_length=2000)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|organisation_confirmed)$")
    metadata: dict[str, Any] = Field(default_factory=dict)



class DealRoomCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opportunity_id: str | None = None
    demand_id: str | None = None
    title: str = Field(min_length=3, max_length=240)
    deal_type: str = Field(pattern="^(licence|research_collaboration|acquisition|investment|joint_venture)$")
    counterparty_name: str | None = Field(default=None, max_length=240)
    confidentiality_level: str = Field(default="restricted", pattern="^(restricted|highly_restricted)$")
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    headline_value: float | None = Field(default=None, ge=0)


class DealEvidenceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_type: str = Field(pattern="^(nda|patent_record|chain_of_title|assignment|licence|research_agreement|financial|technical|regulatory|other)$")
    title: str = Field(min_length=2, max_length=240)
    source_url: str | None = Field(default=None, max_length=2000)
    storage_reference: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=4000)


class DealTermCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1, le=1000)
    term_type: str = Field(pattern="^(licence_fee|royalty|milestone|territory|exclusivity|field_of_use|duration|equity|other)$")
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    amount: float | None = Field(default=None, ge=0)
    term_text: str = Field(min_length=2, max_length=4000)


class DealRoomStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(draft|nda_pending|diligence|term_negotiation|approval|completed|terminated)$")



class IPAssetCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    asset_type: str = Field(pattern="^(patent_application|granted_patent|trademark|design|copyright|trade_secret|software|know_how|other)$")
    title: str = Field(min_length=3, max_length=240)
    jurisdiction: str | None = Field(default=None, max_length=120)
    application_number: str | None = Field(default=None, max_length=80)
    publication_number: str | None = Field(default=None, max_length=80)
    registration_number: str | None = Field(default=None, max_length=80)
    filing_date: date | None = None
    publication_date: date | None = None
    grant_date: date | None = None
    expiry_date: date | None = None
    recorded_owner: str | None = Field(default=None, max_length=240)
    inventor_names: list[str] = Field(default_factory=list, max_length=50)
    technology_keywords: list[str] = Field(default_factory=list, max_length=40)
    source_url: str | None = Field(default=None, max_length=2000)
    legal_status: str = Field(default="unverified", pattern="^(unverified|pending|granted|expired|lapsed|withdrawn|disputed|not_applicable)$")
    ownership_status: str = Field(default="unverified", pattern="^(unverified|reported|documents_reviewed|independently_verified|disputed)$")
    notes: str | None = Field(default=None, max_length=6000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class IPValuationScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_name: str = Field(min_length=2, max_length=120)
    currency: str = Field(pattern="^[A-Z]{3}$")
    forecast_revenue: float = Field(ge=0, le=1_000_000_000_000)
    royalty_rate: float = Field(ge=0, le=1)
    forecast_years: int = Field(ge=1, le=30)
    discount_rate: float = Field(ge=0, le=1)
    annual_growth_rate: float = Field(ge=-1, le=5)
    assumptions: dict[str, Any] = Field(default_factory=dict)



class TTOCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_name: str = Field(min_length=2, max_length=240)
    institution_type: str = Field(default="university", pattern="^(university|research_institute|hospital|government_lab|other)$")
    jurisdiction: str | None = Field(default=None, max_length=120)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    website_url: str | None = Field(default=None, max_length=2000)
    tto_url: str | None = Field(default=None, max_length=2000)
    contact_url: str | None = Field(default=None, max_length=2000)
    technology_focus: list[str] = Field(default_factory=list, max_length=40)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|institution_confirmed)$")
    notes: str | None = Field(default=None, max_length=4000)


class TTOListingCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=240)
    summary: str = Field(min_length=10, max_length=10000)
    technology_keywords: list[str] = Field(default_factory=list, max_length=40)
    sector: str | None = Field(default=None, max_length=120)
    jurisdiction: str | None = Field(default=None, max_length=120)
    patent_identifiers: list[str] = Field(default_factory=list, max_length=30)
    licensing_model: str = Field(default="unspecified", pattern="^(exclusive|non_exclusive|field_limited|research_only|assignment|unspecified)$")
    availability_status: str = Field(default="unverified", pattern="^(unverified|reported_available|institution_confirmed_available|under_discussion|unavailable|withdrawn)$")
    source_url: str | None = Field(default=None, max_length=2000)
    evidence_notes: str | None = Field(default=None, max_length=4000)
    field_of_use: str | None = Field(default=None, max_length=500)
    target_territories: list[str] = Field(default_factory=list, max_length=100)
    indicative_terms: str | None = Field(default=None, max_length=2000)
    institution_contact_url: str | None = Field(default=None, max_length=2000)


class ListingPublicationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    publication_status: str = Field(pattern="^(draft|published|withdrawn)$")


class UkriResearchDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=200)
    resource: str = Field(default="awards", pattern="^(awards|outcomes|organisations|persons)$")
    limit: int = Field(default=20, ge=1, le=100)


class CompanyRegistryDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_query: str = Field(min_length=2, max_length=100)
    limit: int = Field(default=20, ge=1, le=50)


class ConsortiumDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=3, max_length=200)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    limit: int = Field(default=20, ge=1, le=50)


class InstitutionNetworkDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=200)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    limit: int = Field(default=20, ge=1, le=100)









class InstitutionalFundingMatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    founder_country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    founder_nationality_country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    incorporation_country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    company_stage: str | None = Field(default=None, max_length=80)
    sector: str | None = Field(default=None, max_length=120)
    technology_keywords: list[str] = Field(default_factory=list, max_length=30)
    funding_amount: float | None = Field(default=None, ge=0, le=1_000_000_000_000)
    funding_currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    preferred_instruments: list[str] = Field(default_factory=list, max_length=20)
    programme_commitment: str | None = Field(default=None, max_length=80)
    include_closed: bool = False
    limit: int = Field(default=50, ge=1, le=100)


class InstitutionalInvestmentMandateCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mandate_name: str = Field(min_length=2, max_length=240)
    investment_instruments: list[str] = Field(default_factory=list, max_length=20)
    investment_stages: list[str] = Field(default_factory=list, max_length=20)
    sector_restrictions: list[str] = Field(default_factory=list, max_length=40)
    geography_restrictions: list[str] = Field(default_factory=list, max_length=30)
    ticket_min: float | None = Field(default=None, ge=0, le=1_000_000_000_000)
    ticket_max: float | None = Field(default=None, ge=0, le=1_000_000_000_000)
    ticket_currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    eligibility_summary: str | None = Field(default=None, max_length=8000)
    application_url: str | None = Field(default=None, max_length=2000)
    application_status: str = Field(default="not_stated", pattern="^(open|rolling|closed|invitation_only|not_stated)$")
    application_deadline: date | None = None
    funding_window_summary: str | None = Field(default=None, max_length=4000)
    decision_process_summary: str | None = Field(default=None, max_length=8000)
    publicly_disclosed_portfolio: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    source_url: str | None = Field(default=None, max_length=2000)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|independently_reviewed|institution_confirmed)$")
    evidence_notes: str | None = Field(default=None, max_length=4000)


class InstitutionalVentureEntityCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_name: str = Field(min_length=2, max_length=240)
    entity_name: str = Field(min_length=2, max_length=240)
    entity_type: str = Field(pattern="^(university_venture_fund|institutional_investment_programme|corporate_venture_relationship|accelerator|incubator|venture_studio|endowment_investment_vehicle|spinout_portfolio)$")
    jurisdiction: str | None = Field(default=None, max_length=160)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    website_url: str | None = Field(default=None, max_length=2000)
    investment_stage: list[str] = Field(default_factory=list, max_length=20)
    sector_focus: list[str] = Field(default_factory=list, max_length=40)
    geography_focus: list[str] = Field(default_factory=list, max_length=30)
    mandate_summary: str | None = Field(default=None, max_length=8000)
    source_url: str | None = Field(default=None, max_length=2000)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|institution_confirmed)$")
    evidence_notes: str | None = Field(default=None, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class InstitutionInnovationEcosystemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_name: str = Field(min_length=2, max_length=200)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    include_research_funding: bool = True
    include_research_outcomes: bool = True
    include_eu_projects: bool = True
    include_company_candidates: bool = False
    limit: int = Field(default=20, ge=1, le=50)


class InstitutionVenturePortfolioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_name: str = Field(min_length=2, max_length=200)
    country_code: str | None = Field(default="GB", pattern="^[A-Za-z]{2}$")
    include_company_candidates: bool = True
    limit: int = Field(default=25, ge=1, le=50)


class TTODiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=200)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    limit: int = Field(default=20, ge=1, le=50)


class InstitutionTechnologyCapabilityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_openalex_id: str = Field(min_length=10, max_length=120)
    topic: str = Field(min_length=3, max_length=300)
    from_year: int | None = Field(default=None, ge=1900, le=2100)
    limit: int = Field(default=25, ge=1, le=50)


class ORCIDProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    orcid: str = Field(pattern=r"^(\d{4}-){3}\d{3}[\dX]$", max_length=19)




def _normalise_orcid(value: str) -> str:
    return value.strip().upper().replace("https://orcid.org/", "").replace("http://orcid.org/", "")


def _valid_orcid_checksum(value: str) -> bool:
    compact = _normalise_orcid(value).replace("-", "")
    if not re.fullmatch(r"\d{15}[\dX]", compact):
        return False
    total = 0
    for char in compact[:15]:
        total = (total + int(char)) * 2
    remainder = total % 11
    result = (12 - remainder) % 11
    check = "X" if result == 10 else str(result)
    return compact[-1] == check


def _orcid_public_profile(record: dict[str, Any]) -> dict[str, Any]:
    person = record.get("person") if isinstance(record.get("person"), dict) else {}
    activities = record.get("activities-summary") if isinstance(record.get("activities-summary"), dict) else {}
    name = person.get("name") if isinstance(person.get("name"), dict) else {}
    given = name.get("given-names") if isinstance(name.get("given-names"), dict) else {}
    family = name.get("family-name") if isinstance(name.get("family-name"), dict) else {}
    other = person.get("other-names") if isinstance(person.get("other-names"), dict) else {}
    other_names = []
    for item in other.get("other-name", []) if isinstance(other.get("other-name"), list) else []:
        if isinstance(item, dict) and item.get("content"):
            other_names.append(item["content"])

    def groups(key: str) -> list[dict[str, Any]]:
        container = activities.get(key) if isinstance(activities.get(key), dict) else {}
        group_key = "employment-summary" if key == "employments" else "education-summary"
        raw = container.get(group_key, []) if isinstance(container, dict) else []
        output = []
        for entry in raw if isinstance(raw, list) else []:
            if not isinstance(entry, dict):
                continue
            item = entry
            if "summaries" in entry and isinstance(entry.get("summaries"), list) and entry["summaries"]:
                summary = entry["summaries"][0]
                item = summary.get(group_key, {}) if isinstance(summary, dict) else {}
            org = item.get("organization") if isinstance(item, dict) and isinstance(item.get("organization"), dict) else {}
            if item:
                output.append({
                    "role_title": item.get("role-title"),
                    "department_name": item.get("department-name"),
                    "organization_name": org.get("name"),
                    "city": (org.get("address") or {}).get("city") if isinstance(org.get("address"), dict) else None,
                    "region": (org.get("address") or {}).get("region") if isinstance(org.get("address"), dict) else None,
                    "country": (org.get("address") or {}).get("country") if isinstance(org.get("address"), dict) else None,
                    "start_date": item.get("start-date"),
                    "end_date": item.get("end-date"),
                    "put_code": item.get("put-code"),
                    "source": "ORCID public record",
                })
        return output

    works_container = activities.get("works") if isinstance(activities.get("works"), dict) else {}
    work_groups = works_container.get("group", []) if isinstance(works_container, dict) else []
    works = []
    for group in work_groups if isinstance(work_groups, list) else []:
        summaries = group.get("work-summary", []) if isinstance(group, dict) else []
        for work in summaries if isinstance(summaries, list) else []:
            if isinstance(work, dict):
                works.append({
                    "title": ((work.get("title") or {}).get("title") or {}).get("value")
                             if isinstance(work.get("title"), dict) else None,
                    "type": work.get("type"),
                    "publication_date": work.get("publication-date"),
                    "external_ids": work.get("external-ids"),
                    "put_code": work.get("put-code"),
                    "url": (work.get("url") or {}).get("value") if isinstance(work.get("url"), dict) else None,
                    "source": "ORCID public record",
                })
    return {
        "orcid": _normalise_orcid(str((record.get("orcid-identifier") or {}).get("path") or "")) if isinstance(record.get("orcid-identifier"), dict) else None,
        "name": " ".join(x for x in [given.get("value"), family.get("value")] if x),
        "other_names": other_names,
        "biography": (person.get("biography") or {}).get("content") if isinstance(person.get("biography"), dict) else None,
        "researcher_urls": person.get("researcher-urls"),
        "employments": groups("employments"),
        "educations": groups("educations"),
        "works": works,
        "visibility_scope": "public_record_fields_only",
        "identity_status": "orcid_record_retrieved_not_independently_identity_verified",
    }


async def _fetch_orcid_public_record(orcid: str) -> tuple[dict[str, Any], str]:
    token = os.getenv("ORCID_PUBLIC_API_TOKEN")
    if not token:
        raise HTTPException(503, detail={"code": "orcid_public_api_token_not_configured"})
    url = f"https://pub.orcid.org/v3.0/{quote(_normalise_orcid(orcid), safe='')}/record"
    try:
        async with httpx.AsyncClient(
            timeout=HTTP_TIMEOUT,
            follow_redirects=False,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json",
                     "User-Agent": "ORIOM7-Researcher-Intelligence/1.0"},
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            if len(response.content) > MAX_RESPONSE_BYTES:
                raise HTTPException(502, detail={"code": "orcid_response_too_large"})
            data = response.json()
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        code = "orcid_record_not_found" if status == 404 else "orcid_provider_rejected_request"
        raise HTTPException(502 if status != 404 else 404, detail={"code": code, "provider_status": status}) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail={"code": "orcid_provider_unavailable", "failure_type": type(exc).__name__}) from exc
    if not isinstance(data, dict):
        raise HTTPException(502, detail={"code": "orcid_unexpected_response"})
    return data, url


class ResearcherRelationshipCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    researcher_review_id: str
    subject_identifier: str = Field(min_length=1, max_length=240)
    relationship_type: str = Field(pattern="^(affiliated_with|employed_by|educated_at|authored|invented|filed_patent_with|transferred_to_tto|founded|works_with|funded_by|commercialised_by)$")
    object_type: str = Field(pattern="^(institution|department|laboratory|technology_transfer_office|patent|publication|company|funding_programme|research_project|technology)$")
    object_identifier: str = Field(min_length=1, max_length=240)
    subject_label: str | None = Field(default=None, max_length=240)
    object_label: str | None = Field(default=None, max_length=240)
    source_provider: str = Field(default="user_supplied", pattern="^(user_supplied|openalex|orcid|uspto_odp|epo_ops|ror|crossref|institution|other)$")
    source_url: str | None = Field(default=None, max_length=2000)
    evidence: dict[str, Any] = Field(default_factory=dict)


class ResearcherIdentityReviewCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    openalex_author_id: str | None = Field(default=None, pattern=r"^https://openalex\.org/A[A-Za-z0-9]+$", max_length=120)
    orcid: str | None = Field(default=None, pattern=r"^(\d{4}-){3}\d{3}[\dX]$", max_length=19)
    display_name: str = Field(min_length=2, max_length=240)
    candidate_classification: str = Field(default="manual_candidate", pattern="^(unreviewed|provider_identifier_link_match|publication_identifier_overlap_only|manual_candidate)$")
    evidence: dict[str, Any] = Field(default_factory=dict)
    evidence_urls: list[str] = Field(default_factory=list, max_length=30)

    @classmethod
    def validate_identity_reference(cls, values):
        return values


class ResearcherIdentityReviewDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_status: str = Field(pattern="^(pending|needs_more_evidence|confirmed|rejected)$")
    reviewer_notes: str | None = Field(default=None, max_length=5000)
    evidence_delta: dict[str, Any] = Field(default_factory=dict)


class ResearcherIdentityReconciliationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    openalex_author_id: str = Field(pattern=r"^https://openalex\.org/A[A-Za-z0-9]+$", max_length=120)
    orcid: str = Field(pattern=r"^(\d{4}-){3}\d{3}[\dX]$", max_length=19)
    works_limit: int = Field(default=50, ge=1, le=100)


class ResearcherInventorDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=3, max_length=300)
    institution_openalex_id: str | None = Field(default=None, max_length=120)
    from_year: int | None = Field(default=None, ge=1900, le=2100)
    limit: int = Field(default=20, ge=1, le=50)


class InstitutionSpinoutDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=3, max_length=300)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    include_company_candidates: bool = False
    limit: int = Field(default=20, ge=1, le=50)


class CommercialisationDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=3, max_length=300)
    include_nih_awards: bool = True
    include_us_grants: bool = False
    include_ukri_awards: bool = True
    include_cordis_projects: bool = True
    include_uk_company_candidates: bool = False
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    applicant_types: list[str] = Field(default_factory=list, max_length=10)
    limit: int = Field(default=10, ge=1, le=50)


def _openalex_profile(record: dict[str, Any]) -> dict[str, Any]:
    authorships = record.get("authorships") if isinstance(record.get("authorships"), list) else []
    institutions = []
    authors = []
    for item in authorships:
        if not isinstance(item, dict):
            continue
        author = item.get("author")
        if isinstance(author, dict) and author.get("display_name"):
            authors.append({"name": author["display_name"], "id": author.get("id")})
        for inst in item.get("institutions", []) if isinstance(item.get("institutions"), list) else []:
            if isinstance(inst, dict) and inst.get("display_name"):
                institutions.append({"name": inst["display_name"], "id": inst.get("id"), "country_code": inst.get("country_code")})
    unique = {x.get("id") or x["name"]: x for x in institutions}
    return {
        "title": record.get("title"),
        "work_id": record.get("id"),
        "doi": record.get("doi"),
        "publication_year": record.get("publication_year"),
        "type": record.get("type"),
        "authors": authors,
        "institutions": list(unique.values()),
        "topics": record.get("topics", []),
        "cited_by_count": record.get("cited_by_count"),
        "source": "OpenAlex",
    }


def _crossref_profile(record: dict[str, Any]) -> dict[str, Any]:
    authors = record.get("author") if isinstance(record.get("author"), list) else []
    return {
        "title": (record.get("title") or [None])[0],
        "doi": record.get("DOI"),
        "published": record.get("published"),
        "publisher": record.get("publisher"),
        "type": record.get("type"),
        "authors": [{"given": a.get("given"), "family": a.get("family"), "affiliation": a.get("affiliation", [])}
                    for a in authors if isinstance(a, dict)],
        "source": "Crossref",
    }


async def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> tuple[Any, str]:
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=False,
                                     headers={"User-Agent": "ORIOM7-TechnologyIntelligence/1.0", **(headers or {})}) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            if len(response.content) > MAX_RESPONSE_BYTES:
                raise HTTPException(502, detail={"code": "technology_provider_response_too_large"})
            data = response.json()
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail={"code": "technology_provider_unavailable",
                                         "failure_type": type(exc).__name__}) from exc
    if not isinstance(data, (dict, list)):
        raise HTTPException(502, detail={"code": "technology_provider_unexpected_response"})
    return data, str(response.url)


async def _nih_awards(topic: str, limit: int) -> tuple[list[dict[str, Any]], str, dict[str, Any]]:
    url = "https://api.reporter.nih.gov/v2/projects/search"
    payload = {
        "criteria": {
            "advanced_text_search": {
                "operator": "and",
                "search_field": "projecttitle,terms,abstracttext",
                "search_text": topic,
            }
        },
        "include_fields": [
            "ApplId", "ProjectNum", "FiscalYear", "ProjectTitle", "AbstractText",
            "Organization", "PrincipalInvestigators", "AwardAmount", "ProjectStartDate",
            "ProjectEndDate", "AgencyIcFunding", "OpportunityNumber",
        ],
        "offset": 0,
        "limit": min(limit, 50),
        "sort_field": "project_start_date",
        "sort_order": "desc",
    }
    data, source_url = await _post_json(url, payload)
    rows = data.get("results", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        raise HTTPException(502, detail={"code": "nih_reporter_unexpected_response"})
    return [x for x in rows if isinstance(x, dict)], source_url, {
        "provider": "nih_reporter", "total": data.get("meta", {}).get("total") if isinstance(data.get("meta"), dict) else None,
        "records_returned": len(rows),
    }


async def _simpler_grants(topic: str, limit: int, applicant_types: list[str]) -> tuple[list[dict[str, Any]], str, dict[str, Any]]:
    api_key = os.getenv("SIMPLER_GRANTS_API_KEY")
    if not api_key:
        raise HTTPException(503, detail={"code": "simpler_grants_api_key_not_configured"})
    filters: dict[str, Any] = {"opportunity_status": {"one_of": ["posted", "forecasted"]}}
    if applicant_types:
        filters["applicant_type"] = {"one_of": applicant_types}
    payload = {
        "query": topic[:100],
        "filters": filters,
        "pagination": {
            "page_offset": 1,
            "page_size": min(limit, 50),
            "sort_order": [{"order_by": "post_date", "sort_direction": "descending"}],
        },
    }
    data, source_url = await _post_json(
        "https://api.simpler.grants.gov/v1/opportunities/search",
        payload, {"X-API-Key": api_key, "Content-Type": "application/json"},
    )
    rows = data.get("data", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        raise HTTPException(502, detail={"code": "simpler_grants_unexpected_response"})
    return [x for x in rows if isinstance(x, dict)], source_url, {
        "provider": "simpler_grants", "pagination": data.get("pagination_info") if isinstance(data, dict) else None,
    }


@router.post("/organisations/{org_id}/commercialisation-discovery", status_code=200)
async def discover_commercialisation_and_funding(
    org_id: str,
    payload: CommercialisationDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    result: dict[str, Any] = {
        "topic": payload.topic, "research_awards": [], "funding_opportunities": [],
        "ukri_research_awards": [], "eu_research_projects": [], "uk_company_candidates": [],
        "technology_transfer_pathways": [
            {"pathway": "university technology-transfer office", "status": "referral_workflow_not_integrated",
             "note": "Identify the relevant institution from publication affiliations, then verify its official TTO contact and licensing process."},
            {"pathway": "research-to-startup / spinout", "status": "candidate_pathway",
             "note": "Requires confirmation from the institution, inventors and relevant rights holders."},
            {"pathway": "industry research collaboration", "status": "candidate_pathway",
             "note": "A publication, company record or award does not establish that a collaboration opportunity is open."},
        ],
        "limitations": [],
    }

    async def audit(provider: str, query_type: str, metadata: dict[str, Any],
                    rows: list[dict[str, Any]], source_url: str) -> None:
        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6::jsonb,$7,$8)""",
                org_id, subject, provider, query_type,
                json.dumps({"topic": payload.topic, "limit": payload.limit,
                            "country_code": payload.country_code}),
                json.dumps(metadata, default=str), len(rows), source_url)

    if payload.include_nih_awards:
        try:
            rows, source_url, metadata = await _nih_awards(payload.topic, payload.limit)
            result["research_awards"] = rows
            await audit("nih_reporter", "research_award_search", metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({"provider": "nih_reporter",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    if payload.include_us_grants:
        try:
            rows, source_url, metadata = await _simpler_grants(payload.topic, payload.limit, payload.applicant_types)
            result["funding_opportunities"] = rows
            await audit("simpler_grants", "grant_opportunity_search", metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({"provider": "simpler_grants",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    if payload.include_ukri_awards:
        try:
            rows, source_url, metadata = await _ukri_gtr_search(payload.topic, "funds", payload.limit)
            result["ukri_research_awards"] = rows
            await audit("ukri_gtr_v3", "research_funding_search", metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({"provider": "ukri_gtr_v3",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    if payload.include_cordis_projects:
        try:
            rows, source_url, metadata = await _cordis_consortia(payload.topic, payload.country_code, payload.limit)
            result["eu_research_projects"] = rows
            await audit("cordis_eurio", "eu_research_project_search", metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({"provider": "cordis_eurio",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    if payload.include_uk_company_candidates:
        try:
            rows, source_url, metadata = await _companies_house_search(payload.topic, payload.limit)
            result["uk_company_candidates"] = rows
            await audit("companies_house", "uk_company_candidate_search", metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({"provider": "companies_house",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    result["counts"] = {
        "nih_research_awards": len(result["research_awards"]),
        "us_funding_opportunities": len(result["funding_opportunities"]),
        "ukri_research_awards": len(result["ukri_research_awards"]),
        "eu_research_projects": len(result["eu_research_projects"]),
        "uk_company_candidates": len(result["uk_company_candidates"]),
    }
    result["warning"] = (
        "Historical research awards and project participation are not open funding or commercial opportunities. "
        "Company-register matches are identity candidates, not verified spinouts or technology owners. Grants search "
        "results are not eligibility determinations. None of these records establishes IP ownership, chain of title, "
        "licensing authority, institutional endorsement, buyer intent or willingness to transact. Confirm current "
        "deadlines, eligibility, award terms, company identity and IP rights with the relevant official sources."
    )
    return result


async def _ukri_gtr_search(query: str, resource: str, limit: int):
    # UKRI Gateway to Research API v3 is public and does not require credentials.
    url = f"https://gtr.ukri.org/api/v3/{resource}"
    params = {"query": query, "page": 1, "size": min(limit, 100)}
    try:
        async with httpx.AsyncClient(
            timeout=HTTP_TIMEOUT, follow_redirects=False,
            headers={"User-Agent": "ORIOM7-TechnologyIntelligence/1.0", "Accept": "application/json"},
        ) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            if len(response.content) > MAX_RESPONSE_BYTES:
                raise HTTPException(502, detail={"code": "ukri_gtr_response_too_large"})
            data = response.json()
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail={"code": "ukri_gtr_unavailable",
                                         "failure_type": type(exc).__name__}) from exc
    if not isinstance(data, (dict, list)):
        raise HTTPException(502, detail={"code": "ukri_gtr_unexpected_response"})
    # Preserve source fields, but standardise list extraction across v3 resource envelopes.
    rows = []
    if isinstance(data, list):
        rows = data
    else:
        for key in ("items", "results", "awards", "outcomes", "organisations", "persons", "data"):
            value = data.get(key)
            if isinstance(value, list):
                rows = value
                break
        if not rows and any(k in data for k in ("id", "identifier", "title", "name")):
            rows = [data]
    return [row for row in rows if isinstance(row, dict)][:limit], str(response.url), {
        "provider": "ukri_gtr_v3",
        "resource": resource,
        "records_returned": len(rows),
        "response_keys": list(data.keys())[:30] if isinstance(data, dict) else [],
    }


async def _companies_house_search(query: str, limit: int):
    api_key = os.getenv("COMPANIES_HOUSE_API_KEY")
    if not api_key:
        raise HTTPException(503, detail={"code": "companies_house_api_key_not_configured"})
    url = "https://api.company-information.service.gov.uk/advanced-search/companies"
    try:
        async with httpx.AsyncClient(
            timeout=HTTP_TIMEOUT, follow_redirects=False,
            auth=(api_key, ""),
            headers={"User-Agent": "ORIOM7-CompanyIntelligence/1.0"},
        ) as client:
            response = await client.get(url, params={"search": query, "size": min(limit, 50), "start_index": 0})
            response.raise_for_status()
            if len(response.content) > MAX_RESPONSE_BYTES:
                raise HTTPException(502, detail={"code": "companies_house_response_too_large"})
            data = response.json()
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail={"code": "companies_house_unavailable",
                                         "failure_type": type(exc).__name__}) from exc
    items = data.get("items", []) if isinstance(data, dict) else []
    if not isinstance(items, list):
        raise HTTPException(502, detail={"code": "companies_house_unexpected_response"})
    records = []
    for item in items:
        if not isinstance(item, dict):
            continue
        records.append({
            "company_number": item.get("company_number"),
            "company_name": item.get("company_name"),
            "company_status": item.get("company_status"),
            "company_type": item.get("company_type"),
            "date_of_creation": item.get("date_of_creation"),
            "registered_office_address": item.get("registered_office_address"),
            "sic_codes": item.get("sic_codes", []),
            "links": item.get("links", {}),
            "source": "UK Companies House",
            "evidence_status": "registry_identity_candidate_not_verified_spinout",
        })
    return records, str(response.url), {
        "provider": "companies_house", "total_results": data.get("total_results") if isinstance(data, dict) else None,
        "records_returned": len(records),
    }


async def _cordis_consortia(topic: str, country_code: str | None, limit: int):
    # EURIO predicates and classes follow the European Commission's CORDIS SPARQL guide.
    # Restrict query size and never issue federated SERVICE queries.
    escaped = json.dumps(topic)
    country_filter = ""
    if country_code:
        country_filter = f"""
          ?organisation eurio:hasSite ?site .
          ?site eurio:hasAddress ?address .
          ?address eurio:addressCountry {json.dumps(country_code.upper())} .
        """
    query = f"""
      PREFIX eurio: <http://data.europa.eu/s66#>
      SELECT DISTINCT ?project_title ?project_id ?organisation_name
      WHERE {{
        ?project a eurio:Project ;
                 eurio:title ?project_title ;
                 eurio:identifier ?project_id ;
                 eurio:hasInvolvedParty ?participant .
        ?participant eurio:isRoleOf ?organisation .
        ?organisation eurio:legalName ?organisation_name .
        {country_filter}
        FILTER(CONTAINS(LCASE(STR(?project_title)), LCASE({escaped})))
      }}
      ORDER BY LCASE(STR(?project_title))
      LIMIT {min(limit, 50)}
    """
    url = "https://cordis.europa.eu/datalab/sparql"
    try:
        async with httpx.AsyncClient(
            timeout=HTTP_TIMEOUT, follow_redirects=False,
            headers={"User-Agent": "ORIOM7-TechnologyIntelligence/1.0",
                     "Accept": "application/sparql-results+json"}
        ) as client:
            response = await client.post(url, data={"query": query})
            response.raise_for_status()
            if len(response.content) > MAX_RESPONSE_BYTES:
                raise HTTPException(502, detail={"code": "cordis_response_too_large"})
            data = response.json()
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail={"code": "cordis_endpoint_unavailable",
                                         "failure_type": type(exc).__name__}) from exc
    bindings = data.get("results", {}).get("bindings", []) if isinstance(data, dict) else []
    if not isinstance(bindings, list):
        raise HTTPException(502, detail={"code": "cordis_unexpected_response"})
    rows = []
    for item in bindings:
        if not isinstance(item, dict):
            continue
        def value(key):
            node = item.get(key)
            return node.get("value") if isinstance(node, dict) else None
        rows.append({
            "project_title": value("project_title"),
            "project_identifier": value("project_id"),
            "participant_organisation": value("organisation_name"),
            "source": "CORDIS EURIO Knowledge Graph",
            "evidence_status": "recorded_project_participation_not_spinout_or_current_partnership",
        })
    return rows, url, {"provider": "cordis_eurio", "records_returned": len(rows)}


@router.post("/organisations/{org_id}/institution-network-discovery", status_code=200)
async def discover_institution_network(
    org_id: str,
    payload: InstitutionNetworkDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Discover research institutions from OpenAlex; TTO and spinout links remain unverified."""
    pool = await _member(request, org_id, subject, True)
    params: dict[str, str] = {"search": payload.query, "per_page": str(min(payload.limit, 100))}
    if payload.country_code:
        params["filter"] = f"country_code:{payload.country_code.lower()}"
    api_key = os.getenv("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key
    mailto = os.getenv("ORIOM7_OPENALEX_MAILTO")
    if mailto:
        params["mailto"] = mailto
    data, source_url = await _get_json("https://api.openalex.org/institutions", params)
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise HTTPException(502, detail={"code": "openalex_institutions_unexpected_response"})
    institutions = []
    for row in data["results"]:
        if not isinstance(row, dict):
            continue
        institutions.append({
            "openalex_id": row.get("id"),
            "name": row.get("display_name"),
            "ror": row.get("ror"),
            "country_code": row.get("country_code"),
            "type": row.get("type"),
            "homepage_url": row.get("homepage_url"),
            "image_url": row.get("image_url"),
            "works_count": row.get("works_count"),
            "cited_by_count": row.get("cited_by_count"),
            "lineage": row.get("lineage", []),
            "source": "OpenAlex",
            "evidence_status": "institution_record_not_tto_verification",
        })
    metadata = {"provider": "openalex", "total": data.get("meta", {}).get("count")
                if isinstance(data.get("meta"), dict) else None, "records_returned": len(institutions)}
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'openalex','institution_search',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id, subject, json.dumps({"query": payload.query, "country_code": payload.country_code,
                                         "limit": payload.limit}),
            json.dumps(metadata), len(institutions), source_url,
        )
    return {
        "query": payload.query,
        "institutions": institutions,
        "count": len(institutions),
        "source_url": source_url,
        "commercialisation_follow_up": {
            "recommended_action": "Verify each institution's official technology-transfer office, licensing policy and contact details on its own website.",
            "status": "not_integrated",
            "warning": "An institution record or publication affiliation does not establish a technology-transfer office, licensing availability, IP ownership, spinout relationship or willingness to partner.",
        },
    }


@router.post("/organisations/{org_id}/research-consortium-discovery", status_code=200)
async def discover_research_consortia(
    org_id: str,
    payload: ConsortiumDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Find EU-funded research projects and participating organisations via CORDIS EURIO."""
    pool = await _member(request, org_id, subject, True)
    result = {"topic": payload.topic, "projects": [], "limitations": []}
    try:
        rows, source_url, metadata = await _cordis_consortia(
            payload.topic, payload.country_code, payload.limit
        )
        result["projects"] = rows
        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,'cordis_eurio','research_consortium_search',$3::jsonb,$4::jsonb,$5,$6)""",
                org_id, subject, json.dumps({"topic": payload.topic, "country_code": payload.country_code,
                                             "limit": payload.limit}),
                json.dumps(metadata), len(rows), source_url,
            )
    except HTTPException as exc:
        result["limitations"].append({
            "provider": "cordis_eurio",
            "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
        })
    result["counts"] = {"projects": len(result["projects"])}
    result["interpretation_warning"] = (
        "CORDIS project participation is historical or source-recorded consortium evidence. It does not establish "
        "that a participant is a spinout, currently active, seeking investment, offering a licence, or open to a "
        "new partnership. Verify current legal identity, status, IP ownership and commercialisation authority."
    )
    return result


@router.post("/organisations/{org_id}/company-registry-discovery", status_code=200)
async def discover_company_registry_records(
    org_id: str,
    payload: CompanyRegistryDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Search official UK company register records; do not infer spinout status."""
    pool = await _member(request, org_id, subject, True)
    try:
        rows, source_url, metadata = await _companies_house_search(payload.company_query, payload.limit)
        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,'companies_house','company_registry_search',$3::jsonb,$4::jsonb,$5,$6)""",
                org_id, subject, json.dumps({"company_query": payload.company_query, "limit": payload.limit}),
                json.dumps(metadata), len(rows), source_url,
            )
        return {
            "company_query": payload.company_query,
            "companies": rows,
            "count": len(rows),
            "source_url": source_url,
            "warning": (
                "Companies House records establish register-reported company details, not a university spinout "
                "relationship, beneficial ownership, IP ownership, trading activity, investment readiness or "
                "licensing rights. Verify the company number, filings, persons with significant control, institution "
                "confirmation and IP chain of title before making a match."
            ),
        }
    except HTTPException as exc:
        return {
            "company_query": payload.company_query,
            "companies": [],
            "count": 0,
            "limitations": [{"provider": "companies_house",
                             "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"}],
        }


@router.post("/organisations/{org_id}/ukri-research-discovery", status_code=200)
async def discover_ukri_research(
    org_id: str,
    payload: UkriResearchDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Search UKRI-funded research awards, outcomes, organisations or people."""
    pool = await _member(request, org_id, subject, True)
    try:
        rows, source_url, metadata = await _ukri_gtr_search(
            payload.query, payload.resource, payload.limit
        )
        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,'ukri_gtr_v3','research_innovation_search',$3::jsonb,$4::jsonb,$5,$6)""",
                org_id, subject, json.dumps({"query": payload.query, "resource": payload.resource,
                                             "limit": payload.limit}),
                json.dumps(metadata), len(rows), source_url,
            )
        return {
            "query": payload.query,
            "resource": payload.resource,
            "records": rows,
            "count": len(rows),
            "source_url": source_url,
            "warning": (
                "UKRI Gateway to Research records describe publicly funded research and reported outcomes. "
                "They do not by themselves establish current commercialisation status, spinout ownership, "
                "licensing availability, IP chain of title, or that a listed person or organisation is seeking "
                "investment or a corporate partner."
            ),
        }
    except HTTPException as exc:
        return {
            "query": payload.query, "resource": payload.resource, "records": [], "count": 0,
            "limitations": [{"provider": "ukri_gtr_v3",
                             "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"}],
        }



@router.post("/organisations/{org_id}/corporate-demand", status_code=201)
async def create_corporate_demand_profile(
    org_id: str,
    payload: CorporateDemandCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Record corporate technology demand or strategic capital appetite with provenance."""
    pool = await _member(request, org_id, subject, True)
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    keywords = list(dict.fromkeys(x.strip().lower() for x in payload.technology_keywords if x.strip()))
    models = list(dict.fromkeys(x.strip().lower() for x in payload.collaboration_models if x.strip()))
    if any(len(x) > 80 for x in keywords + models):
        raise HTTPException(422, detail={"code": "demand_tag_too_long"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_corporate_demand_profiles
               (org_id,created_by,demand_type,organisation_name,description,sector,technology_keywords,
                geography,collaboration_models,budget_band,investment_stage,source_url,evidence_status,metadata)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14::jsonb)
               RETURNING demand_id::text,created_at,status,evidence_status""",
            org_id, subject, payload.demand_type, payload.organisation_name, payload.description,
            payload.sector, keywords, payload.geography, models, payload.budget_band,
            payload.investment_stage, payload.source_url, payload.evidence_status, json.dumps(payload.metadata),
        )
    return {"demand_id": row["demand_id"], "created_at": row["created_at"], "status": row["status"],
            "evidence_status": row["evidence_status"],
            "note": "Demand profile recorded as a candidate. It does not establish an active mandate, available capital or willingness to transact."}


@router.get("/organisations/{org_id}/corporate-demand")
async def list_corporate_demand_profiles(
    org_id: str,
    request: Request,
    demand_type: str | None = Query(default=None, pattern="^(corporate_r_and_d|technology_acquisition|industrial_buyer|corporate_venture_capital|strategic_investor)$"),
    status: str | None = Query(default=None, pattern="^(candidate|under_review|active|paused|closed)$"),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT demand_id::text,demand_type,organisation_name,description,sector,technology_keywords,
                      geography,collaboration_models,budget_band,investment_stage,source_url,evidence_status,
                      status,metadata,created_at,updated_at
               FROM oriom7_corporate_demand_profiles
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR demand_type=$2)
                 AND ($3::text IS NULL OR status=$3)
                 AND ($4::text IS NULL OR EXISTS
                      (SELECT 1 FROM unnest(technology_keywords) AS k WHERE k LIKE '%'||lower($4)||'%')
                      OR lower(organisation_name) LIKE '%'||lower($4)||'%'
                      OR lower(description) LIKE '%'||lower($4)||'%')
               ORDER BY updated_at DESC LIMIT $5 OFFSET $6""",
            org_id, demand_type, status, keyword, limit, offset,
        )
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_corporate_demand_profiles
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR demand_type=$2)
                 AND ($3::text IS NULL OR status=$3)
                 AND ($4::text IS NULL OR EXISTS
                      (SELECT 1 FROM unnest(technology_keywords) AS k WHERE k LIKE '%'||lower($4)||'%')
                      OR lower(organisation_name) LIKE '%'||lower($4)||'%'
                      OR lower(description) LIKE '%'||lower($4)||'%')""",
            org_id, demand_type, status, keyword,
        )
    return {"demand_profiles": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.get("/organisations/{org_id}/candidate-matches")
async def find_candidate_technology_matches(
    org_id: str,
    request: Request,
    opportunity_id: str | None = Query(default=None),
    demand_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    subject: str = Depends(authenticated_subject),
):
    """Deterministic explainable matching; returns candidates, never certified recommendations."""
    pool = await _member(request, org_id, subject, False)
    if not opportunity_id and not demand_id:
        raise HTTPException(422, detail={"code": "opportunity_id_or_demand_id_required"})
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT o.opportunity_id::text,o.title,o.opportunity_type,o.sector AS opportunity_sector,
                      o.geography AS opportunity_geography,o.technology_keywords AS opportunity_keywords,
                      o.evidence_status AS opportunity_evidence,d.demand_id::text,d.organisation_name,
                      d.demand_type,d.sector AS demand_sector,d.geography AS demand_geography,
                      d.technology_keywords AS demand_keywords,d.evidence_status AS demand_evidence,
                      d.status AS demand_status,
                      (SELECT array_agg(k ORDER BY k) FROM unnest(o.technology_keywords) k
                       WHERE lower(k)=ANY(SELECT lower(x) FROM unnest(d.technology_keywords) x)) AS shared_keywords
               FROM oriom7_technology_opportunities o
               JOIN oriom7_corporate_demand_profiles d ON d.org_id=o.org_id
               WHERE o.org_id=$1::uuid
                 AND o.workflow_status NOT IN ('closed','withdrawn')
                 AND d.status IN ('candidate','under_review','active')
                 AND ($2::uuid IS NULL OR o.opportunity_id=$2::uuid)
                 AND ($3::uuid IS NULL OR d.demand_id=$3::uuid)
               ORDER BY o.updated_at DESC,d.updated_at DESC LIMIT $4""",
            org_id, opportunity_id, demand_id, limit,
        )
    matches = []
    for row in rows:
        shared = row["shared_keywords"] or []
        sector_match = bool(row["opportunity_sector"] and row["demand_sector"]
                            and row["opportunity_sector"].strip().casefold() == row["demand_sector"].strip().casefold())
        geography_match = bool(row["opportunity_geography"] and row["demand_geography"]
                               and row["opportunity_geography"].strip().casefold() == row["demand_geography"].strip().casefold())
        score = min(70, len(shared) * 15) + (20 if sector_match else 0) + (10 if geography_match else 0)
        reasons = []
        if shared: reasons.append({"factor": "shared_technology_keywords", "keywords": shared, "points": min(70, len(shared) * 15)})
        if sector_match: reasons.append({"factor": "sector_match", "points": 20})
        if geography_match: reasons.append({"factor": "geography_match", "points": 10})
        matches.append({
            "opportunity": {"id": row["opportunity_id"], "title": row["title"], "type": row["opportunity_type"],
                            "evidence_status": row["opportunity_evidence"]},
            "demand_profile": {"id": row["demand_id"], "organisation_name": row["organisation_name"],
                               "type": row["demand_type"], "evidence_status": row["demand_evidence"],
                               "status": row["demand_status"]},
            "candidate_score": score, "score_basis": reasons,
            "verification_required": True,
        })
    matches.sort(key=lambda item: item["candidate_score"], reverse=True)
    return {"matches": matches, "count": len(matches),
            "scoring": {"technology_keyword_overlap": "15 points per shared keyword, capped at 70",
                        "exact_sector_match": 20, "exact_geography_match": 10, "maximum": 100},
            "limitations": ["Scores are deterministic screening signals, not AI judgement or a recommendation.",
                            "No rights ownership, licensing authority, investment mandate, available capital or willingness to transact is verified.",
                            "Profiles are matched only within this organisation tenant."]}




@router.post("/organisations/{org_id}/ip-assets", status_code=201)
async def create_ip_asset(
    org_id: str, payload: IPAssetCreateRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    if payload.expiry_date and payload.filing_date and payload.expiry_date < payload.filing_date:
        raise HTTPException(422, detail={"code": "expiry_date_precedes_filing_date"})
    if payload.grant_date and payload.filing_date and payload.grant_date < payload.filing_date:
        raise HTTPException(422, detail={"code": "grant_date_precedes_filing_date"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_ip_assets
               (org_id,created_by,asset_type,title,jurisdiction,application_number,publication_number,
                registration_number,filing_date,publication_date,grant_date,expiry_date,recorded_owner,
                inventor_names,technology_keywords,source_url,legal_status,ownership_status,notes,metadata)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20::jsonb)
               RETURNING ip_asset_id::text,asset_type,title,legal_status,ownership_status,created_at""",
            org_id, subject, payload.asset_type, payload.title, payload.jurisdiction,
            payload.application_number, payload.publication_number, payload.registration_number,
            payload.filing_date, payload.publication_date, payload.grant_date, payload.expiry_date,
            payload.recorded_owner, payload.inventor_names, payload.technology_keywords,
            payload.source_url, payload.legal_status, payload.ownership_status, payload.notes,
            json.dumps(payload.metadata))
    return {**dict(row), "note": "IP asset record created. Register data and ownership have not been independently verified."}


@router.get("/organisations/{org_id}/ip-assets")
async def list_ip_assets(
    org_id: str, request: Request,
    asset_type: str | None = Query(default=None, pattern="^(patent_application|granted_patent|trademark|design|copyright|trade_secret|software|know_how|other)$"),
    legal_status: str | None = Query(default=None, pattern="^(unverified|pending|granted|expired|lapsed|withdrawn|disputed|not_applicable)$"),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    expiring_within_days: int | None = Query(default=None, ge=0, le=3650),
    limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT ip_asset_id::text,asset_type,title,jurisdiction,application_number,publication_number,
                      registration_number,filing_date,publication_date,grant_date,expiry_date,recorded_owner,
                      inventor_names,technology_keywords,source_url,legal_status,ownership_status,notes,metadata,
                      created_at,updated_at
               FROM oriom7_ip_assets
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR asset_type=$2)
                 AND ($3::text IS NULL OR legal_status=$3)
                 AND ($4::text IS NULL OR lower(title) LIKE '%'||lower($4)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($4)||'%')
                      OR lower(coalesce(recorded_owner,'')) LIKE '%'||lower($4)||'%')
                 AND ($5::int IS NULL OR (expiry_date IS NOT NULL AND expiry_date BETWEEN CURRENT_DATE AND CURRENT_DATE+$5))
               ORDER BY expiry_date NULLS LAST,updated_at DESC LIMIT $6 OFFSET $7""",
            org_id, asset_type, legal_status, keyword, expiring_within_days, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_ip_assets
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR asset_type=$2)
                 AND ($3::text IS NULL OR legal_status=$3)
                 AND ($4::text IS NULL OR lower(title) LIKE '%'||lower($4)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($4)||'%')
                      OR lower(coalesce(recorded_owner,'')) LIKE '%'||lower($4)||'%')
                 AND ($5::int IS NULL OR (expiry_date IS NOT NULL AND expiry_date BETWEEN CURRENT_DATE AND CURRENT_DATE+$5))""",
            org_id, asset_type, legal_status, keyword, expiring_within_days)
    return {"ip_assets": [dict(x) for x in rows], "total": total, "limit": limit, "offset": offset}


@router.post("/organisations/{org_id}/ip-assets/{ip_asset_id}/valuation-scenarios", status_code=201)
async def create_ip_valuation_scenario(
    org_id: str, ip_asset_id: str, payload: IPValuationScenarioRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    # Relief-from-royalty screening model: forecast revenue is year-one revenue.
    value = 0.0
    annual_revenue = payload.forecast_revenue
    for year in range(1, payload.forecast_years + 1):
        value += (annual_revenue * payload.royalty_rate) / ((1 + payload.discount_rate) ** year)
        annual_revenue *= (1 + payload.annual_growth_rate)
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid)",
            org_id, ip_asset_id)
        if not exists:
            raise HTTPException(404, detail={"code": "ip_asset_not_found"})
        row = await conn.fetchrow(
            """INSERT INTO oriom7_ip_valuation_scenarios
               (org_id,ip_asset_id,created_by,scenario_name,currency,forecast_revenue,royalty_rate,
                forecast_years,discount_rate,annual_growth_rate,calculated_value,assumptions)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::jsonb)
               RETURNING valuation_id::text,scenario_name,currency,forecast_years,calculated_value,created_at""",
            org_id, ip_asset_id, subject, payload.scenario_name, payload.currency,
            payload.forecast_revenue, payload.royalty_rate, payload.forecast_years,
            payload.discount_rate, payload.annual_growth_rate, round(value, 2),
            json.dumps(payload.assumptions))
    return {**dict(row), "method": "relief_from_royalty_screening",
            "limitations": ["Illustrative scenario only; not an appraisal or fair-market-value opinion.",
                            "User-supplied assumptions are not independently validated.",
                            "No legal status, ownership, remaining useful life, tax, market comparables or enforceability adjustment is applied."]}


@router.get("/organisations/{org_id}/ip-assets/{ip_asset_id}/valuation-scenarios")
async def list_ip_valuation_scenarios(
    org_id: str, ip_asset_id: str, request: Request,
    limit: int = Query(default=25, ge=1, le=100),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid)",
            org_id, ip_asset_id)
        if not exists: raise HTTPException(404, detail={"code": "ip_asset_not_found"})
        rows = await conn.fetch(
            """SELECT valuation_id::text,scenario_name,currency,forecast_revenue,royalty_rate,
                      forecast_years,discount_rate,annual_growth_rate,calculated_value,assumptions,created_at
               FROM oriom7_ip_valuation_scenarios
               WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid
               ORDER BY created_at DESC LIMIT $3""", org_id, ip_asset_id, limit)
    return {"valuation_scenarios": [dict(x) for x in rows], "count": len(rows)}



@router.post("/organisations/{org_id}/technology-transfer-offices", status_code=201)
async def create_technology_transfer_office(
    org_id: str, payload: TTOCreateRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    for url in (payload.website_url, payload.tto_url, payload.contact_url):
        if url and not url.startswith(("https://", "http://")):
            raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_transfer_offices
               (org_id,created_by,institution_name,institution_type,jurisdiction,country_code,
                website_url,tto_url,contact_url,technology_focus,evidence_status,notes)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
               RETURNING tto_id::text,institution_name,institution_type,country_code,evidence_status,created_at""",
            org_id, subject, payload.institution_name, payload.institution_type, payload.jurisdiction,
            payload.country_code.upper() if payload.country_code else None, payload.website_url,
            payload.tto_url, payload.contact_url, payload.technology_focus,
            payload.evidence_status, payload.notes)
    return {**dict(row), "note": "Directory entry recorded. Contact details and institutional authority require confirmation."}


@router.get("/organisations/{org_id}/technology-transfer-offices")
async def list_technology_transfer_offices(
    org_id: str, request: Request,
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    country_code: str | None = Query(default=None, pattern="^[A-Za-z]{2}$"),
    limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT tto_id::text,institution_name,institution_type,jurisdiction,country_code,
                      website_url,tto_url,contact_url,technology_focus,evidence_status,notes,created_at
               FROM oriom7_technology_transfer_offices
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR country_code=upper($2))
                 AND ($3::text IS NULL OR lower(institution_name) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_focus) x WHERE lower(x) LIKE '%'||lower($3)||'%'))
               ORDER BY institution_name LIMIT $4 OFFSET $5""",
            org_id, country_code, keyword, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_technology_transfer_offices
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR country_code=upper($2))
                 AND ($3::text IS NULL OR lower(institution_name) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_focus) x WHERE lower(x) LIKE '%'||lower($3)||'%'))""",
            org_id, country_code, keyword)
    return {"technology_transfer_offices": [dict(x) for x in rows], "total": total, "limit": limit, "offset": offset}


@router.post("/organisations/{org_id}/technology-transfer-offices/{tto_id}/listings", status_code=201)
async def create_tto_licensing_listing(
    org_id: str, tto_id: str, payload: TTOListingCreateRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_technology_transfer_offices WHERE org_id=$1::uuid AND tto_id=$2::uuid)",
            org_id, tto_id)
        if not exists: raise HTTPException(404, detail={"code": "technology_transfer_office_not_found"})
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_transfer_listings
               (org_id,tto_id,created_by,title,summary,technology_keywords,sector,jurisdiction,
                patent_identifiers,licensing_model,availability_status,source_url,evidence_notes,
                field_of_use,target_territories,indicative_terms,institution_contact_url)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17)
               RETURNING listing_id::text,title,licensing_model,availability_status,publication_status,created_at""",
            org_id, tto_id, subject, payload.title, payload.summary, payload.technology_keywords,
            payload.sector, payload.jurisdiction, payload.patent_identifiers,
            payload.licensing_model, payload.availability_status, payload.source_url, payload.evidence_notes,
             payload.field_of_use, payload.target_territories, payload.indicative_terms, payload.institution_contact_url)
    return {**dict(row), "note": "Listing is a candidate record. Availability is not verified unless confirmed by the institution."}


@router.get("/organisations/{org_id}/technology-transfer-listings")
async def list_tto_licensing_listings(
    org_id: str, request: Request,
    availability_status: str | None = Query(default=None, pattern="^(unverified|reported_available|institution_confirmed_available|under_discussion|unavailable|withdrawn)$"),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    country_code: str | None = Query(default=None, pattern="^[A-Za-z]{2}$"),
    limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT l.listing_id::text,l.tto_id::text,t.institution_name,t.country_code,l.title,l.summary,
                      l.technology_keywords,l.sector,l.jurisdiction,l.patent_identifiers,l.licensing_model,
                      l.availability_status,l.source_url,l.evidence_notes,l.created_at,l.updated_at
               FROM oriom7_technology_transfer_listings l
               JOIN oriom7_technology_transfer_offices t ON t.tto_id=l.tto_id AND t.org_id=l.org_id
               WHERE l.org_id=$1::uuid AND ($2::text IS NULL OR l.availability_status=$2)
                 AND ($3::text IS NULL OR t.country_code=upper($3))
                 AND ($4::text IS NULL OR lower(l.title) LIKE '%'||lower($4)||'%'
                      OR lower(l.summary) LIKE '%'||lower($4)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(l.technology_keywords) x WHERE lower(x) LIKE '%'||lower($4)||'%'))
               ORDER BY l.updated_at DESC LIMIT $5 OFFSET $6""",
            org_id, availability_status, country_code, keyword, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_technology_transfer_listings l
               JOIN oriom7_technology_transfer_offices t ON t.tto_id=l.tto_id AND t.org_id=l.org_id
               WHERE l.org_id=$1::uuid AND ($2::text IS NULL OR l.availability_status=$2)
                 AND ($3::text IS NULL OR t.country_code=upper($3))
                 AND ($4::text IS NULL OR lower(l.title) LIKE '%'||lower($4)||'%'
                      OR lower(l.summary) LIKE '%'||lower($4)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(l.technology_keywords) x WHERE lower(x) LIKE '%'||lower($4)||'%'))""",
            org_id, availability_status, country_code, keyword)
    return {"listings": [dict(x) for x in rows], "total": total, "limit": limit, "offset": offset}


@router.post("/organisations/{org_id}/deal-rooms", status_code=201)
async def create_technology_deal_room(
    org_id: str, payload: DealRoomCreateRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if not payload.opportunity_id and not payload.demand_id:
        raise HTTPException(422, detail={"code": "opportunity_id_or_demand_id_required"})
    async with pool.acquire() as conn:
        if payload.opportunity_id:
            exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM oriom7_technology_opportunities WHERE org_id=$1::uuid AND opportunity_id=$2::uuid)",
                org_id, payload.opportunity_id)
            if not exists: raise HTTPException(404, detail={"code": "technology_opportunity_not_found"})
        if payload.demand_id:
            exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM oriom7_corporate_demand_profiles WHERE org_id=$1::uuid AND demand_id=$2::uuid)",
                org_id, payload.demand_id)
            if not exists: raise HTTPException(404, detail={"code": "corporate_demand_profile_not_found"})
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_deal_rooms
               (org_id,created_by,opportunity_id,demand_id,title,deal_type,counterparty_name,
                confidentiality_level,currency,headline_value)
               VALUES($1::uuid,$2,$3::uuid,$4::uuid,$5,$6,$7,$8,$9,$10)
               RETURNING deal_room_id::text,title,deal_type,status,confidentiality_level,created_at""",
            org_id, subject, payload.opportunity_id, payload.demand_id, payload.title,
            payload.deal_type, payload.counterparty_name, payload.confidentiality_level,
            payload.currency, payload.headline_value)
    return {**dict(row), "note": "Internal deal room created. No counterparty has been invited and no legal agreement has been executed."}


@router.get("/organisations/{org_id}/deal-rooms")
async def list_technology_deal_rooms(
    org_id: str, request: Request,
    status: str | None = Query(default=None, pattern="^(draft|nda_pending|diligence|term_negotiation|approval|completed|terminated)$"),
    limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT deal_room_id::text,title,deal_type,status,confidentiality_level,counterparty_name,
                      currency,headline_value,opportunity_id::text,demand_id::text,created_at,updated_at
               FROM oriom7_technology_deal_rooms
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR status=$2)
               ORDER BY updated_at DESC LIMIT $3 OFFSET $4""", org_id, status, limit, offset)
        total = await conn.fetchval(
            "SELECT count(*) FROM oriom7_technology_deal_rooms WHERE org_id=$1::uuid AND ($2::text IS NULL OR status=$2)",
            org_id, status)
    return {"deal_rooms": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.post("/organisations/{org_id}/deal-rooms/{deal_room_id}/evidence", status_code=201)
async def add_deal_room_evidence(
    org_id: str, deal_room_id: str, payload: DealEvidenceCreateRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        room = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_technology_deal_rooms WHERE org_id=$1::uuid AND deal_room_id=$2::uuid)",
            org_id, deal_room_id)
        if not room: raise HTTPException(404, detail={"code": "deal_room_not_found"})
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_deal_evidence
               (deal_room_id,added_by,evidence_type,title,source_url,storage_reference,notes)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7)
               RETURNING evidence_id::text,evidence_type,title,verification_status,created_at""",
            deal_room_id, subject, payload.evidence_type, payload.title,
            payload.source_url, payload.storage_reference, payload.notes)
    return {**dict(row), "note": "Evidence metadata recorded; any linked document and its authenticity remain unverified."}


@router.get("/organisations/{org_id}/deal-rooms/{deal_room_id}")
async def get_technology_deal_room(
    org_id: str, deal_room_id: str, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        room = await conn.fetchrow(
            """SELECT deal_room_id::text,title,deal_type,status,confidentiality_level,counterparty_name,
                      currency,headline_value,opportunity_id::text,demand_id::text,created_at,updated_at
               FROM oriom7_technology_deal_rooms WHERE org_id=$1::uuid AND deal_room_id=$2::uuid""",
            org_id, deal_room_id)
        if not room: raise HTTPException(404, detail={"code": "deal_room_not_found"})
        evidence = await conn.fetch(
            """SELECT evidence_id::text,evidence_type,title,source_url,storage_reference,
                      verification_status,notes,created_at FROM oriom7_technology_deal_evidence
               WHERE deal_room_id=$1::uuid ORDER BY created_at DESC""", deal_room_id)
        terms = await conn.fetch(
            """SELECT term_id::text,version,term_type,currency,amount,term_text,status,created_at
               FROM oriom7_technology_deal_terms WHERE deal_room_id=$1::uuid
               ORDER BY version DESC,created_at DESC""", deal_room_id)
    return {"deal_room": dict(room), "evidence": [dict(x) for x in evidence], "terms": [dict(x) for x in terms]}


@router.post("/organisations/{org_id}/deal-rooms/{deal_room_id}/terms", status_code=201)
async def add_deal_room_term(
    org_id: str, deal_room_id: str, payload: DealTermCreateRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    async with pool.acquire() as conn:
        room = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_technology_deal_rooms WHERE org_id=$1::uuid AND deal_room_id=$2::uuid)",
            org_id, deal_room_id)
        if not room: raise HTTPException(404, detail={"code": "deal_room_not_found"})
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_deal_terms
               (deal_room_id,created_by,version,term_type,currency,amount,term_text)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7)
               RETURNING term_id::text,version,term_type,currency,amount,status,created_at""",
            deal_room_id, subject, payload.version, payload.term_type, payload.currency,
            payload.amount, payload.term_text)
    return {**dict(row), "note": "Proposed term recorded for internal review; it is not an accepted or binding offer."}


@router.put("/organisations/{org_id}/deal-rooms/{deal_room_id}/status")
async def update_deal_room_status(
    org_id: str, deal_room_id: str, payload: DealRoomStatusRequest, request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """UPDATE oriom7_technology_deal_rooms SET status=$3,updated_at=now()
               WHERE org_id=$1::uuid AND deal_room_id=$2::uuid
               RETURNING deal_room_id::text,status,updated_at""",
            org_id, deal_room_id, payload.status)
    if not row: raise HTTPException(404, detail={"code": "deal_room_not_found"})
    return dict(row)


@router.post("/organisations/{org_id}/opportunities", status_code=201)
async def create_technology_opportunity(
    org_id: str,
    payload: TechnologyOpportunityCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Create a tenant-scoped candidate licensing, partnership or capital opportunity."""
    pool = await _member(request, org_id, subject, True)
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    keywords = list(dict.fromkeys(x.strip() for x in payload.technology_keywords if x.strip()))
    if any(len(x) > 80 for x in keywords):
        raise HTTPException(422, detail={"code": "technology_keyword_too_long"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_opportunities
               (org_id,created_by,opportunity_type,title,description,sector,technology_keywords,
                geography,counterparty_name,counterparty_role,source_url,evidence_status,evidence_notes,metadata)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14::jsonb)
               RETURNING opportunity_id::text,created_at,updated_at,workflow_status,evidence_status""",
            org_id, subject, payload.opportunity_type, payload.title, payload.description,
            payload.sector, keywords, payload.geography, payload.counterparty_name,
            payload.counterparty_role, payload.source_url, payload.evidence_status,
            payload.evidence_notes, json.dumps(payload.metadata),
        )
    return {"opportunity_id": row["opportunity_id"], "created_at": row["created_at"],
            "updated_at": row["updated_at"], "workflow_status": row["workflow_status"],
            "evidence_status": row["evidence_status"],
            "note": "Candidate record created. Submission does not verify the counterparty, rights, funding or commercial availability."}


@router.get("/organisations/{org_id}/opportunities")
async def list_technology_opportunities(
    org_id: str,
    request: Request,
    opportunity_type: str | None = Query(default=None, pattern="^(licensing|research_partnership|corporate_r_and_d_need|spinout|investment|acquisition)$"),
    workflow_status: str | None = Query(default=None, pattern="^(candidate|under_review|qualified|in_discussion|closed|withdrawn)$"),
    sector: str | None = Query(default=None, max_length=120),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT opportunity_id::text,opportunity_type,title,description,sector,technology_keywords,
                      geography,counterparty_name,counterparty_role,source_url,evidence_status,workflow_status,
                      evidence_notes,metadata,created_at,updated_at
               FROM oriom7_technology_opportunities
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR opportunity_type=$2)
                 AND ($3::text IS NULL OR workflow_status=$3)
                 AND ($4::text IS NULL OR lower(coalesce(sector,''))=lower($4))
                 AND ($5::text IS NULL OR EXISTS
                      (SELECT 1 FROM unnest(technology_keywords) AS k WHERE lower(k) LIKE '%'||lower($5)||'%')
                      OR lower(title) LIKE '%'||lower($5)||'%' OR lower(description) LIKE '%'||lower($5)||'%')
               ORDER BY updated_at DESC LIMIT $6 OFFSET $7""",
            org_id, opportunity_type, workflow_status, sector, keyword, limit, offset,
        )
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_technology_opportunities
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR opportunity_type=$2)
                 AND ($3::text IS NULL OR workflow_status=$3)
                 AND ($4::text IS NULL OR lower(coalesce(sector,''))=lower($4))
                 AND ($5::text IS NULL OR EXISTS
                      (SELECT 1 FROM unnest(technology_keywords) AS k WHERE lower(k) LIKE '%'||lower($5)||'%')
                      OR lower(title) LIKE '%'||lower($5)||'%' OR lower(description) LIKE '%'||lower($5)||'%')""",
            org_id, opportunity_type, workflow_status, sector, keyword,
        )
    return {"opportunities": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.put("/organisations/{org_id}/opportunities/{opportunity_id}", status_code=200)
async def update_technology_opportunity_status(
    org_id: str,
    opportunity_id: str,
    payload: TechnologyOpportunityStatusRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """UPDATE oriom7_technology_opportunities
               SET workflow_status=$3,
                   evidence_status=coalesce($4,evidence_status),
                   evidence_notes=coalesce($5,evidence_notes),
                   updated_at=now()
               WHERE org_id=$1::uuid AND opportunity_id=$2::uuid
               RETURNING opportunity_id::text,workflow_status,evidence_status,updated_at""",
            org_id, opportunity_id, payload.workflow_status, payload.evidence_status, payload.evidence_notes,
        )
    if not row:
        raise HTTPException(404, detail={"code": "technology_opportunity_not_found"})
    return dict(row)


@router.get("/providers")
async def technology_providers():
    return {
        "providers": [
            {"id": "openalex", "status": "live_adapter", "coverage": "Scholarly works, authors, institutions and topics"},
            {"id": "crossref", "status": "live_adapter", "coverage": "DOI metadata, publication and publisher records"},
            {"id": "uspto_odp", "status": "live_adapter", "coverage": "US patent application discovery; requires USPTO_ODP_API_KEY"},
            {"id": "epo_ops", "status": "catalogued_adapter_pending", "coverage": "International patent family and legal-event data"},
            {"id": "ukri_gtr_v3", "status": "live_adapter", "coverage": "UKRI-funded research awards, outcomes, organisations and people; public API, no key required"},
            {"id": "companies_house", "status": "live_adapter_requires_key", "coverage": "UK company register advanced search; requires COMPANIES_HOUSE_API_KEY"},
            {"id": "cordis_eurio", "status": "adapter_operational_status_unverified", "coverage": "EU-funded project and consortium participant discovery via public EURIO SPARQL endpoint"},
            {"id": "nih_reporter", "status": "live_adapter", "coverage": "US NIH and participating federal research awards; historical funded-project records"},
            {"id": "simpler_grants", "status": "live_adapter_requires_key", "coverage": "US federal grant opportunity search; requires SIMPLER_GRANTS_API_KEY"},
            {"id": "gleif", "status": "separate_live_adapter", "coverage": "Legal entity reference data; no automatic institution-to-company identity match"},
        ],
        "status_note": "Results are source-backed discovery candidates. Cross-source identity, ownership and commercial relationships are not automatically verified.",
    }


@router.post("/organisations/{org_id}/discover", status_code=200)
async def discover_technology(
    org_id: str,
    payload: TechnologyDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    limit = payload.limit_per_source
    results: dict[str, Any] = {"topic": payload.topic, "publications": [], "research_institutions": [],
                               "patent_applications": [], "limitations": []}

    for provider in ("openalex", "crossref"):
        query = PublicDataQuery(provider=provider, query_type="works_search",
                                query_text=payload.topic, limit=limit)
        try:
            rows, source_url, metadata = await _execute(query)
            if provider == "openalex":
                profiles = [_openalex_profile(x) for x in rows if isinstance(x, dict)]
                results["publications"].extend(profiles)
                for profile in profiles:
                    results["research_institutions"].extend(profile["institutions"])
            else:
                results["publications"].extend(_crossref_profile(x) for x in rows if isinstance(x, dict))
            safe = {"query_text": payload.topic, "limit": limit}
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO oriom7_public_data_queries
                       (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                       VALUES($1::uuid,$2,$3,'works_search',$4::jsonb,$5::jsonb,$6,$7)""",
                    org_id, subject, provider, json.dumps(safe), json.dumps(metadata, default=str),
                    len(rows), source_url,
                )
        except HTTPException as exc:
            results["limitations"].append({"provider": provider, "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    # Deduplicate institutions by stable OpenAlex ID where available; names remain candidates, not resolved identities.
    unique_institutions = {}
    for institution in results["research_institutions"]:
        key = institution.get("id") or institution.get("name")
        if key:
            unique_institutions[key] = institution
    results["research_institutions"] = list(unique_institutions.values())

    if payload.patent_query:
        try:
            patents, source_url = await _search_uspto(payload.patent_query, 0, limit)
            await _audit_patent_query(pool, org_id, subject, "technology_patent_discovery",
                                      {"query": payload.patent_query, "limit": limit}, patents, source_url)
            results["patent_applications"] = patents.get("patentFileWrapperDataBag", []) if isinstance(patents, dict) else patents
            results["patent_source_url"] = source_url
        except HTTPException as exc:
            results["limitations"].append({"provider": "uspto_odp",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})
    else:
        results["limitations"].append({"provider": "uspto_odp", "note": "Patent discovery skipped because patent_query was not supplied."})

    results["counts"] = {
        "publications": len(results["publications"]),
        "research_institutions": len(results["research_institutions"]),
        "patent_applications": len(results["patent_applications"]),
    }
    results["interpretation_warning"] = (
        "Publication authorship and affiliation metadata do not establish current employment, IP ownership, "
        "technology licensing availability or institutional endorsement. Patent application search results do not "
        "establish grant, validity, enforceability, current ownership or freedom to operate. Cross-source matches "
        "are discovery candidates requiring independent verification."
    )
    return results


@router.post("/organisations/{org_id}/readiness-projects", status_code=201)
async def create_technology_readiness_project(
    org_id: str,
    payload: TechnologyReadinessProjectCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_technology_readiness_projects
               (org_id,created_by,title,description,technology_keywords,sector,originating_institution,
                lead_company,jurisdiction,target_market,technology_readiness_level,market_readiness_level,
                development_stage,evidence_status,workflow_status,evidence_notes,metadata)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17::jsonb)
               RETURNING project_id::text,title,technology_readiness_level,market_readiness_level,
                         development_stage,evidence_status,workflow_status,created_at""",
            org_id, subject, payload.title, payload.description, payload.technology_keywords,
            payload.sector, payload.originating_institution, payload.lead_company, payload.jurisdiction,
            payload.target_market, payload.technology_readiness_level, payload.market_readiness_level,
            payload.development_stage, payload.evidence_status, payload.workflow_status,
            payload.evidence_notes, json.dumps(payload.metadata))
    return {**dict(row), "warning": "TRL and market-readiness levels are user-entered assessments, not independently certified ratings."}


@router.get("/organisations/{org_id}/readiness-projects")
async def list_technology_readiness_projects(
    org_id: str,
    request: Request,
    workflow_status: str | None = Query(default=None, pattern="^(candidate|assessment|development|partner_search|commercialisation|paused|completed|withdrawn)$"),
    sector: str | None = Query(default=None, max_length=120),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    minimum_trl: int | None = Query(default=None, ge=1, le=9),
    maximum_trl: int | None = Query(default=None, ge=1, le=9),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    if minimum_trl is not None and maximum_trl is not None and minimum_trl > maximum_trl:
        raise HTTPException(422, detail={"code": "minimum_trl_exceeds_maximum_trl"})
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT project_id::text,title,description,technology_keywords,sector,originating_institution,
                      lead_company,jurisdiction,target_market,technology_readiness_level,market_readiness_level,
                      development_stage,evidence_status,workflow_status,evidence_notes,metadata,created_at,updated_at
               FROM oriom7_technology_readiness_projects
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR workflow_status=$2)
                 AND ($3::text IS NULL OR lower(coalesce(sector,''))=lower($3))
                 AND ($4::int IS NULL OR technology_readiness_level >= $4)
                 AND ($5::int IS NULL OR technology_readiness_level <= $5)
                 AND ($6::text IS NULL OR lower(title) LIKE '%'||lower($6)||'%'
                      OR lower(description) LIKE '%'||lower($6)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($6)||'%'))
               ORDER BY updated_at DESC LIMIT $7 OFFSET $8""",
            org_id, workflow_status, sector, minimum_trl, maximum_trl, keyword, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_technology_readiness_projects
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR workflow_status=$2)
                 AND ($3::text IS NULL OR lower(coalesce(sector,''))=lower($3))
                 AND ($4::int IS NULL OR technology_readiness_level >= $4)
                 AND ($5::int IS NULL OR technology_readiness_level <= $5)
                 AND ($6::text IS NULL OR lower(title) LIKE '%'||lower($6)||'%'
                      OR lower(description) LIKE '%'||lower($6)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($6)||'%'))""",
            org_id, workflow_status, sector, minimum_trl, maximum_trl, keyword)
    return {"projects": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.post("/organisations/{org_id}/readiness-projects/{project_id}/assessments", status_code=201)
async def record_technology_readiness_assessment(
    org_id: str,
    project_id: str,
    payload: TechnologyReadinessAssessmentRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if payload.evidence_url and not payload.evidence_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "evidence_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        async with conn.transaction():
            exists = await conn.fetchval(
                """SELECT EXISTS(SELECT 1 FROM oriom7_technology_readiness_projects
                   WHERE org_id=$1::uuid AND project_id=$2::uuid)""", org_id, project_id)
            if not exists:
                raise HTTPException(404, detail={"code": "readiness_project_not_found"})
            row = await conn.fetchrow(
                """INSERT INTO oriom7_technology_readiness_assessments
                   (org_id,project_id,created_by,technology_readiness_level,market_readiness_level,
                    development_stage,evidence_status,rationale,evidence_url)
                   VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9)
                   RETURNING assessment_id::text,project_id::text,technology_readiness_level,
                             market_readiness_level,development_stage,evidence_status,rationale,evidence_url,created_at""",
                org_id, project_id, subject, payload.technology_readiness_level,
                payload.market_readiness_level, payload.development_stage,
                payload.evidence_status, payload.rationale, payload.evidence_url)
            await conn.execute(
                """UPDATE oriom7_technology_readiness_projects
                   SET technology_readiness_level=$3,market_readiness_level=$4,development_stage=$5,
                       evidence_status=$6,updated_at=now()
                   WHERE org_id=$1::uuid AND project_id=$2::uuid""",
                org_id, project_id, payload.technology_readiness_level,
                payload.market_readiness_level, payload.development_stage, payload.evidence_status)
    return {**dict(row), "warning": "Assessment history is append-only through this API. Evidence status reflects the submitter's classification, not independent certification."}


@router.get("/organisations/{org_id}/readiness-projects/{project_id}/assessments")
async def list_technology_readiness_assessments(
    org_id: str,
    project_id: str,
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_technology_readiness_projects WHERE org_id=$1::uuid AND project_id=$2::uuid)",
            org_id, project_id)
        if not exists:
            raise HTTPException(404, detail={"code": "readiness_project_not_found"})
        rows = await conn.fetch(
            """SELECT assessment_id::text,technology_readiness_level,market_readiness_level,
                      development_stage,evidence_status,rationale,evidence_url,created_at
               FROM oriom7_technology_readiness_assessments
               WHERE org_id=$1::uuid AND project_id=$2::uuid
               ORDER BY created_at DESC LIMIT $3 OFFSET $4""", org_id, project_id, limit, offset)
        total = await conn.fetchval(
            "SELECT count(*) FROM oriom7_technology_readiness_assessments WHERE org_id=$1::uuid AND project_id=$2::uuid",
            org_id, project_id)
    return {"assessments": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}





def _acquisition_weighted_score(payload: TechnologyAcquisitionScreenRequest) -> float:
    weights = {
        "strategic_fit": 20, "technology_maturity": 10, "ip_position": 20,
        "market_potential": 15, "commercial_evidence": 10, "team_and_execution": 10,
        "regulatory_and_compliance": 10, "integration_feasibility": 5,
    }
    return round(sum(getattr(payload, key) * weight / 5 for key, weight in weights.items()), 2)


@router.post("/organisations/{org_id}/acquisition-screens", status_code=201)
async def create_technology_acquisition_screen(
    org_id: str,
    payload: TechnologyAcquisitionScreenRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if not any((payload.opportunity_id, payload.demand_id, payload.deal_room_id, payload.ip_asset_id)):
        raise HTTPException(422, detail={"code": "acquisition_screen_requires_linked_record"})
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    # Transparent weighted screening rubric; inputs are analyst-entered 0-5 ratings.
    weights = {
        "strategic_fit": 20, "technology_maturity": 10, "ip_position": 20,
        "market_potential": 15, "commercial_evidence": 10, "team_and_execution": 10,
        "regulatory_and_compliance": 10, "integration_feasibility": 5,
    }
    weighted_score = _acquisition_weighted_score(payload)
    async with pool.acquire() as conn:
        async with conn.transaction():
            if payload.opportunity_id:
                ok = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM oriom7_technology_opportunities WHERE org_id=$1::uuid AND opportunity_id=$2::uuid)",
                    org_id, payload.opportunity_id)
                if not ok: raise HTTPException(404, detail={"code": "linked_opportunity_not_found"})
            if payload.demand_id:
                ok = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM oriom7_corporate_demand_profiles WHERE org_id=$1::uuid AND demand_id=$2::uuid)",
                    org_id, payload.demand_id)
                if not ok: raise HTTPException(404, detail={"code": "linked_demand_not_found"})
            if payload.deal_room_id:
                ok = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM oriom7_technology_deal_rooms WHERE org_id=$1::uuid AND deal_room_id=$2::uuid)",
                    org_id, payload.deal_room_id)
                if not ok: raise HTTPException(404, detail={"code": "linked_deal_room_not_found"})
            if payload.ip_asset_id:
                ok = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid)",
                    org_id, payload.ip_asset_id)
                if not ok: raise HTTPException(404, detail={"code": "linked_ip_asset_not_found"})
            row = await conn.fetchrow(
                """INSERT INTO oriom7_technology_acquisition_screens
                   (org_id,created_by,opportunity_id,demand_id,deal_room_id,ip_asset_id,target_name,target_type,
                    strategic_fit,technology_maturity,ip_position,market_potential,commercial_evidence,
                    team_and_execution,regulatory_and_compliance,integration_feasibility,weighted_score,
                    currency,indicative_value,evidence_status,rationale,key_risks,source_url,metadata)
                   VALUES($1::uuid,$2,$3::uuid,$4::uuid,$5::uuid,$6::uuid,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,
                          $17,$18,$19,$20,$21,$22,$23,$24::jsonb)
                   RETURNING screen_id::text,ip_asset_id::text,target_name,target_type,strategic_fit,technology_maturity,
                     ip_position,market_potential,commercial_evidence,team_and_execution,
                     regulatory_and_compliance,integration_feasibility,weighted_score,evidence_status,
                     screening_status,created_at""",
                org_id, subject, payload.opportunity_id, payload.demand_id, payload.deal_room_id, payload.ip_asset_id,
                payload.target_name, payload.target_type, payload.strategic_fit, payload.technology_maturity,
                payload.ip_position, payload.market_potential, payload.commercial_evidence,
                payload.team_and_execution, payload.regulatory_and_compliance, payload.integration_feasibility,
                weighted_score, payload.currency, payload.indicative_value, payload.evidence_status,
                payload.rationale, payload.key_risks, payload.source_url, json.dumps(payload.metadata))
    return {
        **dict(row),
        "scoring_method": "weighted analyst screening rubric; each dimension 0-5",
        "weights_percent": weights,
        "warning": "Screening score is not an investment recommendation, valuation, legal opinion or proof of ownership. Scores and evidence status are analyst-entered; independently verify IP title, liabilities, financials, regulatory position and authority before any transaction.",
    }


@router.get("/organisations/{org_id}/acquisition-screens")
async def list_technology_acquisition_screens(
    org_id: str,
    request: Request,
    screening_status: str | None = Query(default=None, pattern="^(draft|under_review|diligence|shortlisted|rejected|paused|closed)$"),
    target_type: str | None = Query(default=None, pattern="^(company|spinout|patent_portfolio|technology_asset|research_institution|other)$"),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    minimum_score: float | None = Query(default=None, ge=0, le=100),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT s.screen_id::text,s.opportunity_id::text,s.demand_id::text,s.deal_room_id::text,
                      s.ip_asset_id::text,s.target_name,s.target_type,s.strategic_fit,s.technology_maturity,
                      s.ip_position,s.market_potential,s.commercial_evidence,s.team_and_execution,
                      s.regulatory_and_compliance,s.integration_feasibility,s.weighted_score,s.currency,
                      s.indicative_value,s.evidence_status,s.screening_status,s.rationale,s.key_risks,
                      s.source_url,s.created_at,s.updated_at,
                      pa.risk_score AS linked_ip_risk_score,pa.risk_band AS linked_ip_risk_band,
                      pa.commercial_readiness_score AS linked_ip_commercial_readiness_score,
                      pa.commercial_readiness_band AS linked_ip_commercial_readiness_band,
                      pa.assessed_at AS linked_ip_assessed_at
               FROM oriom7_technology_acquisition_screens s
               LEFT JOIN LATERAL (
                   SELECT risk_score,risk_band,commercial_readiness_score,commercial_readiness_band,assessed_at
                   FROM oriom7_patent_portfolio_assessments
                   WHERE org_id=s.org_id AND ip_asset_id=s.ip_asset_id
                   ORDER BY assessed_at DESC LIMIT 1
               ) pa ON TRUE
               WHERE s.org_id=$1::uuid AND ($2::text IS NULL OR s.screening_status=$2)
                 AND ($3::text IS NULL OR s.target_type=$3)
                 AND ($4::numeric IS NULL OR s.weighted_score >= $4)
                 AND ($5::text IS NULL OR lower(s.target_name) LIKE '%'||lower($5)||'%'
                      OR lower(s.rationale) LIKE '%'||lower($5)||'%')
               ORDER BY s.weighted_score DESC,s.updated_at DESC LIMIT $6 OFFSET $7""",
            org_id, screening_status, target_type, minimum_score, keyword, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_technology_acquisition_screens
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR screening_status=$2)
                 AND ($3::text IS NULL OR target_type=$3)
                 AND ($4::numeric IS NULL OR weighted_score >= $4)
                 AND ($5::text IS NULL OR lower(target_name) LIKE '%'||lower($5)||'%'
                      OR lower(rationale) LIKE '%'||lower($5)||'%')""",
            org_id, screening_status, target_type, minimum_score, keyword)
    return {"screens": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.put("/organisations/{org_id}/acquisition-screens/{screen_id}/status")
async def update_technology_acquisition_screen_status(
    org_id: str,
    screen_id: str,
    payload: TechnologyAcquisitionScreenStatusRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """UPDATE oriom7_technology_acquisition_screens
               SET screening_status=$3,evidence_status=coalesce($4,evidence_status),
                   rationale=coalesce($5,rationale),updated_at=now()
               WHERE org_id=$1::uuid AND screen_id=$2::uuid
               RETURNING screen_id::text,target_name,screening_status,evidence_status,weighted_score,updated_at""",
            org_id, screen_id, payload.screening_status, payload.evidence_status, payload.rationale)
    if not row:
        raise HTTPException(404, detail={"code": "acquisition_screen_not_found"})
    return dict(row)




class InnovationChallengeCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organisation_name: str = Field(min_length=2, max_length=240)
    title: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=10, max_length=12000)
    sector: str | None = Field(default=None, max_length=120)
    technology_keywords: list[str] = Field(default_factory=list, max_length=40)
    target_geographies: list[str] = Field(default_factory=list, max_length=30)
    collaboration_models: list[str] = Field(default_factory=list, max_length=20)
    budget_currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    minimum_trl: int | None = Field(default=None, ge=1, le=9)
    maximum_trl: int | None = Field(default=None, ge=1, le=9)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|organisation_confirmed)$")
    workflow_status: str = Field(default="draft", pattern="^(draft|open|reviewing|partner_selected|paused|closed|withdrawn)$")
    source_url: str | None = Field(default=None, max_length=2000)


class StrategicPartnershipCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    challenge_id: str
    institution_profile_id: str | None = None
    project_id: str | None = None
    partner_name: str = Field(min_length=2, max_length=240)
    partner_type: str = Field(pattern="^(university|research_institute|company|government|investor|nonprofit|other)$")
    collaboration_model: str = Field(pattern="^(research|joint_development|licensing|pilot|commercialisation|investment|joint_venture|other)$")
    fit_score: float = Field(ge=0, le=100)
    qualification_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|identity_checked|authority_checked)$")
    pipeline_status: str = Field(default="identified", pattern="^(identified|screening|contact_planned|engaged|negotiation|approved|declined|on_hold|completed)$")
    rationale: str = Field(min_length=10, max_length=5000)
    source_url: str | None = Field(default=None, max_length=2000)


class StrategicPartnershipStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pipeline_status: str = Field(pattern="^(identified|screening|contact_planned|engaged|negotiation|approved|declined|on_hold|completed)$")
    qualification_status: str | None = Field(default=None, pattern="^(unverified|source_recorded|identity_checked|authority_checked)$")


def _innovation_fit_score(challenge: dict[str, Any], project: dict[str, Any]) -> dict[str, Any]:
    challenge_terms = {str(x).strip().lower() for x in challenge.get("technology_keywords", []) if str(x).strip()}
    project_terms = {str(x).strip().lower() for x in project.get("technology_keywords", []) if str(x).strip()}
    shared = sorted(challenge_terms & project_terms)
    score = min(60, len(shared) * 15)
    reasons = [{"factor": "shared_technology_keywords", "points": min(60, len(shared) * 15), "matched": shared}]
    sector_match = bool(challenge.get("sector") and project.get("sector") and challenge["sector"].lower() == project["sector"].lower())
    if sector_match:
        score += 20
    reasons.append({"factor": "sector", "points": 20 if sector_match else 0})
    trl = project.get("technology_readiness_level")
    trl_match = trl is not None and (challenge.get("minimum_trl") is None or trl >= challenge["minimum_trl"]) and (challenge.get("maximum_trl") is None or trl <= challenge["maximum_trl"])
    if trl_match:
        score += 15
    reasons.append({"factor": "trl_range", "points": 15 if trl_match else 0, "project_trl": trl})
    geography_match = bool(challenge.get("target_geographies") and project.get("jurisdiction") and any(x.lower() in project["jurisdiction"].lower() for x in challenge["target_geographies"]))
    if geography_match:
        score += 5
    reasons.append({"factor": "geography", "points": 5 if geography_match else 0})
    return {"fit_score": min(100, score), "reasons": reasons, "matched_keywords": shared}


@router.post("/organisations/{org_id}/innovation-challenges", status_code=201)
async def create_innovation_challenge(org_id: str, payload: InnovationChallengeCreateRequest,
                                      request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, True)
    if payload.budget_min is not None and payload.budget_max is not None and payload.budget_max < payload.budget_min:
        raise HTTPException(422, detail={"code": "budget_max_below_budget_min"})
    if payload.minimum_trl is not None and payload.maximum_trl is not None and payload.maximum_trl < payload.minimum_trl:
        raise HTTPException(422, detail={"code": "maximum_trl_below_minimum_trl"})
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_innovation_challenges
               (org_id,created_by,organisation_name,title,description,sector,technology_keywords,
                target_geographies,collaboration_models,budget_currency,budget_min,budget_max,
                minimum_trl,maximum_trl,evidence_status,workflow_status,source_url)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17)
               RETURNING challenge_id::text,organisation_name,title,workflow_status,evidence_status,created_at""",
            org_id, subject, payload.organisation_name, payload.title, payload.description, payload.sector,
            payload.technology_keywords, payload.target_geographies, payload.collaboration_models,
            payload.budget_currency, payload.budget_min, payload.budget_max, payload.minimum_trl,
            payload.maximum_trl, payload.evidence_status, payload.workflow_status, payload.source_url)
    return {**dict(row), "warning": "Challenge details and evidence are submitter-provided; an open status does not prove an active mandate, budget approval or authority to contract."}


@router.get("/organisations/{org_id}/innovation-challenges")
async def list_innovation_challenges(org_id: str, request: Request,
                                     workflow_status: str | None = Query(default=None, pattern="^(draft|open|reviewing|partner_selected|paused|closed|withdrawn)$"),
                                     keyword: str | None = Query(default=None, min_length=2, max_length=80),
                                     limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
                                     subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT challenge_id::text,organisation_name,title,description,sector,technology_keywords,
                      target_geographies,collaboration_models,budget_currency,budget_min,budget_max,
                      minimum_trl,maximum_trl,evidence_status,workflow_status,source_url,created_at,updated_at
               FROM oriom7_innovation_challenges WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR workflow_status=$2)
                 AND ($3::text IS NULL OR lower(title) LIKE '%'||lower($3)||'%'
                      OR lower(description) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($3)||'%'))
               ORDER BY updated_at DESC LIMIT $4 OFFSET $5""", org_id, workflow_status, keyword, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_innovation_challenges WHERE org_id=$1::uuid
               AND ($2::text IS NULL OR workflow_status=$2)
               AND ($3::text IS NULL OR lower(title) LIKE '%'||lower($3)||'%' OR lower(description) LIKE '%'||lower($3)||'%')""",
            org_id, workflow_status, keyword)
    return {"challenges": [dict(x) for x in rows], "total": total, "limit": limit, "offset": offset}


@router.get("/organisations/{org_id}/innovation-challenges/{challenge_id}/matches")
async def match_innovation_challenge(org_id: str, challenge_id: str, request: Request,
                                     minimum_score: float = Query(default=0, ge=0, le=100),
                                     limit: int = Query(default=25, ge=1, le=100),
                                     subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        challenge = await conn.fetchrow(
            """SELECT challenge_id::text,sector,technology_keywords,target_geographies,minimum_trl,maximum_trl
               FROM oriom7_innovation_challenges WHERE org_id=$1::uuid AND challenge_id=$2::uuid""", org_id, challenge_id)
        if not challenge:
            raise HTTPException(404, detail={"code": "innovation_challenge_not_found"})
        projects = await conn.fetch(
            """SELECT project_id::text,title,sector,technology_keywords,jurisdiction,technology_readiness_level,
                      originating_institution,workflow_status,evidence_status
               FROM oriom7_technology_readiness_projects WHERE org_id=$1::uuid
                 AND workflow_status NOT IN ('withdrawn','completed')""", org_id)
    matches = []
    for project in projects:
        result = _innovation_fit_score(dict(challenge), dict(project))
        if result["fit_score"] >= minimum_score:
            matches.append({"project": dict(project), **result,
                            "warning": "Algorithmic candidate fit only; it does not establish institutional consent, IP ownership, availability or willingness to partner."})
    matches.sort(key=lambda x: x["fit_score"], reverse=True)
    return {"challenge_id": challenge_id, "matches": matches[:limit], "total_candidates": len(matches),
            "scoring_method": "15 points per shared keyword up to 60; exact sector 20; TRL range 15; geography 5."}


@router.post("/organisations/{org_id}/strategic-partnerships", status_code=201)
async def create_strategic_partnership(org_id: str, payload: StrategicPartnershipCreateRequest,
                                       request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, True)
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        async with conn.transaction():
            if not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_innovation_challenges WHERE org_id=$1::uuid AND challenge_id=$2::uuid)", org_id, payload.challenge_id):
                raise HTTPException(404, detail={"code": "innovation_challenge_not_found"})
            if payload.project_id and not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_technology_readiness_projects WHERE org_id=$1::uuid AND project_id=$2::uuid)", org_id, payload.project_id):
                raise HTTPException(404, detail={"code": "technology_project_not_found"})
            if payload.institution_profile_id and not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_institution_partnership_profiles WHERE org_id=$1::uuid AND institution_profile_id=$2::uuid)", org_id, payload.institution_profile_id):
                raise HTTPException(404, detail={"code": "institution_profile_not_found"})
            row = await conn.fetchrow(
                """INSERT INTO oriom7_strategic_partnerships
                   (org_id,created_by,challenge_id,institution_profile_id,project_id,partner_name,partner_type,collaboration_model,
                    fit_score,qualification_status,pipeline_status,rationale,source_url)
                   VALUES($1::uuid,$2,$3::uuid,$4::uuid,$5::uuid,$6,$7,$8,$9,$10,$11,$12,$13)
                   RETURNING partnership_id::text,challenge_id::text,institution_profile_id::text,project_id::text,
                     partner_name,partner_type,collaboration_model,fit_score,qualification_status,pipeline_status,created_at""",
                org_id, subject, payload.challenge_id, payload.institution_profile_id, payload.project_id,
                payload.partner_name, payload.partner_type, payload.collaboration_model, payload.fit_score,
                payload.qualification_status, payload.pipeline_status, payload.rationale, payload.source_url)
    return {**dict(row), "warning": "Qualification status is operator-entered. Identity, authority, funding and willingness to partner require independent confirmation."}


@router.get("/organisations/{org_id}/strategic-partnerships")
async def list_strategic_partnerships(org_id: str, request: Request,
                                      pipeline_status: str | None = Query(default=None, pattern="^(identified|screening|contact_planned|engaged|negotiation|approved|declined|on_hold|completed)$"),
                                      limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
                                      subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT partnership_id::text,challenge_id::text,project_id::text,partner_name,partner_type,
                      collaboration_model,fit_score,qualification_status,pipeline_status,rationale,source_url,
                      created_at,updated_at FROM oriom7_strategic_partnerships
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR pipeline_status=$2)
               ORDER BY fit_score DESC,updated_at DESC LIMIT $3 OFFSET $4""", org_id, pipeline_status, limit, offset)
        total = await conn.fetchval("SELECT count(*) FROM oriom7_strategic_partnerships WHERE org_id=$1::uuid AND ($2::text IS NULL OR pipeline_status=$2)", org_id, pipeline_status)
    return {"partnerships": [dict(x) for x in rows], "total": total, "limit": limit, "offset": offset}


@router.put("/organisations/{org_id}/strategic-partnerships/{partnership_id}/status")
async def update_strategic_partnership_status(org_id: str, partnership_id: str,
                                              payload: StrategicPartnershipStatusRequest,
                                              request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, True)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """UPDATE oriom7_strategic_partnerships SET pipeline_status=$3,
                      qualification_status=coalesce($4,qualification_status),updated_at=now()
               WHERE org_id=$1::uuid AND partnership_id=$2::uuid
               RETURNING partnership_id::text,partner_name,pipeline_status,qualification_status,updated_at""",
            org_id, partnership_id, payload.pipeline_status, payload.qualification_status)
    if not row:
        raise HTTPException(404, detail={"code": "strategic_partnership_not_found"})
    return dict(row)


class InstitutionPartnershipProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_name: str = Field(min_length=2, max_length=240)
    institution_type: str = Field(pattern="^(university|research_institute|hospital|government_lab|industry_consortium|other)$")
    jurisdiction: str | None = Field(default=None, max_length=120)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    website_url: str | None = Field(default=None, max_length=2000)
    partnership_contact_url: str | None = Field(default=None, max_length=2000)
    technology_capabilities: list[str] = Field(default_factory=list, max_length=50)
    sectors: list[str] = Field(default_factory=list, max_length=30)
    collaboration_models: list[str] = Field(default_factory=list, max_length=20)
    facilities_and_assets: list[str] = Field(default_factory=list, max_length=40)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|institution_confirmed|independently_reviewed)$")
    profile_status: str = Field(default="candidate", pattern="^(candidate|screened|qualified|inactive|withdrawn)$")
    evidence_notes: str | None = Field(default=None, max_length=5000)


def _institution_challenge_fit(challenge: dict[str, Any], institution: dict[str, Any]) -> dict[str, Any]:
    required = {str(x).strip().lower() for x in challenge.get("technology_keywords", []) if str(x).strip()}
    capabilities = {str(x).strip().lower() for x in institution.get("technology_capabilities", []) if str(x).strip()}
    shared = sorted(required & capabilities)
    keyword_points = min(60, 15 * len(shared))
    sectors = {str(x).lower() for x in institution.get("sectors", [])}
    sector_match = bool(challenge.get("sector") and challenge["sector"].lower() in sectors)
    models = {str(x).lower() for x in institution.get("collaboration_models", [])}
    model_overlap = sorted(models & {str(x).lower() for x in challenge.get("collaboration_models", [])})
    model_points = 10 if model_overlap else 0
    geography = challenge.get("target_geographies") or []
    jurisdiction = (institution.get("jurisdiction") or "").lower()
    country = (institution.get("country_code") or "").lower()
    geo_match = any(str(x).lower() in jurisdiction or str(x).lower() == country for x in geography)
    geo_points = 10 if geo_match else 0
    score = min(100, keyword_points + (20 if sector_match else 0) + model_points + geo_points)
    return {"fit_score": score, "matched_capabilities": shared, "matched_collaboration_models": model_overlap,
            "reasons": [{"factor":"technology_capabilities","points":keyword_points},
                        {"factor":"sector","points":20 if sector_match else 0},
                        {"factor":"collaboration_model","points":model_points},
                        {"factor":"geography","points":geo_points}]}


@router.post("/organisations/{org_id}/institution-partners", status_code=201)
async def create_institution_partner_profile(org_id: str, payload: InstitutionPartnershipProfileRequest,
                                             request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, True)
    for url in (payload.website_url, payload.partnership_contact_url):
        if url and not url.startswith(("https://", "http://")):
            raise HTTPException(422, detail={"code":"source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_institution_partnership_profiles
               (org_id,created_by,institution_name,institution_type,jurisdiction,country_code,website_url,
                partnership_contact_url,technology_capabilities,sectors,collaboration_models,facilities_and_assets,
                evidence_status,profile_status,evidence_notes)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)
               RETURNING institution_profile_id::text,institution_name,institution_type,country_code,
                         evidence_status,profile_status,created_at""",
            org_id,subject,payload.institution_name,payload.institution_type,payload.jurisdiction,
            payload.country_code.upper() if payload.country_code else None,payload.website_url,
            payload.partnership_contact_url,payload.technology_capabilities,payload.sectors,
            payload.collaboration_models,payload.facilities_and_assets,payload.evidence_status,
            payload.profile_status,payload.evidence_notes)
    return {**dict(row),"warning":"Profile information is tenant-submitted. Institution identity, facilities, contact authority and partnership willingness require independent confirmation."}


@router.get("/organisations/{org_id}/institution-partners")
async def list_institution_partner_profiles(org_id: str, request: Request,
                                            profile_status: str | None = Query(default=None,pattern="^(candidate|screened|qualified|inactive|withdrawn)$"),
                                            country_code: str | None = Query(default=None,pattern="^[A-Za-z]{2}$"),
                                            keyword: str | None = Query(default=None,min_length=2,max_length=80),
                                            limit: int = Query(default=25,ge=1,le=100),offset: int = Query(default=0,ge=0),
                                            subject: str = Depends(authenticated_subject)):
    pool = await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT institution_profile_id::text,institution_name,institution_type,jurisdiction,country_code,
                      website_url,technology_capabilities,sectors,collaboration_models,facilities_and_assets,
                      evidence_status,profile_status,created_at,updated_at
               FROM oriom7_institution_partnership_profiles WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR profile_status=$2)
                 AND ($3::text IS NULL OR country_code=upper($3))
                 AND ($4::text IS NULL OR lower(institution_name) LIKE '%'||lower($4)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_capabilities) x WHERE lower(x) LIKE '%'||lower($4)||'%'))
               ORDER BY updated_at DESC LIMIT $5 OFFSET $6""",
            org_id,profile_status,country_code,keyword,limit,offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_institution_partnership_profiles WHERE org_id=$1::uuid
               AND ($2::text IS NULL OR profile_status=$2) AND ($3::text IS NULL OR country_code=upper($3))""",
            org_id,profile_status,country_code)
    return {"institutions":[dict(x) for x in rows],"total":total,"limit":limit,"offset":offset}


@router.get("/organisations/{org_id}/institution-partners/matches/{challenge_id}")
async def match_institutions_to_challenge(org_id: str,challenge_id: str,request: Request,
                                          minimum_score: int = Query(default=0,ge=0,le=100),
                                          limit: int = Query(default=25,ge=1,le=100),
                                          subject: str = Depends(authenticated_subject)):
    pool = await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        challenge = await conn.fetchrow(
            """SELECT challenge_id::text,sector,technology_keywords,target_geographies,collaboration_models
               FROM oriom7_innovation_challenges WHERE org_id=$1::uuid AND challenge_id=$2::uuid""",
            org_id,challenge_id)
        if not challenge:
            raise HTTPException(404,detail={"code":"innovation_challenge_not_found"})
        institutions = await conn.fetch(
            """SELECT institution_profile_id::text,institution_name,institution_type,jurisdiction,country_code,
                      technology_capabilities,sectors,collaboration_models,evidence_status,profile_status
               FROM oriom7_institution_partnership_profiles WHERE org_id=$1::uuid
                 AND profile_status IN ('candidate','screened','qualified')""",org_id)
    matches=[]
    for institution in institutions:
        result=_institution_challenge_fit(dict(challenge),dict(institution))
        if result["fit_score"]>=minimum_score:
            matches.append({"institution":dict(institution),**result,
                            "warning":"Candidate fit only; this does not verify identity, capability, rights, availability or willingness to collaborate."})
    matches.sort(key=lambda x:x["fit_score"],reverse=True)
    return {"challenge_id":challenge_id,"matches":matches[:limit],"total_candidates":len(matches),
            "scoring_method":"15 points per shared capability up to 60; exact sector 20; collaboration model 10; geography 10."}


class FundingProgrammeCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    funder_name: str = Field(min_length=2,max_length=240)
    programme_name: str = Field(min_length=3,max_length=240)
    programme_type: str = Field(pattern="^(grant|prize|challenge_fund|research_contract|equity_free_support|development_finance|other)$")
    description: str = Field(min_length=10,max_length=12000)
    source_url: str | None = Field(default=None,max_length=2000)
    countries: list[str] = Field(default_factory=list,max_length=100)
    eligible_applicant_types: list[str] = Field(default_factory=list,max_length=20)
    eligible_sectors: list[str] = Field(default_factory=list,max_length=40)
    technology_keywords: list[str] = Field(default_factory=list,max_length=50)
    funding_currency: str | None = Field(default=None,pattern="^[A-Z]{3}$")
    funding_min: float | None = Field(default=None,ge=0)
    funding_max: float | None = Field(default=None,ge=0)
    deadline: date | None = None
    programme_status: str = Field(default="unverified",pattern="^(unverified|open_reported|confirmed_open|closed|forecasted|withdrawn)$")
    evidence_status: str = Field(default="unverified",pattern="^(unverified|source_recorded|funder_confirmed|independently_reviewed)$")
    terms_notes: str | None = Field(default=None,max_length=6000)


class FundingApplicantProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    applicant_name: str = Field(min_length=2,max_length=240)
    applicant_type: str = Field(pattern="^(individual|startup|sme|large_company|university|research_institute|nonprofit|public_body|consortium|other)$")
    country_code: str | None = Field(default=None,pattern="^[A-Za-z]{2}$")
    incorporation_status: str = Field(default="unknown",pattern="^(unknown|unincorporated|incorporated)$")
    company_age_years: int | None = Field(default=None,ge=0,le=200)
    sectors: list[str] = Field(default_factory=list,max_length=40)
    technology_keywords: list[str] = Field(default_factory=list,max_length=50)
    project_summary: str = Field(min_length=10,max_length=8000)
    evidence_status: str = Field(default="unverified",pattern="^(unverified|source_recorded|applicant_confirmed|independently_reviewed)$")


class InnovationConsortiumCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    programme_id: str | None = None
    challenge_id: str | None = None
    consortium_name: str = Field(min_length=3,max_length=240)
    objective: str = Field(min_length=10,max_length=8000)
    lead_organisation: str = Field(min_length=2,max_length=240)
    consortium_status: str = Field(default="forming",pattern="^(forming|partner_identification|drafting|submitted|awarded|declined|closed)$")


class InnovationConsortiumMemberRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution_profile_id: str | None = None
    organisation_name: str = Field(min_length=2,max_length=240)
    member_role: str = Field(pattern="^(coordinator|research_partner|industry_partner|technology_provider|end_user|investor|other)$")
    evidence_status: str = Field(default="unverified",pattern="^(unverified|invited|interest_reported|confirmed)$")


def _funding_eligibility_fit(programme: dict[str, Any], applicant: dict[str, Any]) -> dict[str, Any]:
    reasons=[]
    score=0
    allowed_types={str(x).lower() for x in programme.get("eligible_applicant_types",[])}
    type_match=not allowed_types or applicant.get("applicant_type","").lower() in allowed_types
    reasons.append({"factor":"applicant_type","match":type_match,"points":30 if type_match else 0})
    if type_match: score+=30
    countries={str(x).lower() for x in programme.get("countries",[])}
    country_match=not countries or (applicant.get("country_code") or "").lower() in countries
    reasons.append({"factor":"country","match":country_match,"points":25 if country_match else 0})
    if country_match: score+=25
    programme_sectors={str(x).lower() for x in programme.get("eligible_sectors",[])}
    shared_sectors=sorted(programme_sectors & {str(x).lower() for x in applicant.get("sectors",[])})
    sector_match=not programme_sectors or bool(shared_sectors)
    reasons.append({"factor":"sector","match":sector_match,"points":20 if sector_match else 0,"matched":shared_sectors})
    if sector_match: score+=20
    shared_keywords=sorted({str(x).lower() for x in programme.get("technology_keywords",[])} & {str(x).lower() for x in applicant.get("technology_keywords",[])})
    keyword_points=min(25,len(shared_keywords)*5)
    score+=keyword_points
    reasons.append({"factor":"technology_keywords","match":bool(shared_keywords) or not programme.get("technology_keywords"),"points":keyword_points,"matched":shared_keywords})
    return {"fit_score":score,"potential_mismatch":not (type_match and country_match and sector_match),
            "reasons":reasons,"warning":"Indicative screening only. Official programme rules, incorporation date, co-funding, state-aid, geography and applicant eligibility must be checked with the funder."}


@router.post("/organisations/{org_id}/funding-programmes",status_code=201)
async def create_funding_programme(org_id: str,payload: FundingProgrammeCreateRequest,request: Request,
                                   subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    if payload.funding_min is not None and payload.funding_max is not None and payload.funding_max<payload.funding_min:
        raise HTTPException(422,detail={"code":"funding_max_below_funding_min"})
    if payload.source_url and not payload.source_url.startswith(("https://","http://")):
        raise HTTPException(422,detail={"code":"source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        row=await conn.fetchrow(
            """INSERT INTO oriom7_funding_programmes
               (org_id,created_by,funder_name,programme_name,programme_type,description,source_url,countries,
                eligible_applicant_types,eligible_sectors,technology_keywords,funding_currency,funding_min,
                funding_max,deadline,programme_status,evidence_status,terms_notes)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18)
               RETURNING programme_id::text,funder_name,programme_name,programme_type,programme_status,evidence_status,deadline,created_at""",
            org_id,subject,payload.funder_name,payload.programme_name,payload.programme_type,payload.description,
            payload.source_url,payload.countries,payload.eligible_applicant_types,payload.eligible_sectors,
            payload.technology_keywords,payload.funding_currency,payload.funding_min,payload.funding_max,
            payload.deadline,payload.programme_status,payload.evidence_status,payload.terms_notes)
    return {**dict(row),"warning":"Programme information is user-entered unless separately verified. This record is not a funder endorsement or eligibility decision."}


@router.get("/organisations/{org_id}/funding-programmes")
async def list_funding_programmes(org_id: str,request: Request,
                                  programme_status: str | None = Query(default=None,pattern="^(unverified|open_reported|confirmed_open|closed|forecasted|withdrawn)$"),
                                  keyword: str | None = Query(default=None,min_length=2,max_length=80),
                                  limit: int = Query(default=25,ge=1,le=100),offset: int = Query(default=0,ge=0),
                                  subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows=await conn.fetch(
            """SELECT programme_id::text,funder_name,programme_name,programme_type,description,source_url,countries,
                      eligible_applicant_types,eligible_sectors,technology_keywords,funding_currency,funding_min,
                      funding_max,deadline,programme_status,evidence_status,terms_notes,created_at,updated_at
               FROM oriom7_funding_programmes WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR programme_status=$2)
                 AND ($3::text IS NULL OR lower(funder_name) LIKE '%'||lower($3)||'%'
                      OR lower(programme_name) LIKE '%'||lower($3)||'%'
                      OR lower(description) LIKE '%'||lower($3)||'%')
               ORDER BY deadline NULLS LAST,updated_at DESC LIMIT $4 OFFSET $5""",
            org_id,programme_status,keyword,limit,offset)
        total=await conn.fetchval("SELECT count(*) FROM oriom7_funding_programmes WHERE org_id=$1::uuid AND ($2::text IS NULL OR programme_status=$2)",org_id,programme_status)
    return {"programmes":[dict(x) for x in rows],"total":total,"limit":limit,"offset":offset}


@router.post("/organisations/{org_id}/funding-applicants",status_code=201)
async def create_funding_applicant_profile(org_id: str,payload: FundingApplicantProfileRequest,request: Request,
                                           subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        row=await conn.fetchrow(
            """INSERT INTO oriom7_funding_applicant_profiles
               (org_id,created_by,applicant_name,applicant_type,country_code,incorporation_status,
                company_age_years,sectors,technology_keywords,project_summary,evidence_status)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
               RETURNING applicant_profile_id::text,applicant_name,applicant_type,country_code,
                         incorporation_status,evidence_status,created_at""",
            org_id,subject,payload.applicant_name,payload.applicant_type,
            payload.country_code.upper() if payload.country_code else None,payload.incorporation_status,
            payload.company_age_years,payload.sectors,payload.technology_keywords,payload.project_summary,
            payload.evidence_status)
    return {**dict(row),"warning":"Applicant details are self-reported. No legal entity, incorporation date or eligibility has been independently verified."}


@router.get("/organisations/{org_id}/funding-applicants/{applicant_id}/matches")
async def match_funding_programmes(org_id: str,applicant_id: str,request: Request,
                                   minimum_score: int = Query(default=0,ge=0,le=100),
                                   limit: int = Query(default=25,ge=1,le=100),
                                   subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        applicant=await conn.fetchrow(
            """SELECT applicant_profile_id::text,applicant_name,applicant_type,country_code,sectors,
                      technology_keywords,incorporation_status,company_age_years
               FROM oriom7_funding_applicant_profiles WHERE org_id=$1::uuid AND applicant_profile_id=$2::uuid""",
            org_id,applicant_id)
        if not applicant: raise HTTPException(404,detail={"code":"funding_applicant_not_found"})
        programmes=await conn.fetch(
            """SELECT programme_id::text,funder_name,programme_name,programme_type,countries,
                      eligible_applicant_types,eligible_sectors,technology_keywords,deadline,
                      programme_status,evidence_status,source_url
               FROM oriom7_funding_programmes WHERE org_id=$1::uuid
                 AND programme_status IN ('unverified','open_reported','confirmed_open','forecasted')""",org_id)
    matches=[]
    for programme in programmes:
        result=_funding_eligibility_fit(dict(programme),dict(applicant))
        if result["fit_score"]>=minimum_score:
            matches.append({"programme":dict(programme),**result})
    matches.sort(key=lambda x:x["fit_score"],reverse=True)
    return {"applicant_id":applicant_id,"matches":matches[:limit],"total_candidates":len(matches),
            "scoring_method":"applicant type 30; country 25; sector 20; shared technology keywords 5 each up to 25."}


@router.post("/organisations/{org_id}/innovation-consortia",status_code=201)
async def create_innovation_consortium(org_id: str,payload: InnovationConsortiumCreateRequest,request: Request,
                                       subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        async with conn.transaction():
            if payload.programme_id and not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_funding_programmes WHERE org_id=$1::uuid AND programme_id=$2::uuid)",org_id,payload.programme_id):
                raise HTTPException(404,detail={"code":"funding_programme_not_found"})
            if payload.challenge_id and not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_innovation_challenges WHERE org_id=$1::uuid AND challenge_id=$2::uuid)",org_id,payload.challenge_id):
                raise HTTPException(404,detail={"code":"innovation_challenge_not_found"})
            row=await conn.fetchrow(
                """INSERT INTO oriom7_innovation_consortia
                   (org_id,created_by,programme_id,challenge_id,consortium_name,objective,lead_organisation,consortium_status)
                   VALUES($1::uuid,$2,$3::uuid,$4::uuid,$5,$6,$7,$8)
                   RETURNING consortium_id::text,programme_id::text,challenge_id::text,consortium_name,
                             lead_organisation,consortium_status,created_at""",
                org_id,subject,payload.programme_id,payload.challenge_id,payload.consortium_name,
                payload.objective,payload.lead_organisation,payload.consortium_status)
    return dict(row)


@router.post("/organisations/{org_id}/innovation-consortia/{consortium_id}/members",status_code=201)
async def add_innovation_consortium_member(org_id: str,consortium_id: str,payload: InnovationConsortiumMemberRequest,
                                           request: Request,subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        async with conn.transaction():
            if not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_innovation_consortia WHERE org_id=$1::uuid AND consortium_id=$2::uuid)",org_id,consortium_id):
                raise HTTPException(404,detail={"code":"consortium_not_found"})
            if payload.institution_profile_id and not await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_institution_partnership_profiles WHERE org_id=$1::uuid AND institution_profile_id=$2::uuid)",org_id,payload.institution_profile_id):
                raise HTTPException(404,detail={"code":"institution_profile_not_found"})
            row=await conn.fetchrow(
                """INSERT INTO oriom7_innovation_consortium_members
                   (org_id,consortium_id,institution_profile_id,organisation_name,member_role,evidence_status)
                   VALUES($1::uuid,$2::uuid,$3::uuid,$4,$5,$6)
                   RETURNING member_id::text,consortium_id::text,institution_profile_id::text,
                             organisation_name,member_role,evidence_status,created_at""",
                org_id,consortium_id,payload.institution_profile_id,payload.organisation_name,
                payload.member_role,payload.evidence_status)
    return dict(row)


@router.get("/organisations/{org_id}/innovation-consortia")
async def list_innovation_consortia(org_id: str,request: Request,
                                    consortium_status: str | None = Query(default=None,pattern="^(forming|partner_identification|drafting|submitted|awarded|declined|closed)$"),
                                    limit: int = Query(default=25,ge=1,le=100),offset: int = Query(default=0,ge=0),
                                    subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows=await conn.fetch(
            """SELECT c.consortium_id::text,c.programme_id::text,c.challenge_id::text,c.consortium_name,
                      c.objective,c.lead_organisation,c.consortium_status,c.created_at,c.updated_at,
                      count(m.member_id)::int AS member_count
               FROM oriom7_innovation_consortia c LEFT JOIN oriom7_innovation_consortium_members m
                 ON m.org_id=c.org_id AND m.consortium_id=c.consortium_id
               WHERE c.org_id=$1::uuid AND ($2::text IS NULL OR c.consortium_status=$2)
               GROUP BY c.consortium_id ORDER BY c.updated_at DESC LIMIT $3 OFFSET $4""",
            org_id,consortium_status,limit,offset)
        total=await conn.fetchval("SELECT count(*) FROM oriom7_innovation_consortia WHERE org_id=$1::uuid AND ($2::text IS NULL OR consortium_status=$2)",org_id,consortium_status)
    return {"consortia":[dict(x) for x in rows],"total":total,"limit":limit,"offset":offset}


@router.get("/organisations/{org_id}/innovation-consortia/{consortium_id}/members")
async def list_innovation_consortium_members(org_id: str,consortium_id: str,request: Request,
                                             limit: int = Query(default=50,ge=1,le=100),
                                             offset: int = Query(default=0,ge=0),
                                             subject: str = Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        exists=await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_innovation_consortia WHERE org_id=$1::uuid AND consortium_id=$2::uuid)",
            org_id,consortium_id)
        if not exists:
            raise HTTPException(404,detail={"code":"consortium_not_found"})
        rows=await conn.fetch(
            """SELECT member_id::text,institution_profile_id::text,organisation_name,member_role,
                      evidence_status,created_at FROM oriom7_innovation_consortium_members
               WHERE org_id=$1::uuid AND consortium_id=$2::uuid
               ORDER BY created_at LIMIT $3 OFFSET $4""",org_id,consortium_id,limit,offset)
        total=await conn.fetchval(
            "SELECT count(*) FROM oriom7_innovation_consortium_members WHERE org_id=$1::uuid AND consortium_id=$2::uuid",
            org_id,consortium_id)
    return {"members":[dict(x) for x in rows],"total":total,"limit":limit,"offset":offset}



# Global Technology Transfer Exchange: unified commercialisation case workflow.
class CommercialisationCaseCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_reference: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=240)
    summary: str = Field(min_length=10, max_length=12000)
    case_type: str = Field(pattern="^(patent_licensing|know_how_licensing|software_licensing|research_collaboration|sponsored_research|spinout|joint_development|technology_acquisition|other)$")
    jurisdiction_codes: list[str] = Field(default_factory=list, max_length=30)
    technology_keywords: list[str] = Field(default_factory=list, max_length=40)
    sector_tags: list[str] = Field(default_factory=list, max_length=30)
    source_opportunity_id: str | None = None
    ip_asset_id: str | None = None
    tto_id: str | None = None
    institution_profile_id: str | None = None
    corporate_demand_id: str | None = None
    deal_room_id: str | None = None
    technology_project_id: str | None = None
    target_market: str | None = Field(default=None, max_length=240)
    target_application: str | None = Field(default=None, max_length=2000)
    target_exclusivity: str | None = Field(default=None, pattern="^(exclusive|non_exclusive|sole|undecided)$")
    target_field_of_use: str | None = Field(default=None, max_length=2000)
    target_territories: list[str] = Field(default_factory=list, max_length=80)
    owner_subject: str | None = Field(default=None, max_length=240)

class CommercialisationCaseStageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lifecycle_stage: str = Field(pattern="^(discovery|initial_screening|rights_review|institution_review|market_validation|partner_matching|term_development|diligence|approval|contracting|execution|post_agreement|completed|paused|declined|withdrawn)$")
    event_summary: str = Field(min_length=3, max_length=4000)

class CommercialisationParticipantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    participant_type: str = Field(pattern="^(inventor|researcher|university|tto|rights_holder|licensee|corporate_buyer|investor|legal_adviser|regulator|other)$")
    organisation_name: str | None = Field(default=None, max_length=240)
    person_name: str | None = Field(default=None, max_length=240)
    contact_reference: str | None = Field(default=None, max_length=500)
    role_description: str | None = Field(default=None, max_length=2000)

class CommercialisationEvidenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_type: str = Field(pattern="^(publication|patent_record|assignment|chain_of_title|inventor_declaration|institution_authority|tto_mandate|prior_art|prototype|test_report|market_study|regulatory_assessment|freedom_to_operate|nda|research_agreement|licence|financial_model|other)$")
    title: str = Field(min_length=3, max_length=240)
    source_url: str | None = Field(default=None, max_length=2000)
    storage_reference: str | None = Field(default=None, max_length=1000)
    content_sha256: str | None = Field(default=None, pattern="^[0-9a-fA-F]{64}$")

@router.post("/organisations/{org_id}/commercialisation-cases", status_code=201)
async def create_commercialisation_case(org_id: str, payload: CommercialisationCaseCreateRequest,
                                        request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, True)
    links = [
        ("source_opportunity_id", "oriom7_technology_opportunities", "opportunity_id"),
        ("ip_asset_id", "oriom7_ip_assets", "ip_asset_id"),
        ("tto_id", "oriom7_technology_transfer_offices", "tto_id"),
        ("institution_profile_id", "oriom7_institution_partnership_profiles", "institution_profile_id"),
        ("corporate_demand_id", "oriom7_corporate_demand_profiles", "demand_id"),
        ("deal_room_id", "oriom7_technology_deal_rooms", "deal_room_id"),
        ("technology_project_id", "oriom7_technology_readiness_projects", "project_id"),
    ]
    async with pool.acquire() as conn:
        async with conn.transaction():
            for field, table, key in links:
                value = getattr(payload, field)
                if value and not await conn.fetchval(
                    f"SELECT EXISTS(SELECT 1 FROM {table} WHERE org_id=$1::uuid AND {key}=$2::uuid)",
                    org_id, value
                ):
                    raise HTTPException(404, detail={"code": "linked_record_not_found_in_organisation", "field": field})
            row = await conn.fetchrow(
                """INSERT INTO oriom7_commercialisation_cases
                   (org_id,created_by,case_reference,title,summary,case_type,jurisdiction_codes,
                    technology_keywords,sector_tags,source_opportunity_id,ip_asset_id,tto_id,
                    institution_profile_id,corporate_demand_id,deal_room_id,technology_project_id,
                    target_market,target_application,target_exclusivity,target_field_of_use,
                    target_territories,owner_subject)
                   VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10::uuid,$11::uuid,$12::uuid,
                          $13::uuid,$14::uuid,$15::uuid,$16::uuid,$17,$18,$19,$20,$21,$22)
                   RETURNING case_id::text,case_reference,title,case_type,lifecycle_stage,evidence_status,created_at""",
                org_id,subject,payload.case_reference,payload.title,payload.summary,payload.case_type,
                payload.jurisdiction_codes,payload.technology_keywords,payload.sector_tags,
                payload.source_opportunity_id,payload.ip_asset_id,payload.tto_id,
                payload.institution_profile_id,payload.corporate_demand_id,payload.deal_room_id,
                payload.technology_project_id,payload.target_market,payload.target_application,
                payload.target_exclusivity,payload.target_field_of_use,payload.target_territories,
                payload.owner_subject
            )
            await conn.execute(
                """INSERT INTO oriom7_commercialisation_case_events
                   (org_id,case_id,event_type,actor_subject,event_summary)
                   VALUES($1::uuid,$2::uuid,'case_created',$3,'Commercialisation case created')""",
                org_id,row["case_id"],subject
            )
    return {**dict(row), "note": "Case created. Linked records remain subject to independent rights, authority and availability verification."}

@router.get("/organisations/{org_id}/commercialisation-cases")
async def list_commercialisation_cases(org_id: str, request: Request,
    lifecycle_stage: str | None = Query(default=None, pattern="^(discovery|initial_screening|rights_review|institution_review|market_validation|partner_matching|term_development|diligence|approval|contracting|execution|post_agreement|completed|paused|declined|withdrawn)$"),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    limit: int = Query(default=25, ge=1, le=100), offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT case_id::text,case_reference,title,summary,case_type,lifecycle_stage,evidence_status,
                      confidentiality_level,target_market,next_action,next_action_due_at,created_at,updated_at
               FROM oriom7_commercialisation_cases
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR lifecycle_stage=$2)
                 AND ($3::text IS NULL OR lower(title) LIKE '%'||lower($3)||'%'
                      OR lower(summary) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($3)||'%'))
               ORDER BY updated_at DESC LIMIT $4 OFFSET $5""", org_id,lifecycle_stage,keyword,limit,offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_commercialisation_cases
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR lifecycle_stage=$2)""",org_id,lifecycle_stage)
    return {"cases":[dict(x) for x in rows],"total":total,"limit":limit,"offset":offset}

@router.get("/organisations/{org_id}/commercialisation-cases/{case_id}")
async def get_commercialisation_case(org_id: str, case_id: str, request: Request,
                                     subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """SELECT case_id::text,case_reference,title,summary,case_type,lifecycle_stage,evidence_status,
                      confidentiality_level,jurisdiction_codes,technology_keywords,sector_tags,
                      source_opportunity_id::text,ip_asset_id::text,tto_id::text,
                      institution_profile_id::text,corporate_demand_id::text,deal_room_id::text,
                      technology_project_id::text,target_market,target_application,target_exclusivity,
                      target_field_of_use,target_territories,next_action,next_action_due_at,owner_subject,
                      created_at,updated_at
               FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid""",org_id,case_id)
        if not row: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
        participants = await conn.fetch(
            """SELECT participant_id::text,participant_type,organisation_name,person_name,role_description,
                      consent_status,authority_status,created_at
               FROM oriom7_commercialisation_case_participants
               WHERE org_id=$1::uuid AND case_id=$2::uuid ORDER BY created_at""",org_id,case_id)
        evidence = await conn.fetch(
            """SELECT evidence_id::text,evidence_type,title,source_url,content_sha256,evidence_status,
                      submitted_by,reviewed_by,reviewed_at,review_notes,created_at
               FROM oriom7_commercialisation_case_evidence
               WHERE org_id=$1::uuid AND case_id=$2::uuid ORDER BY created_at DESC""",org_id,case_id)
    return {"case":dict(row),"participants":[dict(x) for x in participants],"evidence":[dict(x) for x in evidence]}

@router.patch("/organisations/{org_id}/commercialisation-cases/{case_id}/stage")
async def advance_commercialisation_case(org_id: str, case_id: str,
    payload: CommercialisationCaseStageRequest, request: Request,
    subject: str = Depends(authenticated_subject)):
    pool = await _member(request, org_id, subject, True)
    transitions = {
      "discovery":{"initial_screening","paused","withdrawn"},
      "initial_screening":{"rights_review","institution_review","market_validation","paused","declined","withdrawn"},
      "rights_review":{"institution_review","market_validation","paused","declined","withdrawn"},
      "institution_review":{"market_validation","partner_matching","paused","declined","withdrawn"},
      "market_validation":{"partner_matching","term_development","paused","declined","withdrawn"},
      "partner_matching":{"term_development","diligence","paused","declined","withdrawn"},
      "term_development":{"diligence","approval","paused","declined","withdrawn"},
      "diligence":{"approval","term_development","paused","declined","withdrawn"},
      "approval":{"contracting","diligence","paused","declined","withdrawn"},
      "contracting":{"execution","approval","paused","declined","withdrawn"},
      "execution":{"post_agreement","completed","paused","withdrawn"},
      "post_agreement":{"completed","paused"},
      "paused":{"discovery","initial_screening","rights_review","institution_review","market_validation","partner_matching","term_development","diligence","approval","contracting","execution","post_agreement","withdrawn"},
      "completed":set(),"declined":set(),"withdrawn":set()
    }
    async with pool.acquire() as conn:
        async with conn.transaction():
            current = await conn.fetchrow(
                "SELECT lifecycle_stage FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid FOR UPDATE",
                org_id,case_id)
            if not current: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
            old = current["lifecycle_stage"]
            if payload.lifecycle_stage not in transitions[old]:
                raise HTTPException(409,detail={"code":"invalid_lifecycle_transition","from":old,"to":payload.lifecycle_stage})
            await conn.execute(
                """UPDATE oriom7_commercialisation_cases SET lifecycle_stage=$3,updated_at=now()
                   WHERE org_id=$1::uuid AND case_id=$2::uuid""",org_id,case_id,payload.lifecycle_stage)
            await conn.execute(
                """INSERT INTO oriom7_commercialisation_case_events
                   (org_id,case_id,event_type,from_stage,to_stage,actor_subject,event_summary)
                   VALUES($1::uuid,$2::uuid,'stage_changed',$3,$4,$5,$6)""",
                org_id,case_id,old,payload.lifecycle_stage,subject,payload.event_summary)
    return {"case_id":case_id,"from_stage":old,"lifecycle_stage":payload.lifecycle_stage}

@router.post("/organisations/{org_id}/commercialisation-cases/{case_id}/participants",status_code=201)
async def add_commercialisation_participant(org_id: str,case_id: str,payload: CommercialisationParticipantRequest,
    request: Request,subject: str = Depends(authenticated_subject)):
    pool = await _member(request,org_id,subject,True)
    if not payload.organisation_name and not payload.person_name:
        raise HTTPException(422,detail={"code":"participant_name_required"})
    async with pool.acquire() as conn:
        async with conn.transaction():
            exists = await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid)",org_id,case_id)
            if not exists: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
            row = await conn.fetchrow(
                """INSERT INTO oriom7_commercialisation_case_participants
                   (org_id,case_id,participant_type,organisation_name,person_name,contact_reference,role_description)
                   VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7)
                   RETURNING participant_id::text,participant_type,organisation_name,person_name,consent_status,authority_status,created_at""",
                org_id,case_id,payload.participant_type,payload.organisation_name,payload.person_name,
                payload.contact_reference,payload.role_description)
            await conn.execute(
                """INSERT INTO oriom7_commercialisation_case_events
                   (org_id,case_id,event_type,actor_subject,event_summary)
                   VALUES($1::uuid,$2::uuid,'participant_added',$3,'Participant candidate added; consent and authority remain unverified')""",
                org_id,case_id,subject)
    return {**dict(row),"note":"Participant added as a candidate. Consent and authority have not been established."}

@router.post("/organisations/{org_id}/commercialisation-cases/{case_id}/evidence",status_code=201)
async def add_commercialisation_evidence(org_id: str,case_id: str,payload: CommercialisationEvidenceRequest,
    request: Request,subject: str = Depends(authenticated_subject)):
    pool = await _member(request,org_id,subject,True)
    if payload.source_url and not payload.source_url.startswith(("https://","http://")):
        raise HTTPException(422,detail={"code":"source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        async with conn.transaction():
            exists = await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid)",org_id,case_id)
            if not exists: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
            row = await conn.fetchrow(
                """INSERT INTO oriom7_commercialisation_case_evidence
                   (org_id,case_id,evidence_type,title,source_url,storage_reference,content_sha256,submitted_by)
                   VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8)
                   RETURNING evidence_id::text,evidence_type,title,evidence_status,content_sha256,created_at""",
                org_id,case_id,payload.evidence_type,payload.title,payload.source_url,
                payload.storage_reference,payload.content_sha256,subject)
            await conn.execute(
                """INSERT INTO oriom7_commercialisation_case_events
                   (org_id,case_id,event_type,actor_subject,event_summary)
                   VALUES($1::uuid,$2::uuid,'evidence_added',$3,'Evidence metadata added; verification remains pending')""",
                org_id,case_id,subject)
    return {**dict(row),"note":"Evidence metadata recorded. The underlying document and its legal significance have not been independently verified."}

@router.get("/organisations/{org_id}/commercialisation-cases/{case_id}/timeline")
async def commercialisation_case_timeline(org_id: str,case_id: str,request: Request,
    limit: int = Query(default=50,ge=1,le=200),offset: int = Query(default=0,ge=0),
    subject: str = Depends(authenticated_subject)):
    pool = await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        exists = await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid)",org_id,case_id)
        if not exists: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
        rows = await conn.fetch(
            """SELECT event_id::text,event_type,from_stage,to_stage,actor_subject,event_summary,metadata,created_at
               FROM oriom7_commercialisation_case_events WHERE org_id=$1::uuid AND case_id=$2::uuid
               ORDER BY created_at DESC LIMIT $3 OFFSET $4""",org_id,case_id,limit,offset)
    return {"events":[dict(x) for x in rows],"limit":limit,"offset":offset}



@router.get("/organisations/{org_id}/commercialisation-cases/{case_id}/matches")
async def match_commercialisation_case(org_id: str,case_id: str,request: Request,
    limit: int = Query(default=25,ge=1,le=100),
    subject: str = Depends(authenticated_subject)):
    """Explainable same-tenant candidate matching across institutional, TTO and corporate demand records."""
    pool = await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        case = await conn.fetchrow(
            """SELECT title,summary,technology_keywords,sector_tags,jurisdiction_codes,target_market
               FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid""",
            org_id,case_id)
        if not case: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
        demands = await conn.fetch(
            """SELECT demand_id::text AS candidate_id,organisation_name AS candidate_name,demand_type AS candidate_type,
                      description,technology_keywords,sector,geography,evidence_status
               FROM oriom7_corporate_demand_profiles
               WHERE org_id=$1::uuid AND status IN ('candidate','under_review','active')""",org_id)
        institutions = await conn.fetch(
            """SELECT institution_profile_id::text AS candidate_id,institution_name AS candidate_name,
                      institution_type AS candidate_type,technology_capabilities AS technology_keywords,
                      sectors,evidence_status,jurisdiction
               FROM oriom7_institution_partnership_profiles
               WHERE org_id=$1::uuid AND profile_status IN ('candidate','screened','qualified')""",org_id)
        listings = await conn.fetch(
            """SELECT l.listing_id::text AS candidate_id,l.title AS candidate_name,
                      'tto_licensing_listing'::text AS candidate_type,l.summary AS description,
                      l.technology_keywords,l.sector,l.jurisdiction,l.availability_status AS evidence_status,
                      t.institution_name
               FROM oriom7_technology_transfer_listings l
               JOIN oriom7_technology_transfer_offices t
                 ON t.org_id=l.org_id AND t.tto_id=l.tto_id
               WHERE l.org_id=$1::uuid AND l.availability_status NOT IN ('unavailable','withdrawn')""",org_id)
    case_terms = {str(x).strip().lower() for x in (case["technology_keywords"] or []) if str(x).strip()}
    case_sectors = {str(x).strip().lower() for x in (case["sector_tags"] or []) if str(x).strip()}
    case_text = (str(case["title"] or "")+" "+str(case["summary"] or "")).lower()
    case_geo = {str(x).strip().lower() for x in (case["jurisdiction_codes"] or []) if str(x).strip()}
    if case["target_market"]: case_geo.add(str(case["target_market"]).lower())
    results = []
    for category,rows in (("corporate_demand",demands),("institution",institutions),("tto_listing",listings)):
        for row in rows:
            terms = {str(x).strip().lower() for x in (row.get("technology_keywords") or []) if str(x).strip()}
            if row.get("sectors"):
                terms.update(str(x).strip().lower() for x in (row["sectors"] or []) if str(x).strip())
            shared = sorted(case_terms.intersection(terms))
            candidate_sector = str(row.get("sector") or "").lower()
            sector_match = bool(candidate_sector and candidate_sector in case_sectors)
            geo = str(row.get("geography") or row.get("jurisdiction") or "").lower()
            geo_match = bool(geo and any(g in geo or geo in g for g in case_geo))
            haystack = str(row.get("description") or "").lower()
            title_terms = [x for x in re.findall(r"[a-z0-9]{4,}",str(case["title"] or "").lower())]
            text_hits = sorted({x for x in title_terms if x in haystack})
            score = min(70,15*len(shared)) + (20 if sector_match else 0) + (10 if geo_match else 0) + min(10,2*len(text_hits))
            if score <= 0: continue
            evidence = str(row.get("evidence_status") or "unverified")
            results.append({
                "candidate_id":row["candidate_id"],"candidate_name":row["candidate_name"],
                "candidate_type":row.get("candidate_type") or category,"category":category,
                "score":min(100,score),
                "signals":{"shared_technology_keywords":shared,"sector_match":sector_match,
                           "geography_match":geo_match,"title_term_hits":text_hits},
                "evidence_status":evidence,
                "institution_name":row.get("institution_name"),
                "limitations":["Candidate match is based on tenant-entered profile fields, not independently verified external research.",
                               "A match does not establish rights ownership, authority, consent, commercial availability or willingness to transact."]
            })
    results.sort(key=lambda x:(x["score"],x["candidate_name"].lower()),reverse=True)
    return {"case_id":case_id,"matching_method":"deterministic_explainable_screening_v1",
            "candidate_count":len(results),"matches":results[:limit],
            "score_weights":{"shared_technology_keywords":"15 points each, capped at 70","sector_match":20,
                             "geography_match":10,"title_term_hits":"2 points each, capped at 10"},
            "note":"Scores prioritise candidates for human review; they are not AI conclusions, legal clearance or endorsements."}



class CaseResearchDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patent_query: str | None = Field(default=None, min_length=3, max_length=500)
    include_ukri: bool = True
    limit_per_source: int = Field(default=10, ge=1, le=30)


@router.post("/organisations/{org_id}/commercialisation-cases/{case_id}/research-discovery")
async def discover_research_for_commercialisation_case(
    org_id: str, case_id: str, payload: CaseResearchDiscoveryRequest,
    request: Request, subject: str = Depends(authenticated_subject)
):
    """Search public research and patent sources using a commercialisation case as context."""
    pool = await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        case = await conn.fetchrow(
            """SELECT title,summary,technology_keywords,sector_tags
               FROM oriom7_commercialisation_cases WHERE org_id=$1::uuid AND case_id=$2::uuid""",
            org_id,case_id)
    if not case: raise HTTPException(404,detail={"code":"commercialisation_case_not_found"})
    topic = " ".join([str(case["title"] or "")] + [str(x) for x in (case["technology_keywords"] or [])])
    results: dict[str,Any] = {"case_id":case_id,"query":topic,"publications":[],"research_institutions":[],
                              "ukri_research_records":[],"patent_applications":[],"limitations":[]}
    for provider in ("openalex","crossref"):
        query = PublicDataQuery(provider=provider,query_type="works_search",query_text=topic,limit=payload.limit_per_source)
        try:
            rows,source_url,metadata = await _execute(query)
            if provider == "openalex":
                profiles = [_openalex_profile(x) for x in rows if isinstance(x,dict)]
                results["publications"].extend(profiles)
                for profile in profiles: results["research_institutions"].extend(profile.get("institutions",[]))
            else:
                results["publications"].extend(_crossref_profile(x) for x in rows if isinstance(x,dict))
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO oriom7_public_data_queries
                       (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                       VALUES($1::uuid,$2,$3,'case_research_discovery',$4::jsonb,$5::jsonb,$6,$7)""",
                    org_id,subject,provider,json.dumps({"case_id":case_id,"topic":topic,"limit":payload.limit_per_source}),
                    json.dumps(metadata,default=str),len(rows),source_url)
        except HTTPException as exc:
            results["limitations"].append({"provider":provider,"code":exc.detail.get("code") if isinstance(exc.detail,dict) else "provider_error"})
    if payload.include_ukri:
        try:
            rows,source_url,metadata = await _ukri_gtr_search(topic,"awards",payload.limit_per_source)
            results["ukri_research_records"] = rows
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO oriom7_public_data_queries
                       (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                       VALUES($1::uuid,$2,'ukri_gtr_v3','case_research_discovery',$3::jsonb,$4::jsonb,$5,$6)""",
                    org_id,subject,json.dumps({"case_id":case_id,"topic":topic,"limit":payload.limit_per_source}),
                    json.dumps(metadata,default=str),len(rows),source_url)
        except HTTPException as exc:
            results["limitations"].append({"provider":"ukri_gtr_v3","code":exc.detail.get("code") if isinstance(exc.detail,dict) else "provider_error"})
    patent_query = payload.patent_query or str(case["title"] or "")
    if patent_query:
        try:
            patents,source_url = await _search_uspto(patent_query,0,payload.limit_per_source)
            await _audit_patent_query(pool,org_id,subject,"case_patent_discovery",
                {"case_id":case_id,"query":patent_query,"limit":payload.limit_per_source},patents,source_url)
            results["patent_applications"] = patents.get("patentFileWrapperDataBag",[]) if isinstance(patents,dict) else patents
            results["patent_source_url"] = source_url
        except HTTPException as exc:
            results["limitations"].append({"provider":"uspto_odp","code":exc.detail.get("code") if isinstance(exc.detail,dict) else "provider_error"})
    unique = {}
    for institution in results["research_institutions"]:
        key = institution.get("id") or institution.get("name")
        if key: unique[key] = institution
    results["research_institutions"] = list(unique.values())
    results["counts"] = {key:len(results[key]) for key in ("publications","research_institutions","ukri_research_records","patent_applications")}
    results["interpretation_warning"] = (
        "These are public-source discovery candidates. Publication authorship and affiliations do not establish current employment, "
        "IP ownership, institutional endorsement or licensing availability. Patent search results do not establish grant, validity, "
        "enforceability, current ownership or freedom to operate. Verify source records and rights with the institution and rights holders."
    )
    return results



class InstitutionIdentityDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    entity_type: str = Field(pattern="^(tto|institution_profile)$")
    local_entity_id: UUID
    institution_name: str = Field(min_length=2, max_length=240)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    limit: int = Field(default=10, ge=1, le=25)


def _identity_normalize(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", " ", value.lower())
    return re.sub(r"\b(the|of|and|for|university|universities|college)\b", " ", value).strip()


@router.post("/organisations/{org_id}/institution-identity-discovery")
async def discover_institution_identity_candidates(
    org_id: str, payload: InstitutionIdentityDiscoveryRequest,
    request: Request, subject: str = Depends(authenticated_subject)
):
    """Resolve tenant-owned institution/TTO records to candidate ROR registry identities."""
    pool = await _member(request,org_id,subject,True)
    table = "oriom7_technology_transfer_offices" if payload.entity_type == "tto" else "oriom7_institution_partnership_profiles"
    id_column = "tto_id" if payload.entity_type == "tto" else "institution_profile_id"
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            f"SELECT EXISTS(SELECT 1 FROM {table} WHERE org_id=$1::uuid AND {id_column}=$2::uuid)",
            org_id,payload.local_entity_id)
    if not exists: raise HTTPException(404,detail={"code":"institution_record_not_found"})
    params = {"query":payload.institution_name,"page":"1","page_size":str(payload.limit)}
    if payload.country_code: params["filter"] = f"locations.geonames_details.country_code:{payload.country_code.lower()}"
    data,source_url = await _get_json("https://api.ror.org/v2/organizations",params)
    if not isinstance(data,dict) or not isinstance(data.get("items"),list):
        raise HTTPException(502,detail={"code":"ror_unexpected_response"})
    local_name = _identity_normalize(payload.institution_name)
    candidates = []
    for row in data["items"][:payload.limit]:
        if not isinstance(row,dict) or not row.get("id"): continue
        names = row.get("names") or []
        primary = next((x.get("value") for x in names if isinstance(x,dict) and "ror_display" in (x.get("types") or [])),None)
        if not primary:
            primary = next((x.get("value") for x in names if isinstance(x,dict) and x.get("value")),None)
        if not primary: continue
        similarity = SequenceMatcher(None,local_name,_identity_normalize(primary)).ratio()
        country = next((x.get("geonames_details",{}).get("country_code") for x in (row.get("locations") or [])
                        if isinstance(x,dict) and isinstance(x.get("geonames_details"),dict)),None)
        candidate = {"external_id":row["id"],"candidate_name":primary,"country_code":country,
                     "name_similarity":round(similarity,4),"evidence_url":row["id"],
                     "types":row.get("types",[]),"status":"candidate"}
        candidates.append(candidate)
    async with pool.acquire() as conn:
        for item in candidates:
            await conn.execute(
                """INSERT INTO oriom7_institution_identity_candidates
                   (org_id,entity_type,local_entity_id,provider,external_id,candidate_name,candidate_country_code,
                    name_similarity,evidence_url,source_payload)
                   VALUES($1::uuid,$2,$3::uuid,'ror',$4,$5,$6,$7,$8,$9::jsonb)
                   ON CONFLICT(org_id,entity_type,local_entity_id,provider,external_id)
                   DO UPDATE SET candidate_name=EXCLUDED.candidate_name,candidate_country_code=EXCLUDED.candidate_country_code,
                     name_similarity=EXCLUDED.name_similarity,evidence_url=EXCLUDED.evidence_url,
                     source_payload=EXCLUDED.source_payload,updated_at=now()
                   WHERE oriom7_institution_identity_candidates.candidate_status='candidate'""",
                org_id,payload.entity_type,payload.local_entity_id,item["external_id"],item["candidate_name"],
                item["country_code"],item["name_similarity"],item["evidence_url"],json.dumps(item))
        rows = await conn.fetch(
            """SELECT candidate_id::text,external_id,candidate_name,candidate_country_code,
                      name_similarity,candidate_status,evidence_url
               FROM oriom7_institution_identity_candidates
               WHERE org_id=$1::uuid AND entity_type=$2 AND local_entity_id=$3::uuid
               ORDER BY name_similarity DESC, candidate_name LIMIT $4""",
            org_id,payload.entity_type,payload.local_entity_id,payload.limit)
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'ror','institution_identity_search',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id,subject,json.dumps({"entity_type":payload.entity_type,"local_entity_id":payload.local_entity_id,
                                      "institution_name":payload.institution_name,"country_code":payload.country_code}),
            json.dumps({"provider":"ror","records_returned":len(candidates)}),len(candidates),source_url)
    return {"entity_type":payload.entity_type,"local_entity_id":payload.local_entity_id,
            "candidates":[dict(row) for row in rows],"count":len(rows),
            "warning":"ROR matches are identity candidates only. Similarity is name-based and does not prove legal identity, ownership, institutional authority or a technology-transfer relationship. Human review is required."}



class InstitutionIdentityReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: str = Field(pattern="^(confirmed|rejected)$")
    review_notes: str = Field(min_length=5, max_length=3000)


@router.patch("/organisations/{org_id}/institution-identity-candidates/{candidate_id}")
async def review_institution_identity_candidate(
    org_id: str, candidate_id: UUID, payload: InstitutionIdentityReviewRequest,
    request: Request, subject: str = Depends(authenticated_subject)
):
    """Human review is required before a ROR candidate becomes a local institution identity."""
    pool = await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow(
                """SELECT entity_type,local_entity_id::text,external_id,candidate_name,candidate_status
                   FROM oriom7_institution_identity_candidates
                   WHERE org_id=$1::uuid AND candidate_id=$2::uuid FOR UPDATE""",org_id,str(candidate_id))
            if not row: raise HTTPException(404,detail={"code":"institution_identity_candidate_not_found"})
            if row["candidate_status"] != "candidate":
                raise HTTPException(409,detail={"code":"institution_identity_candidate_already_reviewed"})
            table = "oriom7_technology_transfer_offices" if row["entity_type"] == "tto" else "oriom7_institution_partnership_profiles"
            id_column = "tto_id" if row["entity_type"] == "tto" else "institution_profile_id"
            status = payload.decision
            ror_id = row["external_id"] if status == "confirmed" else None
            identity_status = "confirmed" if status == "confirmed" else "candidate"
            await conn.execute(
                """UPDATE oriom7_institution_identity_candidates
                   SET candidate_status=$3,reviewed_by=$4,reviewed_at=now(),review_notes=$5,updated_at=now()
                   WHERE org_id=$1::uuid AND candidate_id=$2::uuid""",
                org_id,str(candidate_id),status,subject,payload.review_notes)
            await conn.execute(
                f"""UPDATE {table} SET ror_id=$3,identity_status=$4
                    WHERE org_id=$1::uuid AND {id_column}=$2::uuid""",
                org_id,row["local_entity_id"],ror_id,identity_status)
    return {"candidate_id":str(candidate_id),"decision":status,
            "ror_id":ror_id,"note":"Human review decision recorded. This does not establish IP ownership, licensing rights or institutional authority."}


class GlobalInstitutionDirectorySearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=240)
    country_code: str | None = Field(default=None, pattern="^[A-Za-z]{2}$")
    limit: int = Field(default=20, ge=1, le=50)


@router.post("/organisations/{org_id}/global-institution-directory/search")
async def search_global_institution_directory(
    org_id: str, payload: GlobalInstitutionDirectorySearchRequest,
    request: Request, subject: str = Depends(authenticated_subject)
):
    """Search and cache public ROR institution records; results are not TTO endorsements."""
    pool = await _member(request,org_id,subject,False)
    params = {"query":payload.query,"page":"1","page_size":str(payload.limit)}
    if payload.country_code:
        params["filter"] = f"locations.geonames_details.country_code:{payload.country_code.lower()}"
    data,source_url = await _get_json("https://api.ror.org/v2/organizations",params)
    if not isinstance(data,dict) or not isinstance(data.get("items"),list):
        raise HTTPException(502,detail={"code":"ror_unexpected_response"})
    institutions=[]
    async with pool.acquire() as conn:
        for row in data["items"][:payload.limit]:
            if not isinstance(row,dict) or not row.get("id"): continue
            names=row.get("names") or []
            name=next((x.get("value") for x in names if isinstance(x,dict) and "ror_display" in (x.get("types") or [])),None)
            if not name:
                name=next((x.get("value") for x in names if isinstance(x,dict) and x.get("value")),None)
            if not name: continue
            locations=[x for x in row.get("locations",[]) if isinstance(x,dict)]
            geo=next((x.get("geonames_details") for x in locations if x.get("geonames_details")),{})
            website=next((x.get("value") for x in (row.get("links") or []) if isinstance(x,dict) and x.get("type")=="website"),None)
            item={"ror_id":row["id"],"institution_name":name,"aliases":[x.get("value") for x in names if isinstance(x,dict) and x.get("value")],
                  "institution_types":row.get("types",[]),"country_code":geo.get("country_code"),"city":geo.get("name"),
                  "website_url":website,"registry_url":row["id"],"source_payload":row}
            await conn.execute(
                """INSERT INTO oriom7_global_research_institutions
                   (ror_id,institution_name,aliases,institution_types,country_code,city,website_url,registry_url,source_payload)
                   VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9::jsonb)
                   ON CONFLICT(ror_id) DO UPDATE SET institution_name=EXCLUDED.institution_name,aliases=EXCLUDED.aliases,
                   institution_types=EXCLUDED.institution_types,country_code=EXCLUDED.country_code,city=EXCLUDED.city,
                   website_url=EXCLUDED.website_url,registry_url=EXCLUDED.registry_url,source_payload=EXCLUDED.source_payload,
                   source_retrieved_at=now(),updated_at=now()""",
                item["ror_id"],item["institution_name"],item["aliases"],item["institution_types"],item["country_code"],
                item["city"],item["website_url"],item["registry_url"],json.dumps(item["source_payload"]))
            item.pop("source_payload",None)
            institutions.append(item)
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'ror','global_institution_directory',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id,subject,json.dumps({"query":payload.query,"country_code":payload.country_code,"limit":payload.limit}),
            json.dumps({"provider":"ror"}),len(institutions),source_url)
    return {"institutions":institutions,"count":len(institutions),"source":"Research Organization Registry",
            "warning":"Registry records identify research organisations. They do not confirm an active technology transfer office, licensing mandate, contact validity or willingness to collaborate."}


@router.patch("/organisations/{org_id}/technology-transfer-listings/{listing_id}/publication")
async def set_licensing_listing_publication_status(
    org_id: str, listing_id: UUID, payload: ListingPublicationRequest,
    request: Request, subject: str = Depends(authenticated_subject)
):
    """Allow tenant-controlled publication of candidate listings after internal review."""
    pool = await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        if payload.publication_status == "published":
            eligible = await conn.fetchval(
                """SELECT EXISTS(
                     SELECT 1 FROM oriom7_technology_transfer_listings l
                     JOIN oriom7_technology_transfer_offices t ON t.org_id=l.org_id AND t.tto_id=l.tto_id
                     WHERE l.org_id=$1::uuid AND l.listing_id=$2::uuid
                       AND t.evidence_status='institution_confirmed' AND t.identity_status='confirmed')""",
                org_id,str(listing_id))
            if not eligible:
                raise HTTPException(409,detail={"code":"institution_identity_and_authority_confirmation_required"})
        row=await conn.fetchrow(
            """UPDATE oriom7_technology_transfer_listings SET publication_status=$3,updated_at=now()
               WHERE org_id=$1::uuid AND listing_id=$2::uuid
               RETURNING listing_id::text,publication_status,availability_status""",
            org_id,str(listing_id),payload.publication_status)
    if not row: raise HTTPException(404,detail={"code":"technology_transfer_listing_not_found"})
    return {**dict(row),"warning":"Publication status controls visibility only. It does not verify availability, rights, ownership or authority."}


@router.get("/organisations/{org_id}/licensing-marketplace")
async def search_licensing_marketplace(
    org_id: str, request: Request,
    keyword: str | None = Query(default=None,min_length=2,max_length=80),
    country_code: str | None = Query(default=None,pattern="^[A-Za-z]{2}$"),
    licensing_model: str | None = Query(default=None,pattern="^(exclusive|non_exclusive|field_limited|research_only|assignment|unspecified)$"),
    limit: int = Query(default=25,ge=1,le=100), offset: int = Query(default=0,ge=0),
    subject: str = Depends(authenticated_subject)
):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows=await conn.fetch(
            """SELECT l.listing_id::text,l.title,l.summary,l.technology_keywords,l.sector,l.jurisdiction,
                      l.patent_identifiers,l.licensing_model,l.availability_status,l.field_of_use,l.target_territories,
                      l.indicative_terms,l.institution_contact_url,l.source_url,l.publication_status,
                      t.institution_name,t.country_code,t.website_url,t.tto_url,t.evidence_status AS institution_evidence_status,
                      t.identity_status
               FROM oriom7_technology_transfer_listings l
               JOIN oriom7_technology_transfer_offices t ON t.org_id=l.org_id AND t.tto_id=l.tto_id
               WHERE l.org_id=$1::uuid AND l.publication_status='published'
                 AND l.availability_status NOT IN ('unavailable','withdrawn')
                 AND ($2::text IS NULL OR t.country_code=upper($2))
                 AND ($3::text IS NULL OR l.licensing_model=$3)
                 AND ($4::text IS NULL OR lower(l.title) LIKE '%'||lower($4)||'%'
                   OR lower(l.summary) LIKE '%'||lower($4)||'%'
                   OR EXISTS(SELECT 1 FROM unnest(l.technology_keywords) k WHERE lower(k) LIKE '%'||lower($4)||'%'))
               ORDER BY l.updated_at DESC LIMIT $5 OFFSET $6""",
            org_id,country_code,licensing_model,keyword,limit,offset)
        total=await conn.fetchval(
            """SELECT count(*) FROM oriom7_technology_transfer_listings l
               JOIN oriom7_technology_transfer_offices t ON t.org_id=l.org_id AND t.tto_id=l.tto_id
               WHERE l.org_id=$1::uuid AND l.publication_status='published'
                 AND l.availability_status NOT IN ('unavailable','withdrawn')
                 AND ($2::text IS NULL OR t.country_code=upper($2))
                 AND ($3::text IS NULL OR l.licensing_model=$3)
                 AND ($4::text IS NULL OR lower(l.title) LIKE '%'||lower($4)||'%'
                   OR lower(l.summary) LIKE '%'||lower($4)||'%'
                   OR EXISTS(SELECT 1 FROM unnest(l.technology_keywords) k WHERE lower(k) LIKE '%'||lower($4)||'%'))""",
            org_id,country_code,licensing_model,keyword)
    return {"listings":[dict(x) for x in rows],"total":total,"limit":limit,"offset":offset,
            "warning":"Marketplace entries are published by tenant users. Institution identity, listing authority and licensing availability must be independently confirmed."}

@router.get("/organisations/{org_id}/ip-demand-matches")
async def find_ip_asset_demand_matches(
    org_id: str,
    request: Request,
    ip_asset_id: str | None = Query(default=None),
    demand_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    subject: str = Depends(authenticated_subject),
):
    """Match tenant IP records to corporate demand using explainable metadata signals."""
    pool = await _member(request, org_id, subject, False)
    if not ip_asset_id and not demand_id:
        raise HTTPException(422, detail={"code": "ip_asset_id_or_demand_id_required"})
    async with pool.acquire() as conn:
        assets = await conn.fetch(
            """SELECT ip_asset_id::text,title,asset_type,jurisdiction,technology_keywords,
                      legal_status,ownership_status,recorded_owner,source_url,metadata
               FROM oriom7_ip_assets
               WHERE org_id=$1::uuid AND ($2::uuid IS NULL OR ip_asset_id=$2::uuid)
               ORDER BY updated_at DESC LIMIT $3""",
            org_id, ip_asset_id, limit if demand_id else 500)
        demands = await conn.fetch(
            """SELECT demand_id::text,demand_type,organisation_name,description,sector,
                      technology_keywords,geography,evidence_status,status,source_url
               FROM oriom7_corporate_demand_profiles
               WHERE org_id=$1::uuid AND status IN ('candidate','under_review','active')
                 AND ($2::uuid IS NULL OR demand_id=$2::uuid)
               ORDER BY updated_at DESC LIMIT $3""",
            org_id, demand_id, limit if ip_asset_id else 500)
    matches = []
    for asset in assets:
        asset_keywords = {str(x).strip().casefold() for x in (asset["technology_keywords"] or []) if str(x).strip()}
        metadata = asset["metadata"] if isinstance(asset["metadata"], dict) else {}
        asset_sector = str(metadata.get("sector") or "").strip()
        for demand in demands:
            demand_keywords = {str(x).strip().casefold() for x in (demand["technology_keywords"] or []) if str(x).strip()}
            shared = sorted(asset_keywords & demand_keywords)
            sector_match = bool(asset_sector and demand["sector"] and asset_sector.casefold() == demand["sector"].strip().casefold())
            jurisdiction_match = bool(asset["jurisdiction"] and demand["geography"]
                and asset["jurisdiction"].strip().casefold() == demand["geography"].strip().casefold())
            keyword_points = min(60, len(shared) * 15)
            score = keyword_points + (20 if sector_match else 0) + (20 if jurisdiction_match else 0)
            if score == 0:
                continue
            matches.append({
                "ip_asset": {
                    "id": asset["ip_asset_id"], "title": asset["title"], "asset_type": asset["asset_type"],
                    "jurisdiction": asset["jurisdiction"], "legal_status_recorded": asset["legal_status"],
                    "ownership_status_recorded": asset["ownership_status"], "recorded_owner": asset["recorded_owner"],
                    "source_url": asset["source_url"],
                },
                "demand_profile": {
                    "id": demand["demand_id"], "organisation_name": demand["organisation_name"],
                    "demand_type": demand["demand_type"], "sector": demand["sector"],
                    "geography": demand["geography"], "evidence_status": demand["evidence_status"],
                    "status": demand["status"], "source_url": demand["source_url"],
                },
                "candidate_score": score,
                "score_basis": [
                    *([{"factor": "shared_technology_keywords", "keywords": shared, "points": keyword_points}] if shared else []),
                    *([{"factor": "sector_match", "points": 20}] if sector_match else []),
                    *([{"factor": "jurisdiction_geography_match", "points": 20}] if jurisdiction_match else []),
                ],
                "verification_required": True,
            })
    matches.sort(key=lambda item: item["candidate_score"], reverse=True)
    return {
        "matches": matches[:limit],
        "count": min(len(matches), limit),
        "scoring": {
            "shared_technology_keywords": "15 points per exact case-insensitive keyword, capped at 60",
            "exact_sector_match": 20,
            "exact_jurisdiction_geography_match": 20,
            "maximum": 100,
        },
        "limitations": [
            "This is a tenant-scoped discovery screen, not a buyer match, offer, mandate or recommendation.",
            "Recorded legal status and ownership status are tenant-supplied fields and are not independently verified by this match.",
            "A match does not establish IP ownership, chain of title, licensing authority, freedom to operate, commercial availability or willingness to transact.",
            "Jurisdiction-to-geography comparison is a simple exact text match and may omit relevant territories.",
            "Assets without matching keywords, sector or jurisdiction metadata are not returned.",
        ],
    }


@router.get("/organisations/{org_id}/commercialisation-intelligence")
async def get_global_commercialisation_intelligence(
    org_id: str,
    request: Request,
    sector: str | None = Query(default=None, max_length=120),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
    subject: str = Depends(authenticated_subject),
):
    """Unify tenant-held technology, demand, IP and acquisition records for analyst triage."""
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        projects = await conn.fetch(
            """SELECT project_id::text,title,sector,technology_keywords,jurisdiction,target_market,
                      technology_readiness_level,market_readiness_level,development_stage,
                      evidence_status,workflow_status,updated_at
               FROM oriom7_technology_readiness_projects
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(coalesce(sector,''))=lower($2))
                 AND ($3::text IS NULL OR lower(title) LIKE '%'||lower($3)||'%'
                      OR lower(coalesce(description,'')) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($3)||'%'))
               ORDER BY updated_at DESC LIMIT $4""", org_id, sector, keyword, limit)
        opportunities = await conn.fetch(
            """SELECT opportunity_id::text,opportunity_type,title,sector,technology_keywords,geography,
                      evidence_status,workflow_status,updated_at
               FROM oriom7_technology_opportunities
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(coalesce(sector,''))=lower($2))
                 AND ($3::text IS NULL OR lower(title) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($3)||'%'))
               ORDER BY updated_at DESC LIMIT $4""", org_id, sector, keyword, limit)
        demands = await conn.fetch(
            """SELECT demand_id::text,organisation_name,demand_type,sector,geography,technology_keywords,
                      evidence_status,status,updated_at
               FROM oriom7_corporate_demand_profiles
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(coalesce(sector,''))=lower($2))
                 AND ($3::text IS NULL OR lower(organisation_name) LIKE '%'||lower($3)||'%'
                      OR lower(coalesce(description,'')) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(technology_keywords) k WHERE lower(k) LIKE '%'||lower($3)||'%'))
               ORDER BY updated_at DESC LIMIT $4""", org_id, sector, keyword, limit)
        assets = await conn.fetch(
            """SELECT a.ip_asset_id::text,a.asset_type,a.title,a.jurisdiction,a.technology_keywords,
                      a.legal_status,a.ownership_status,a.recorded_owner,a.updated_at,
                      p.risk_score,p.risk_band,p.commercial_readiness_score,p.commercial_readiness_band,p.assessed_at
               FROM oriom7_ip_assets a
               LEFT JOIN LATERAL (
                   SELECT risk_score,risk_band,commercial_readiness_score,commercial_readiness_band,assessed_at
                   FROM oriom7_patent_portfolio_assessments
                   WHERE org_id=a.org_id AND ip_asset_id=a.ip_asset_id
                   ORDER BY assessed_at DESC LIMIT 1
               ) p ON TRUE
               WHERE a.org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(coalesce(a.metadata->>'sector',''))=lower($2))
                 AND ($3::text IS NULL OR lower(a.title) LIKE '%'||lower($3)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(a.technology_keywords) k WHERE lower(k) LIKE '%'||lower($3)||'%'))
               ORDER BY a.updated_at DESC LIMIT $4""", org_id, sector, keyword, limit)
        screens = await conn.fetch(
            """SELECT s.screen_id::text,s.target_name,s.target_type,s.weighted_score,s.screening_status,
                      s.ip_asset_id::text,s.created_at,
                      p.risk_score AS linked_ip_risk_score,p.risk_band AS linked_ip_risk_band,
                      p.commercial_readiness_score AS linked_ip_commercial_readiness_score,
                      p.commercial_readiness_band AS linked_ip_commercial_readiness_band
               FROM oriom7_technology_acquisition_screens s
               LEFT JOIN LATERAL (
                   SELECT risk_score,risk_band,commercial_readiness_score,commercial_readiness_band
                   FROM oriom7_patent_portfolio_assessments
                   WHERE org_id=s.org_id AND ip_asset_id=s.ip_asset_id
                   ORDER BY assessed_at DESC LIMIT 1
               ) p ON TRUE
               WHERE s.org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(s.target_name) LIKE '%'||lower($2)||'%')
               ORDER BY s.created_at DESC LIMIT $3""", org_id, keyword, limit)
    return {
        "filters": {"sector": sector, "keyword": keyword, "limit_per_category": limit},
        "portfolio": {
            "technology_readiness_projects": [dict(x) for x in projects],
            "technology_opportunities": [dict(x) for x in opportunities],
            "corporate_demand_profiles": [dict(x) for x in demands],
            "ip_assets": [dict(x) for x in assets],
            "acquisition_screens": [dict(x) for x in screens],
        },
        "counts_returned": {
            "technology_readiness_projects": len(projects),
            "technology_opportunities": len(opportunities),
            "corporate_demand_profiles": len(demands),
            "ip_assets": len(assets),
            "acquisition_screens": len(screens),
        },
        "interpretation": {
            "purpose": "Consolidated analyst workspace view across tenant-held technology and commercialisation records.",
            "ranking": "Records are ordered by their source record update or creation timestamps; no cross-category investment ranking is calculated.",
            "evidence": "Evidence and readiness classifications may be user-entered and are not independently certified.",
            "limitations": [
                "This endpoint is tenant-scoped and only aggregates records already entered or imported into this tenant.",
                "It does not discover global institutions, buyers, investors, grants or funding availability.",
                "It does not establish ownership, chain of title, licensing authority, freedom to operate, buyer intent or willingness to transact.",
                "Patent portfolio scores are screening indicators, not legal opinions, patent valuations or investment recommendations.",
                "Missing assessments or evidence are not proof of low risk, poor quality or lack of commercial potential."
            ]
        }
    }

@router.post("/organisations/{org_id}/institution-spinout-discovery", status_code=200)
async def discover_institution_spinout_candidates(
    org_id: str,
    payload: InstitutionSpinoutDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Discover research-to-commercialisation signals; never assert spinout status."""
    pool = await _member(request, org_id, subject, True)
    result: dict[str, Any] = {
        "topic": payload.topic,
        "research_organisations": [],
        "research_outcomes": [],
        "eu_project_participants": [],
        "uk_company_candidates": [],
        "limitations": [],
    }

    async def audit(provider: str, query_type: str, metadata: dict[str, Any],
                    rows: list[dict[str, Any]], source_url: str) -> None:
        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6::jsonb,$7,$8)""",
                org_id, subject, provider, query_type,
                json.dumps({"topic": payload.topic, "country_code": payload.country_code,
                            "limit": payload.limit}),
                json.dumps(metadata, default=str), len(rows), source_url)

    for resource, output_key, query_type in (
        ("organisations", "research_organisations", "research_organisation_discovery"),
        ("outcomes", "research_outcomes", "research_outcome_discovery"),
    ):
        try:
            rows, source_url, metadata = await _ukri_gtr_search(payload.topic, resource, payload.limit)
            result[output_key] = rows
            await audit("ukri_gtr_v3", query_type, metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({
                "provider": "ukri_gtr_v3", "resource": resource,
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
            })

    try:
        rows, source_url, metadata = await _cordis_consortia(
            payload.topic, payload.country_code, payload.limit)
        result["eu_project_participants"] = rows
        await audit("cordis_eurio", "eu_project_participant_discovery", metadata, rows, source_url)
    except HTTPException as exc:
        result["limitations"].append({
            "provider": "cordis_eurio",
            "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
        })

    if payload.include_company_candidates:
        try:
            rows, source_url, metadata = await _companies_house_search(payload.topic, payload.limit)
            result["uk_company_candidates"] = rows
            await audit("companies_house", "spinout_company_candidate_discovery", metadata, rows, source_url)
        except HTTPException as exc:
            result["limitations"].append({
                "provider": "companies_house",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
            })

    result["counts"] = {
        "research_organisations": len(result["research_organisations"]),
        "research_outcomes": len(result["research_outcomes"]),
        "eu_project_participants": len(result["eu_project_participants"]),
        "uk_company_candidates": len(result["uk_company_candidates"]),
    }
    result["interpretation"] = {
        "status": "discovery_candidates_only",
        "meaning": "Records indicate research organisations, reported outcomes, EU project participation or company-register matches.",
        "not_established": [
            "university spinout status or institutional endorsement",
            "researcher employment or inventor identity",
            "IP ownership, chain of title or licensing authority",
            "current commercial availability, buyer intent or investor interest",
        ],
        "verification_required": [
            "confirm institution and relevant technology-transfer office through official institutional channels",
            "confirm spinout relationship and company identity with the institution and company",
            "confirm inventorship, ownership, assignments and licensing authority from authoritative IP records",
            "confirm commercialisation status and any active mandate directly with rights holders",
        ],
    }
    return result

@router.post("/organisations/{org_id}/researcher-inventor-discovery", status_code=200)
async def discover_researcher_inventor_candidates(
    org_id: str,
    payload: ResearcherInventorDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Discover publication authors and affiliations as candidates, not verified inventors."""
    pool = await _member(request, org_id, subject, True)
    filters = ["type:article"]
    if payload.institution_openalex_id:
        institution_id = payload.institution_openalex_id.strip()
        if not institution_id.startswith("https://openalex.org/I"):
            raise HTTPException(422, detail={"code": "invalid_openalex_institution_id"})
        filters.append(f"institutions.id:{institution_id}")
    if payload.from_year:
        filters.append(f"from_publication_date:{payload.from_year}-01-01")
    params: dict[str, str] = {
        "search": payload.topic,
        "filter": ",".join(filters),
        "per_page": str(min(payload.limit, 50)),
        "select": "id,doi,title,publication_year,authorships,topics,cited_by_count",
        "sort": "cited_by_count:desc",
    }
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.getenv("OPENALEX_API_KEY")
    if os.getenv("ORIOM7_OPENALEX_MAILTO"):
        params["mailto"] = os.getenv("ORIOM7_OPENALEX_MAILTO")
    data, source_url = await _get_json("https://api.openalex.org/works", params)
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise HTTPException(502, detail={"code": "openalex_works_unexpected_response"})

    people: dict[str, dict[str, Any]] = {}
    works = []
    for record in data["results"]:
        if not isinstance(record, dict):
            continue
        works.append({
            "openalex_work_id": record.get("id"),
            "doi": record.get("doi"),
            "title": record.get("title"),
            "publication_year": record.get("publication_year"),
            "cited_by_count": record.get("cited_by_count"),
        })
        for authorship in record.get("authorships", []) if isinstance(record.get("authorships"), list) else []:
            author = authorship.get("author") if isinstance(authorship, dict) else None
            if not isinstance(author, dict) or not author.get("id"):
                continue
            key = author["id"]
            item = people.setdefault(key, {
                "openalex_author_id": key,
                "display_name": author.get("display_name"),
                "orcid": author.get("orcid"),
                "works": [],
                "affiliations_observed": [],
                "source": "OpenAlex",
                "identity_status": "provider_author_record_unverified",
            })
            item["works"].append(record.get("id"))
            for inst in authorship.get("institutions", []) if isinstance(authorship.get("institutions"), list) else []:
                if isinstance(inst, dict):
                    affiliation = {
                        "openalex_institution_id": inst.get("id"),
                        "name": inst.get("display_name"),
                        "ror": inst.get("ror"),
                        "country_code": inst.get("country_code"),
                    }
                    if affiliation not in item["affiliations_observed"]:
                        item["affiliations_observed"].append(affiliation)

    researchers = list(people.values())
    metadata = {
        "provider": "openalex",
        "total": data.get("meta", {}).get("count") if isinstance(data.get("meta"), dict) else None,
        "works_returned": len(works),
        "distinct_author_records": len(researchers),
    }
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'openalex','researcher_inventor_candidate_discovery',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id, subject,
            json.dumps({"topic": payload.topic, "institution_openalex_id": payload.institution_openalex_id,
                        "from_year": payload.from_year, "limit": payload.limit}),
            json.dumps(metadata), len(researchers), source_url,
        )
    return {
        "topic": payload.topic,
        "researchers": researchers,
        "works": works,
        "counts": {"researchers": len(researchers), "works": len(works)},
        "source_url": source_url,
        "interpretation": {
            "status": "publication_author_candidates",
            "not_established": [
                "legal identity or current employment",
                "inventorship of any patent",
                "IP ownership or chain of title",
                "institutional endorsement or technology-transfer authority",
                "availability for collaboration or commercialisation",
            ],
            "verification_required": [
                "resolve identity with ORCID and the researcher's institution",
                "compare candidate authors with patent inventor records and verify independently",
                "confirm current affiliation and any relevant institutional IP policy",
                "verify patent assignments and rights-holder authority before commercial engagement",
            ],
        },
    }

@router.post("/organisations/{org_id}/orcid-public-profile")
async def get_orcid_public_researcher_profile(
    org_id: str,
    payload: ORCIDProfileRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    orcid = _normalise_orcid(payload.orcid)
    if not _valid_orcid_checksum(orcid):
        raise HTTPException(422, detail={"code": "invalid_orcid_checksum"})
    record, source_url = await _fetch_orcid_public_record(orcid)
    profile = _orcid_public_profile(record)
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'orcid','orcid_public_researcher_profile',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id, subject, json.dumps({"orcid": orcid}),
            json.dumps({"employment_records": len(profile["employments"]),
                        "education_records": len(profile["educations"]),
                        "works_returned": len(profile["works"])}),
            1, source_url,
        )
    return {
        "provider": "orcid_public_api_v3",
        "source_url": source_url,
        "profile": profile,
        "interpretation": {
            "status": "public_orcid_profile_retrieved",
            "not_established": [
                "legal identity beyond the ORCID record",
                "current employment where dates are absent or stale",
                "patent inventorship or IP ownership",
                "institutional endorsement or licensing authority",
            ],
            "limitations": [
                "only public ORCID fields are returned",
                "record content is user- or trusted-party supplied and may be incomplete or outdated",
                "ORCID identifier checksum validation does not prove control of the record",
            ],
            "verification_required": [
                "confirm identity and current affiliation directly with the researcher and institution",
                "review work identifiers and patent records independently",
                "confirm rights and authority with the relevant institution or rights holder",
            ],
        },
    }

@router.post("/organisations/{org_id}/researcher-identity-reconciliation")
async def reconcile_openalex_orcid_researcher_identity(
    org_id: str,
    payload: ResearcherIdentityReconciliationRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Compare provider-linked researcher identifiers and publication evidence; do not assert identity."""
    pool = await _member(request, org_id, subject, True)
    orcid = _normalise_orcid(payload.orcid)
    if not _valid_orcid_checksum(orcid):
        raise HTTPException(422, detail={"code": "invalid_orcid_checksum"})

    author_url = payload.openalex_author_id
    author, author_source_url = await _get_json(author_url, {})
    if not isinstance(author, dict) or author.get("id") != author_url:
        raise HTTPException(502, detail={"code": "openalex_author_unexpected_response"})
    author_orcid = _normalise_orcid(str(author.get("orcid") or "")) if author.get("orcid") else None

    orcid_record, orcid_source_url = await _fetch_orcid_public_record(orcid)
    orcid_profile = _orcid_public_profile(orcid_record)
    author_params = {
        "filter": f"authorships.author.id:{author_url}",
        "per_page": str(payload.works_limit),
        "select": "id,doi,title,publication_year,authorships",
        "sort": "publication_year:desc",
    }
    if os.getenv("OPENALEX_API_KEY"):
        author_params["api_key"] = os.getenv("OPENALEX_API_KEY")
    if os.getenv("ORIOM7_OPENALEX_MAILTO"):
        author_params["mailto"] = os.getenv("ORIOM7_OPENALEX_MAILTO")
    works_data, works_source_url = await _get_json("https://api.openalex.org/works", author_params)
    if not isinstance(works_data, dict) or not isinstance(works_data.get("results"), list):
        raise HTTPException(502, detail={"code": "openalex_author_works_unexpected_response"})

    def doi_set(items: list[dict[str, Any]]) -> set[str]:
        found = set()
        for item in items:
            doi = item.get("doi") if isinstance(item, dict) else None
            if isinstance(doi, str) and doi.strip():
                found.add(doi.strip().lower().replace("https://doi.org/", "").replace("http://doi.org/", ""))
        return found

    openalex_works = [item for item in works_data["results"] if isinstance(item, dict)]
    orcid_works = orcid_profile["works"]
    openalex_dois = doi_set(openalex_works)
    orcid_dois = set()
    for item in orcid_works:
        external = item.get("external_ids") if isinstance(item, dict) else None
        ids = external.get("external-id", []) if isinstance(external, dict) else []
        for identifier in ids if isinstance(ids, list) else []:
            if isinstance(identifier, dict) and str(identifier.get("external-id-type", "")).lower() == "doi":
                value = identifier.get("external-id-value")
                if isinstance(value, str) and value.strip():
                    orcid_dois.add(value.strip().lower().replace("https://doi.org/", "").replace("http://doi.org/", ""))

    shared_dois = sorted(openalex_dois & orcid_dois)
    author_name = author.get("display_name")
    orcid_name = orcid_profile.get("name")
    linked_identifier_match = bool(author_orcid and author_orcid == orcid)
    evidence = {
        "openalex_author_id": author_url,
        "openalex_display_name": author_name,
        "openalex_orcid": author_orcid,
        "orcid": orcid,
        "orcid_display_name": orcid_name,
        "openalex_orcid_identifier_exact_match": linked_identifier_match,
        "doi_overlap_count": len(shared_dois),
        "shared_dois": shared_dois[:payload.works_limit],
        "openalex_works_examined": len(openalex_works),
        "orcid_works_examined": len(orcid_works),
        "openalex_observed_institutions": author.get("last_known_institutions") or [],
    }
    if linked_identifier_match:
        classification = "provider_identifier_link_match"
    elif shared_dois:
        classification = "publication_identifier_overlap_only"
    else:
        classification = "insufficient_cross_source_linkage_evidence"
    result = {
        "classification": classification,
        "evidence": evidence,
        "identity_status": "candidate_reconciliation_not_independent_identity_verification",
        "limitations": [
            "OpenAlex ORCID identifiers and ORCID works are provider-recorded data and may be incomplete or outdated",
            "DOI overlap supports publication-record linkage only and does not prove the same natural person",
            "name similarity is reported as context only and is not used as an identity decision",
            "observed institutions do not establish current employment or institutional endorsement",
            "no researcher-to-inventor or graph relationship is created",
        ],
        "review_required": [
            "confirm the ORCID record and researcher identity directly",
            "review shared DOI records and author contribution evidence",
            "confirm current affiliation with the institution",
            "verify inventorship, ownership and licensing authority from authoritative records",
        ],
        "sources": [author_source_url, works_source_url, orcid_source_url],
    }
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'openalex+orcid','researcher_identity_reconciliation',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id, subject,
            json.dumps({"openalex_author_id": author_url, "orcid": orcid,
                        "works_limit": payload.works_limit}),
            json.dumps({"classification": classification,
                        "openalex_works_examined": len(openalex_works),
                        "orcid_works_examined": len(orcid_works),
                        "doi_overlap_count": len(shared_dois),
                        "identifier_match": linked_identifier_match}),
            len(shared_dois), works_source_url,
        )
    return result

@router.post("/organisations/{org_id}/researcher-identity-reviews", status_code=201)
async def create_researcher_identity_review(
    org_id: str,
    payload: ResearcherIdentityReviewCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if not payload.openalex_author_id and not payload.orcid:
        raise HTTPException(422, detail={"code": "researcher_identifier_required"})
    orcid = _normalise_orcid(payload.orcid) if payload.orcid else None
    if orcid and not _valid_orcid_checksum(orcid):
        raise HTTPException(422, detail={"code": "invalid_orcid_checksum"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_researcher_identity_reviews
               (org_id,openalex_author_id,orcid,display_name,candidate_classification,
                evidence,evidence_urls,created_by)
               VALUES($1::uuid,$2,$3,$4,$5,$6::jsonb,$7,$8)
               RETURNING review_id,org_id,openalex_author_id,orcid,display_name,
                         candidate_classification,review_status,evidence,evidence_urls,
                         reviewer_subject,reviewer_notes,reviewed_at,created_by,created_at,updated_at""",
            org_id, payload.openalex_author_id, orcid, payload.display_name.strip(),
            payload.candidate_classification, json.dumps(payload.evidence),
            payload.evidence_urls, subject,
        )
        await conn.execute(
            """INSERT INTO oriom7_researcher_identity_review_events
               (org_id,review_id,actor_subject,from_status,to_status,notes,evidence_delta)
               VALUES($1::uuid,$2::uuid,$3,NULL,'pending','Candidate created',$4::jsonb)""",
            org_id, str(row["review_id"]), subject, json.dumps(payload.evidence),
        )
    return dict(row)


@router.get("/organisations/{org_id}/researcher-identity-reviews")
async def list_researcher_identity_reviews(
    org_id: str,
    request: Request,
    review_status: str | None = Query(default=None, pattern="^(pending|needs_more_evidence|confirmed|rejected)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT review_id,openalex_author_id,orcid,display_name,candidate_classification,
                      review_status,evidence,evidence_urls,reviewer_subject,reviewer_notes,
                      reviewed_at,created_by,created_at,updated_at
               FROM oriom7_researcher_identity_reviews
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR review_status=$2)
               ORDER BY updated_at DESC LIMIT $3 OFFSET $4""",
            org_id, review_status, limit, offset,
        )
    return {"items": [dict(row) for row in rows], "limit": limit, "offset": offset}


@router.post("/organisations/{org_id}/researcher-identity-reviews/{review_id}/decision")
async def decide_researcher_identity_review(
    org_id: str,
    review_id: str,
    payload: ResearcherIdentityReviewDecisionRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    try:
        review_uuid = UUID(review_id)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "invalid_review_id"}) from exc
    async with pool.acquire() as conn:
        async with conn.transaction():
            current = await conn.fetchrow(
                """SELECT review_status FROM oriom7_researcher_identity_reviews
                   WHERE org_id=$1::uuid AND review_id=$2::uuid FOR UPDATE""",
                org_id, review_uuid,
            )
            if not current:
                raise HTTPException(404, detail={"code": "researcher_identity_review_not_found"})
            previous = current["review_status"]
            updated = await conn.fetchrow(
                """UPDATE oriom7_researcher_identity_reviews
                   SET review_status=$3,reviewer_subject=$4,reviewer_notes=$5,
                       evidence=evidence || $6::jsonb,
                       reviewed_at=now(),updated_at=now()
                   WHERE org_id=$1::uuid AND review_id=$2::uuid
                   RETURNING review_id,openalex_author_id,orcid,display_name,
                             candidate_classification,review_status,evidence,evidence_urls,
                             reviewer_subject,reviewer_notes,reviewed_at,created_by,created_at,updated_at""",
                org_id, review_uuid, payload.review_status, subject,
                payload.reviewer_notes, json.dumps(payload.evidence_delta),
            )
            await conn.execute(
                """INSERT INTO oriom7_researcher_identity_review_events
                   (org_id,review_id,actor_subject,from_status,to_status,notes,evidence_delta)
                   VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7::jsonb)""",
                org_id, review_uuid, subject, previous, payload.review_status,
                payload.reviewer_notes, json.dumps(payload.evidence_delta),
            )
    return dict(updated)


@router.get("/organisations/{org_id}/researcher-identity-reviews/{review_id}/events")
async def get_researcher_identity_review_events(
    org_id: str,
    review_id: str,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    try:
        review_uuid = UUID(review_id)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "invalid_review_id"}) from exc
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            """SELECT EXISTS(SELECT 1 FROM oriom7_researcher_identity_reviews
               WHERE org_id=$1::uuid AND review_id=$2::uuid)""",
            org_id, review_uuid,
        )
        if not exists:
            raise HTTPException(404, detail={"code": "researcher_identity_review_not_found"})
        rows = await conn.fetch(
            """SELECT event_id,actor_subject,from_status,to_status,notes,evidence_delta,created_at
               FROM oriom7_researcher_identity_review_events
               WHERE org_id=$1::uuid AND review_id=$2::uuid ORDER BY created_at ASC""",
            org_id, review_uuid,
        )
    return {"items": [dict(row) for row in rows]}

@router.post("/organisations/{org_id}/researcher-relationships", status_code=201)
async def propose_researcher_relationship(
    org_id: str,
    payload: ResearcherRelationshipCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    try:
        review_uuid = UUID(payload.researcher_review_id)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "invalid_researcher_review_id"}) from exc
    async with pool.acquire() as conn:
        review = await conn.fetchrow(
            """SELECT review_status,openalex_author_id,orcid,display_name
               FROM oriom7_researcher_identity_reviews
               WHERE org_id=$1::uuid AND review_id=$2::uuid""",
            org_id, review_uuid,
        )
        if not review:
            raise HTTPException(404, detail={"code": "researcher_identity_review_not_found"})
        allowed_ids = {value for value in (review["openalex_author_id"], review["orcid"]) if value}
        if payload.subject_identifier not in allowed_ids:
            raise HTTPException(422, detail={"code": "researcher_identifier_not_linked_to_review"})
        if review["review_status"] == "rejected":
            raise HTTPException(409, detail={"code": "rejected_researcher_candidate_cannot_be_linked"})
        status = "tenant_reviewed" if review["review_status"] == "confirmed" else "review_candidate"
        row = await conn.fetchrow(
            """INSERT INTO oriom7_researcher_relationship_edges
               (org_id,researcher_review_id,subject_identifier,subject_label,relationship_type,
                object_type,object_identifier,object_label,source_provider,source_url,
                evidence_status,evidence,created_by,reviewed_by,reviewed_at)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::jsonb,$13,
                      CASE WHEN $11='tenant_reviewed' THEN $13 ELSE NULL END,
                      CASE WHEN $11='tenant_reviewed' THEN now() ELSE NULL END)
               RETURNING *""",
            org_id, review_uuid, payload.subject_identifier, payload.subject_label or review["display_name"],
            payload.relationship_type, payload.object_type, payload.object_identifier,
            payload.object_label, payload.source_provider, payload.source_url, status,
            json.dumps(payload.evidence), subject,
        )
    return dict(row)


@router.get("/organisations/{org_id}/researcher-relationships")
async def list_researcher_relationships(
    org_id: str,
    request: Request,
    review_id: str | None = None,
    evidence_status: str | None = Query(default=None, pattern="^(review_candidate|tenant_reviewed|institution_confirmed|rights_holder_confirmed|rejected)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=100000),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    review_uuid = None
    if review_id:
        try:
            review_uuid = UUID(review_id)
        except ValueError as exc:
            raise HTTPException(422, detail={"code": "invalid_researcher_review_id"}) from exc
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT edge_id,researcher_review_id,subject_identifier,subject_label,
                      relationship_type,object_type,object_identifier,object_label,
                      source_provider,source_url,evidence_status,evidence,created_by,
                      reviewed_by,reviewed_at,created_at
               FROM oriom7_researcher_relationship_edges
               WHERE org_id=$1::uuid
                 AND ($2::uuid IS NULL OR researcher_review_id=$2::uuid)
                 AND ($3::text IS NULL OR evidence_status=$3)
               ORDER BY created_at DESC LIMIT $4 OFFSET $5""",
            org_id, review_uuid, evidence_status, limit, offset,
        )
    return {"items": [dict(row) for row in rows], "limit": limit, "offset": offset}

@router.get("/organisations/{org_id}/researcher-commercialisation-matches")
async def match_researchers_to_commercialisation_opportunities(
    org_id: str,
    request: Request,
    review_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    subject: str = Depends(authenticated_subject),
):
    """Explainable tenant-local matching of reviewed researchers to recorded demand/opportunities."""
    pool = await _member(request, org_id, subject, False)
    review_uuid = None
    if review_id:
        try:
            review_uuid = UUID(review_id)
        except ValueError as exc:
            raise HTTPException(422, detail={"code": "invalid_researcher_review_id"}) from exc
    async with pool.acquire() as conn:
        researchers = await conn.fetch(
            """SELECT review_id::text,display_name,openalex_author_id,orcid,evidence
               FROM oriom7_researcher_identity_reviews
               WHERE org_id=$1::uuid AND review_status='confirmed'
                 AND ($2::uuid IS NULL OR review_id=$2::uuid)
               ORDER BY updated_at DESC LIMIT $3""",
            org_id, review_uuid, limit,
        )
        edges = await conn.fetch(
            """SELECT researcher_review_id::text,relationship_type,object_type,
                      object_identifier,object_label,evidence_status,source_url
               FROM oriom7_researcher_relationship_edges
               WHERE org_id=$1::uuid AND evidence_status IN ('tenant_reviewed','institution_confirmed','rights_holder_confirmed')
                 AND ($2::uuid IS NULL OR researcher_review_id=$2::uuid)
               ORDER BY created_at DESC LIMIT 1000""",
            org_id, review_uuid,
        )
        demands = await conn.fetch(
            """SELECT demand_id::text,organisation_name,demand_type,sector,geography,
                      technology_keywords,evidence_status,status,source_url
               FROM oriom7_corporate_demand_profiles
               WHERE org_id=$1::uuid AND status IN ('candidate','under_review','active')
               ORDER BY updated_at DESC LIMIT 500""", org_id)
        opportunities = await conn.fetch(
            """SELECT opportunity_id::text,title,opportunity_type,sector,geography,
                      technology_keywords,evidence_status,workflow_status
               FROM oriom7_technology_opportunities
               WHERE org_id=$1::uuid AND workflow_status NOT IN ('closed','withdrawn')
               ORDER BY updated_at DESC LIMIT 500""", org_id)

    edge_map: dict[str, list[dict[str, Any]]] = {}
    for edge in edges:
        edge_map.setdefault(edge["researcher_review_id"], []).append(dict(edge))

    def terms(values: list[Any]) -> set[str]:
        result = set()
        for value in values:
            if isinstance(value, str):
                result.update(token.casefold() for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9+.#-]{2,}", value))
        return result

    matches = []
    for researcher in researchers:
        researcher_edges = edge_map.get(researcher["review_id"], [])
        if not researcher_edges:
            continue
        evidence_terms = terms([
            edge.get("object_label") or "" for edge in researcher_edges
            if edge.get("object_type") in {"technology", "research_project", "publication", "patent", "laboratory"}
        ])
        for edge in researcher_edges:
            evidence_terms.update(terms([edge.get("object_identifier") or ""]))
        if not evidence_terms:
            continue
        for demand in demands:
            keywords = {str(x).casefold() for x in (demand["technology_keywords"] or []) if str(x).strip()}
            shared = sorted(evidence_terms & keywords)
            if not shared:
                continue
            score = min(75, len(shared) * 25)
            matches.append({
                "researcher": {"review_id": researcher["review_id"], "display_name": researcher["display_name"],
                               "openalex_author_id": researcher["openalex_author_id"], "orcid": researcher["orcid"],
                               "identity_review_status": "confirmed"},
                "commercial_target": {"type": "corporate_demand", "id": demand["demand_id"],
                                      "name": demand["organisation_name"], "sector": demand["sector"],
                                      "geography": demand["geography"], "evidence_status": demand["evidence_status"],
                                      "workflow_status": demand["status"]},
                "candidate_score": score,
                "score_basis": [{"factor": "shared_exact_keywords", "keywords": shared, "points": score}],
                "relationship_evidence": researcher_edges,
                "verification_required": True,
            })
        for opportunity in opportunities:
            keywords = {str(x).casefold() for x in (opportunity["technology_keywords"] or []) if str(x).strip()}
            shared = sorted(evidence_terms & keywords)
            if not shared:
                continue
            score = min(75, len(shared) * 25)
            matches.append({
                "researcher": {"review_id": researcher["review_id"], "display_name": researcher["display_name"],
                               "openalex_author_id": researcher["openalex_author_id"], "orcid": researcher["orcid"],
                               "identity_review_status": "confirmed"},
                "commercial_target": {"type": "technology_opportunity", "id": opportunity["opportunity_id"],
                                      "name": opportunity["title"], "sector": opportunity["sector"],
                                      "geography": opportunity["geography"], "evidence_status": opportunity["evidence_status"],
                                      "workflow_status": opportunity["workflow_status"]},
                "candidate_score": score,
                "score_basis": [{"factor": "shared_exact_keywords", "keywords": shared, "points": score}],
                "relationship_evidence": researcher_edges,
                "verification_required": True,
            })
    matches.sort(key=lambda item: item["candidate_score"], reverse=True)
    return {
        "matches": matches[:limit],
        "count": min(len(matches), limit),
        "matching_method": "exact case-insensitive overlap between reviewed researcher relationship labels/identifiers and tenant demand/opportunity technology keywords",
        "limitations": [
            "Only researcher identity reviews marked confirmed and relationship edges marked tenant_reviewed or stronger are considered.",
            "A tenant review status is not independent identity or institutional verification.",
            "Keyword overlap is a discovery signal, not evidence of researcher interest, capacity, availability, buyer intent or commercial fit.",
            "This endpoint does not contact researchers, institutions or companies and does not create partnerships or graph edges.",
            "No cross-tenant records or public global marketplace data are queried.",
        ],
    }

@router.post("/organisations/{org_id}/institution-technology-capability-discovery", status_code=200)
async def discover_institution_technology_capabilities(
    org_id: str,
    payload: InstitutionTechnologyCapabilityRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Build an evidence-labelled institution capability profile from OpenAlex works."""
    pool = await _member(request, org_id, subject, True)
    institution_id = payload.institution_openalex_id.strip()
    if not re.fullmatch(r"https://openalex\.org/I[0-9A-Za-z]+", institution_id):
        raise HTTPException(422, detail={"code": "invalid_openalex_institution_id"})
    filters = [f"institutions.id:{institution_id}", "type:article"]
    if payload.from_year:
        filters.append(f"from_publication_date:{payload.from_year}-01-01")
    params: dict[str, str] = {
        "search": payload.topic,
        "filter": ",".join(filters),
        "per_page": str(payload.limit),
        "select": "id,doi,title,publication_year,authorships,topics,cited_by_count,type",
        "sort": "cited_by_count:desc",
    }
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.getenv("OPENALEX_API_KEY")
    if os.getenv("ORIOM7_OPENALEX_MAILTO"):
        params["mailto"] = os.getenv("ORIOM7_OPENALEX_MAILTO")
    data, source_url = await _get_json("https://api.openalex.org/works", params)
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise HTTPException(502, detail={"code": "openalex_institution_works_unexpected_response"})

    capabilities: dict[str, dict[str, Any]] = {}
    institution_records: dict[str, dict[str, Any]] = {}
    works = []
    for record in data["results"]:
        if not isinstance(record, dict):
            continue
        works.append({
            "openalex_work_id": record.get("id"), "doi": record.get("doi"),
            "title": record.get("title"), "publication_year": record.get("publication_year"),
            "cited_by_count": record.get("cited_by_count"),
        })
        for authorship in record.get("authorships", []) if isinstance(record.get("authorships"), list) else []:
            if not isinstance(authorship, dict):
                continue
            author = authorship.get("author") if isinstance(authorship.get("author"), dict) else {}
            for institution in authorship.get("institutions", []) if isinstance(authorship.get("institutions"), list) else []:
                if not isinstance(institution, dict) or institution.get("id") != institution_id:
                    continue
                institution_records[institution_id] = {
                    "openalex_id": institution.get("id"), "name": institution.get("display_name"),
                    "ror": institution.get("ror"), "country_code": institution.get("country_code"),
                }
                for topic in record.get("topics", []) if isinstance(record.get("topics"), list) else []:
                    if not isinstance(topic, dict):
                        continue
                    topic_id = topic.get("id") or topic.get("display_name")
                    if not topic_id:
                        continue
                    item = capabilities.setdefault(topic_id, {
                        "topic_id": topic.get("id"), "topic": topic.get("display_name"),
                        "field": (topic.get("field") or {}).get("display_name") if isinstance(topic.get("field"), dict) else None,
                        "domain": (topic.get("domain") or {}).get("display_name") if isinstance(topic.get("domain"), dict) else None,
                        "works": [], "author_records": {},
                    })
                    item["works"].append(record.get("id"))
                    if author.get("id"):
                        item["author_records"][author["id"]] = author.get("display_name")

    capability_rows = []
    for item in capabilities.values():
        capability_rows.append({
            "topic_id": item["topic_id"], "topic": item["topic"], "field": item["field"],
            "domain": item["domain"], "works_count": len(set(item["works"])),
            "author_record_count": len(item["author_records"]),
            "sample_work_ids": list(dict.fromkeys(item["works"]))[:10],
        })
    capability_rows.sort(key=lambda item: (item["works_count"], item["author_record_count"]), reverse=True)
    metadata = {
        "provider": "openalex", "institution_openalex_id": institution_id,
        "total_matching_works": data.get("meta", {}).get("count") if isinstance(data.get("meta"), dict) else None,
        "works_returned": len(works), "capability_topics": len(capability_rows),
    }
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'openalex','institution_technology_capability_discovery',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id, subject,
            json.dumps({"institution_openalex_id": institution_id, "topic": payload.topic,
                        "from_year": payload.from_year, "limit": payload.limit}),
            json.dumps(metadata), len(capability_rows), source_url,
        )
    return {
        "institution": institution_records.get(institution_id, {"openalex_id": institution_id, "name": None}),
        "query": {"topic": payload.topic, "from_year": payload.from_year},
        "capability_topics": capability_rows,
        "sample_works": works,
        "counts": {"works_returned": len(works), "capability_topics": len(capability_rows)},
        "source": {"provider": "OpenAlex", "source_url": source_url, "evidence_status": "bibliographic_observation"},
        "interpretation": {
            "status": "research_capability_candidates",
            "limitations": [
                "Publication topics are bibliographic classifications, not a verified current laboratory capability inventory.",
                "Author affiliation in a work does not establish current employment, institutional endorsement or authority to negotiate.",
                "Publication volume and citation counts are not technology readiness, patent ownership, commercial availability or licensing status.",
                "This endpoint does not discover TTO contact details, verify research facilities, or contact the institution.",
            ],
        },
    }

@router.post("/organisations/{org_id}/technology-transfer-office-discovery", status_code=200)
async def discover_technology_transfer_offices(
    org_id: str,
    payload: TTODiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Discover institutions and reconcile them with the tenant's manually verified TTO directory."""
    pool = await _member(request, org_id, subject, True)
    params: dict[str, str] = {
        "search": payload.query,
        "per_page": str(payload.limit),
        "select": "id,display_name,ror,country_code,type,homepage_url,works_count,cited_by_count",
    }
    if payload.country_code:
        params["filter"] = f"country_code:{payload.country_code.lower()}"
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.getenv("OPENALEX_API_KEY")
    if os.getenv("ORIOM7_OPENALEX_MAILTO"):
        params["mailto"] = os.getenv("ORIOM7_OPENALEX_MAILTO")
    data, source_url = await _get_json("https://api.openalex.org/institutions", params)
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise HTTPException(502, detail={"code": "openalex_institutions_unexpected_response"})

    candidates = []
    for item in data["results"]:
        if not isinstance(item, dict) or not item.get("display_name"):
            continue
        candidates.append({
            "openalex_id": item.get("id"),
            "institution_name": item.get("display_name"),
            "ror": item.get("ror"),
            "country_code": item.get("country_code"),
            "institution_type": item.get("type"),
            "official_homepage_url": item.get("homepage_url"),
            "works_count": item.get("works_count"),
            "cited_by_count": item.get("cited_by_count"),
            "evidence_status": "openalex_institution_candidate",
        })

    async with pool.acquire() as conn:
        directory = await conn.fetch(
            """SELECT tto_id::text,institution_name,country_code,website_url,tto_url,contact_url,
                      evidence_status,technology_focus
               FROM oriom7_technology_transfer_offices
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR country_code=upper($2))
               ORDER BY institution_name""",
            org_id, payload.country_code,
        )
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'openalex','technology_transfer_office_discovery',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id, subject,
            json.dumps({"query": payload.query, "country_code": payload.country_code, "limit": payload.limit}),
            json.dumps({"provider": "openalex", "total": data.get("meta", {}).get("count")
                        if isinstance(data.get("meta"), dict) else None,
                        "institutions_returned": len(candidates), "directory_records_checked": len(directory)}),
            len(candidates), source_url,
        )

    def norm(value: Any) -> str:
        return re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).strip()

    directory_by_name = {norm(row["institution_name"]): row for row in directory}
    results = []
    for candidate in candidates:
        record = directory_by_name.get(norm(candidate["institution_name"]))
        if record:
            candidate["tto_directory"] = {
                "tto_id": record["tto_id"],
                "evidence_status": record["evidence_status"],
                "website_url": record["website_url"],
                "tto_url": record["tto_url"],
                "contact_url": record["contact_url"],
                "technology_focus": record["technology_focus"],
            }
            candidate["tto_discovery_status"] = "tenant_directory_match"
        else:
            candidate["tto_directory"] = None
            candidate["tto_discovery_status"] = "institution_candidate_tto_not_verified"
        candidate["recommended_next_step"] = (
            "Review the existing tenant directory entry and independently confirm the TTO details."
            if record else
            "Visit the institution's official homepage and locate its technology transfer, innovation, enterprise or knowledge exchange office; add only verified details to the tenant directory."
        )
        candidate["suggested_search_phrases"] = [
            f"{candidate['institution_name']} technology transfer office",
            f"{candidate['institution_name']} research commercialisation licensing",
            f"{candidate['institution_name']} innovation enterprise knowledge exchange",
        ]
        results.append(candidate)

    return {
        "query": payload.query,
        "institutions": results,
        "count": len(results),
        "directory_reconciliation": {
            "tenant_directory_records_checked": len(directory),
            "matched_institutions": sum(1 for item in results if item["tto_directory"]),
            "unverified_tto_candidates": sum(1 for item in results if not item["tto_directory"]),
        },
        "source": {"provider": "OpenAlex", "source_url": source_url},
        "guardrails": [
            "OpenAlex institution records are discovery candidates, not TTO records.",
            "No TTO website, email address, phone number or licensing contact is inferred from an institution homepage.",
            "A directory match is a tenant-record match, not proof that the office is current or institution-authorised.",
            "Confirm TTO identity, contact route, licensing authority and institutional mandate using official institutional sources before outreach or reliance.",
        ],
    }

@router.post("/organisations/{org_id}/institution-venture-portfolio-discovery", status_code=200)
async def discover_institution_venture_portfolio(
    org_id: str,
    payload: InstitutionVenturePortfolioRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Discover company-register candidates associated by search terms, not verified spinouts."""
    pool = await _member(request, org_id, subject, True)
    result: dict[str, Any] = {
        "institution_name": payload.institution_name,
        "company_candidates": [],
        "research_outcomes": [],
        "limitations": [],
    }

    if payload.include_company_candidates:
        try:
            companies, source_url, metadata = await _companies_house_search(
                payload.institution_name, payload.limit
            )
            result["company_candidates"] = companies
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO oriom7_public_data_queries
                       (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                       VALUES($1::uuid,$2,'companies_house','institution_venture_portfolio_candidate_search',$3::jsonb,$4::jsonb,$5,$6)""",
                    org_id, subject,
                    json.dumps({"institution_name": payload.institution_name,
                                "country_code": payload.country_code, "limit": payload.limit}),
                    json.dumps(metadata, default=str), len(companies), source_url,
                )
        except HTTPException as exc:
            result["limitations"].append({
                "provider": "companies_house",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
            })

    try:
        outcomes, source_url, metadata = await _ukri_gtr_search(
            payload.institution_name, "outcomes", payload.limit
        )
        result["research_outcomes"] = outcomes
        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,'ukri_gtr_v3','institution_research_outcome_search',$3::jsonb,$4::jsonb,$5,$6)""",
                org_id, subject,
                json.dumps({"institution_name": payload.institution_name,
                            "country_code": payload.country_code, "limit": payload.limit}),
                json.dumps(metadata, default=str), len(outcomes), source_url,
            )
    except HTTPException as exc:
        result["limitations"].append({
            "provider": "ukri_gtr_v3",
            "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
        })

    result["counts"] = {
        "company_candidates": len(result["company_candidates"]),
        "research_outcomes": len(result["research_outcomes"]),
    }
    result["interpretation"] = {
        "status": "institution_association_candidates_only",
        "warning": (
            "Company-name search matches and research outcome records do not establish that a company is a university "
            "spinout, is owned or endorsed by the institution, received institutional investment, or has rights to "
            "commercialise a research result."
        ),
        "verification_required": [
            "Confirm the company-institution relationship directly with the institution and company.",
            "Verify incorporation, current status and persons with significant control using official registry records.",
            "Confirm IP ownership, assignments, licence rights and any institutional equity from authoritative documents.",
            "Confirm current operating status and any fundraising or partnership mandate directly with the company.",
        ],
    }
    return result

@router.post("/organisations/{org_id}/institution-innovation-ecosystem-discovery", status_code=200)
async def discover_institution_innovation_ecosystem(
    org_id: str,
    payload: InstitutionInnovationEcosystemRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Aggregate institution-associated public research and company candidates with explicit evidence limits."""
    pool = await _member(request, org_id, subject, True)
    result: dict[str, Any] = {
        "institution_name": payload.institution_name,
        "research_funding_records": [],
        "research_outcomes": [],
        "eu_research_projects": [],
        "company_candidates": [],
        "limitations": [],
    }

    async def collect(flag: bool, key: str, provider: str, resource: str, query_type: str):
        if not flag:
            return
        try:
            if provider == "companies_house":
                rows, source_url, metadata = await _companies_house_search(payload.institution_name, payload.limit)
            elif provider == "cordis_eurio":
                rows, source_url, metadata = await _cordis_consortia(
                    payload.institution_name, payload.country_code, payload.limit
                )
            else:
                rows, source_url, metadata = await _ukri_gtr_search(
                    payload.institution_name, resource, payload.limit
                )
            result[key] = rows
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO oriom7_public_data_queries
                       (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                       VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6::jsonb,$7,$8)""",
                    org_id, subject, provider, query_type,
                    json.dumps({"institution_name": payload.institution_name,
                                "country_code": payload.country_code, "limit": payload.limit}),
                    json.dumps(metadata, default=str), len(rows), source_url,
                )
        except HTTPException as exc:
            result["limitations"].append({
                "provider": provider,
                "resource": resource,
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error",
            })

    await collect(payload.include_research_funding, "research_funding_records",
                  "ukri_gtr_v3", "funds", "institution_research_funding_search")
    await collect(payload.include_research_outcomes, "research_outcomes",
                  "ukri_gtr_v3", "outcomes", "institution_research_outcome_search")
    await collect(payload.include_eu_projects, "eu_research_projects",
                  "cordis_eurio", "projects", "institution_eu_project_search")
    await collect(payload.include_company_candidates, "company_candidates",
                  "companies_house", "companies", "institution_company_name_candidate_search")

    async with pool.acquire() as conn:
        tto_rows = await conn.fetch(
            """SELECT tto_id::text,institution_name,institution_type,country_code,website_url,tto_url,
                      contact_url,evidence_status,technology_focus
               FROM oriom7_technology_transfer_offices
               WHERE org_id=$1::uuid
                 AND lower(institution_name)=lower($2)
                 AND ($3::text IS NULL OR country_code=upper($3))
               ORDER BY institution_name""",
            org_id, payload.institution_name, payload.country_code,
        )
    result["tenant_tto_directory_records"] = [dict(row) for row in tto_rows]
    result["counts"] = {
        key: len(result[key]) for key in (
            "research_funding_records", "research_outcomes", "eu_research_projects",
            "company_candidates", "tenant_tto_directory_records"
        )
    }
    result["evidence_interpretation"] = {
        "status": "public_record_discovery_candidates",
        "warning": (
            "Research awards, project participation, company-name matches and tenant directory entries do not prove "
            "university investment, spinout status, accelerator membership, ownership, endorsement, IP rights, "
            "licensing authority, or current willingness to transact."
        ),
        "not_discovered_as_verified_facts": [
            "university-affiliated venture capital funds",
            "institutional investment mandates and portfolio holdings",
            "accelerator or incubator membership",
            "venture studio participation",
            "spinout equity ownership",
        ],
        "verification_required": [
            "Confirm institutional relationships directly with the university and relevant company or programme.",
            "Verify current fund, accelerator and investment programme details from official institutional sources.",
            "Verify company status, investment, equity and governance from authoritative records.",
            "Verify IP chain of title and licensing authority before any transaction.",
        ],
    }
    return result

@router.post("/organisations/{org_id}/institutional-venture-entities", status_code=201)
async def create_institutional_venture_entity(
    org_id: str,
    payload: InstitutionalVentureEntityCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Record a sourced institutional venture entity; confirmation remains evidence-governed."""
    pool = await _member(request, org_id, subject, True)
    for url in (payload.website_url, payload.source_url):
        if url and not url.startswith(("https://", "http://")):
            raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    def clean(values: list[str], maximum: int) -> list[str]:
        result = list(dict.fromkeys(item.strip() for item in values if item.strip()))
        if any(len(item) > maximum for item in result):
            raise HTTPException(422, detail={"code": "directory_value_too_long"})
        return result
    stages = clean(payload.investment_stage, 80)
    sectors = clean(payload.sector_focus, 120)
    geographies = clean(payload.geography_focus, 120)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_institutional_venture_entities
               (org_id,created_by,institution_name,entity_name,entity_type,jurisdiction,country_code,
                website_url,investment_stage,sector_focus,geography_focus,mandate_summary,
                source_url,evidence_status,evidence_notes,metadata,source_checked_at)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16::jsonb,
                      CASE WHEN $13::text IS NOT NULL THEN now() ELSE NULL END)
               RETURNING entity_id::text,institution_name,entity_name,entity_type,country_code,
                         evidence_status,source_checked_at,created_at""",
            org_id, subject, payload.institution_name, payload.entity_name, payload.entity_type,
            payload.jurisdiction, payload.country_code.upper() if payload.country_code else None,
            payload.website_url, stages, sectors, geographies, payload.mandate_summary,
            payload.source_url, payload.evidence_status, payload.evidence_notes,
            json.dumps(payload.metadata),
        )
    return {**dict(row), "note": "Directory record saved. Evidence status is a tenant-entered assertion, not independent verification."}


@router.get("/organisations/{org_id}/institutional-venture-entities")
async def list_institutional_venture_entities(
    org_id: str,
    request: Request,
    institution_name: str | None = Query(default=None, min_length=2, max_length=240),
    entity_type: str | None = Query(default=None, pattern="^(university_venture_fund|institutional_investment_programme|corporate_venture_relationship|accelerator|incubator|venture_studio|endowment_investment_vehicle|spinout_portfolio)$"),
    country_code: str | None = Query(default=None, pattern="^[A-Za-z]{2}$"),
    evidence_status: str | None = Query(default=None, pattern="^(unverified|source_recorded|institution_confirmed)$"),
    keyword: str | None = Query(default=None, min_length=2, max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT entity_id::text,institution_name,entity_name,entity_type,jurisdiction,country_code,
                      website_url,investment_stage,sector_focus,geography_focus,mandate_summary,
                      source_url,source_checked_at,evidence_status,evidence_notes,metadata,created_at,updated_at
               FROM oriom7_institutional_venture_entities
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(institution_name)=lower($2))
                 AND ($3::text IS NULL OR entity_type=$3)
                 AND ($4::text IS NULL OR country_code=upper($4))
                 AND ($5::text IS NULL OR evidence_status=$5)
                 AND ($6::text IS NULL OR lower(entity_name) LIKE '%'||lower($6)||'%'
                      OR lower(coalesce(mandate_summary,'')) LIKE '%'||lower($6)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(sector_focus) x WHERE lower(x) LIKE '%'||lower($6)||'%'))
               ORDER BY institution_name,entity_name LIMIT $7 OFFSET $8""",
            org_id, institution_name, entity_type, country_code, evidence_status, keyword, limit, offset,
        )
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_institutional_venture_entities
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR lower(institution_name)=lower($2))
                 AND ($3::text IS NULL OR entity_type=$3)
                 AND ($4::text IS NULL OR country_code=upper($4))
                 AND ($5::text IS NULL OR evidence_status=$5)
                 AND ($6::text IS NULL OR lower(entity_name) LIKE '%'||lower($6)||'%'
                      OR lower(coalesce(mandate_summary,'')) LIKE '%'||lower($6)||'%'
                      OR EXISTS(SELECT 1 FROM unnest(sector_focus) x WHERE lower(x) LIKE '%'||lower($6)||'%'))""",
            org_id, institution_name, entity_type, country_code, evidence_status, keyword,
        )
    return {"institutional_venture_entities": [dict(row) for row in rows],
            "total": total, "limit": limit, "offset": offset,
            "evidence_note": "institution_confirmed is a tenant-recorded status and is not independently authenticated by this API."}

@router.post("/organisations/{org_id}/institutional-venture-entities/{entity_id}/mandates", status_code=201)
async def create_institutional_investment_mandate(
    org_id: str,
    entity_id: str,
    payload: InstitutionalInvestmentMandateCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if payload.ticket_min is not None and payload.ticket_max is not None and payload.ticket_max < payload.ticket_min:
        raise HTTPException(422, detail={"code": "ticket_max_must_be_greater_than_or_equal_to_ticket_min"})
    for url in (payload.application_url, payload.source_url):
        if url and not url.startswith(("https://", "http://")):
            raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    def clean(values: list[str], maximum: int) -> list[str]:
        items = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if any(len(value) > maximum for value in items):
            raise HTTPException(422, detail={"code": "mandate_value_too_long"})
        return items
    instruments = clean(payload.investment_instruments, 80)
    stages = clean(payload.investment_stages, 80)
    sectors = clean(payload.sector_restrictions, 120)
    geographies = clean(payload.geography_restrictions, 120)
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_institutional_venture_entities WHERE org_id=$1::uuid AND entity_id=$2::uuid)",
            org_id, entity_id,
        )
        if not exists:
            raise HTTPException(404, detail={"code": "institutional_venture_entity_not_found"})
        row = await conn.fetchrow(
            """INSERT INTO oriom7_institutional_investment_mandates
               (org_id,entity_id,created_by,mandate_name,investment_instruments,investment_stages,
                sector_restrictions,geography_restrictions,ticket_min,ticket_max,ticket_currency,
                eligibility_summary,application_url,application_status,application_deadline,
                funding_window_summary,decision_process_summary,publicly_disclosed_portfolio,
                source_url,source_checked_at,evidence_status,evidence_notes)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,
                      $18::jsonb,$19,CASE WHEN $19::text IS NOT NULL THEN now() ELSE NULL END,$20,$21)
               RETURNING mandate_id::text,entity_id::text,mandate_name,application_status,
                         application_deadline,evidence_status,source_checked_at,created_at""",
            org_id, entity_id, subject, payload.mandate_name, instruments, stages, sectors, geographies,
            payload.ticket_min, payload.ticket_max, payload.ticket_currency, payload.eligibility_summary,
            payload.application_url, payload.application_status, payload.application_deadline,
            payload.funding_window_summary, payload.decision_process_summary,
            json.dumps(payload.publicly_disclosed_portfolio), payload.source_url,
            payload.evidence_status, payload.evidence_notes,
        )
    return {**dict(row), "note": "Mandate snapshot recorded; current availability and terms require source verification."}


@router.get("/organisations/{org_id}/institutional-venture-entities/{entity_id}/mandates")
async def list_institutional_investment_mandates(
    org_id: str,
    entity_id: str,
    request: Request,
    application_status: str | None = Query(default=None, pattern="^(open|rolling|closed|invitation_only|not_stated)$"),
    evidence_status: str | None = Query(default=None, pattern="^(unverified|source_recorded|independently_reviewed|institution_confirmed)$"),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, False)
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_institutional_venture_entities WHERE org_id=$1::uuid AND entity_id=$2::uuid)",
            org_id, entity_id,
        )
        if not exists:
            raise HTTPException(404, detail={"code": "institutional_venture_entity_not_found"})
        rows = await conn.fetch(
            """SELECT mandate_id::text,entity_id::text,mandate_name,investment_instruments,
                      investment_stages,sector_restrictions,geography_restrictions,ticket_min,ticket_max,
                      ticket_currency,eligibility_summary,application_url,application_status,
                      application_deadline,funding_window_summary,decision_process_summary,
                      publicly_disclosed_portfolio,source_url,source_checked_at,evidence_status,
                      evidence_notes,created_at,updated_at
               FROM oriom7_institutional_investment_mandates
               WHERE org_id=$1::uuid AND entity_id=$2::uuid
                 AND ($3::text IS NULL OR application_status=$3)
                 AND ($4::text IS NULL OR evidence_status=$4)
               ORDER BY source_checked_at DESC NULLS LAST,created_at DESC LIMIT $5 OFFSET $6""",
            org_id, entity_id, application_status, evidence_status, limit, offset,
        )
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_institutional_investment_mandates
               WHERE org_id=$1::uuid AND entity_id=$2::uuid
                 AND ($3::text IS NULL OR application_status=$3)
                 AND ($4::text IS NULL OR evidence_status=$4)""",
            org_id, entity_id, application_status, evidence_status,
        )
    return {"mandates": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset,
            "evidence_note": "Application status and evidence classifications are recorded assertions; confirm current terms with the fund or institution."}

@router.post("/organisations/{org_id}/institutional-funding-matches")
async def match_institutional_funding_opportunities(
    org_id: str,
    payload: InstitutionalFundingMatchRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Rank tenant-recorded institutional mandates against explicit founder/company criteria."""
    pool = await _member(request, org_id, subject, False)
    criteria = {
        "founder_country_code": payload.founder_country_code.upper() if payload.founder_country_code else None,
        "founder_nationality_country_code": payload.founder_nationality_country_code.upper() if payload.founder_nationality_country_code else None,
        "incorporation_country_code": payload.incorporation_country_code.upper() if payload.incorporation_country_code else None,
        "company_stage": payload.company_stage.strip().casefold() if payload.company_stage else None,
        "sector": payload.sector.strip().casefold() if payload.sector else None,
        "technology_keywords": [x.strip().casefold() for x in payload.technology_keywords if x.strip()],
        "funding_amount": payload.funding_amount,
        "funding_currency": payload.funding_currency,
        "preferred_instruments": [x.strip().casefold() for x in payload.preferred_instruments if x.strip()],
        "programme_commitment": payload.programme_commitment.strip().casefold() if payload.programme_commitment else None,
    }
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT m.mandate_id::text,m.entity_id::text,m.mandate_name,m.investment_instruments,
                      m.investment_stages,m.sector_restrictions,m.geography_restrictions,
                      m.ticket_min,m.ticket_max,m.ticket_currency,m.eligibility_summary,
                      m.application_url,m.application_status,m.application_deadline,
                      m.funding_window_summary,m.decision_process_summary,m.source_url,
                      m.source_checked_at,m.evidence_status,m.evidence_notes,
                      e.entity_name,e.entity_type,e.institution_name,e.country_code AS entity_country_code,
                      e.website_url AS entity_website_url
               FROM oriom7_institutional_investment_mandates m
               JOIN oriom7_institutional_venture_entities e
                 ON e.entity_id=m.entity_id AND e.org_id=m.org_id
               WHERE m.org_id=$1::uuid
                 AND ($2::boolean OR m.application_status NOT IN ('closed'))
               ORDER BY m.source_checked_at DESC NULLS LAST,m.created_at DESC
               LIMIT 1000""",
            org_id, payload.include_closed,
        )

    def values(items: Any) -> set[str]:
        return {str(x).strip().casefold() for x in (items or []) if str(x).strip()}

    matches = []
    for row in rows:
        mandate = dict(row)
        reasons: list[str] = []
        unknowns: list[str] = []
        hard_mismatches: list[str] = []
        score = 0
        stages = values(mandate.get("investment_stages"))
        sectors = values(mandate.get("sector_restrictions"))
        geographies = values(mandate.get("geography_restrictions"))
        instruments = values(mandate.get("investment_instruments"))

        if criteria["company_stage"]:
            if not stages:
                unknowns.append("Investment stage is not specified by the mandate.")
            elif criteria["company_stage"] in stages:
                score += 20; reasons.append("Company stage exactly matches a recorded investment stage.")
            else:
                hard_mismatches.append("Company stage is not listed in the recorded investment stages.")

        if criteria["sector"]:
            if not sectors:
                unknowns.append("Sector restrictions/focus are not specified.")
            elif criteria["sector"] in sectors:
                score += 15; reasons.append("Sector exactly matches a recorded sector.")
            elif any(criteria["sector"] in item or item in criteria["sector"] for item in sectors):
                score += 8; reasons.append("Sector has a partial text match.")
            else:
                hard_mismatches.append("Sector does not match the recorded sector restrictions.")

        if criteria["technology_keywords"]:
            shared = sorted(set(criteria["technology_keywords"]) & sectors)
            if shared:
                score += min(15, 5 * len(shared))
                reasons.append("Shared exact mandate focus terms: " + ", ".join(shared))
            else:
                unknowns.append("No exact technology keyword overlap with the mandate's sector restrictions.")

        geo_codes = geographies
        geo_match = any(code in geo_codes for code in (
            criteria["founder_country_code"], criteria["incorporation_country_code"]
        ) if code)
        if geo_codes:
            if geo_match:
                score += 15; reasons.append("Founder or incorporation country matches a recorded geographic focus.")
            else:
                hard_mismatches.append("Founder/incorporation country does not match recorded geographic restrictions.")
        elif criteria["founder_country_code"] or criteria["incorporation_country_code"]:
            unknowns.append("Geographic eligibility is not specified in the mandate.")

        if criteria["funding_amount"] is not None:
            currency = mandate.get("ticket_currency")
            minimum, maximum = mandate.get("ticket_min"), mandate.get("ticket_max")
            if not currency or (minimum is None and maximum is None):
                unknowns.append("Ticket range or currency is incomplete.")
            elif criteria["funding_currency"] != currency:
                unknowns.append("Funding currency differs or is not supplied; no foreign-exchange conversion is performed.")
            elif (minimum is None or criteria["funding_amount"] >= float(minimum)) and (maximum is None or criteria["funding_amount"] <= float(maximum)):
                score += 20; reasons.append("Requested amount falls within the recorded ticket range.")
            else:
                hard_mismatches.append("Requested amount falls outside the recorded ticket range.")

        if criteria["preferred_instruments"]:
            shared = sorted(set(criteria["preferred_instruments"]) & instruments)
            if shared:
                score += 10; reasons.append("Preferred instrument matches: " + ", ".join(shared))
            elif instruments:
                hard_mismatches.append("No preferred instrument matches the recorded instruments.")
            else:
                unknowns.append("Investment instruments are not specified.")

        if criteria["programme_commitment"]:
            eligibility = str(mandate.get("eligibility_summary") or "").casefold()
            if criteria["programme_commitment"] in eligibility:
                score += 5; reasons.append("Commitment wording appears in the recorded eligibility summary.")
            else:
                unknowns.append("Programme commitment compatibility is not established by structured mandate fields.")

        status = mandate.get("application_status")
        deadline = mandate.get("application_deadline")
        if status == "closed" or (deadline and deadline < date.today()):
            hard_mismatches.append("Recorded application status is closed or its recorded deadline has passed.")
        elif status in ("open", "rolling"):
            score += 5; reasons.append("Mandate is recorded as open or rolling; confirm this remains current.")
        else:
            unknowns.append("Application availability is not stated.")

        score = min(score, 100)
        if hard_mismatches:
            fit = "mismatch"
        elif unknowns:
            fit = "provisional"
        else:
            fit = "potential_fit"
        matches.append({
            "mandate": mandate,
            "fit_score": score,
            "fit_status": fit,
            "matching_reasons": reasons,
            "hard_mismatches": hard_mismatches,
            "unknown_or_unverified_criteria": unknowns,
        })

    matches.sort(key=lambda item: (item["fit_status"] != "potential_fit",
                                   item["fit_status"] == "mismatch",
                                   -item["fit_score"]))
    return {
        "criteria": criteria,
        "matches": matches[:payload.limit],
        "total_evaluated": len(rows),
        "returned": min(len(matches), payload.limit),
        "methodology": {
            "score_maximum": 100,
            "weights": {"stage": 20, "sector": 15, "technology_terms": 15,
                        "geography": 15, "ticket_range": 20, "instrument": 10,
                        "commitment_text": 5, "open_or_rolling_status": 5},
            "note": "The listed weights are indicative and may sum above 100; final score is capped at 100. Missing fields are unknown, not matches. Exact text comparison is used; no semantic or FX inference is performed.",
        },
        "guardrails": [
            "This is a tenant-recorded mandate matching aid, not an eligibility determination, funding offer, investment recommendation or approval.",
            "Nationality, founder residence, incorporation, visa/work authorisation and programme rules may be distinct; only recorded geography focus is compared.",
            "Application status, deadlines, ticket sizes, portfolio disclosures and evidence labels may be stale or user-entered; verify with the official fund or institution.",
            "No fund or programme is contacted and no application is submitted.",
        ],
    }
