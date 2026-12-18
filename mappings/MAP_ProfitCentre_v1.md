# MAP Profit Centre v1 (Domain 5 of 10)

Day 6, Dec 18, 2026. Source SRC-005
`GET /v1/source/profit-centre-postings` (ACDOCA amounts aggregated by
profit centre, G/L account and fiscal period; masters CEPC/CEPCT;
hierarchy SETNODE/SETLEAF refreshed daily), hourly. Target DST-005
`POST /v1/destination/profit-centre-postings`. Natural key (D2):
`controlling_area + profit_centre_id + gl_account + fiscal_year +
fiscal_period`. 4 mappings, MAP-PC-001 to MAP-PC-004. Shared rules:
fiscal period, hierarchy handling in `MAP_TransformationRules_v1.md`.
Like cost centre, these are period aggregates restated by upsert, not
appended documents. Segment alignment is the domain's defining rule:
profit centre to segment is what makes segment reporting (Ind AS 108
style operating segments) reconcilable from FinSight.

Derived-output note: as MAP-CC-006, DST-005 v1 carries `hierarchy_node`
only; flattened path/level/version are transformation outputs pending
platform confirmation (OQ-PC-1, shared with OQ-CC-1).

## Mapping index

| ID | Source (SRC-005) | Target (DST-005) | Rule type |
|---|---|---|---|
| MAP-PC-001 | controllingArea + profitCentre + companyCode + fiscalYear + fiscalPeriod + glAccount | lineage_ref (+ controlling_area, company_code, fiscal_year, fiscal_period) | Composite key, fiscal mapping |
| MAP-PC-002 | profitCentre (PRCTR) + profitCentreName (CEPCT-KTEXT) + segment (CEPC-SEGMENT) | profit_centre_id + profit_centre_name + segment | Master enrichment, segment alignment |
| MAP-PC-003 | glAccount (RACCT) + amount + currency | gl_account + amount + currency | Signed decimal, currency rule |
| MAP-PC-004 | hierarchyNode (SETNODE/SETLEAF) | hierarchy_node + derived path/level/version | Hierarchy flattening |

## Mapping details

### MAP-PC-001 - Composite lineage key, company and fiscal period

- **Mapping ID:** MAP-PC-001
- **Source:** SRC-005 `controllingArea` (KOKRS) + `profitCentre` (PRCTR)
  + `companyCode` (BUKRS) + `fiscalYear` (ACDOCA-RYEAR) + `fiscalPeriod`
  (ACDOCA-POPER, 001-016) + `glAccount` (ACDOCA-RACCT)
