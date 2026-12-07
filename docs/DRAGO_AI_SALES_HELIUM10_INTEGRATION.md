# DRAGO AI SALES — Helium 10 Commerce Intelligence Integration

**Status:** Architecture specification / integration workstream  
**Parent platform:** ORIOM7 — DX Global Commerce Agentic Operating System (GCAOS)  
**Integration:** Optional Helium 10 MCP connector  
**Principle:** Helium 10 is a specialist data provider, not the platform's core dependency.

## 1. Objective

Add Helium 10's marketplace intelligence to DRAGO AI SALES so merchants and DRAGO X businesses can discover demand, research products and competitors, improve marketplace search visibility, optimise listings and advertising, and measure traffic and conversion performance.

DRAGO AI SALES is intended to support commerce across all industries, verticals, sub-industries, sub-verticals, hybrid categories and sub-hybrids, including physical goods, digital goods, SaaS, industrial products, commodities and services. Helium 10 contributes marketplace-specific intelligence where its data coverage exists; it does not provide universal SEO, traffic or demand data for every industry or sales channel.

## 2. Integration decision

Use an adapter-based, provider-neutral architecture:

- Add a Helium 10 MCP connector behind a DRAGO Commerce Intelligence Provider interface.
- Connect using Helium 10's official MCP endpoint and supported authentication/OAuth flow, subject to the merchant's eligible Helium 10 subscription and account authorisation.
- Do not scrape Helium 10's website or reverse-engineer private endpoints.
- Do not assume a general-purpose REST API exists. Use the documented MCP interface unless Helium 10 separately supplies and licenses an API contract.
- Keep Helium 10 optional. DRAGO's own SEO, analytics, search, product taxonomy and other marketplace connectors must continue to work without it.
- Keep provider credentials and OAuth tokens in the server-side secret store; never expose them to browsers, prompts, logs or source control.
- Apply per-tenant and per-account authorisation, usage metering, quotas, caching and audit logs.

Official reference: https://kb.helium10.com/hc/en-us/articles/51580564409883-Getting-Started-with-Helium-10-MCP

## 3. Functional capabilities to expose through DRAGO

### A. Marketplace product and market research
- Product discovery and filtering.
- Niche and category opportunity research.
- Competitor discovery and ASIN/item analysis.
- Product demand, sales and revenue estimates where supplied by Helium 10.
- Product status and listing detail retrieval.
- Product opportunity and competitor comparison reports.

### B. Marketplace keyword intelligence and SEO
- Seed-keyword expansion and long-tail discovery.
- Reverse-ASIN keyword research.
- Competitor keyword overlap and gap analysis.
- Search volume, CPC and keyword trend metrics where available.
- Organic and sponsored keyword visibility.
- Keyword tracking and ranking history.
- Keyword indexing checks.
- Marketplace listing keyword coverage and quality analysis.
- Listing title, bullets, description and backend search-term recommendations.
- Keyword prioritisation using demand, competition and conversion signals.

### C. Traffic, conversion and search-query analytics
- Amazon store-level sessions, page views and conversion rates.
- Amazon product-level traffic series.
- Search-query impressions, clicks, click-through rates and conversions where account permissions allow.
- Organic-versus-paid traffic and performance diagnostics where exposed by the connected data.
- Traffic-drop investigation and opportunity recommendations.
- Conversion-funnel analysis using available marketplace metrics.

### D. Advertising intelligence
- Campaign and keyword performance analysis.
- ACoS, TACoS and ROAS analysis where available.
- Bid, budget and campaign optimisation recommendations.
- Negative keyword opportunities.
- Rules-based automation and dayparting capabilities where supported.
- Explicit human approval before any campaign changes are applied.

### E. Commerce operations and profitability
- Product and account P&L analytics.
- SKU/product profitability and fee breakdowns.
- Inventory values, stock health and sales velocity.
- Listing and account monitoring.
- Review and customer feedback analysis.
- Buy Box and seller reputation signals.
- TikTok Shop product and creator discovery where supported.
- Walmart marketplace analytics where supported.

## 4. Marketplace and coverage boundaries

The initial connector must explicitly declare platform, marketplace, metric and tool coverage rather than implying universal availability.

