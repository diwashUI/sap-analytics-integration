# MAP Advanced Patterns v1 (Day 7)

Day 7, Dec 19, 2026. The algorithms every domain mapping references
instead of re-deriving: currency conversion, hierarchy flattening,
fiscal-to-calendar mapping, plus the cross-cutting rules Day 6-7
mappings rely on (decimal handling, lineage construction, restatement,
absent-versus-zero). This file extends
`MAP_TransformationRules_v1.md` (Day 6 shared rules); where the two
overlap, this file is the algorithm and that file is the policy
summary. Values the brief does not state are labelled proposed or
open question.

## 1. Currency conversion algorithm

Policy (rate source TCURR only, proposed rate type M, rate-date rules,
GST components converted independently, missing-rate quarantine) is in
Transformation Rules section 2. The executable algorithm:

```
function convert(amount, fromCcy, toCcy, rateDate, rateType):
    if fromCcy == toCcy: return amount, audit{rate: 1, source: identity}
    rate = TCURR lookup(fromCcy, toCcy, rateType,
                        latest valid-from <= rateDate)
    if rate is missing: quarantine record (never guess a rate)
    if rateDate - rate.validFrom > 7 days: warn stale rate (proposed bound)
    if quotation is direct:   multiplier = rate.value * TFACT / FFACT
    if quotation is indirect: multiplier = (1 / rate.value) * TFACT / FFACT
    derived = round_half_up(amount * multiplier, minorUnits(toCcy))
    audit = {rate.value, quotation, FFACT, TFACT, rateType,
             rate.validFrom, rateDate, multiplier}
    return derived, audit
```

Rules that make it auditable:

- All arithmetic in decimal; amounts travel as decimal strings; the
  multiplier keeps full precision and rounding happens once, half-up,
  to the target currency minor unit (INR 2 digits).
- The audit tuple is stored with every derived amount, so any
  converted figure can be reproduced exactly on replay. Extraction
  or load date is never the rate date: document conversions use
  posting/document date, period aggregates use period-end date.
- GST: net, CGST, SGST and IGST convert independently with the same
  rate and audit tuple; if rounded components plus converted net
  differ from converted gross by more than 0.01, the residual goes
  to the largest GST component and the adjustment is recorded (C8:
  components are never merged to hide rounding).
- Illustrative example only (rate invented for arithmetic, not a
  Meridian fact): USD 1,000.00 at a direct rate of 83.25000 INR/USD,
  FFACT = TFACT = 1, converts to INR 83,250.00. With FFACT 100
  (rate quoted per 100 USD) the same stored rate would need the
  factor term; skipping FFACT/TFACT is the classic 100x error this
  algorithm exists to prevent.
- Posted SAP amounts are never converted in place. Conversion only
  ever produces a separate derived amount beside the posted one.

Open: OQ-CUR-1 rate type, OQ-CUR-2 tolerances, OQ-CUR-3 reporting
currency scope (Transformation Rules).

## 2. Hierarchy flattening algorithm (SETNODE/SETLEAF)

Contract fixed Day 6 (MAP-CC-006, MAP-PC-004): inputs are the daily
SETNODE/SETLEAF snapshot, the leaf's immediate parent node and the
posting period; outputs are `hierarchy_node` (loaded), derived
`hierarchy_path` (root-first ancestor list), `hierarchy_level` and
`hierarchy_version` (snapshot date). Algorithm:

```
function flatten(leaf, snapshot):
    path = []
    seen = set()
    node = parentOf(leaf, snapshot)     # immediate SETNODE parent
    if node is none: return {node: null, path: [], level: 0,
                             version: snapshot.date, flag: no-hierarchy}
    while node is not none:
        if node in seen: fail cycle
        if depth > maxDepth: fail depth   # bound agreed with Operations
        seen.add(node); path.prepend(node)
        node = parentOf(node, snapshot)
    return {node: path.last, path: path, level: len(path),
            version: snapshot.date}
```

- Effective dating: the snapshot effective for the posting period
  produces the path. A mid-period restructure (RSK-14) creates a new
  version; re-flattening a closed period under its original version
  reproduces the original rollup exactly. Current-period records use
  the latest snapshot; history is never silently re-parented.
- One leaf, one path: if SETLEAF places a cost/profit centre in two
  sets of the same hierarchy, that is a master-data defect. The
  record loads with the amount and null hierarchy fields plus a
  quality event; the integration never picks a parent arbitrarily.
- Failure isolation: cycle, orphan (parent named but absent from
  snapshot) or depth breach quarantines only the hierarchy
  assignment. The amount record still loads, because losing money
  data over a tree defect would break reconciliation worse.
- Stale snapshot (older than the daily refresh cadence) loads with
  the previous version stamped and alerts; version stamping is what
  makes staleness visible instead of silent.
- Cost-centre and profit-centre hierarchies flatten independently;
  segment (MAP-PC-002) is never derived from the tree, and the tree
  is never derived from segment.
- Complexity is linear in depth per leaf; the snapshot is indexed by
  leaf and node before a run, so a full re-flatten is one pass.

