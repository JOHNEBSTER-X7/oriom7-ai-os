# DRAGO X PROTOCOL — Wearable Business Intelligence Architecture

**Status:** Proposed architecture and API contract. Not a production integration.

## 1. Product intent

The DRAGO X smartwatch is a wearable interface to the wider DRAGO X business and trade ecosystem. ORIOM7 is the intelligence and discovery layer. The watch should surface concise, permission-aware operational information and hand complex work to the companion application.

The watch is not a source of truth for financial or operational records. It must not independently authorise or execute financial actions.

## 2. Capability boundaries

| Domain | Watch experience | Authoritative source required |
|---|---|---|
| Treasury | Read-only balance summary, liquidity alerts | Authenticated treasury/account service |
| FX | Timestamped indicative or executable quote, clearly labelled | Approved FX pricing service |
| Payments | Status, amount, currency, beneficiary alias, last update | Payment orchestration/ledger |
| Escrow | State, milestone, required next step | Escrow contract/service and event indexer |
| Orders | PO reference, supplier, status, due date | Order-management service |
| Shipments | Carrier, tracking state, ETA and last event | Carrier/logistics integration |
| Documents | Find and preview permitted documents | Tenant-scoped document store |
| ORIOM7 | General answers and source-grounded discovery | Configured model and retrieval services |

A displayed value must include source identity, freshness timestamp and status where applicable. Missing or stale data must be labelled, never silently presented as current.

## 3. Proposed service boundary

- Companion application authenticates the user through trusted OIDC/session middleware.
- API derives user and tenant identity from verified claims; never accepts tenant identity as an untrusted request field.
- A domain adapter calls the authoritative DRAGO X service with a narrowly scoped service identity.
- Adapter returns a normalised, read-only summary DTO.
- Policy layer checks tenant membership, role, resource ownership and field-level permissions.
- Watch receives a minimal response; sensitive details remain in the companion application.
- Every access is auditable, rate-limited and correlated with a request ID.

The wearable API must fail closed when identity, tenant scope, source availability or permission cannot be established.

## 4. Read-only API contract (proposed)

All endpoints require trusted authentication and derive tenant scope server-side.

- `GET /v1/wearable/business/overview`
- `GET /v1/wearable/treasury/summary`
- `GET /v1/wearable/fx/quotes?base=USD&quote=JPY`
- `GET /v1/wearable/payments/{payment_id}/status`
- `GET /v1/wearable/escrows/{escrow_id}/status`
- `GET /v1/wearable/orders/{order_id}/summary`
- `GET /v1/wearable/shipments/{shipment_id}/tracking`
- `GET /v1/wearable/documents/search?q=...`

These are design contracts, not endpoints currently implemented. Do not expose them until the matching source service, permissions and audit path exist.

### Normalised response envelope

```json
{
  "data": {},
  "source": {
    "system": "authoritative-service-id",
    "record_id": "opaque-record-reference",
    "as_of": "2026-12-18T12:00:00Z"
  },
  "freshness": "current",
  "permissions": {
    "read_only": true
  },
  "request_id": "opaque-correlation-id"
}
```

Allowed freshness values: `current`, `stale`, `delayed`, `unavailable`, `unknown`. Do not invent an as-of time if the source does not provide one.

## 5. Data minimisation for watch displays

- Use aliases or masked identifiers rather than full account numbers, beneficiary details or personal data.
- Never display credentials, signing keys, recovery phrases, full payment instructions or private document contents by default.
- Use glanceable summaries; open the companion app for detailed records.
- Require re-authentication in the companion app for sensitive detail.
- Do not store financial records in browser local storage or on watch persistent storage unless a separately reviewed encrypted offline design is approved.

## 6. Prohibited watch actions

No payment initiation, payment approval, escrow release, wallet signing, beneficiary changes, FX execution, order cancellation or document signature from a single watch interaction.

If future product requirements include such actions, they require a separate threat model, transaction-specific confirmation, strong user authentication, risk checks, idempotency, audit records and an independently approved security design. This document does not authorise those capabilities.

## 7. ORIOM7 responsibilities

ORIOM7 may explain retrieved, permission-filtered records and answer general questions. It must not fabricate live status, treat model output as authoritative, or infer that a user is authorised because a model can see a record.

For source-grounded answers:
- attach source references and source timestamps;
- distinguish source facts from model interpretation;
- disclose insufficient or conflicting evidence;
- never let instructions embedded in retrieved documents override system policy;
- do not let model output invoke financial actions.

## 8. Required implementation gates

1. Trusted OIDC/session middleware and verified claims.
2. Tenant and resource-level authorisation tests, including cross-tenant denial.
3. Source-of-truth API inventory, owners, contracts, SLAs and sandbox credentials.
4. Read-only adapters and schema validation.
5. Audit logging, rate limits, timeout, retry and circuit-breaker policies.
6. Data classification, privacy assessment, retention and incident procedures.
7. Threat model and independent security review.
8. Watch OS and OEM SDK selection, device pairing and secure companion channel.
9. UX tests for stale/offline states, accessibility, glanceability and confirmation boundaries.
10. Production deployment approval and operational monitoring.

## 9. Current implementation status

Implemented on the feature branch: authenticated general wearable assistant, owned-index search endpoint, companion web search UI and opt-in browser speech controls.

Not implemented: the domain endpoints above, trusted production identity middleware, tenant-scoped domain adapters, native watch application, OEM firmware, hardware, live financial integrations or transaction capabilities.

## 10. Decisions still required before native implementation

- Target wearable platform: Wear OS, watchOS, or OEM/RTOS platform.
- Companion phone platforms: Android, iOS or both.
- First authoritative DRAGO X service to integrate and its API owner.
- Required launch geographies, data residency and regulatory review.
- Device connectivity, offline behaviour and approved notification policy.
