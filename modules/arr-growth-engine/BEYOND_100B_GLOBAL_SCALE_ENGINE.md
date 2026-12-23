# ORIOM7 Beyond-$100B Global Scale Engine

## Purpose

The Beyond-$100B Global Scale Engine is an optional strategic planning module extending the ARR Growth Engine beyond the initial $300M–$1B company-scale scenarios. It supports long-range modelling at $100B, $1T, $5T and $50T, while making clear that these are aspirational scenario horizons rather than forecasts, promises, or claims of achievable outcomes.

This module must not collapse fundamentally different measures into a single "growth" number.

## Scale horizons

| Horizon | Label | Intended use |
|---:|---|---|
| $1B | Billion-dollar scale | Company operating scale |
| $10B | Decacorn scale | Large global company scenario |
| $50B | Mega-scale | Global category leadership scenario |
| $100B | Centibillion scale | Extreme enterprise-scale scenario |
| $1T | Trillion scale | Multi-business / ecosystem scenario |
| $5T | Multi-trillion scale | Global platform / network scenario |
| $50T | Ultra-scale | Economy-wide ecosystem scenario |

The horizons are configurable and are not valuation or ARR labels by default.

## Separate value ledgers

Every scenario and dashboard must explicitly select its metric:

1. **ARR** — annualised recurring contracted subscription revenue, net of churn and contraction, with a defined recognition policy.
2. **Revenue** — recognised revenue over a stated accounting period; recurring and non-recurring components must be separated.
3. **Bookings / ACV / TCV** — signed commercial commitments, shown separately from recognised revenue and ARR.
4. **GMV / GTV** — gross transaction value processed through a marketplace or network, not platform revenue.
5. **Market capitalisation / enterprise value** — valuation measures, never presented as operating revenue.
6. **AUM / assets administered** — asset balances under management or administration, not revenue.
7. **Balance-sheet assets / financing volume** — assets, credit originated, or capital facilitated, separately defined.
8. **Economic value / ecosystem impact** — modelled wider economic activity, with methodology, attribution limits and confidence ranges.

No cross-metric aggregation is permitted. Currency, period, consolidation perimeter, gross-versus-net basis, and source must accompany each reported value.

## Strategic planning capabilities

- Multi-horizon scenario builder for $100B, $1T, $5T and $50T.
- Business portfolio and subsidiary consolidation, with elimination of intercompany transactions.
- Market sizing (TAM/SAM/SOM), penetration, capacity and adoption curves.
- Geographic, industry and product expansion models.
- Revenue architecture by business model: SaaS, usage-based, marketplace, payments, licensing, services and other approved streams.
- Unit economics: gross margin, contribution margin, CAC, payback, retention, LTV and cohort performance.
- Capital strategy: equity, debt, project finance, infrastructure investment and cash requirements.
- Operational capacity: workforce, compute, energy, supply chain, facilities, compliance and partner capacity.
- Risk register covering regulatory, geopolitical, concentration, cyber, execution, liquidity and model risks.
- Sensitivity analysis, Monte Carlo-ready assumptions, downside/base/upside cases and reverse stress tests.
- Milestone gates with evidence requirements, owners, dates and kill / pause criteria.

## Modelling rules

- Treat $100B, $1T, $5T and $50T as selectable scenario targets, not implied forecasts.
- Never extrapolate a straight-line growth curve to claim a credible route to these horizons.
- Every scenario must disclose assumptions, time horizon, required market share, customer or transaction volumes, pricing, margins, capital needs and operating constraints.
- Show the implied scale arithmetic. For example, distinguish 1,000,000 customers at $1M annual contract value from 100,000,000 customers at $10,000; do not treat either as a forecast.
- Require a market and capacity thesis for each business line and geography.
- Model dilution, financing costs, working capital, taxes and cash conversion where applicable.
- Mark missing or unverified data clearly. Do not fabricate actuals.
- Keep actuals, management targets, pipeline, scenario outputs and externally sourced benchmarks visually and programmatically distinct.

## Dashboard and reporting requirements

Each scale horizon should show:
- Selected metric and definition.
- Current verified baseline (or "not yet established").
- Target value and target date.
- Gap to target and required compound growth rate.
- Revenue / ARR bridge where relevant.
- Segment, product and geographic contribution.
- Customer, transaction, volume and pricing assumptions.
- Gross margin, contribution margin and cash requirements.
- Capacity and infrastructure constraints.
- Funding requirement and capital structure assumptions.
- Downside, base and upside scenario ranges.
- Evidence quality, source freshness and confidence rating.

The system must not display a "progress to $50T" percentage unless the selected metric and baseline are comparable and supported by verified data.

## Governance and safeguards

- Tenant-scoped workspaces and role-based access.
- Versioned assumptions and immutable scenario snapshots.
- Full audit trail for changes to assumptions, targets and source data.
- Clear labels for actual, forecast, target, simulation and benchmark.
- Approval workflow for publishing board, investor or public reports.
- No automatic investment, fundraising, pricing, hiring, customer outreach or capital-allocation actions.
- Include a plain-language warning that long-range scenarios are highly uncertain and are not financial, investment or valuation advice.

## Phased delivery

1. **Specification and metric taxonomy:** definitions, scenario schema, governance and data provenance.
2. **Scenario engine:** configurable assumptions, horizon arithmetic, sensitivity and scenario comparisons.
3. **Portfolio and market models:** business lines, geographies, capacity and capital requirements.
4. **Intelligence dashboard:** verified baselines, target gaps, constraints and scenario ranges.
5. **Validation:** unit tests, database integration, tenant isolation, reconciliation and review of model assumptions.

## Relationship to ARR Growth Engine

The existing ARR Growth Engine remains the source for pipeline and ARR activity. The global scale module consumes reconciled metrics from it but does not relabel pipeline ACV, GMV, AUM, valuation or economic impact as ARR. A verified opening balance and reconciled recurring-revenue source are prerequisites before reporting closing ARR as actual.
