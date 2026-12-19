# MAP Budget/Actual v1 (supplementary domain, SRC-011 to DST-011)

Day 7, Dec 19, 2026. Supplementary file, outside the brief's counted
10 mapping domains, written because DST-011 needs transformed records
and leaving it undocumented would be a completeness hole (decision
recorded in D3). These 6 mappings are not counted in the 56-mapping
brief total. Source SRC-011 `GET /v1/source/budget-actuals`
(COSP/COSS plan and actual by cost centre). Target DST-011
`POST /v1/destination/budget-actuals`. Natural key:
`controlling_area + company_code + cost_centre_id + cost_element +
fiscal_year + fiscal_period + plan_version`. Period records restate
by upsert as actuals and commitments move.

## Mapping index

| ID | Source (SRC-011) | Target (DST-011) | Rule type |
|---|---|---|---|
| MAP-BA-001 | controllingArea + companyCode + costCentre + costElement + fiscalYear + fiscalPeriod + planVersion | lineage_ref (+ controlling_area, company_code, cost_centre_id, cost_element, fiscal_year, fiscal_period, plan_version) | Composite key, version |
| MAP-BA-002 | budgetAmount + currency | budget_amount + currency | Plan amount |
| MAP-BA-003 | actualAmount + currency | actual_amount + currency | Actual amount, tie to CC domain |
| MAP-BA-004 | committedAmount + currency | committed_amount + currency | Commitment amount |
| MAP-BA-005 | budgetAmount + actualAmount | derived variance_amount, variance_pct | Variance derivation |
| MAP-BA-006 | budgetAmount + actualAmount + committedAmount | derived utilisation_pct, remaining_amount | Utilisation derivation |

## Mapping details

### MAP-BA-001 - Composite lineage key, cost centre, element, period, plan version

- **Mapping ID:** MAP-BA-001
- **Source:** SRC-011 `controllingArea` + `companyCode` + `costCentre`
  + `costElement` + `fiscalYear` + `fiscalPeriod` + `planVersion`
