# DX Global Commerce Agentic Operating System

## Purpose
GCAOS is the shared commercial-intelligence, supplier-discovery, sales-workflow and logistics-partner layer for ORIOM7 and DRAGO X ventures. ORIOM7 remains the discovery and evidence platform; GCAOS turns verified discoveries into controlled commercial workflows. DRAGO X QUANT is an initial internal demand centre for servers, GPUs, networking, storage, power and cooling.

## Product boundaries
- ORIOM7 discovers public and authorised company, product, technical and logistics information.
- GCAOS qualifies organisations, records evidence and provenance, manages RFQs and drafts outreach.
- Procurement workflows compare quotations and prepare decisions.
- Logistics workflows discover and compare carriers, forwarders, customs brokers and warehouse partners.
- Human operators approve supplier verification, outreach dispatch, contracts, purchase orders, payments and freight commitments.

GCAOS V1 does not send email, LinkedIn messages or other external communications. It does not make purchases, sign contracts, book freight, clear customs or transfer funds. The initial API stores prospect records and outreach drafts for review only.

## Shared platform architecture
1. Discovery: ORIOM7 hybrid search, public registries, official supplier directories, trade-fair catalogues, licensed datasets and approved APIs.
2. Evidence and entity resolution: source URL, retrieval timestamp, publisher, source type, confidence, rights basis and review status. Conflicting identities remain separate until human resolution.
3. Commercial graph: parent/subsidiary, manufacturer/distributor, supplier/customer, factory/warehouse, forwarder/carrier, port/airport/rail terminal and service-area relationships.
4. Country desks: reusable country configuration containing languages, sectors, procurement rules, logistics modes, trade constraints and local review requirements.
5. Specialist agents: prospect discovery, company research, supplier qualification, product intelligence, outreach drafting, RFQ analysis, logistics comparison and compliance checks.
6. Workflow engine: durable jobs, retries, idempotency, approvals, audit events and role-based permissions.
7. Commercial workspace: prospects, accounts, opportunities, RFQs, quotations, partner records, shipments and performance reporting.

## Initial country corridor
Pilot desks: United Kingdom (GB), China (CN), United States (US), Singapore (SG) and United Arab Emirates (AE). These are configuration targets, not proof that local representatives, suppliers, warehouses or carrier agreements already exist.

Initial sectors: GPU servers, accelerators and compute systems; semiconductor and electronic components; enterprise storage and networking; data-centre power, UPS and cooling; freight forwarding, air cargo, ocean freight, rail and road; warehousing, bonded storage and customs services.

## Agent autonomy levels
- A0 Research: retrieve and summarise permitted public or authorised information.
- A1 Prepare: create prospect records, scorecards, RFQs and outreach drafts.
- A2 Recommend: compare quotations and recommend next steps with evidence.
- A3 Human-approved action: execute only after a named authorised person approves the exact action and payload.
- Prohibited by default: autonomous contract signature, purchase order acceptance, payment, credit commitment, freight booking, customs declaration or representation as a human.

Outbound automation is not enabled in V1. Before enabling any channel, implement jurisdiction-specific legal review, suppression/opt-out handling, identity and sender controls, rate limits, approved templates, message logging and human override.

## Country desk operating model
A country desk is a configuration and workflow boundary, not necessarily a local legal entity or employee. Each desk requires a country owner and escalation contact; approved sectors and target account profiles; local language and translation review; source register and data rights basis; outreach rules and suppression process; import/export, sanctions and product-control checks; local logistics map; qualified partner register with evidence and expiry dates; service-level and incident escalation procedures.

Do not claim local coverage until partner due diligence and service agreements are complete.

## Supplier qualification
Record legal name, registration jurisdiction, official domain, parent/subsidiary evidence, supplier role, product/service scope, specifications, capacity, lead time, certifications, insurance, licences, source provenance, date checked, verification status and reviewer. Add sanctions, export-control, modern-slavery, anti-bribery and responsible-sourcing checks appropriate to the transaction.

An online listing or AI-generated summary is not proof of supplier legitimacy.

## Logistics operating model
Build an asset-light partner network first. Compare ocean FCL/LCL, breakbulk, air cargo, rail/intermodal, road haulage and final-mile delivery. Warehouse categories include general, bonded, customs, secure-electronics, temperature-controlled and dangerous-goods facilities.

Every quote should include route, mode, Incoterms 2020 rule and named place, origin/destination charges, transit estimate, cut-off, capacity, insurance, exclusions, customs responsibilities, quote validity and currency. Landed-cost calculations must distinguish verified quotes from estimates.

## Data protection and compliance
Collect only business data necessary for a defined purpose. Record source, collection date, purpose, lawful-basis assessment, retention date and opt-out/suppression status where personal data is involved. Publicly visible personal contact details are not automatically free for unrestricted marketing use. Apply local privacy, electronic-marketing, competition, sanctions, export-control, customs, anti-bribery and sector-specific rules. Do not scrape behind authentication, bypass access controls, ignore platform terms or republish third-party datasets without rights.

## V1 delivery sequence
1. Establish domain model, country-desk register and evidence requirements.
2. Implement prospect and outreach-draft review APIs.
3. Add approved-source discovery connectors to ORIOM7.
4. Add RFQ and quotation comparison workflows.
5. Add logistics partner and route/warehouse registers.
6. Add CRM workspace and audit reporting.
7. Pilot with the five country desks; expand only after measured quality and partner verification.

## Success measures
Track verified prospects, source freshness, duplicate rate, qualification completion, reply rate, qualified meetings, RFQs issued, quote completeness, supplier onboarding time, landed-cost variance, shipment milestone accuracy, opt-out compliance and human approval turnaround. Do not optimise solely for email volume or agent count.


## Global knowledge repositories and universal accessibility

ORIOM7 is designed for worldwide country × language × domain coverage, not a five-country pilot ceiling. The original GB/CN/US/SG/AE country desks remain initial commerce pilots only. Milestone 9 adds extensible country, BCP-47 language, repository-domain and source-candidate catalogs. Intended domains include registries, suppliers, products, buyers, procurement, trade, logistics and sector knowledge. Coverage must be measured per country/language/domain and must never be represented as complete merely because a catalog row exists.

Universal accessibility is a product requirement: user-selected languages, plain language, voice input/output, audio alternatives, visual/picture-supported navigation, screen-reader/keyboard access and low-bandwidth operation. Existing accessibility profiles already store preferred language, speech output, voice input/navigation and plain-language preferences. The global-knowledge accessibility contract records UI/orchestration requirements, but actual speech, translation and pictorial UI providers are not connected by this milestone. Preserve original source text and label machine translations pending human review. Never infer literacy or disability.
