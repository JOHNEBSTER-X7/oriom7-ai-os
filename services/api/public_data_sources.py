"""Official public statistical and trade data adapters with bounded, tenant-audited queries."""
from __future__ import annotations
import json,re
from urllib.parse import urlencode
from uuid import UUID
import httpx
from fastapi import APIRouter,Depends,HTTPException,Query,Request
from pydantic import BaseModel,ConfigDict,Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/public-data",tags=["Public Data Providers"])
TIMEOUT=20.0
MAX_RESPONSE_BYTES=5_000_000
SOURCES={
 "world_bank":{"name":"World Bank Indicators API v2","status":"live_adapter","base_url":"https://api.worldbank.org/v2","auth":"none","coverage":"Indicator catalogue and country indicator time series","docs":"https://datahelpdesk.worldbank.org/knowledgebase/articles/889392"},
 "un_comtrade":{"name":"UN Comtrade Public API","status":"live_adapter","base_url":"https://comtradeapi.un.org/public/v1","auth":"none_for_public_preview","coverage":"Public preview trade records; maximum 500 rows","docs":"https://comtrade.un.org/en/api-docs"},
 "eurostat":{"name":"Eurostat Dissemination API","status":"live_adapter","base_url":"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0","auth":"none","coverage":"Public statistical datasets by dataset code and dimensions","docs":"https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-getting-started"},
 "imf":{"name":"International Monetary Fund","status":"catalogued_adapter_pending","base_url":"https://www.imf.org/external/datamapper/api/v1","auth":"varies_by_dataset","coverage":"Macro-financial indicators; endpoint and dataset mapping pending"},
 "oecd":{"name":"OECD Data Explorer","status":"catalogued_adapter_pending","base_url":"https://sdmx.oecd.org/public/rest/v1","auth":"none_for_public_datasets","coverage":"SDMX datasets; dataset-specific dimension mapping pending"},
 "ons":{"name":"UK Office for National Statistics","status":"catalogued_adapter_pending","base_url":"https://api.beta.ons.gov.uk/v1","auth":"none","coverage":"UK datasets and publications; dataset search mapping pending"},
 "us_census":{"name":"US Census Bureau","status":"catalogued_adapter_pending","base_url":"https://api.census.gov/data","auth":"key_optional_for_some_endpoints","coverage":"US demographic, economic and trade datasets; dataset-specific query mapping pending"},
 "wto":{"name":"World Trade Organization","status":"catalogued_adapter_pending","base_url":"https://api.wto.org","auth":"api_key_required_for_some_services","coverage":"Trade policy and tariff datasets; service entitlement and API key configuration pending"},
 "gleif":{"name":"Global Legal Entity Identifier Foundation","status":"live_adapter","base_url":"https://api.gleif.org/api/v1","auth":"none","coverage":"Legal Entity Identifier records and legal-name/country lookup"},
 "openalex":{"name":"OpenAlex","status":"live_adapter","base_url":"https://api.openalex.org","auth":"none_or_optional_api_key","coverage":"Scholarly works, authors, institutions, topics and funders"},
 "crossref":{"name":"Crossref REST API","status":"live_adapter","base_url":"https://api.crossref.org","auth":"none_or_optional_metadata_plus","coverage":"DOI-registered scholarly and publication metadata"},
 "uspto":{"name":"United States Patent and Trademark Office Open Data Portal","status":"live_adapter","base_url":"https://api.uspto.gov/api/v1/patent/applications/search","auth":"USPTO_ODP_API_KEY","coverage":"Patent application search through the dedicated patent-intelligence endpoint"},
 "epo":{"name":"European Patent Office OPS","status":"catalogued_adapter_pending","base_url":"https://ops.epo.org","auth":"oauth_client_credentials","coverage":"Patent bibliographic and legal event data; API credentials and quotas required"},
 "global_energy_monitor":{"name":"Global Energy Monitor","status":"catalogued_adapter_pending","base_url":"https://globalenergymonitor.org","auth":"dataset_specific","coverage":"Power, coal, oil, gas and other infrastructure datasets; licensed/API delivery to be assessed"}
}
class PublicDataQuery(BaseModel):
 model_config=ConfigDict(extra="forbid")
 provider:str=Field(pattern="^(world_bank|un_comtrade|eurostat|gleif|openalex|crossref)$")
 query_type:str=Field(pattern="^(indicator|trade_preview|dataset|entity_search|works_search)$")
 country_code:str|None=Field(default=None,pattern="^[A-Za-z0-9]{2,3}$")
 indicator_code:str|None=Field(default=None,pattern="^[A-Za-z0-9._-]{2,80}$")
 start_year:int|None=Field(default=None,ge=1960,le=2100)
 end_year:int|None=Field(default=None,ge=1960,le=2100)
 reporter_code:int|None=Field(default=None,ge=0,le=999)
 partner_code:int=Field(default=0,ge=0,le=999)
 commodity_code:str=Field(default="TOTAL",pattern="^[A-Za-z0-9.]{1,20}$")
 flow_code:str=Field(default="X",pattern="^(X|M|RX|RM)$")
 period:str|None=Field(default=None,pattern="^[0-9,]{4,40}$")
 dataset_code:str|None=Field(default=None,pattern="^[A-Za-z0-9_.-]{2,80}$")
 query_text:str|None=Field(default=None,min_length=2,max_length=300)
 api_key:str|None=Field(default=None,min_length=8,max_length=300)
 country_filter:str|None=Field(default=None,pattern="^[A-Za-z]{2}$")
 filters:dict[str,str]=Field(default_factory=dict)
 limit:int=Field(default=100,ge=1,le=500)

