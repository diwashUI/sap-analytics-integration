# MAP Inventory v1 (supplementary domain, SRC-012 to DST-012)

Day 7, Dec 19, 2026. Supplementary file, outside the brief's counted
10 mapping domains, written because DST-012 needs transformed records
(decision recorded in D3). These 6 mappings are not counted in the
56-mapping brief total. Source SRC-012
`GET /v1/source/inventory-positions` (MBEW valuation, MARD storage
location stock, ODP delta). Target DST-012
`POST /v1/destination/inventory-positions`. Natural key:
`company_code + plant + storage_location + material_id + batch`.
Positions are snapshots that restate by upsert; a position that goes
to zero loads as zero so stale stock does not linger.

## Mapping index

| ID | Source (SRC-012) | Target (DST-012) | Rule type |
|---|---|---|---|
| MAP-INV-001 | companyCode + plant + storageLocation + material + batch | lineage_ref (+ company_code, plant, storage_location, material_id, batch) | Composite key, batch null rule |
| MAP-INV-002 | unrestrictedQuantity + stockUnit | unrestricted_quantity + stock_unit | Available quantity |
| MAP-INV-003 | qualityInspectionQuantity + blockedQuantity | quality_inspection_quantity + blocked_quantity | Restricted quantities |
| MAP-INV-004 | unrestricted + qualityInspection + blocked quantities | derived total_quantity, restricted_pct | Total derivation, ML tie-out |
| MAP-INV-005 | stockValue + currency | stock_value + currency | Valuation amount |
| MAP-INV-006 | lastMovementDate | last_movement_date | Ageing/slow-moving input |

## Mapping details

### MAP-INV-001 - Composite lineage key, plant, storage location, material, batch

- **Mapping ID:** MAP-INV-001
- **Source:** SRC-012 `companyCode` + `plant` + `storageLocation` +
  `material` + `batch` (MARD)