Helium 10's published MCP documentation identifies Amazon marketplaces including UK, US, Germany, Japan, Canada, Australia, France, Spain, Italy, Netherlands, Poland, Sweden and Mexico; Walmart US; and TikTok Shop US. Tool availability differs by marketplace and account permissions. Traffic analytics described in the documentation are Amazon store/product traffic metrics; do not represent them as website-wide analytics or traffic metrics for every marketplace.

Helium 10 is therefore one specialist connector in a broader DRAGO ecosystem. It is not the global SEO engine for all DRAGO X stores.

## 5. DRAGO's independent Global SEO & Traffic Growth Engine

Build a first-party, channel-neutral engine alongside the Helium 10 adapter. Its purpose is to support DRAGO-owned storefronts and merchants across the full DRAGO industry taxonomy.

Core modules:
1. **SEO Technical Audit:** crawl authorised merchant domains; inspect status codes, redirects, canonical tags, robots directives, sitemap coverage, page speed/Core Web Vitals data, structured data and indexability.
2. **Content & On-Page SEO:** titles, meta descriptions, headings, product descriptions, image alt text, internal links, schema and multilingual content.
3. **Keyword & Search Demand Intelligence:** combine licensed search data, approved search APIs, first-party Search Console data and marketplace-specific providers.
4. **Product Feed & Catalogue Optimisation:** normalise titles, attributes, identifiers, categories, variants, availability, pricing and channel feed requirements.
5. **Marketplace SEO Adapters:** Helium 10 for supported Amazon/Walmart/TikTok workflows; additional official marketplace APIs/providers can be added independently.
6. **Traffic Acquisition Analytics:** connect consented/authorised analytics and ad accounts to measure organic, paid, referral, social, email and direct acquisition.
7. **Conversion Rate Optimisation:** landing-page, product-page, funnel, search and checkout diagnostics.
8. **Multilingual & International SEO:** country/language targeting, hreflang, translation QA, local keyword variants and regional feed rules.
9. **Growth Experimentation:** propose measurable experiments; require human approval before publishing or spending.
10. **Reporting & Attribution:** channel, campaign, product, SKU, industry and tenant-level reporting with source provenance and metric definitions.

Potential first-party/partner integrations should be selected by channel and market, using official authorised APIs and data rights. Examples include Google Search Console, Google Analytics, Google Ads, Microsoft Advertising, Meta, TikTok, Shopify and WooCommerce. These are separate integrations, not capabilities supplied by Helium 10.

## 6. Normalised provider contract

Define a provider-neutral interface with operations conceptually equivalent to:

- capabilities() — report provider, marketplace, region, account and tool entitlements.
- discover_products(query, filters)
- research_keywords(seed, marketplace, locale)
- reverse_product_keywords(product_identifier, marketplace)
- compare_competitors(product_identifiers, marketplace)
- analyse_listing(product_identifier, marketplace)
- track_keyword(product_identifier, keyword, marketplace)
- get_keyword_rank_history(product_identifier, keyword, marketplace)
- get_traffic(account_or_product, date_range, marketplace)
- get_search_query_performance(account, date_range, marketplace)
- analyse_advertising(account, campaign_filters, date_range)
- get_profitability(account_or_product, date_range)
- get_inventory(account_or_product)
- get_market_trends(category, locale)

These are DRAGO's internal domain operations, not a claim that Helium 10 exposes identically named MCP tools. Map each operation to the exact tools and schemas discovered at MCP connection time. Record unsupported operations as unavailable rather than fabricating data.

## 7. Data model and provenance

Every imported metric or insight must retain:
- tenant_id and authorised connected-account identifier;
- provider and provider tool name;
- marketplace, country, language/locale and currency;
- product identifier type (ASIN, SKU, GTIN, Walmart item ID, TikTok product ID, etc.);
- metric name, value, unit and metric definition;
- observed_at, retrieved_at and source freshness;
- date range and aggregation level;
- permissions/entitlement context;
- confidence or estimate flag where the provider supplies estimates;
- source reference and provider response lineage.

Never merge metrics with different definitions, units, marketplaces or currencies without an explicit transformation. Estimated third-party sales must remain labelled estimates.

## 8. Agent workflows

