# Global Trade Intelligence and Execution — GCAOS V1.6

## Purpose
Connect buyer requirements, supplier quotations, logistics partners, route lanes, freight cost inputs and trade-document drafts in one owner-scoped workflow. The feature is an operator workspace, not a live freight exchange, customs platform or booking system.

## Route lanes
- `POST/GET /v1/commerce/trade/routes`
- `POST /v1/commerce/trade/routes/{route_id}/match-logistics`

A lane stores origin/destination country, node and node type, transport mode, optional logistics-provider prospect, optional transit estimate, source URL and notes. The route matcher finds existing owner-scoped freight forwarder, carrier, customs broker and warehouse operator prospects in the origin or destination country. It is a role/country shortlist only; it does not prove route coverage, licensing, insurance or capacity.

## Freight quote register
- `POST /v1/commerce/trade/routes/{route_id}/freight-quotes`
- `GET /v1/commerce/trade/routes/{route_id}/freight-quotes`

Quotes are entered by the operator: provider name, currency, base freight, surcharges, insurance, handling, transit days, Incoterm, validity, source URL and notes. Totals are calculated from those inputs. No carrier rate API, FX, tariff or tax lookup is performed. Quotes are not bookings or accepted offers.

## Trade cases and document drafts
- `POST/GET /v1/commerce/trade/cases`
- `POST/GET /v1/commerce/trade/cases/{trade_case_id}/documents`

A trade case can link an existing sales/procurement opportunity, supplier quotation, freight quote and route lane, subject to owner-scoped reference checks. Draft document types:
- Pro forma invoice
- Commercial invoice draft
- Packing list
- Purchase order draft
- Shipping instructions

Each draft stores seller/buyer labels, optional prospect references, currency, origin/destination, Incoterm, delivery-location text and structured line items. Quantities and prices are validated and line totals calculated. HS codes and country-of-origin values are optional operator-entered fields only; ORIOM7 does not classify goods or verify origin. Drafts are not issued, signed, sent or filed. Do not enter bank account details or unnecessary personal data.

## Transaction-readiness checklist
- `POST /v1/commerce/trade/cases/{trade_case_id}/checks/{check_key}`
- `GET /v1/commerce/trade/cases/{trade_case_id}/readiness`

Each case has 12 human-maintained checks:
1. HS classification review
2. Export controls review
3. Sanctions review
4. Country-of-origin review
5. Product compliance review
6. Licence requirements review
7. Import duties and taxes review
8. Incoterm review
9. Insurance review
10. Logistics quote review
11. Document consistency review
12. Human approval

Check states are `pending`, `complete`, `not_applicable` and `needs_review`. Any `needs_review` item blocks readiness. When all pre-approval checks are complete or not applicable, the case is marked `ready_for_human_review`. This is not clearance or transaction authorisation; the response always returns `transaction_authorised: false`.

## Data and security
Migration 017 creates owner-scoped route, freight quote, trade case, document and readiness-check tables. Every endpoint uses the trusted authenticated subject and checks ownership for referenced prospects, opportunities, supplier quotes, routes and freight quotes. Do not apply the migration to a live database until reviewed and scheduled by the operator.

## API and cost boundaries
- No external API calls or paid provider use are made by these endpoints.
- No live schedules, rates, customs tariffs, taxes, FX or commodity classifications are fetched.
- No email dispatch, RFQ dispatch, purchase order acceptance, contract signature, payment, freight booking or customs submission is implemented.
- A logistics prospect match is a lead for due diligence, not a verified provider recommendation.
- Draft templates are operational starting points and should be checked by qualified trade/compliance professionals before real use.

## Migration
Apply migrations 001–017 in numerical order in a controlled environment after reviewing backups and database compatibility.
