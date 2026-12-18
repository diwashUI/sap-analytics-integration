# MAP Transformation Rules v1 (shared Day 6 rules)

Day 6, Dec 18, 2026. The rules every Day 6 mapping references instead of
re-deriving: the mapping template, currency conversion, fiscal period
mapping, ageing buckets and the hierarchy-flattening contract. Day 7
extends this into the advanced-patterns file (full hierarchy algorithm,
domains 6-10); nothing here is Day 7 work pulled forward. Sources: D1
constraints C7/C8, D2 field contracts, brief Appendix C detail bar.
Values the brief does not state are labelled proposed or open question,
never presented as fact.

## 1. Mapping template (final, as used by domains 1-5)

Every mapping carries exactly: Mapping ID (`MAP-<DOMAIN>-NNN`), Source
(SRC endpoint + field + SAP table/field), Target (DST endpoint + field,
or a derived transformation output explicitly flagged when D2 defines no
such field), Transformation Rule, Validation, Error Handling, Business
Context. Each domain file adds: overview with natural key and cadence, a
mapping index table, one detail block per mapping, a worked example
using the D2 example record, a domain validation summary and open
questions. Error handling names the FinSight Appendix B code where one
applies; the internal ERR-MAP registry codes are assigned in D4 (Day 8),
so Day 6 mappings describe the action (quarantine, hold, warn, fail
batch) without inventing registry meanings.

Derived-output register (Day 6): `fiscal_period_key` (GL),
`ageing_bucket` + `days_overdue` (AP, AR), `payment_terms` (AR only;
DST-002 carries it, DST-003 does not), `credit_limit` /
`credit_exposure` / `credit_utilisation_pct` (AR), `calendar_period_key`
(CC, PC), `hierarchy_path` / `hierarchy_level` / `hierarchy_version`
(CC, PC). Each is specified where it is produced and raised as an open
question to the platform engineer; none is sent to a DST endpoint until
D2 is extended to carry it.

## 2. Currency conversion specification

Scope: conversion is needed only where a reporting-currency amount is
derived (foreign-currency AP/AR exposure, credit exposure in limit
currency, future group reporting). Posted SAP amounts are never
recalculated: GL local/transaction pairs and AP/AR/CC/PC amounts load as
posted (MAP-GL-009/010, MAP-AP-005, MAP-AR-005, MAP-CC-005,
MAP-PC-003). Conversion produces a separate derived amount alongside
the posted one.

- **Rate source:** SAP TCURR only; no external feed in this phase (REQ
  assumption). Rates refresh daily with on-demand refresh before a run
  that needs a missing rate (DIS source domains; risk RSK-13).
- **Rate type:** proposed `M` (average rate), the standard SAP
  translation type, to be confirmed with Finance (OQ-CUR-1). The brief
  does not state a rate type, so no mapping hard-codes one; every
  conversion records the type actually used.
- **Rate date:** posting date for document-level conversion (AP/AR
  exposure, GL implied-rate check); period-end date (last calendar day
  of the fiscal period's calendar month) for period aggregates (CC/PC
  reporting conversion). Extraction or load date is never the rate date,
  so replays reproduce identical amounts.
- **Quotation and factors:** TCURR stores direct or indirect quotation
  with from/to factors (FFACT/TFACT). The converter normalises to a
  single multiplier: `derived = posted x rate x (TFACT / FFACT)` for
  direct quotation, `derived = posted / rate x (TFACT / FFACT)` for
  indirect, using decimal arithmetic throughout. The applied rate,
  quotation, factors, rate type and rate date are stored with the
  derived amount for audit.
- **Rounding:** half-up to the target currency's minor unit (INR: two
  fraction digits, paise). Rounding happens once, at the end; intermediate
  values keep full decimal precision. Amounts travel as decimal strings
  at every hop, never binary floating point.
- **GST components:** CGST, SGST and IGST convert independently with the
  same rate (constraint C8). If independently rounded components plus
  the converted net do not sum to the converted gross within 0.01, the
  residual (at most a few paise) is assigned to the largest GST
  component and the adjustment is recorded; components are never merged
  to hide the difference.
- **Implied-rate check (GL):** where SAP posted both transaction and
  local amounts, implied rate = local / transaction is compared with
  the TCURR rate for the posting date. Proposed tolerance: 0.5 percent,
  to be confirmed (OQ-CUR-2). Outside tolerance loads with a D5 accuracy
  warning; SAP's posted amount stands.
- **Missing or stale rate:** a record needing conversion with no TCURR
  rate on or before the rate date is quarantined, never converted at a
  guessed or current rate (RSK-13). A rate older than the proposed
  7-day staleness bound converts but raises a warning (OQ-CUR-2). After
  rate maintenance in SAP, quarantined records replay from the DLQ
  (D4) and accuracy reconciliation confirms.
