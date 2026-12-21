# Data Quality Rules v1

Day 9, Dec 21, 2026. Companion to
`docs/D5_Reconciliation_DataQuality_v1.md`. Thirty rules, five in each
of the six brief categories (null, format, range, referential,
cross-field, business), brief minimum 25. Rules run in the
Transformation Engine in category order (structural before
referential before business, per D3 section 5) and again as
detective checks in daily reconciliation where noted. Every rule
failure quarantines, holds or flags the record with lineage; no rule
silently drops or auto-corrects a money record (D4 commitments).
Severity scale (proposed design decision): Critical blocks period
sign-off, High blocks the record, Medium loads with a quality flag
only where the action column says so, Low is counted and trended.
Actions map to D4 registry codes so a rule hit and a DLQ entry always
agree. Validity target >99% and uniqueness 100% (brief Part A4) are
measured from these rules; see
`docs/REC_Dimensions_Tolerances_v1.md` section 3.

## 1. Null rules, DQ-NUL

| ID | Rule | Applies to | Severity | Action |
|---|---|---|---|---|
| DQ-NUL-001 | Natural key fields present and non-empty (company code, document number, fiscal year, line item or domain equivalent) | All SRC-001..012 | Critical | Quarantine, ERR-MAP-001; a record without identity cannot load or reconcile |
| DQ-NUL-002 | Amount fields present; absent is not zero (D3 absent-versus-zero rule) | GL, AP, AR, ML, PO, SO, BS | Critical | Quarantine, ERR-MAP-001; never default money to 0.00 |
| DQ-NUL-003 | GST components present wherever a tax amount exists; all three of CGST, SGST, IGST stated, zeroes explicit | AP, AR, SO, GL tax lines | Critical | Quarantine, ERR-MAP-005; split preservation (C8) cannot be proven from a missing component |
| DQ-NUL-004 | Posting date and fiscal period present; period never derived from a date (D3) | All period-bearing domains | High | Quarantine, ERR-MAP-001 |
| DQ-NUL-005 | Master reference present (vendor, customer, material, cost/profit centre) where the domain requires one | AP, AR, ML, CC, PC, INV | High | Hold pending master, ERR-MAP-006 |

## 2. Format rules, DQ-FMT

| ID | Rule | Applies to | Severity | Action |
|---|---|---|---|---|
| DQ-FMT-001 | Amounts are decimal strings, optional sign, exactly the D3 decimal places; no float artefacts, no thousands separators | All amount fields | High | Quarantine, ERR-MAP-002; never guess a corrected value |
| DQ-FMT-002 | Currency code is a valid ISO 4217 code known to TCURR maintenance | All currency fields | High | Quarantine, ERR-MAP-002 (FinSight INVALID_CURRENCY_CODE) |
| DQ-FMT-003 | Dates ISO 8601 and real calendar dates; fiscal period 001-016 with 013-016 flagged special | All date/period fields | High | Quarantine, ERR-MAP-002 (INVALID_DATE_FORMAT) |
| DQ-FMT-004 | Company code in MC01/MC02/MC03 and plant in PL01-PL07, plant belonging to that company code | All domains carrying either | High | Quarantine, ERR-MAP-002; an unknown plant is a mapping or master-data fault, not a new plant |
| DQ-FMT-005 | lineage_ref well-formed and unique within the batch (uniqueness gate) | All records | Critical | Duplicate with identical payload closes as loaded (D4); duplicate with different payload quarantines, ERR-LOAD-001 |

## 3. Range rules, DQ-RNG

| ID | Rule | Applies to | Severity | Action |
|---|---|---|---|---|
| DQ-RNG-001 | Debit/credit indicator consistent with amount sign convention per D3 (S/H translation) | GL, AP, AR | High | Quarantine, ERR-MAP-005 |
| DQ-RNG-002 | Quantities non-negative except documented reversal movements, which must carry a reversal reference | ML, PO, SO, INV | High | Quarantine, ERR-MAP-005 |
| DQ-RNG-003 | Percentages within bounds: utilisation and coverage may exceed 100% only where D3 defines them so, never negative | BA, PO, SO, AR | Medium | Load with quality flag, count toward validity; repeated hits escalate to High |
| DQ-RNG-004 | Exchange rate positive and within a proposed sanity band of the prior TCURR rate for the pair | Currency conversion, all domains | High | Quarantine, ERR-MAP-003 path; rate maintenance review before replay |
| DQ-RNG-005 | Ageing inputs sane: due date not before posting date by more than a proposed threshold, ageing bucket derivable | AP, AR | Medium | Load with quality flag; bucket marked provisional in derived output |

