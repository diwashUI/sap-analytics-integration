# MAP Fixed Assets v1 (Domain 9 of 10)

Day 7, Dec 19, 2026. Source SRC-009 `GET /v1/source/fixed-assets`
(ANLA master, ANLZ time-dependent assignment, ANLP period values, ODP
delta). Target DST-009 `POST /v1/destination/fixed-assets`. Natural
key: `company_code + asset_number + asset_sub_number +
depreciation_area + fiscal_year + fiscal_period`. 3 mappings,
MAP-FA-001 to MAP-FA-003. Period values restate by upsert.

Cautions carried from the plan: brief Appendix A field names for ANLP
look partly garbled, so this file maps the D2 contract fields and
names SAP tables only, it does not invent ANLP column names; live
field verification is OQ-FA-1. Schema gap: SRC-009 carries
`capitalisationDate`, DST-009 does not; it is a derived output below
(OQ-FA-2).

## Mapping index

| ID | Source (SRC-009) | Target (DST-009) | Rule type |
|---|---|---|---|
| MAP-FA-001 | companyCode + assetNumber + assetSubNumber + assetClass + description + costCentre + capitalisationDate | lineage_ref (+ company_code, asset_number, asset_sub_number, asset_class, description, cost_centre_id) | Composite key, master enrichment |
| MAP-FA-002 | depreciationArea + fiscalYear + fiscalPeriod | depreciation_area + fiscal_year + fiscal_period | Valuation area and period |
| MAP-FA-003 | acquisitionValue + periodDepreciation + accumulatedDepreciation + netBookValue + currency | acquisition_value + period_depreciation + accumulated_depreciation + net_book_value + currency | Value roll-forward, identity check |

## Mapping details

### MAP-FA-001 - Asset identity, class, description and cost centre

- **Mapping ID:** MAP-FA-001
- **Source:** SRC-009 `companyCode` + `assetNumber` + `assetSubNumber`
  (ANLA) + `assetClass` + `description` + `costCentre` (ANLZ) +
  `capitalisationDate`
