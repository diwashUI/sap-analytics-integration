# Data Transformation Specification — Structure (D3 skeleton)

Begun Day 5, Dec 17, 2026, as the plan requires ("begin mapping spec
structure"). This file fixes the structure: template, ID conventions,
domain plan and file layout. Day 6 (Dec 18) wrote domains 1-5: 38
mappings (GL 12, AP 8, AR 8, Cost Centre 6, Profit Centre 4) plus the
shared currency, fiscal period, ageing and hierarchy rules in
`MAP_TransformationRules_v1.md`. Domains 6-10 and D3 completion are
Day 7 work.
Source fields come from `api-specs/API_SAP_Source_v1.yaml` (SRC-001..012),
target fields from `api-specs/API_FinSight_Destination_v1.yaml`
(DST-001..012), both completed in D2.

## 1. Mapping template (every mapping, no exceptions)

Each field mapping is one row/block with exactly these fields (brief
template):

| Field | Content |
|---|---|
| Mapping ID | `MAP-<DOMAIN>-NNN`, e.g. `MAP-GL-001` |
| Source | SRC endpoint + source field + SAP table/field, e.g. SRC-001 `glAccount` (ACDOCA-RACCT) |
| Target | DST endpoint + target field, e.g. DST-001 `gl_account` |
| Transformation Rule | Exact rule: direct copy, code translation, derivation, aggregation, format conversion; pseudocode where non-trivial |
| Validation | Checks applied before load: type, range, referential, cross-field |
| Error Handling | What happens on failure: reject record, default, quarantine; error code from the D4 registry |
| Business Context | Why this field matters, in stakeholder terms (which KPI/report it feeds) |

The worked GL example in brief Appendix C (MAP-GL-001..012) sets the detail
bar; Day 6 GL mappings follow it field for field in depth, with original
rules for Meridian.

## 2. Domain plan (brief counts; 56 planned, 50 minimum)

| # | Domain | ID prefix | Mappings | Source -> Destination | Day |
|---|---|---|---|---|---|
| 1 | General Ledger | MAP-GL | 12 | SRC-001 -> DST-001 | 6 |
| 2 | Accounts Payable | MAP-AP | 8 | SRC-002 -> DST-002 | 6 |
| 3 | Accounts Receivable | MAP-AR | 8 | SRC-003 -> DST-003 | 6 |
| 4 | Cost Centre | MAP-CC | 6 | SRC-004 -> DST-004 | 6 |
| 5 | Profit Centre | MAP-PC | 4 | SRC-005 -> DST-005 | 6 |
| 6 | Material Ledger | MAP-ML | 5 | SRC-006 -> DST-006 | 7 |
| 7 | Purchase Orders | MAP-PO | 4 | SRC-007 -> DST-007 | 7 |
| 8 | Sales Orders | MAP-SO | 3 | SRC-008 -> DST-008 | 7 |
| 9 | Fixed Assets | MAP-FA | 3 | SRC-009 -> DST-009 | 7 |
| 10 | Bank Statements | MAP-BS | 3 | SRC-010 -> DST-010 | 7 |

Day 6 total 38, Day 7 total 18, overall 56. The brief's Data Alchemist
badge needs 80+ mappings; whether to extend beyond 56 (deeper per-domain
coverage, e.g. master-data and hierarchy mappings) is a Day 7 decision
based on quality, not a Day 5 commitment.

Open question recorded now so it is not lost: the brief's 10 mapping
domains do not include Budget/Actual (SRC-011 -> DST-011) or Inventory
(SRC-012 -> DST-012), yet both destination endpoints need transformed
records. Decide on Day 7 whether those two get mapping files outside the
counted 10 domains (recommended, for completeness) or are documented as
direct-copy domains inside D3's advanced-patterns section.

## 3. File layout

One file per domain under `mappings/`, brief naming `MAP_{Domain}_{version}.md`:

```
mappings/
  MAP_Specification_Structure_v1.md   (this file)
  MAP_GeneralLedger_v1.md             (Day 6, done: MAP-GL-001..012)
  MAP_AccountsPayable_v1.md           (Day 6, done: MAP-AP-001..008)
  MAP_AccountsReceivable_v1.md        (Day 6, done: MAP-AR-001..008)
  MAP_CostCentre_v1.md                (Day 6, done: MAP-CC-001..006)
  MAP_ProfitCentre_v1.md              (Day 6, done: MAP-PC-001..004)
  MAP_TransformationRules_v1.md       (Day 6, done: template, currency,
                                       fiscal period, ageing, hierarchy
                                       contract; Day 7 extends it)
  MAP_MaterialLedger_v1.md            (Day 7)
  MAP_PurchaseOrders_v1.md            (Day 7)
  MAP_SalesOrders_v1.md               (Day 7)
  MAP_FixedAssets_v1.md               (Day 7)
  MAP_BankStatements_v1.md            (Day 7)
  MAP_AdvancedPatterns_v1.md          (Day 7: currency, hierarchy, fiscal calendar)
```

D3 itself is compiled as `docs/D3_Data_Transformation_v1.md` on Day 7,
summarising and linking the domain files.

## 4. Section skeleton for each domain file

1. Domain overview: source/destination endpoints, natural key, extraction
   cadence, volume note.
2. Mapping table: one row per mapping (ID, source, target, rule summary).
3. Mapping details: one block per mapping with the seven template fields.
4. Worked example: one source record transformed end to end, values shown.
5. Domain validation summary: checks that span fields.
6. Open questions: SAP field verification, code-table gaps, assumptions.

## 5. Rules every mapping must honour (from D1/D2 constraints)

- GST CGST/SGST/IGST breakdown preserved wherever amounts transform (C8).
- Amounts stay decimal strings; currency conversion uses TCURR rates with
  the rate type and date rule stated per mapping (Day 6 currency spec).
- Fiscal period mapping (SAP fiscal year/period to calendar) stated once in
  advanced patterns and referenced, never re-derived per mapping.
- Hierarchy flattening (SETNODE/SETLEAF) algorithm stated once, referenced
  by Cost Centre and Profit Centre mappings.
- Every target record keeps `lineage_ref` back to its SAP source record
  (C7); the lineage construction rule is itself a mapping in each domain.
- No invented SAP field names: Appendix A garbling (FEBKO/FEBEP, ANLP)
  stays flagged as verify-against-live-system in the affected domains.
