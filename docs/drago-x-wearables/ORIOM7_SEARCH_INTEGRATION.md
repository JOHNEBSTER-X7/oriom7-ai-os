# DRAGO X PROTOCOL Smartwatch — ORIOM7 Search Integration

**Status:** Product requirement / proposed integration  
**Date recorded:** 2026-12-18  
**Parent product:** DRAGO X PROTOCOL Smart Watch Collection  
**Search platform:** ORIOM7 AI Search Engine / ORIOM7 AI OS  
**Repository:** https://github.com/JOHNEBSTER-X7/oriom7-ai-os

## Product decision

ORIOM7 SEARCH is a **core feature of the future DRAGO X PROTOCOL smartwatch experience**, not an optional add-on or a separate novelty application. Preserve this requirement across product strategy, industrial design, hardware selection, firmware, companion application, backend architecture and future release planning.

The intended product concept is a premium **Wearable Business & Treasury Command Centre**. ORIOM7 provides the search and knowledge-discovery layer across the wider DRAGO X ecosystem.

## User-facing capability

The wearer should be able to invoke ORIOM7 from the watch and search for relevant information using supported input methods, subject to device capability:

- Voice query, with on-watch or companion-device speech capture as appropriate.
- Short text query using a suitable watch input method.
- Contextual search from an authorised notification or workflow.
- Search across permitted DRAGO X information and approved connected sources.

Example use cases (proposed, not yet implemented):

- “Find the latest USD/JPY rate information.”
- “Show the status of my supplier payment.”
- “Find the shipment update for order [reference].”
- “Search my approved trade documents for the invoice.”
- “Summarise the latest update on this supplier.”
- “Find the relevant DRAGO X help or product documentation.”

## ORIOM7 result experience

Results should be optimised for glanceable wearable use:

1. Concise answer or result summary.
2. Source attribution and a route to inspect the source on the companion device.
3. Relevant result cards, status and timestamps where available.
4. A clear indication when information is stale, unavailable, incomplete or unverified.
5. Follow-up actions that open the authorised companion application for complex tasks.

ORIOM7 should preserve its evidence-grounded search principles. Do not fabricate facts, prices, FX rates, payment states, shipment events or document contents.

## Integration architecture

Proposed flow:

`Smartwatch UI → DRAGO X companion app / secure gateway → ORIOM7 API → retrieval and ranking → source-grounded response → wearable result card`

Integration requirements:

- Reuse ORIOM7's existing API and service architecture where suitable; assess actual endpoint readiness before implementation.
- Use authenticated, scoped API access; never embed privileged ORIOM7 or DRAGO X secrets in watch firmware.
- Enforce user identity, tenant boundaries, role-based access and source permissions server-side.
- Minimise data sent to the watch; return compact summaries and references.
- Support request IDs, timeouts, retries, cancellation and graceful offline/unavailable states.
- Apply rate limits, abuse protection, audit logging and privacy-aware telemetry.
- Define data retention and voice/audio handling explicitly; do not retain recordings by default without a justified, disclosed purpose and consent.
- Use TLS in transit and appropriate encryption at rest.
- Require explicit confirmation and stronger authentication for sensitive actions. Search results and watch notifications must not independently authorise payments, release escrow or execute financial transactions.

## Search domains and permissions

Potential search domains, enabled only where the user is authorised:

- DRAGO X product help, documentation and knowledge base.
- User-authorised treasury and financial information.
- User-authorised wallet and digital-asset information.
- Payment, settlement and escrow status returned by trusted DRAGO X services.
- Supplier, purchase-order, shipment and trade-document records.
- Approved external web and knowledge sources supported by ORIOM7.

Financial or operational records must come from their authoritative connected services. ORIOM7 is the discovery and explanation layer; it is not itself the source of truth for transaction execution or live account balances.

## Wearable UX and performance

- Premium, minimal, high-contrast interface aligned with DRAGO X luxury design language.
- Short summaries first; deeper results handed off to the phone.
- Low-power operation; avoid continuous microphone or network activity unless explicitly enabled.
- Respect accessibility, localisation and user notification preferences.
- Provide clear microphone, permission and data-use indicators.
- Support secure pairing, device revocation and session expiry.

## Development stages

