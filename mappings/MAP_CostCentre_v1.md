# MAP Cost Centre v1 (Domain 4 of 10)

Day 6, Dec 18, 2026. Source SRC-004
`GET /v1/source/cost-centre-postings` (COSP external and COSS internal
postings flattened to one record per cost centre, cost element and
fiscal period; masters CSKS/CSKT; hierarchy SETNODE/SETLEAF refreshed
daily), hourly. Target DST-004 `POST /v1/destination/cost-centre-postings`.
Natural key (D2): `controlling_area + cost_centre_id + cost_element +
fiscal_year + fiscal_period`. 6 mappings, MAP-CC-001 to MAP-CC-006.
Shared rules: fiscal period, hierarchy handling in
`MAP_TransformationRules_v1.md`. These are period aggregates, not
documents: a late posting restates the period record by upsert, it does
not append.

Derived-output note: DST-004 v1 carries `hierarchy_node` only. The
flattened `hierarchy_path`, `hierarchy_level` and `hierarchy_version`
from MAP-CC-006 are transformation outputs flagged for platform
confirmation (OQ-CC-1); the full flattening algorithm is Day 7 advanced
patterns, this file fixes the mapping-level contract it must satisfy.

## Mapping index

| ID | Source (SRC-004) | Target (DST-004) | Rule type |
|---|---|---|---|
| MAP-CC-001 | controllingArea + costCentre + costElement + fiscalYear + fiscalPeriod | lineage_ref (+ controlling_area) | Composite key construction |
| MAP-CC-002 | costCentre (KOSTL) + costCentreName (CSKT-KTEXT) + companyCode + validFrom (CSKS-DATAB) | cost_centre_id + cost_centre_name + company_code | Master enrichment, validity check |
| MAP-CC-003 | fiscalYear (GJAHR) + fiscalPeriod (001-016) | fiscal_year + fiscal_period + derived calendar key | Fiscal period mapping |
| MAP-CC-004 | costElement (KSTAR) | cost_element | Direct copy, master validation |
| MAP-CC-005 | actualAmount + currency (controlling area currency) | actual_amount + currency | Signed decimal, currency rule |
| MAP-CC-006 | hierarchyNode (SETNODE/SETLEAF) | hierarchy_node + derived path/level/version | Hierarchy flattening |

## Mapping details

### MAP-CC-001 - Composite lineage key and controlling area

- **Mapping ID:** MAP-CC-001
- **Source:** SRC-004 `controllingArea` (COSP/COSS-KOKRS) + `costCentre`
  (KOSTL) + `costElement` (KSTAR) + `fiscalYear` (GJAHR) + `fiscalPeriod`
  (period 001-016)