- **Target:** DST-009 `lineage_ref` + `company_code` + `asset_number`
  + `asset_sub_number` + `asset_class` + `description` +
  `cost_centre_id`; derived `capitalisation_date`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-009:{companyCode}:{assetNumber}:{assetSubNumber}:{depreciationArea}:{fiscalYear}-{fiscalPeriod}`
  (area and period from MAP-FA-002, included because the same asset
  has one record per area and period). Asset number and sub-number
  copy verbatim including leading zeros in the sub-number (0000 is
  the main asset, not an absence). Description copies verbatim,
  trimmed only; commas and other punctuation are preserved, since
  description is free text. Cost centre copies the ANLZ assignment
  effective for the record period, so a transferred asset reports
  history under the cost centre that owned it then. Capitalisation
  date is a derived output because DST-009 omits it; without it asset
  age cannot be computed in FinSight (OQ-FA-2).
- **Validation:** Company code in {MC01, MC02, MC03}; asset number
  and sub-number non-blank; cost centre, when present, exists in the
  cost-centre master for the period; capitalisation date valid ISO
  and not after the record period end.
- **Error Handling:** Missing key component quarantines the record.
  Unknown cost centre loads with a quality flag and null-safe
  reporting, the asset value is not dropped over an assignment gap.
- **Business Context:** Fixed-asset register by class and cost centre
  is capex accountability: which plant and cost centre owns the CNC
  machining centre and carries its depreciation.

### MAP-FA-002 - Depreciation area and fiscal period

- **Mapping ID:** MAP-FA-002
- **Source:** SRC-009 `depreciationArea` + `fiscalYear` +
  `fiscalPeriod` (ANLP period values)
- **Target:** DST-009 `depreciation_area` + `fiscal_year` +
  `fiscal_period`; derived `calendar_period_key`
- **Transformation Rule:** All three copy verbatim. Depreciation
  areas are never merged or averaged: area 01 in the D2 example is
  one valuation view, and other areas (for example a tax view, if
  Meridian configures one) are separate records with separate lineage.
  The brief does not enumerate Meridian's depreciation areas, so no
  area list or meaning is asserted here; the configured list is
  OQ-FA-3. Fiscal fields copy verbatim with `calendar_period_key`
  per Transformation Rules section 3, special periods flagged.
- **Validation:** Depreciation area non-blank; fiscalYear `^\d{4}$`;
  fiscalPeriod 001-016; no duplicate natural key in one batch.
- **Error Handling:** Missing area or out-of-range period quarantines
  the record. An area not in the confirmed list (once OQ-FA-3 lands)
  loads with a flag, not a rejection, so a new SAP area does not
  silently vanish.
- **Business Context:** Book versus tax depreciation views must stay
  separable for statutory and tax reporting; period fidelity keeps
  depreciation expense in the month SAP posted it.

### MAP-FA-003 - Acquisition, depreciation and net book value

- **Mapping ID:** MAP-FA-003
- **Source:** SRC-009 `acquisitionValue` + `periodDepreciation` +
  `accumulatedDepreciation` + `netBookValue` + `currency`
- **Target:** DST-009 `acquisition_value` + `period_depreciation` +
  `accumulated_depreciation` + `net_book_value` + `currency`
- **Transformation Rule:** All amounts copy as signed decimal strings
  verbatim; the integration never recomputes depreciation. Identity
  check only: netBookValue should equal acquisitionValue -
  accumulatedDepreciation where no revaluation, impairment or partial
  retirement has intervened; D2 example 48,500,000.00 - 12,125,000.00
  = 36,375,000.00 exact. A difference is therefore explained, not
  auto-failed: it loads with a warning for Finance to attribute.
  Period depreciation sign is preserved as SAP posts it; a negative
  period amount (reversal) is not absolutised. Optional amounts stay
  absent when SAP does not supply them, net book value is required by
  D2 and its absence quarantines. Currency conversion is not applied
  to posted asset values; any reporting derivation follows
  Transformation Rules section 2.
- **Validation:** Decimal-string amounts; currency ISO 4217 known
  code; accumulated depreciation not greater than acquisition value
  unless a revaluation explanation exists (flag, proposed rule for
  Finance confirmation, OQ-FA-4); period depreciation present for a
  capitalised, not fully depreciated asset is checked as a warning.
- **Error Handling:** Malformed amount or missing net book value
  quarantines the record. Identity difference loads with a D5
  accuracy warning naming the three values.
- **Business Context:** Net book value is balance-sheet carrying
  amount and period depreciation is P&L cost by cost centre; the
  identity check catches extraction gaps before month-end close
  relies on them.

## Worked example (D2 example record, end to end)

Source SRC-009: MC01, asset 1000234 sub 0000, class 3000, description
"CNC machining centre, Pune line 3", costCentre CC-PL01-100,
capitalisationDate 2024-06-15, depreciationArea 01, FY2026 period 009,
acquisitionValue 48500000.00, periodDepreciation 404166.67,
accumulatedDepreciation 12125000.00, netBookValue 36375000.00 INR.

Target DST-009: lineage_ref `SAP:SRC-009:MC01:1000234:0000:01:2026-009`,
company_code MC01, asset_number 1000234, asset_sub_number 0000,
asset_class 3000, description as source, cost_centre_id CC-PL01-100,
depreciation_area 01, fiscal_year 2026, fiscal_period 009 (derived
calendar_period_key `2026-12`, capitalisation_date 2024-06-15),
acquisition_value 48500000.00, period_depreciation 404166.67,
accumulated_depreciation 12125000.00, net_book_value 36375000.00,
currency INR. Identity check exact, as shown in MAP-FA-003.

## Domain validation summary

- Sum of net book value by company code and depreciation area ties to
  the GL asset accounts at the same watermark within D5 tolerance.
- Period depreciation by cost centre ties to cost-centre postings
  (MAP-CC domain) for depreciation cost elements.
- Asset master and cost-centre master land before period values.

## Open questions

- OQ-FA-1: Verify ANLP/ANLZ field names against the live system;
  Appendix A extraction looks garbled. (Priya Deshmukh)
- OQ-FA-2: DST-009 omits capitalisation_date; extend D2 or derived-only.
  (Marcus Wei)
- OQ-FA-3: Meridian depreciation area list and meaning per area.
  (Finance)
- OQ-FA-4: Confirm accumulated-greater-than-acquisition flag rule and
  revaluation/impairment handling. (Finance)