- **Target:** DST-005 `lineage_ref` + `controlling_area` + `company_code`
  + `fiscal_year` + `fiscal_period`; derived `calendar_period_key`
  (transformation output)
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-005:{controllingArea}:{profitCentre}:{companyCode}:{glAccount}:{fiscalYear}-{fiscalPeriod}`,
  components verbatim. Company code is part of the loaded record even
  though the D2 natural key does not include it: the same profit centre
  and account can post in more than one company code, so the
  transformation treats company_code as part of record identity and
  raises OQ-PC-2 to confirm the DST-005 upsert key, rather than letting
  MC01 and MC02 amounts overwrite each other. Fiscal fields copy
  verbatim; `calendar_period_key` follows
  `MAP_TransformationRules_v1.md` section 3 (001-012 to April-March
  calendar months, 013-016 flagged special periods in March), identical
  to MAP-CC-003.
- **Validation:** All components present; companyCode in {MC01, MC02,
  MC03}; fiscalYear `^\d{4}$`; fiscalPeriod 001-016; no duplicate
  composite (including company code) in one batch.
- **Error Handling:** Missing component or out-of-range period
  quarantines the record. Two records differing only by company code
  both load; if DST-005 upserts without company code they would collide,
  which is exactly what OQ-PC-2 must resolve before go-live.
- **Business Context:** Segment and profit-centre P&L restate as late
  postings land; identity that includes company code keeps plant-group
  results from overwriting each other.

### MAP-PC-002 - Profit centre identity and segment alignment

- **Mapping ID:** MAP-PC-002
- **Source:** SRC-005 `profitCentre` (CEPC-PRCTR) + `profitCentreName`
  (CEPCT-KTEXT) + `segment` (CEPC-SEGMENT)
- **Target:** DST-005 `profit_centre_id` + `profit_centre_name` +
  `segment`
- **Transformation Rule:** `profit_centre_id` copies PRCTR verbatim
  (e.g. PC-AUTO); `profit_centre_name` is the enriched CEPCT-KTEXT,
  trimmed, case preserved, master delta applied before postings.
  Segment alignment: `segment` copies CEPC-SEGMENT after trim and
  upper-casing (e.g. SEG-AUTO), validated against the segment reference
  list extracted with the CEPC master. Alignment is one profit centre to
  exactly one segment at a point in time; the segment effective for the
  posting period is used, so a profit centre moved between segments
  mid-year reports history under the segment that owned it then, with
  the change visible in reference-data versioning. A blank CEPC-SEGMENT
  maps to the explicit value `UNALLOCATED` with a quality flag, never to
  a guessed segment and never silently dropped: segment totals must sum
  to the company total, and an explicit unallocated bucket keeps that
  reconciliation exact while making the master-data gap visible. (The
  `UNALLOCATED` convention needs Finance confirmation, OQ-PC-3.)
- **Validation:** Profit centre exists in CEPC for the controlling area
  and is valid in the posting period; segment, when present, is in the
  segment reference list; a segment change for a profit centre between
  runs is accepted only with an effective date, otherwise flagged.
- **Error Handling:** Unknown profit centre holds the record until the
  master lands (RSK-06). Unknown segment code quarantines the record for
  Finance review, because loading it would create a phantom segment.
  Blank segment loads as `UNALLOCATED` with a warning, per the rule
  above.
- **Business Context:** Segment reporting is a statutory and board view;
  alignment quality decides whether automotive, aerospace and electronics
  results sum to the audited total with nothing lost between segments.

### MAP-PC-003 - G/L account, amount and currency

- **Mapping ID:** MAP-PC-003
- **Source:** SRC-005 `glAccount` (ACDOCA-RACCT) + `amount` (ACDOCA period
  amount aggregated by profit centre and account) + `currency`
- **Target:** DST-005 `gl_account` + `amount` + `currency`
- **Transformation Rule:** `gl_account` copies RACCT verbatim, leading
  zeros preserved, no renumbering (as MAP-GL-007). `amount` copies the
  signed decimal string verbatim with format normalisation only, never
  through floating point; sign follows the journal convention (revenue
  credit negative, as in the D2 example `-9640000.00` on account 400100;
  cost debit positive), so profit-centre totals tie to the GL domain
  without sign flips. Currency copies after ISO 4217 validation.
  Reporting-currency conversion, if ever needed, is a separate derived
  amount per `MAP_TransformationRules_v1.md` section 2 at the period-end
  rate, never overwriting this field. Restated period amounts replace
  by upsert; zero amounts load to clear earlier values.
- **Validation:** Account non-blank max 10 chars and present in the chart
  of accounts; decimal-string amount; currency `^[A-Z]{3}$` known ISO
  code; per profit centre and period, the sum over accounts is checked
  in D5 against the ACDOCA control total for the same watermark.
- **Error Handling:** Unknown account holds the record pending master
  refresh; malformed amount or unknown currency quarantines it
  (`INVALID_CURRENCY_CODE` handling for the latter).
- **Business Context:** Profit-centre P&L by account is the margin view
  the CFO uses per business line; sign and account fidelity keep it tied
  to the statutory GL.

### MAP-PC-004 - Hierarchy flattening to node, path and level

- **Mapping ID:** MAP-PC-004
- **Source:** SRC-005 `hierarchyNode` (SETNODE set name for the profit
  centre's immediate parent node, daily SETNODE/SETLEAF refresh)
- **Target:** DST-005 `hierarchy_node`; derived `hierarchy_path`,
  `hierarchy_level`, `hierarchy_version` (transformation outputs)
- **Transformation Rule:** Same contract as MAP-CC-006, applied to the
  profit centre hierarchy: immediate node copied verbatim (e.g.
  MC-GROUP-AUTO); path is the ordered ancestor list root-first from the
  snapshot effective for the posting period; level is path length;
  version stamps the snapshot date so restructures (RSK-14) are visible
  and re-flattening is reproducible. Profit centre hierarchy and segment
  (MAP-PC-002) are independent dimensions: the tree is a management
  rollup, the segment is the reporting alignment, and neither is derived
  from the other. A profit centre in no set maps to null node, empty
  path, quality flag; no invented parent. Full algorithm is a Day 7
  advanced pattern; this mapping fixes inputs, outputs and failures.
- **Validation:** Node exists in the current SETNODE snapshot; ancestor
  chain acyclic and root-terminated; depth within the bound agreed with
  Operations; snapshot within daily refresh cadence.
- **Error Handling:** Cycle or orphan quarantines the hierarchy
  assignment only; the amount record loads with null hierarchy fields
  and a quality event. Stale snapshot loads with the previous version
  stamped and alerts.
- **Business Context:** Management rollups (group, division, business
  line) read through this tree; versioned flattening keeps last
  quarter's rollup reproducible after a reorganisation.

## Worked example (D2 example record, end to end)

Source SRC-005: controllingArea MC00, profitCentre PC-AUTO, name
Automotive Components, segment SEG-AUTO, companyCode MC01, fiscalYear
2026, fiscalPeriod 009, glAccount 400100, amount -9640000.00 INR,
hierarchyNode MC-GROUP-AUTO.

Target DST-005: lineage_ref
`SAP:SRC-005:MC00:PC-AUTO:MC01:400100:2026-009`, controlling_area MC00,
profit_centre_id PC-AUTO, profit_centre_name Automotive Components,
segment SEG-AUTO, company_code MC01, fiscal_year 2026, fiscal_period 009
(derived calendar_period_key `2026-12`), gl_account 400100, amount
`-9640000.00`, currency INR, hierarchy_node MC-GROUP-AUTO (derived
path/level/version from the daily snapshot).

## Domain validation summary

- Segment completeness: sum over segments including `UNALLOCATED` equals
  the company-code total per period (D5); a growing UNALLOCATED bucket
  is a master-data defect, reported, not hidden.
- Profit-centre totals tie to GL (MAP-GL-011 profit_centre_id sums) at
  the same watermark within D5 tolerance.
- Masters, segment reference and hierarchy land before postings each run.

## Open questions

- OQ-PC-1: Hierarchy path/level/version acceptance, shared with
  OQ-CC-1. (Marcus Wei)
- OQ-PC-2: DST-005 upsert natural key omits company_code; confirm
  whether FinSight keys profit-centre postings per company code or
  expects pre-aggregation across company codes. (Marcus Wei)
- OQ-PC-3: Confirm the `UNALLOCATED` segment convention and the segment
  reference list owner. (Ananya Krishnan / Finance)