Range thresholds the brief does not state (DQ-RNG-004 band,
DQ-RNG-005 threshold) are proposed values for finance confirmation,
recorded in D5 section 8; the rule shape does not depend on them.

## 4. Referential rules, DQ-REF

| ID | Rule | Applies to | Severity | Action |
|---|---|---|---|---|
| DQ-REF-001 | Vendor exists in landed vendor master (LFA1/LFC1 enrichment source) | AP SRC-002 | High | Hold pending master, ERR-MAP-006; auto-replay when master lands (D4) |
| DQ-REF-002 | Customer exists in landed customer master (KNA1/KNC1) | AR SRC-003 | High | Hold pending master, ERR-MAP-006 |
| DQ-REF-003 | Material and valuation area exist for plant | ML SRC-006, INV SRC-012 | High | Hold pending master, ERR-MAP-006 |
| DQ-REF-004 | Cost centre and profit centre exist in current hierarchy snapshot; orphan or cycle isolates the assignment only | CC SRC-004, PC SRC-005 | Medium | Amount loads with flag, assignment quarantined, ERR-MAP-004 (D3/D4 behaviour) |
| DQ-REF-005 | Clearing document references an existing GL/AP/AR document, or is explicitly open | BS SRC-010 | High | Hold, ERR-MAP-006; unresolved at daily run becomes ERR-RECON-001 consistency exception |

## 5. Cross-field rules, DQ-XFD

| ID | Rule | Applies to | Severity | Action |
|---|---|---|---|---|
| DQ-XFD-001 | Gross = net + CGST + SGST + IGST exactly as loaded, GST pattern valid (CGST+SGST together or IGST, never all three positive) | SO, AP, AR | Critical | Quarantine, ERR-MAP-005; tax review before replay |
| DQ-XFD-002 | Document debits equal credits within 0.01 INR per document (accuracy tolerance) | GL SRC-001 | Critical | Quarantine whole document, ERR-MAP-005; partial documents never load |
| DQ-XFD-003 | Fiscal period agrees with posting date under the April-March variant, special periods excepted and flagged | All period domains | High | Quarantine, ERR-MAP-005 |
| DQ-XFD-004 | Local-currency amount agrees with transaction amount converted at the recorded TCURR rate and audit tuple | Multi-currency records | High | Quarantine, ERR-MAP-005; recompute, never adjust |
| DQ-XFD-005 | Open quantity and fulfilment derivations agree with ordered, delivered and invoiced quantities (D3 MAP-PO rules) | PO SRC-007, SO SRC-008 | Medium | Load with quality flag; derivation marked provisional |

## 6. Business rules, DQ-BUS

| ID | Rule | Applies to | Severity | Action |
|---|---|---|---|---|
| DQ-BUS-001 | No posting into a closed fiscal period except through the restatement path with lineage to the original | All period domains | Critical | Quarantine, ERR-MAP-005; Internal Audit approval to restate |
| DQ-BUS-002 | Net book value identity holds per depreciation area, areas never merged (MAP-FA-003) | FA SRC-009 | High | Quarantine, ERR-MAP-005 |
| DQ-BUS-003 | Stock value and price-difference tie-outs hold (MAP-ML-004/005); ML to Inventory totals agree per plant/material | ML, INV | High | Quarantine record; daily tie-out failure is ERR-RECON-002 |
| DQ-BUS-004 | Credit exposure derivation does not silently exceed the customer credit limit; breach loads flagged, never suppressed | AR SRC-003 | Medium | Load with quality flag for credit review; analytics must show the breach |
| DQ-BUS-005 | Budget/Actual actual equals Cost Centre actual for same centre, element and period; variance derivation recomputes | BA SRC-011, CC SRC-004 | High | Quarantine BA record, ERR-MAP-005; daily failure is ERR-RECON-002 |

## 7. Rule governance

Rules are versioned with the mappings they guard; a rule change is a
mapping-version change and replays follow D4 bulk-replay approval.
Hit rates per rule appear in the daily report: a rule that suddenly
fires at scale is treated as a suspected mapping or source change
(SYSTEM investigation), not as thousands of individual bad records,
following the D4 poison-record judgement. Disabling a rule requires
Internal Audit approval recorded in the monthly report; there is no
operator switch that turns a Critical rule off. New rules are added
with the next ID in their category and never renumber existing IDs,
so historical reports stay interpretable.
