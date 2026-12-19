# MAP Material Ledger v1 (Domain 6 of 10)

Day 7, Dec 19, 2026. Source SRC-006
`GET /v1/source/material-ledger-entries` (ACDOCA/MBEW valuation entries,
ODP delta). Target DST-006 `POST /v1/destination/material-ledger-entries`.
Natural key: `company_code + plant + material_id + fiscal_year +
fiscal_period`. 5 mappings, MAP-ML-001 to MAP-ML-005. Period valuation
snapshots restate by upsert, they are not appended documents. Shared
rules: currency and fiscal period in `MAP_TransformationRules_v1.md`,
algorithms in `MAP_AdvancedPatterns_v1.md`.

Schema gap, recorded not hidden: SRC-006 carries `valuationArea` and
`priceUnit`, DST-006 carries neither. Both are specified below as
derived transformation outputs and raised as OQ-ML-1. No mapping claims
a DST field D2 does not define.

## Mapping index

| ID | Source (SRC-006) | Target (DST-006) | Rule type |
|---|---|---|---|
| MAP-ML-001 | companyCode + plant + material + valuationArea + fiscalYear + fiscalPeriod | lineage_ref (+ company_code, plant, material_id, fiscal_year, fiscal_period) | Composite key, fiscal mapping |
| MAP-ML-002 | standardPrice + movingAveragePrice + priceUnit + currency | standard_price + moving_average_price + currency | Price per price-unit, decimal |
| MAP-ML-003 | stockQuantity + stockUnit | stock_quantity + stock_unit | Quantity, unit fidelity |
| MAP-ML-004 | stockValue + currency | stock_value + currency | Valuation amount, tie-out |
| MAP-ML-005 | priceDifferenceAmount + currency | price_difference_amount + currency | Signed variance amount |

## Mapping details

### MAP-ML-001 - Composite lineage key, plant, material and fiscal period

- **Mapping ID:** MAP-ML-001
- **Source:** SRC-006 `companyCode` + `plant` + `material` +
  `valuationArea` + `fiscalYear` + `fiscalPeriod` (001-016)