- **Target:** DST-011 `lineage_ref` + `controlling_area` +
  `company_code` + `cost_centre_id` + `cost_element` + `fiscal_year`
  + `fiscal_period` + `plan_version`; derived `calendar_period_key`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-011:{controllingArea}:{companyCode}:{costCentre}:{costElement}:{fiscalYear}-{fiscalPeriod}:V{planVersion}`,
  verbatim. Plan version is part of identity: version 001 budget and
  a later revised version are different records, never overwrites of
  each other, so budget history stays auditable. Cost centre identity
  follows MAP-CC rules; hierarchy rollup reuses the cost-centre
  hierarchy, it is not re-flattened here. Fiscal fields copy verbatim,
  calendar key per Transformation Rules section 3.
- **Validation:** Company code in {MC01, MC02, MC03}; cost centre
  exists for the period; fiscalPeriod 001-016; planVersion non-blank.
- **Error Handling:** Missing component quarantines the record.
  Unknown cost centre holds the record pending master refresh.
- **Business Context:** Budget accountability is per cost centre and
  plan version; mixing versions would let a revised budget quietly
  erase an overrun against the original.

### MAP-BA-002 - Budget amount

- **Mapping ID:** MAP-BA-002
- **Source:** SRC-011 `budgetAmount` + `currency`
- **Target:** DST-011 `budget_amount` + `currency`
- **Transformation Rule:** Copies the signed decimal string verbatim.
  Zero budget loads: an unbudgeted cost element with actual spend is
  exactly the exception Finance wants visible, so it is never
  suppressed. Negative budget (income planning on a cost element) is
  preserved with sign.
- **Validation:** Decimal string; currency ISO 4217 known code.
- **Error Handling:** Malformed amount or unknown currency
  quarantines the record.
- **Business Context:** The budget is the control total every variance
  in this domain is judged against.

### MAP-BA-003 - Actual amount

- **Mapping ID:** MAP-BA-003
- **Source:** SRC-011 `actualAmount` + `currency`
- **Target:** DST-011 `actual_amount` + `currency`
- **Transformation Rule:** Copies the signed decimal string verbatim.
  This actual must tie to the Cost Centre domain (MAP-CC-005
  actual_amount) for the same cost centre, cost element and period at
  the same watermark; the tie is a D5 consistency check, and neither
  domain overwrites the other. Restated actuals replace by upsert.
- **Validation:** Decimal string; currency matches MAP-BA-002.
- **Error Handling:** Malformed amount quarantines the record.
  Cross-domain tie difference loads with a D5 warning.
- **Business Context:** One actual figure everywhere: budget reports
  and cost-centre reports must never disagree in FinSight.

### MAP-BA-004 - Committed amount

- **Mapping ID:** MAP-BA-004
- **Source:** SRC-011 `committedAmount` + `currency`
- **Target:** DST-011 `committed_amount` + `currency`
- **Transformation Rule:** Copies the signed decimal string verbatim;
  absent stays absent, it is not defaulted to zero, because "no
  commitment data" and "zero commitment" lead to different decisions.
  Commitment here is SAP's committed value (open PO/PR commitments
  against the cost centre); it is not recomputed from the PO domain,
  whose open quantity values a different population.
- **Validation:** Decimal string when present; currency matches
  MAP-BA-002.
- **Error Handling:** Malformed amount quarantines the record.
  Absent commitment loads with utilisation marked partial in
  MAP-BA-006.
- **Business Context:** Commitment is spend already promised; budget
  control that ignores it discovers overruns only after invoice.

### MAP-BA-005 - Variance amount and percent (derived)

- **Mapping ID:** MAP-BA-005
- **Source:** SRC-011 `budgetAmount` + `actualAmount`
- **Target:** Derived `variance_amount`, `variance_pct` (no DST-011
  fields; D2 extension question OQ-BA-1)
- **Transformation Rule:** Decimal arithmetic:
  `variance_amount` = actualAmount - budgetAmount (positive means
  over budget for a cost element); `variance_pct` =
  variance_amount / budgetAmount x 100, half-up to 2 decimals, absent
  when budgetAmount is zero (division by zero is reported as
  unbudgeted spend, not as an infinite percent). D2 example:
  1,845,000.00 - 1,750,000.00 = 95,000.00 over budget, 5.43 percent.
  Sign interpretation flips for income elements, so reports must
  label favourability using cost-element type, which SRC-011 does
  not carry (OQ-BA-2); the derived values themselves stay neutral.
- **Validation:** Inputs present and decimal; percent absent-rule
  applied exactly.
- **Error Handling:** Missing input makes the derived pair absent,
  the base record still loads.
- **Business Context:** Variance is the monthly management question;
  computing it once, identically, stops every report inventing its
  own formula.

### MAP-BA-006 - Utilisation and remaining budget (derived)

- **Mapping ID:** MAP-BA-006
- **Source:** SRC-011 `budgetAmount` + `actualAmount` +
  `committedAmount`
- **Target:** Derived `utilisation_pct`, `remaining_amount` (OQ-BA-1)
- **Transformation Rule:** Decimal arithmetic:
  `remaining_amount` = budgetAmount - actualAmount - committedAmount;
  `utilisation_pct` = (actualAmount + committedAmount) /
  budgetAmount x 100, half-up to 2 decimals, absent when budget is
  zero or commitment is absent (partial data, see MAP-BA-004). D2
  example: remaining 1,750,000.00 - 1,845,000.00 - 96,000.00 =
  -191,000.00; utilisation 110.91 percent. Negative remaining is
  preserved, never clamped to zero.
- **Validation:** Inputs decimal; absent-rule applied exactly.
- **Error Handling:** Missing commitment makes utilisation absent and
  remaining marked partial; base record still loads.
- **Business Context:** Utilisation including commitments is the
  early-warning number that stops a cost centre promising spend it
  no longer has budget for.

## Worked example (D2 example record, end to end)

Source SRC-011: MC00, MC01, CC-PL01-100, costElement 610100, FY2026
period 009, planVersion 001, budgetAmount 1750000.00, actualAmount
1845000.00, committedAmount 96000.00 INR.

Target DST-011: lineage_ref
`SAP:SRC-011:MC00:MC01:CC-PL01-100:610100:2026-009:V001`,
controlling_area MC00, company_code MC01, cost_centre_id CC-PL01-100,
cost_element 610100, fiscal_year 2026, fiscal_period 009,
plan_version 001, budget_amount 1750000.00, actual_amount 1845000.00,
committed_amount 96000.00, currency INR; derived calendar_period_key
`2026-12`, variance_amount 95000.00, variance_pct 5.43,
remaining_amount -191000.00, utilisation_pct 110.91.

## Domain validation summary

- Actual ties to Cost Centre domain per MAP-BA-003; budget by version
  is immutable once a period closes, changes arrive as new versions.
- Cost-centre master and hierarchy land before budget records.

## Open questions

- OQ-BA-1: DST-011 has no variance/utilisation fields; extend D2 or
  keep derived in the transformation layer. (Marcus Wei)
- OQ-BA-2: Cost-element type (cost vs income) source for favourability
  labelling. (Finance)