async def _member(request,org_id,subject,write=False):
 pool=getattr(request.app.state,"database_pool",None)
 if pool is None: raise HTTPException(503,detail={"code":"public_data_database_unavailable"})
 async with pool.acquire() as conn:
  row=await conn.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
  if not row: raise HTTPException(403,detail={"code":"organisation_access_denied"})
  if write and row["role"] not in {"owner","admin","member"}: raise HTTPException(403,detail={"code":"organisation_role_required"})
 return pool

async def _get_json(url,params):
 try:
  async with httpx.AsyncClient(timeout=TIMEOUT,follow_redirects=False,headers={"User-Agent":"ORIOM7-PublicData/1.0"}) as client:
   response=await client.get(url,params=params)
   response.raise_for_status()
   if len(response.content)>MAX_RESPONSE_BYTES: raise HTTPException(502,detail={"code":"public_data_response_too_large"})
   return response.json(),str(response.url)
 except HTTPException: raise
 except (httpx.HTTPError,ValueError) as exc:
  raise HTTPException(502,detail={"code":"public_data_provider_unavailable","provider_url":url,"failure_type":type(exc).__name__}) from exc

async def _execute(payload):
 if payload.provider=="gleif":
  if payload.query_type!="entity_search" or not payload.query_text:
   raise HTTPException(422,detail={"code":"gleif_requires_entity_name"})
  params={"filter[entity.legalName]":payload.query_text,"page[number]":"1","page[size]":str(min(payload.limit,200))}
  if payload.country_filter: params["filter[entity.legalAddress.country]"]=payload.country_filter.upper()
  data,source_url=await _get_json("https://api.gleif.org/api/v1/lei-records",params)
  if not isinstance(data,dict) or not isinstance(data.get("data"),list):
   raise HTTPException(502,detail={"code":"gleif_unexpected_response"})
  return data["data"],source_url,{"provider":"gleif","pagination":data.get("links",{}),"matching_warning":"Name matches require manual verification against jurisdiction, registration number and address."}
 if payload.provider=="openalex":
  if payload.query_type!="works_search" or not payload.query_text:
   raise HTTPException(422,detail={"code":"openalex_requires_search_text"})
  params={"search":payload.query_text,"per_page":str(min(payload.limit,100))}
  openalex_key=__import__("os").getenv("OPENALEX_API_KEY")
  if openalex_key: params["api_key"]=openalex_key
  mailto=__import__("os").getenv("ORIOM7_OPENALEX_MAILTO")
  if mailto: params["mailto"]=mailto
  data,source_url=await _get_json("https://api.openalex.org/works",params)
  if not isinstance(data,dict) or not isinstance(data.get("results"),list):
   raise HTTPException(502,detail={"code":"openalex_unexpected_response"})
  return data["results"],source_url,{"provider":"openalex","meta":data.get("meta")}
 if payload.provider=="crossref":
  if payload.query_type!="works_search" or not payload.query_text:
   raise HTTPException(422,detail={"code":"crossref_requires_search_text"})
  params={"query":payload.query_text,"rows":str(min(payload.limit,1000))}
  if payload.api_key:
   # Crossref Metadata Plus keys belong in a header, never in query history or URLs.
   try:
    async with httpx.AsyncClient(timeout=TIMEOUT,follow_redirects=False,headers={"User-Agent":"ORIOM7-PublicData/1.0","crossref-api-key":f"Bearer {payload.api_key}"}) as client:
     response=await client.get("https://api.crossref.org/works",params=params)
     response.raise_for_status()
     if len(response.content)>MAX_RESPONSE_BYTES: raise HTTPException(502,detail={"code":"public_data_response_too_large"})
     data=response.json(); source_url=str(response.url)
   except HTTPException: raise
   except (httpx.HTTPError,ValueError) as exc:
    raise HTTPException(502,detail={"code":"public_data_provider_unavailable","provider_url":"https://api.crossref.org/works","failure_type":type(exc).__name__}) from exc
  else:
   data,source_url=await _get_json("https://api.crossref.org/works",params)
  message=data.get("message",{}) if isinstance(data,dict) else {}
  if not isinstance(message,dict) or not isinstance(message.get("items"),list):
   raise HTTPException(502,detail={"code":"crossref_unexpected_response"})
  return message["items"],source_url,{"provider":"crossref","total_results":message.get("total-results"),"items_per_page":message.get("items-per-page")}
 if payload.provider=="world_bank":
  if payload.query_type!="indicator" or not payload.country_code or not payload.indicator_code:
   raise HTTPException(422,detail={"code":"world_bank_requires_country_and_indicator"})
  country=payload.country_code.lower()
  url=f"https://api.worldbank.org/v2/country/{country}/indicator/{payload.indicator_code}"
  params={"format":"json","per_page":str(min(payload.limit,1000))}
  if payload.start_year or payload.end_year:
   params["date"]=f"{payload.start_year or 1960}:{payload.end_year or 2100}"
  data,source_url=await _get_json(url,params)
  if not isinstance(data,list) or len(data)<2 or not isinstance(data[1],list):
   raise HTTPException(502,detail={"code":"world_bank_unexpected_response"})
  metadata=data[0] if isinstance(data[0],dict) else {}
  rows=data[1][:payload.limit]
  return rows,source_url,{"provider":"world_bank","indicator":payload.indicator_code,"country":country,"pagination":metadata}
 if payload.provider=="un_comtrade":
  if payload.query_type!="trade_preview" or payload.reporter_code is None or not payload.period:
   raise HTTPException(422,detail={"code":"comtrade_requires_reporter_and_period"})
  url="https://comtradeapi.un.org/public/v1/preview/C/A/HS"
  params={"reporterCode":payload.reporter_code,"period":payload.period,"partnerCode":payload.partner_code,
   "cmdCode":payload.commodity_code,"flowCode":payload.flow_code}
  data,source_url=await _get_json(url,params)
  if not isinstance(data,dict) or not isinstance(data.get("data"),list):
   raise HTTPException(502,detail={"code":"comtrade_unexpected_response"})
  rows=data["data"][:min(payload.limit,500)]
  return rows,source_url,{"provider":"un_comtrade","count":data.get("count"),"elapsed_time":data.get("elapsedTime"),"preview_limit":500}
 if payload.provider=="eurostat":
  if payload.query_type!="dataset" or not payload.dataset_code:
   raise HTTPException(422,detail={"code":"eurostat_requires_dataset_code"})
  url=f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{payload.dataset_code}"
  params={"lang":"en","format":"JSON"}
  for key,value in payload.filters.items():
   if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,40}",key) or len(value)>300:
    raise HTTPException(422,detail={"code":"invalid_eurostat_filter"})
   params[key]=value
  data,source_url=await _get_json(url,params)
  if not isinstance(data,dict): raise HTTPException(502,detail={"code":"eurostat_unexpected_response"})
  return [data],source_url,{"provider":"eurostat","dataset_code":payload.dataset_code,"format":"JSON-stat"}
 raise HTTPException(422,detail={"code":"provider_not_implemented"})