Open: OQ-CC-1/OQ-PC-1 hierarchy path/level/version acceptance in
FinSight; maxDepth bound to agree with Operations.

## 3. Fiscal-to-calendar mapping algorithm

Policy table is Transformation Rules section 3 (April-March variant,
FY named by start year, special periods 013-016). Algorithm form:

```
function calendarKey(fiscalYear, fiscalPeriod):
    if fiscalPeriod in 001..009: return {fiscalYear}-{period + 3}
    if fiscalPeriod in 010..012: return {fiscalYear + 1}-{period - 9}
    if fiscalPeriod in 013..016: return {fiscalYear + 1}-03
                                 with special_period = true

function fiscalFromDate(date):            # consistency check only
    period = ((month + 8) mod 12) + 1
    year = calendarYear if month >= 4 else calendarYear - 1
```

- Worked checks: FY2026 period 009 gives 2026-12; FY2026 period 010
  gives 2027-01; a posting dated 2026-12-15 derives FY2026 period
  009; a posting dated 2027-02-10 derives FY2026 period 011.
- Special periods exist only when SAP carries them; they are never
  derived from a date, never folded into period 012, and report as a
  separately labelled year-end line with Q4.
- Fiscal fields are the grouping truth for close and budget control;
  the calendar key exists only for calendar-aligned presentation. No
  mapping groups on calendar month after converting from fiscal.
- Disagreement between a document's posting date and its stated
  fiscal year/period flags or quarantines per the domain mapping;
  SAP's fiscal assignment is never rewritten by the integration.
- Quarter derivation: Q1 periods 001-003, Q2 004-006, Q3 007-009,
  Q4 010-012.

## 4. Decimal, sign and absent-versus-zero rules

- Amounts and quantities are decimal strings end to end; binary
  floating point is never used for money or quantity arithmetic.
  Derived percents round half-up to 2 decimals, once, at the end.
- Sign is preserved exactly as SAP posts it in every domain (GL
  debit/credit, price difference, bank amount, variance). Derived
  direction/favourability labels sit beside the signed value, they
  never replace it, and nothing is absolutised to look tidy.
- Absent is not zero. Optional source fields that SAP does not supply
  stay absent in the target (prices, committed amount, restricted
  quantities, batch, last movement date). Zero is loaded only when
  SAP actually sends zero, where it often carries meaning: a cleared
  position, an unbudgeted element, a zero GST component beside a
  non-zero one. Derivations that need a missing input produce an
  absent derived value marked partial, never a zero-filled guess.
- Leading zeros in SAP document, item, asset sub-number and line
  fields are identity, preserved verbatim in loaded fields and
  lineage.

## 5. Lineage construction rule

Every target record carries `lineage_ref` back to its SAP source
record (C7), built by the domain mapping as
`SAP:{SRC-id}:{key components joined by ':'}`. Components are
verbatim; a component containing ':' or '\' is escaped as '\:' or
'\\' so the reference stays parseable (proposed escaping, confirm
with platform, OQ-ADV-1). Null batch uses the explicit `NO-BATCH`
token in lineage only (MAP-INV-001). Lineage is stable across
replays and restatements: the same SAP record always produces the
same lineage_ref, which is what makes upsert and audit work.

## 6. Restatement, upsert and disappearance

- Period aggregates and living documents (CC, PC, ML, PO, SO, FA, BA,
  INV) restate by upsert on natural key plus lineage; late postings
  replace the earlier snapshot of the same key.
- Immutable documents (GL lines, bank lines) upsert only to repair
  identical re-extraction; a changed amount under the same lineage
  is a quarantine event, not an overwrite.
- Disappearance is not deletion. SRC contracts carry no deletion,
  cancellation or clearing flags for AP/AR open items, PO/SO items
  or inventory positions, so how a cleared/cancelled record leaves
  FinSight is an open mechanism decision (OQ-PO-5, OQ-SO-5, Day 6
  AP/AR gap), with full-refresh reconciliation in D5 as the safety
  net. No mapping assumes silent disappearance.
- Idempotency: re-running a batch with the same source_run_id and
  lineage set changes nothing (D2 idempotency keys); derived values
  recompute identically because every derivation is a pure function
  of the source record plus versioned reference data (TCURR rate,
  hierarchy snapshot, ageing watermark).

## 7. Unit and quantity rule

Quantities load in their source unit, verbatim. No unit conversion
(KG to tonnes, EA to cases) is performed anywhere in D3, because the
brief supplies no conversion-factor master and SAP factors are
material-specific. If FinSight reporting later needs a common unit,
conversion factors must come from SAP material master as versioned
reference data, with the original quantity and unit always retained
beside any converted value (OQ-ML-2 unit list is the first step).

## Open questions

- OQ-ADV-1: Lineage escaping convention confirmation. (Marcus Wei)
- Plus OQ-CUR-1..3, OQ-CC-1/OQ-PC-1 and the disappearance mechanism
  questions referenced above, consolidated in D3.