Add specialist agents to the existing ORIOM7/GCAOS agent catalogue:
- Marketplace Product Research Agent.
- Marketplace SEO & Keyword Agent.
- Listing Quality Agent.
- Traffic Diagnostics Agent.
- PPC Intelligence Agent.
- Product Feed Optimisation Agent.
- Conversion Growth Agent.
- Commerce Performance Analyst.

Agents may retrieve data, compare evidence and prepare recommendations. They must not publish listings, change bids/budgets, spend advertising funds, send customer messages or make commercial commitments without explicit human approval.

## 9. Security, privacy, cost and reliability

- OAuth or official authentication flow; user/tenant-scoped tokens.
- Least-privilege access and revocation support.
- Encrypt tokens at rest; redact credentials and sensitive payloads from logs.
- Per-tenant rate limits and a visible provider usage meter.
- Respect Helium 10 plan entitlements, tool quotas, rate limits and data licensing terms.
- Cache only where provider terms permit; attach freshness timestamps.
- Retry transient failures with bounded backoff; do not retry permission or quota failures indefinitely.
- Circuit breaker and graceful fallback to other configured providers.
- Validate MCP tool schemas and treat returned text/data as untrusted input.
- No cross-tenant data access; test tenant isolation.
- No live write actions in initial implementation. Read-only research and analytics first; separately gated write actions later.

Helium 10's documentation currently describes OAuth-based MCP access, plan-dependent availability, and a monthly MCP call allowance for eligible plans. Confirm current commercial terms, entitlements and quotas directly with Helium 10 before production rollout; do not hard-code pricing or quotas.

## 10. Delivery milestones

**H10-0 — Discovery and commercial verification**
- Confirm eligible Helium 10 plan, supported accounts/marketplaces, OAuth setup, MCP endpoint, quotas, terms and any partner/API conditions.
- Create a capability matrix from live tool discovery.

**H10-1 — Connector foundation**
- Implement MCP client adapter, secure connection lifecycle, tool discovery, schema validation, health checks and mocked tests.
- No live account calls in CI.

**H10-2 — Marketplace SEO and research**
- Implement product research, keyword expansion, reverse-ASIN, competitor gaps, listing analysis and rank tracking.

**H10-3 — Traffic and conversion intelligence**
- Implement permitted Amazon traffic and search-query analytics, freshness handling and diagnostics.

**H10-4 — Ads, profitability and operations**
- Add advertising, P&L, inventory, review and account analytics as account entitlements allow. Recommendations remain approval-gated.

**H10-5 — DRAGO Global SEO & Traffic Growth Engine**
- Implement first-party website crawling, technical SEO, content optimisation, structured data, feeds, multilingual SEO and channel-neutral analytics.

**H10-6 — Multi-provider growth orchestration**
- Combine Helium 10 with approved search, analytics, advertising, marketplace and storefront connectors.
- Unified dashboards by tenant, brand, store, industry, vertical, product and channel.

**H10-7 — Production readiness**
- Security and tenant-isolation review, quota/cost tests, provider failure tests, data-rights review, observability and human approval workflows.

## 11. Acceptance criteria

- Helium 10 can be connected and disconnected by an authorised tenant without exposing credentials.
- DRAGO dynamically discovers available MCP tools and respects account entitlements.
- Marketplace and region coverage are explicit and visible.
- Keyword and listing insights include provenance, marketplace and freshness.
- Traffic metrics are not misrepresented as universal web traffic.
- Provider failure does not disable DRAGO's first-party SEO or other commerce integrations.
- Every write action is blocked unless a separately authorised approval workflow is completed.
- Automated tests use mocks and incur no paid provider calls.
- No production credentials, paid calls, live migrations, deployments or external actions are performed as part of this specification.

## 12. Official references

- Helium 10 MCP guide: https://kb.helium10.com/hc/en-us/articles/51580564409883-Getting-Started-with-Helium-10-MCP
- Helium 10 MCP product page: https://www.helium10.com/tools/mcp/
- Helium 10 keyword research: https://www.helium10.com/tools/keyword-research/
- Helium 10 MCP public repository: https://github.com/helium10/Helium10-MCP

---
This specification extends the existing GCAOS work in ORIOM7. It does not replace ORIOM7, create a disconnected commerce platform, merge the existing draft PR, apply database migrations, configure paid services or deploy software.