@router.get("/providers")
async def provider_catalogue():
 return {"providers":[{"id":k,**v} for k,v in SOURCES.items()],
  "status_note":"Only providers marked live_adapter are callable through this API. Other entries are a roadmap catalogue, not connected services."}

@router.post("/organisations/{org_id}/queries",status_code=201)
async def query_public_data(org_id:str,payload:PublicDataQuery,request:Request,
 subject:str=Depends(authenticated_subject)):
 pool=await _member(request,org_id,subject,True)
 if payload.start_year and payload.end_year and payload.start_year>payload.end_year:
  raise HTTPException(422,detail={"code":"invalid_year_range"})
 rows,source_url,metadata=await _execute(payload)
 safe_params=payload.model_dump(exclude_none=True)
 safe_params.pop("api_key",None)
 async with pool.acquire() as conn:
  row=await conn.fetchrow("""INSERT INTO oriom7_public_data_queries
   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
   VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6::jsonb,$7,$8)
   RETURNING query_id::text,retrieved_at""",org_id,subject,payload.provider,payload.query_type,
   json.dumps(safe_params),json.dumps(metadata,default=str),len(rows),source_url)
 return {"query_id":row["query_id"],"retrieved_at":row["retrieved_at"],"provider":payload.provider,
  "query_type":payload.query_type,"source_url":source_url,"metadata":metadata,"result_count":len(rows),
  "results":rows,"warning":"Official-source API output is reproduced as received. Validate units, revision status, definitions and licensing before business or policy decisions."}

@router.get("/organisations/{org_id}/queries")
async def list_queries(org_id:str,request:Request,limit:int=Query(default=20,ge=1,le=100),
 subject:str=Depends(authenticated_subject)):
 pool=await _member(request,org_id,subject)
 async with pool.acquire() as conn:
  rows=await conn.fetch("""SELECT query_id::text,provider,query_type,query_parameters,response_metadata,
   result_count,source_url,retrieved_at FROM oriom7_public_data_queries
   WHERE org_id=$1::uuid ORDER BY retrieved_at DESC LIMIT $2""",org_id,limit)
 return {"queries":[dict(x) for x in rows]}