- **Target:** DST-004 `lineage_ref` + `controlling_area`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-004:{controllingArea}:{costCentre}:{costElement}:{fiscalYear}-{fiscalPeriod}`,
  components verbatim. `controlling_area` copies KOKRS verbatim (MC00 in
  the D2 example; the brief does not enumerate controlling areas, so no
  enum is asserted here). The composite is the DST-004 upsert natural
  key: restated period aggregates replace, never duplicate.
- **Validation:** All components present; fiscalYear `^\d{4}$`;
  fiscalPeriod in 001-016; no duplicate composite in one batch (a
  duplicate means COSP and COSS rows were not merged upstream).
- **Error Handling:** Missing component quarantines the record; duplicate
  composite in batch rejects the later copy and raises a data-quality
  event, because silently summing duplicates would double-count cost.
- **Business Context:** Variance reporting restates as late postings land;
  stable period identity is what lets Operations trust that the number
  moved because cost moved, not because rows duplicated.

### MAP-CC-002 - Cost centre identity, name, company and validity

- **Mapping ID:** MAP-CC-002
- **Source:** SRC-004 `costCentre` (CSKS-KOSTL) + `costCentreName`
  (CSKT-KTEXT) + `companyCode` (via CSKS-BUKRS) + `validFrom`
  (CSKS-DATAB)
- **Target:** DST-004 `cost_centre_id` + `cost_centre_name` +
  `company_code`; validFrom retained in the lineage/reference store
- **Transformation Rule:** `cost_centre_id` copies KOSTL verbatim
  (e.g. CC-PL01-100); `cost_centre_name` is the enriched CSKT-KTEXT,
  trimmed, case preserved, in the logon language of the extract (language
  key recorded in reference data, OQ-CC-2). `company_code` is the CSKS
  company-code assignment, not derived from the cost centre code prefix;
  parsing plant or company out of the code string is forbidden, because
  code conventions change. Master delta (CSKS/CSKT) applies before
  postings in the same run.
- **Validation:** Cost centre exists in CSKS for the controlling area;
  companyCode in {MC01, MC02, MC03} and matches the CSKS assignment;
  the posting period falls within the cost centre validity window
  (validFrom and, where mastered, valid-to); a posting to a cost centre
  not yet valid or already closed is flagged.
- **Error Handling:** Unknown cost centre holds the record until the
  master lands, then auto-releases (RSK-06). Company-code mismatch
  quarantines the record: plant results would otherwise be misstated.
  Out-of-validity posting loads with a warning for Operations review.
- **Business Context:** Fatima Al-Hassan reads cost by plant and line;
  name and company assignment are what make a cost centre recognisable
  and correctly owned in that view.

### MAP-CC-003 - Fiscal year and period to calendar mapping

- **Mapping ID:** MAP-CC-003
- **Source:** SRC-004 `fiscalYear` (GJAHR) + `fiscalPeriod` (001-016
  including special periods)
- **Target:** DST-004 `fiscal_year` + `fiscal_period`; derived
  `calendar_period_key` (transformation output)
- **Transformation Rule:** Both fields copy verbatim, period zero-padded
  to three digits. `calendar_period_key` follows
  `MAP_TransformationRules_v1.md` section 3 under the April-March
  variant: periods 001-012 map to calendar months April of fiscalYear
  through March of fiscalYear+1 (009 = December of fiscalYear, matching
  the D2 example); special periods 013-016 map to March of fiscalYear+1
  with a `special_period` flag and are never presented as calendar
  months 13-16. The fiscal fields remain the grouping truth for close;
  the calendar key exists for calendar-aligned charts only.
- **Validation:** Period in 001-016; fiscalYear `^\d{4}$`; a special
  period record arriving before period 012 has closed for that fiscal
  year is a warning (year-end adjustments posted early).
- **Error Handling:** Period outside 001-016 quarantines the record.
  Special-period records are never dropped or folded into period 012;
  folding would hide year-end adjustments inside March operations.
- **Business Context:** Budget-vs-actual and month-end variance group on
  fiscal period; the calendar key keeps board charts honest without
  moving the close boundary.

### MAP-CC-004 - Cost element

- **Mapping ID:** MAP-CC-004
- **Source:** SRC-004 `costElement` (COSP/COSS-KSTAR)
- **Target:** DST-004 `cost_element`
- **Transformation Rule:** Direct copy as a string, leading zeros
  preserved. No renumbering and no primary/secondary cost element
  reclassification in the transformation; element grouping (material,
  labour, overhead, depreciation) is a FinSight report definition over
  the copied code. COSP (external, primary) and COSS (internal,
  secondary) rows arrive already flattened per SRC-004; if both exist
  for one composite key they are separate cost elements by definition,
  so no summing happens here.
- **Validation:** Non-blank, max 10 characters; element exists in the
  cost element master for the controlling area and fiscal year (elements
  are year-dependent in SAP); element category consistent with the
  source table where known.
- **Error Handling:** Unknown element holds the record pending master
  refresh; blank element quarantines it, because unclassified cost
  cannot be reported or allocated.
- **Business Context:** Cost-element mix is how Operations separates
  material inflation from labour or overhead creep at each plant.

### MAP-CC-005 - Actual amount and currency

- **Mapping ID:** MAP-CC-005
- **Source:** SRC-004 `actualAmount` (COSP/COSS period value) + `currency`
  (controlling area currency)
- **Target:** DST-004 `actual_amount` + `currency`
- **Transformation Rule:** Copy the signed decimal string verbatim with
  format normalisation only, never through floating point. Sign
  convention: costs positive, credits and allocations received negative,
  as posted. Currency is the controlling area currency (INR in the D2
  example) after ISO 4217 validation; it is not converted per company
  code. If a future controlling area currency differs from group
  reporting currency, conversion is a separate derived amount per
  `MAP_TransformationRules_v1.md` section 2 using the period-end rate
  rule stated there, never overwriting this field. A restated period
  amount replaces the previous value by upsert (MAP-CC-001); deltas are
  never added on top.
- **Validation:** Decimal-string pattern; currency `^[A-Z]{3}$` known ISO
  code; amount may be zero (a zeroed period after reversal is a real
  restatement and must load to clear the earlier value).
- **Error Handling:** Malformed amount or unknown currency quarantines
  the record (`INVALID_CURRENCY_CODE` handling for the latter). Zero
  amounts load; suppressing them would leave stale cost in FinSight.
- **Business Context:** Plant cost and variance totals sum this field;
  replace-not-add semantics keep late postings and reversals truthful.

### MAP-CC-006 - Hierarchy flattening to node, path and level

- **Mapping ID:** MAP-CC-006
- **Source:** SRC-004 `hierarchyNode` (SETNODE set name for the cost
  centre's immediate parent node, from the daily SETNODE/SETLEAF
  refresh)
- **Target:** DST-004 `hierarchy_node`; derived `hierarchy_path`
  (ordered node list, root first), `hierarchy_level` (integer depth),
  `hierarchy_version` (refresh date) as transformation outputs
- **Transformation Rule:** `hierarchy_node` copies the immediate parent
  set name verbatim (e.g. MC01-PROD-PUNE). Flattening resolves the full
  ancestor chain from the SETNODE/SETLEAF snapshot effective for the
  posting period: path is the ordered list from the hierarchy root to
  the immediate node, level is the path length, version stamps which
  daily snapshot produced it, so a mid-period restructure (RSK-14) is
  visible and re-flattening a period is reproducible. A cost centre in
  no hierarchy set maps to hierarchy_node null with path empty and a
  quality flag; it is never attached to an invented "other" node. The
  algorithm (traversal, cycle and orphan handling, effective dating) is
  specified as a Day 7 advanced pattern; this mapping fixes its inputs,
  outputs and failure behaviour.
- **Validation:** Node exists in the current SETNODE snapshot; ancestor
  chain terminates at a root without cycles; depth within the sanity
  bound agreed with Operations (test planning assumes 7 levels, REQ open
  question, not asserted as fact); snapshot date not older than the
  daily refresh cadence allows.
- **Error Handling:** Cycle or orphan node quarantines the hierarchy
  assignment only: the cost record loads with hierarchy fields null and
  a hierarchy quality event, because cost completeness outranks tree
  completeness. Stale snapshot (refresh missed) loads with the previous
  version stamped and alerts; it never silently reuses a tree while
  claiming the new version.
- **Business Context:** Operations rolls plant cost up through the
  hierarchy for variance review; path and version make every rollup
  reproducible after reorganisations.

## Worked example (D2 example record, end to end)

Source SRC-004: controllingArea MC00, costCentre CC-PL01-100, name Pune
Engine Machining, companyCode MC01, fiscalYear 2026, fiscalPeriod 009,
costElement 610100, actualAmount 1845000.00 INR, hierarchyNode
MC01-PROD-PUNE, validFrom 2026-04-01.

Target DST-004: lineage_ref `SAP:SRC-004:MC00:CC-PL01-100:610100:2026-009`,
controlling_area MC00, cost_centre_id CC-PL01-100, cost_centre_name Pune
Engine Machining, company_code MC01, fiscal_year 2026, fiscal_period 009
(derived calendar_period_key `2026-12`), cost_element 610100,
actual_amount `1845000.00`, currency INR, hierarchy_node MC01-PROD-PUNE
(derived path/level/version from the daily snapshot).

## Domain validation summary

- Period restatement: upsert replace semantics; D5 compares period
  totals per controlling area and fiscal period against SAP control
  totals at the same watermark.
- Masters and hierarchy before postings each run (RSK-06, RSK-14).

## Open questions

- OQ-CC-1: Will DST-004 accept hierarchy_path / level / version, or does
  FinSight hold the tree and join on hierarchy_node alone? (Marcus Wei)
- OQ-CC-2: CSKT text language key for the extract, and whether FinSight
  needs more than one language. (Priya Deshmukh)
- OQ-CC-3: Confirm controlling area code(s) and hierarchy depth in
  production; MC00 and 7 levels are planning assumptions only.
  (Priya Deshmukh / Fatima Al-Hassan)
