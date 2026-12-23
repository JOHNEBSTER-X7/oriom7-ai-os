# ARR Model and Metric Definitions

## 1. ARR definition

ARR is the annualised value of active, contracted recurring subscription revenue at a point in time, using a documented policy for contract terms, discounts, currency conversion, usage commitments and cancellations.

A simple monthly-subscription approximation is:

`ARR = active monthly recurring revenue (MRR) × 12`

For annual contracts, use the recurring contract value normalised to one year. Exclude one-time setup fees, implementation services, non-recurring consulting, GMV, unsigned pipeline and non-binding letters of intent.

Usage-based revenue should be reported separately unless there is a defensible contracted minimum or a documented policy for committed recurring usage. Report actual usage revenue alongside contracted ARR.

## 2. ARR bridge

Opening ARR
+ New business ARR
+ Expansion ARR
- Contraction ARR
- Churned ARR
= Closing ARR

Reconcile this bridge to subscription and contract records. Track foreign-exchange effects separately rather than hiding them in commercial movement.

## 3. Core metrics

| Metric | Definition |
|---|---|
| MRR | Monthly recurring revenue under the chosen policy |
| ARR | Annualised recurring revenue at a point in time |
| New ARR | ARR from newly acquired customers |
| Expansion ARR | Increase from existing customers |
| Contraction ARR | Reduction from existing customers |
| Churned ARR | ARR lost from fully churned customers |
| GRR | (Opening recurring revenue - churn - contraction) / opening recurring revenue |
| NRR | (Opening recurring revenue - churn - contraction + expansion) / opening recurring revenue |
| Logo churn | Customers lost / customers at start of period |
| CAC | Acquisition costs attributable to new customers / new customers acquired |
| CAC payback | CAC / monthly gross profit contribution per new customer |
| LTV | Modelled customer lifetime gross profit, with assumptions disclosed |
| Gross margin | (Revenue - cost of revenue) / revenue |
| Pipeline coverage | Qualified pipeline / target bookings or ARR for a defined period |
| Win rate | Won opportunities / closed won plus closed lost opportunities |
| Sales cycle | Elapsed time from defined opportunity creation to close |
| Activation rate | New accounts reaching the defined value event / eligible new accounts |
| Time-to-value | Time from signup or contract start to first measurable customer value |

Metric definitions must be versioned. Cohort, period, currency, segment, channel and source system must be retained for reproducibility.

## 4. Scale arithmetic

Illustrative customer-count arithmetic, not a target customer mix:

| Average recurring contract value (ACV) | Customers for $300M ARR | Customers for $1B ARR |
|---:|---:|---:|
| $10,000 | 30,000 | 100,000 |
| $50,000 | 6,000 | 20,000 |
| $100,000 | 3,000 | 10,000 |
| $250,000 | 1,200 | 4,000 |
| $1,000,000 | 300 | 1,000 |

This makes clear why ICP, contract size, sales capacity, gross margin, retention and distribution design must be modelled together.

## 5. Scenario planning inputs

Each forecast scenario should explicitly state:
- Starting ARR and date.
- New customer count by segment and period.
- Average ACV by segment.
- New ARR conversion and sales-cycle assumptions.
- Expansion, contraction and churn assumptions.
- Pricing and usage mix.
- Gross margin and inference/hosting cost assumptions.
- Sales and marketing spend.
- Hiring capacity, quota, ramp time and productivity.
- Currency and FX assumptions.
- Confidence range and source for each assumption.

Do not publish a single-point forecast without downside/base/upside scenarios and sensitivity analysis.

## 6. ARR target decomposition

For a chosen horizon, calculate the required net ARR growth:

`Required net ARR addition = target ARR - starting ARR`

Then build monthly or quarterly cohorts that include new business, expansion, contraction and churn. The model should solve for required qualified pipeline and acquisition volume using observed conversion rates, not invented benchmark rates.

## 7. Data quality rules

- Store source contract, subscription and invoice references.
- Distinguish cash collected from recurring revenue contracted.
- Deduplicate customers and subscriptions.
- Record amendments, credits, refunds and cancellations as auditable events.
- Preserve historical snapshots.
- Make currency conversion policy explicit.
- Label estimates, simulations and manual adjustments.
- Reconcile actuals to the financial system of record.

## 8. Required dashboards

1. ARR executive overview and bridge.
2. New business and expansion cohorts.
3. Pipeline, conversion and forecast.
4. CAC, payback and channel economics.
5. Activation, retention, GRR and NRR.
6. Pricing, usage and gross margin.
7. Segment, geography and product-line performance.
8. Scenario and sensitivity planning.