1. **Discovery:** confirm smartwatch OS, device class, API contracts, identity model and source permissions.
2. **API readiness:** define and test a wearable-safe ORIOM7 search endpoint and compact response schema.
3. **Companion prototype:** implement search in the mobile companion application first.
4. **Watch prototype:** implement voice/text invocation and concise results on selected hardware.
5. **Security and privacy validation:** threat model, tenant isolation, access controls, logging, retention and penetration testing.
6. **Pilot:** usability, latency, battery, reliability and search-quality evaluation with consenting test users.
7. **Release:** staged rollout, monitoring, incident response and ongoing model/search evaluation.

## Acceptance criteria

- ORIOM7 Search is visible as a first-class core capability in the smartwatch product requirements and roadmap.
- An authenticated user can initiate a permitted search from the watch or its companion app.
- Results are concise, source-grounded and linked to inspectable evidence.
- Unauthorised records are never returned across users or tenants.
- Search failures, stale data and unavailable sources are clearly identified.
- No sensitive financial action can be completed solely by an unverified watch tap.
- API secrets are not stored in the wearable client.
- Voice and personal data handling is documented and user-controlled.

## Current status and caveats

This document records a product requirement and proposed architecture. It does **not** claim that ORIOM7 is already integrated into a smartwatch, that a smartwatch prototype exists, or that the proposed watch features are production-ready. The ORIOM7 repository is an MVP-stage project; endpoint, authentication, latency and device compatibility must be verified during engineering discovery.


## Initial API implementation recorded in the ORIOM7 repository

The first wearable-facing API slice has now been added on the integration branch:

- `POST /v1/wearable/search` — FastAPI endpoint reusing the existing ORIOM7 retrieval service.
- `POST /api/wearable/search` — Next.js same-origin proxy forwarding the authenticated session to the API.

Request example:

```json
{
  "query": "latest supplier payment guidance",
  "language": "en",
  "limit": 5,
  "sources": ["oriom7_index"]
}
```

The endpoint deliberately restricts wearable search to the owned ORIOM7 index in this first slice, returns at most five compact source-linked results, rejects unknown request fields, sends no-store cache headers and exposes no transaction-execution action. External web search, live financial account data, voice capture, watch-native UI and payment/escrow actions are not implemented by this endpoint.

### Deployment gate

The endpoint uses the existing `authenticated_subject` dependency. The API README currently states that a complete OIDC/session authentication middleware is not included in this repository. Therefore, production wearable access is blocked until trusted authentication middleware is deployed and verified to set `request.state.user_id`. Do not enable the development user header in production.

The tests added for the new route have been committed, but they have **not yet been executed in this environment**. Run the API test suite and web typecheck/build before merging or deploying.


## Companion-web prototype and opt-in voice controls

The branch now includes an early browser companion page at `/wearable`, linked from the ORIOM7 research workspace. It exercises the wearable-safe search endpoint and displays compact source-linked results.

The prototype now also offers:
- User-initiated browser speech recognition to populate the search field, where supported by the browser and after microphone permission is granted.
- Browser text-to-speech for returned result titles and snippets, with a stop control.
- Typed-search fallback when speech recognition is unavailable or permission is denied.

These are browser capabilities, not smartwatch firmware features. Speech recognition may be processed by the browser/device vendor's speech service; this implementation does not claim on-device recognition, end-to-end encrypted voice processing or a production voice privacy pipeline. No microphone starts automatically.

## Verification update

GitHub Actions workflow run #592 passed the API test and web typecheck jobs for the initial wearable API slice. Workflow run #593 subsequently passed the same API test and web typecheck jobs for the first companion page changes. The latest opt-in voice-control change has been committed after run #593 and requires a fresh CI run before it can be considered verified.


## General wearable assistant slice

A separate authenticated `POST /v1/wearable/assistant` endpoint and same-origin companion proxy are now included on the feature branch. The companion page provides an **Ask ORIOM7** panel for short general questions.

This endpoint intentionally:
- Uses the configured ORIOM7 model orchestrator without retrieval.
- Does not use personal memory, private records, connected tools or external search.
- Returns a concise answer and explicit flags showing grounding, memory, tools and actions are disabled.
- Rejects unknown request fields and sets private no-store response headers.
- Tells the assistant to decline claims about live balances, FX, payments, shipments or private documents.

This is a bounded general-purpose assistant, not the business-intelligence layer. It cannot answer a user's actual account or trade status. Those capabilities require trusted integrations, tenant-level authorisation, source-of-truth APIs, audit controls and security review before implementation.