- **Validation:** currency codes ISO 4217 (`^[A-Z]{3}$` plus known-code
  check); unknown code follows FinSight `INVALID_CURRENCY_CODE`:
  quarantine, fix at source, no unchanged retry.

## 3. Fiscal period mapping logic

Meridian fiscal variant: April to March (V3), special periods 013-016
(DIS technology landscape). Fiscal year is named by the calendar year in
which it starts: FY2026 runs April 2026 to March 2027, matching the D2
examples (December 2026 posting, fiscalYear 2026, period 009).

| Fiscal period | Calendar month | Calendar period key (FY2026) |
|---|---|---|
| 001 | April FY | 2026-04 |
| 002 | May FY | 2026-05 |
| 003 | June FY | 2026-06 |
| 004 | July FY | 2026-07 |
| 005 | August FY | 2026-08 |
| 006 | September FY | 2026-09 |
| 007 | October FY | 2026-10 |
| 008 | November FY | 2026-11 |
| 009 | December FY | 2026-12 |
| 010 | January FY+1 | 2027-01 |
| 011 | February FY+1 | 2027-02 |
| 012 | March FY+1 | 2027-03 |
| 013-016 | Special periods (year-end adjustments) | 2027-03 with special_period flag |

Rules:

- **Derivation from a date:** period = ((calendar month + 8) mod 12) + 1;
  fiscal year = calendar year if month is April-December, else calendar
  year minus 1. Used by MAP-GL-004 and as a consistency check wherever a
  document carries both postingDate and fiscalYear.
- **Special periods are never derived from a date.** Periods 013-016
  exist only when SAP POPER / the period field carries them. They map
  to March of FY+1 for calendar display with `special_period = true`,
  are grouped separately from period 012 in every fiscal view, and are
  never folded into March operations.
- **Fiscal fields are the grouping truth** for close, budget-vs-actual
  and period comparison; `calendar_period_key` exists only for
  calendar-aligned presentation. No mapping converts a fiscal period to
  a calendar month and then groups on the month.
- **Disagreement handling:** derived period versus SAP POPER, or
  postingDate outside the stated fiscal year, quarantines or flags per
  the domain mapping; the integration never rewrites SAP's fiscal
  assignment.
- **Quarter derivation** (for reporting): Q1 = periods 001-003, Q2 =
  004-006, Q3 = 007-009, Q4 = 010-012; special periods report with Q4
  only in a separately labelled year-end line.

## 4. Ageing bucket rule (AP and AR)

- `days_overdue` = extraction watermark date (IST) minus netDueDate, in
  whole days. As-of is the watermark, never load time, so replays
  reproduce buckets.
- Buckets: `current` (days_overdue <= 0), `1-30`, `31-60`, `61-90`,
  `90+` (days_overdue > 90). Boundaries are proposed to match the ageing
  report Finance already publishes and need confirmation (OQ-AP-3) so
  FinSight and SAP ageing reconcile bucket by bucket.
- Buckets recompute every run for still-open items; the daily full
  open-item refresh moves buckets for items SAP did not change.
- Debit-balance and credit-balance items bucket by the same date rule
  but total separately; they are never netted inside a bucket.

## 5. Hierarchy flattening contract (CC and PC)

Mapping-level contract fixed Day 6 (MAP-CC-006, MAP-PC-004); the
algorithm itself is a Day 7 advanced pattern.

- Inputs: daily SETNODE/SETLEAF snapshot, leaf's immediate parent node,
  posting period. Outputs: `hierarchy_node` (loaded), derived
  `hierarchy_path` (root-first ancestor list), `hierarchy_level`,
  `hierarchy_version` (snapshot date).
- Effective dating: the snapshot effective for the posting period
  produces the path; a mid-period restructure (RSK-14) creates a new
  version, and re-flattening a period under a named version is
  reproducible.
- Failure behaviour: cycle or orphan quarantines the hierarchy
  assignment only, the amount record still loads; missing hierarchy
  membership is null plus a quality flag, never an invented parent;
  stale snapshot loads with the old version stamped and alerts.

## Open questions

- OQ-CUR-1: TCURR rate type for derived conversion (proposed M) and who
  owns rate maintenance timing. (Finance / Priya Deshmukh)
- OQ-CUR-2: Implied-rate tolerance (proposed 0.5 percent) and rate
  staleness bound (proposed 7 days). (Finance)
- OQ-CUR-3: Is a group reporting currency beyond INR required in this
  phase, or is conversion only for exposure analytics? (Ananya Krishnan)