- **Target:** DST-006 `lineage_ref` + `company_code` + `plant` +
  `material_id` + `fiscal_year` + `fiscal_period`; derived
  `valuation_area`, `calendar_period_key`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-006:{companyCode}:{plant}:{material}:{fiscalYear}-{fiscalPeriod}`,
  components verbatim, delimiter escaping per Advanced Patterns section 5.
  `material_id` copies `material` verbatim (e.g. RM-STEEL-4140), no
  renumbering. `valuationArea` is retained as a derived output because
  valuation can be at plant level or company-code level; dropping it
  silently would make two valuation scopes indistinguishable. Fiscal
  fields copy verbatim; `calendar_period_key` follows Transformation
  Rules section 3, special periods 013-016 flagged, never folded into
  period 012.
- **Validation:** Company code in {MC01, MC02, MC03}; plant in
  {PL01..PL07} and belonging to that company code per the plant table
  in the plan (PL01-PL03 MC01, PL04-PL05 MC02, PL06-PL07 MC03);
  fiscalYear `^\d{4}$`; fiscalPeriod 001-016; no duplicate composite
  in one batch.
- **Error Handling:** Missing component, plant/company mismatch or
  out-of-range period quarantines the record. A valuation area that is
  neither the plant nor the company code loads with a quality flag and
  OQ-ML-1 review, it is not guessed.
- **Business Context:** Plant-level material valuation is how Operations
  sees which plant carries stock value and price variance; identity
  must separate plants and periods so restatements replace, not add.

### MAP-ML-002 - Standard and moving average price

- **Mapping ID:** MAP-ML-002
- **Source:** SRC-006 `standardPrice` + `movingAveragePrice` +
  `priceUnit` + `currency` (MBEW valuation fields)
- **Target:** DST-006 `standard_price` + `moving_average_price` +
  `currency`; derived `price_unit`
- **Transformation Rule:** Prices copy as decimal strings verbatim,
  never through floating point. They are prices per `priceUnit` units
  of material (priceUnit 1 in the D2 example, so 612.50 is per 1 KG);
  because DST-006 has no price-unit field, `price_unit` travels as a
  derived output and any record with priceUnit other than 1 is flagged
  until the platform confirms how FinSight interprets the price
  (OQ-ML-1). Prices are never rescaled by the integration: rescaling
  612.50 per 100 KG to 6.125 per KG would change rounding and break
  tie-out to SAP. Either price may be absent (a material is normally
  standard-price or moving-average controlled); absence stays absent,
  it is never filled with the other price or zero.
- **Validation:** Present prices are non-negative decimal strings;
  priceUnit is a positive integer when present; currency `^[A-Z]{3}$`
  known ISO code; at least one of the two prices present when
  stock quantity is non-zero.
- **Error Handling:** Negative price or unknown currency quarantines
  the record (`INVALID_CURRENCY_CODE` handling for the latter). Both
  prices absent with stock on hand holds the record for master-data
  review instead of loading an unpriced valuation.
- **Business Context:** Standard versus moving average price is the
  purchase-price variance story for steel and other raw materials;
  preserving which price SAP actually used keeps variance analysis
  honest.

### MAP-ML-003 - Stock quantity and unit

- **Mapping ID:** MAP-ML-003
- **Source:** SRC-006 `stockQuantity` + `stockUnit`
- **Target:** DST-006 `stock_quantity` + `stock_unit`
- **Transformation Rule:** Quantity copies as a signed decimal string
  verbatim, unit copies verbatim (e.g. KG). No unit conversion is
  performed: the brief supplies no conversion-factor master, and
  converting KG to tonnes or EA to cases without SAP material-specific
  factors would invent data. A negative quantity is preserved, not
  zeroed, because it signals a posting or goods-issue timing problem
  Finance must see. Zero quantity loads, so a cleared stock position
  restates the earlier snapshot.
- **Validation:** Decimal-string quantity; unit non-blank and in the
  agreed unit list (list ownership is OQ-ML-2); quantity scale does
  not exceed the source scale.
- **Error Handling:** Malformed quantity or blank unit quarantines
  the record. Unknown unit code loads with a quality flag, since the
  quantity is still true in that unit.
- **Business Context:** Stock quantity by plant feeds working-capital
  and production-cover views; unit fidelity prevents a KG/EA mix-up
  from overstating cover by orders of magnitude.

### MAP-ML-004 - Stock value

- **Mapping ID:** MAP-ML-004
- **Source:** SRC-006 `stockValue` + `currency`
- **Target:** DST-006 `stock_value` + `currency`
- **Transformation Rule:** Copies the signed decimal string verbatim.
  The integration does not recompute stock value from quantity times
  price and overwrite SAP: SAP valuation (price control, price unit,
  period closing) is the truth. Instead a tie-out check compares
  `stockValue` with quantity x the controlling price / priceUnit and
  reports the difference. In the D2 example that check is exact at
  the moving average price: 45,210.000 KG x 618.75 = 27,973,687.50.
  Proposed tie-out tolerance is 0.01 in record currency, to be
  confirmed (OQ-ML-3); a difference can be legitimate after period-end
  revaluation, so it warns, it does not block.
- **Validation:** Decimal-string amount; currency matches MAP-ML-002;
  zero quantity with non-zero value, or non-zero quantity with zero
  value, is flagged.
- **Error Handling:** Malformed amount quarantines the record.
  Tie-out difference beyond tolerance loads with a D5 accuracy
  warning naming both values.
- **Business Context:** Stock value is balance-sheet inventory;
  loading SAP's value with a visible tie-out keeps FinSight reconcilable
  to the GL inventory accounts.

### MAP-ML-005 - Price difference amount

- **Mapping ID:** MAP-ML-005
- **Source:** SRC-006 `priceDifferenceAmount` + `currency`
- **Target:** DST-006 `price_difference_amount` + `currency`
- **Transformation Rule:** Copies the signed decimal string verbatim;
  sign is preserved exactly as SAP posts it, never absolutised. As a
  check only, where both prices exist the expected difference is
  quantity x (movingAveragePrice - standardPrice) / priceUnit; in the
  D2 example 45,210 x (618.75 - 612.50) = 282,562.50, matching the
  source. The check explains the amount, it never replaces it, because
  SAP price-difference postings can include settlements the simple
  formula does not capture.
- **Validation:** Decimal-string amount when present; currency
  matches MAP-ML-002; sign consistency with the price gap is checked
  where both prices and quantity are present.
- **Error Handling:** Malformed amount quarantines the record.
  Formula mismatch beyond the OQ-ML-3 tolerance loads with a warning
  for period-close review.
- **Business Context:** Price difference is where raw-material inflation
  first appears; plant-wise variance lets the CFO separate price
  inflation from consumption growth.

## Worked example (D2 example record, end to end)

Source SRC-006: MC01, PL01, RM-STEEL-4140, valuationArea PL01, FY2026
period 009, standardPrice 612.50, movingAveragePrice 618.75, priceUnit
1, stockQuantity 45210.000 KG, stockValue 27973687.50,
priceDifferenceAmount 282562.50 INR.

Target DST-006: lineage_ref `SAP:SRC-006:MC01:PL01:RM-STEEL-4140:2026-009`,
company_code MC01, plant PL01, material_id RM-STEEL-4140, fiscal_year
2026, fiscal_period 009 (derived calendar_period_key `2026-12`,
valuation_area PL01, price_unit 1), standard_price 612.50,
moving_average_price 618.75, stock_quantity 45210.000, stock_unit KG,
stock_value 27973687.50, price_difference_amount 282562.50, currency INR.
Checks: 45210 x 618.75 = 27973687.50 exact; price difference formula
exact, as shown in MAP-ML-004/005.

## Domain validation summary

- Per plant and period, summed stock_value ties to the GL inventory
  account balance at the same watermark within D5 tolerance.
- Stock quantity ties to Inventory domain total quantity for the same
  plant/material/period (see MAP_Inventory_v1.md); the D2 examples
  agree at 45,210.000 KG.
- Masters (material, plant, unit list) land before valuation records.

## Open questions

- OQ-ML-1: DST-006 has no valuation_area or price_unit field; confirm
  FinSight price interpretation and whether D2 extends. (Marcus Wei)
- OQ-ML-2: Agreed unit-of-measure list and its owner. (Priya Deshmukh)
- OQ-ML-3: Stock-value and price-difference tie-out tolerance,
  proposed 0.01. (Finance)