- **Target:** DST-012 `lineage_ref` + `company_code` + `plant` +
  `storage_location` + `material_id` + `batch`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-012:{companyCode}:{plant}:{storageLocation}:{material}:{batch}`,
  verbatim, with the explicit token `NO-BATCH` in lineage when batch
  is null, while the loaded `batch` field itself stays null. The
  token prevents a null-batch record and a record whose batch string
  is empty from colliding, and keeps lineage parseable. Whether a
  batch-managed material may ever arrive with null batch is a master-data
  rule to confirm (OQ-INV-1); until then null batch loads, it
  is not rejected on an assumed rule.
- **Validation:** Company code in {MC01, MC02, MC03}; plant belongs
  to that company code; storage location and material non-blank; no
  duplicate lineage in one batch.
- **Error Handling:** Missing key component (other than batch)
  quarantines the record. Duplicate lineage with different quantities
  quarantines both copies for review.
- **Business Context:** Stock by plant and storage location is what
  production planning can actually consume; batch identity matters
  for traceability of quality holds.

### MAP-INV-002 - Unrestricted-use quantity and unit

- **Mapping ID:** MAP-INV-002
- **Source:** SRC-012 `unrestrictedQuantity` + `stockUnit`
- **Target:** DST-012 `unrestricted_quantity` + `stock_unit`
- **Transformation Rule:** Quantity and unit copy verbatim as decimal
  string and code; no unit conversion without a factor master (as
  MAP-ML-003). Negative unrestricted quantity is preserved and
  flagged, never zeroed: it indicates goods issue ahead of receipt
  posting. Zero loads to clear a previous position.
- **Validation:** Decimal-string quantity; unit non-blank and in the
  agreed unit list (OQ-ML-2).
- **Error Handling:** Malformed quantity or blank unit quarantines
  the record; negative quantity loads with a quality flag.
- **Business Context:** Unrestricted stock is available-to-promise;
  overstating it breaks production plans and customer promises.

### MAP-INV-003 - Quality-inspection and blocked quantities

- **Mapping ID:** MAP-INV-003
- **Source:** SRC-012 `qualityInspectionQuantity` + `blockedQuantity`
- **Target:** DST-012 `quality_inspection_quantity` +
  `blocked_quantity`
- **Transformation Rule:** Both copy verbatim in stockUnit; absent
  stays absent rather than defaulting to zero, so "not extracted" is
  distinguishable from "none held" until the connector guarantees
  both fields (OQ-INV-2). Restricted quantities are never added into
  unrestricted by the transformation; availability logic belongs to
  reporting, with the three buckets visible.
- **Validation:** Decimal strings when present; negative restricted
  quantity flagged.
- **Error Handling:** Malformed quantity quarantines the record.
- **Business Context:** Quality and blocked stock is cash tied up
  that cannot be used; its size by plant is a quality-system KPI
  Fatima Al-Hassan owns.

### MAP-INV-004 - Total quantity and restricted share (derived)

- **Mapping ID:** MAP-INV-004
- **Source:** SRC-012 `unrestrictedQuantity` +
  `qualityInspectionQuantity` + `blockedQuantity`
- **Target:** Derived `total_quantity`, `restricted_pct` (no DST-012
  fields; OQ-INV-3)
- **Transformation Rule:** Decimal arithmetic: `total_quantity` =
  unrestricted + qualityInspection + blocked, treating an absent
  restricted quantity as unknown, not zero: if either restricted
  field is absent, total is absent and marked partial.
  `restricted_pct` = (qualityInspection + blocked) / total x 100,
  half-up to 2 decimals, absent when total is zero or partial. D2
  example: 39,850.000 + 4,200.000 + 1,160.000 = 45,210.000 KG, which
  ties exactly to the Material Ledger stock quantity for the same
  plant/material (MAP-ML-003); restricted share 5,360 / 45,210 =
  11.86 percent. That ML tie is a D5 consistency check per plant and
  material, summed over storage locations and batches.
- **Validation:** Inputs decimal; absent-rule applied exactly.
- **Error Handling:** Partial inputs make derived values absent; base
  record still loads. ML tie difference loads with a D5 warning.
- **Business Context:** Total stock ties operations quantity to
  finance valuation; restricted share shows how much of it is stuck.

### MAP-INV-005 - Stock value

- **Mapping ID:** MAP-INV-005
- **Source:** SRC-012 `stockValue` + `currency` (MBEW)
- **Target:** DST-012 `stock_value` + `currency`
- **Transformation Rule:** Copies the signed decimal string verbatim;
  never recomputed from quantity and price (as MAP-ML-004). Per plant
  and material, summed inventory stock_value should tie to Material
  Ledger stock_value at the same watermark; D2 examples agree at
  27,973,687.50 INR. A storage-location record carrying full material
  value while other locations also carry value would double count,
  so whether SRC-012 value is per position or per material/plant is
  OQ-INV-4 to confirm with the connector design before go-live.
- **Validation:** Decimal string; currency ISO 4217 known code; zero
  total quantity with non-zero value flagged.
- **Error Handling:** Malformed amount quarantines the record. ML tie
  difference loads with a D5 accuracy warning.
- **Business Context:** Inventory value by location supports
  working-capital and insurance views; double counting would inflate
  both.

### MAP-INV-006 - Last movement date

- **Mapping ID:** MAP-INV-006
- **Source:** SRC-012 `lastMovementDate`
- **Target:** DST-012 `last_movement_date`; derived
  `days_since_movement` at reporting time
- **Transformation Rule:** Date copies verbatim; absent stays absent
  (a position with no movement in the extraction horizon is not
  assigned a fake date). `days_since_movement` is derived against the
  extraction watermark date, never load time, so replays reproduce
  ageing; slow-moving thresholds are a Finance/Operations policy not
  stated in the brief (OQ-INV-5), so no threshold is hard-coded here.
- **Validation:** Valid ISO date when present; a date after the
  watermark is flagged.
- **Error Handling:** Malformed date quarantines the record; future
  date loads with a quality flag.
- **Business Context:** Slow-moving and obsolete stock provisioning
  starts from last movement; honest absence beats invented recency.

## Worked example (D2 example record, end to end)

Source SRC-012: MC01, PL01, storageLocation RM01, material
RM-STEEL-4140, batch null, unrestrictedQuantity 39850.000,
qualityInspectionQuantity 4200.000, blockedQuantity 1160.000, unit
KG, stockValue 27973687.50 INR, lastMovementDate 2026-12-15.

Target DST-012: lineage_ref
`SAP:SRC-012:MC01:PL01:RM01:RM-STEEL-4140:NO-BATCH`, company_code
MC01, plant PL01, storage_location RM01, material_id RM-STEEL-4140,
batch null, unrestricted_quantity 39850.000,
quality_inspection_quantity 4200.000, blocked_quantity 1160.000,
stock_unit KG, stock_value 27973687.50, currency INR,
last_movement_date 2026-12-15; derived total_quantity 45210.000,
restricted_pct 11.86.

## Domain validation summary

- Total quantity and stock value tie to Material Ledger per plant and
  material at the same watermark (MAP-INV-004/005).
- Material, plant and unit masters land before positions each run.
- Zero positions load once to clear, then may be suppressed by the
  connector; suppression rule is part of OQ-INV-2.

## Open questions

- OQ-INV-1: Batch-managed material with null batch rule. (Operations)
- OQ-INV-2: Guaranteed presence of restricted quantities and zero-
  position suppression rule. (Priya Deshmukh)
- OQ-INV-3: DST-012 derived total/restricted fields. (Marcus Wei)
- OQ-INV-4: Stock value granularity, per position or per material.
  (Priya Deshmukh)
- OQ-INV-5: Slow-moving thresholds. (Finance / Operations)
