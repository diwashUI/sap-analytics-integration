# Reconciliation Dimensions and Tolerances v1

Day 9, Dec 21, 2026. Companion to
`docs/D5_Reconciliation_DataQuality_v1.md`. This file defines how the
four D5 dimensions are measured for every SRC to DST domain pair, and
the tolerances that turn a difference into an exception. Targets are
the brief Part A4 (DAMA) values recorded in the project plan:
completeness >99.5%, accuracy >99.9%, consistency 100%, timeliness
>98%, validity >99%, uniqueness 100%. Tolerances, windows and
thresholds the brief does not state are labelled **proposed design
decision** and collected as open questions in D5 section 8; none is
presented as a brief fact.

## 1. Scope: twelve domain pairs, one method

Reconciliation runs per domain pair, never only in aggregate, so a
clean General Ledger cannot hide a broken Bank Statements feed
(zero-break across domains is the standard this design aims at).

| Pair | Domain | Pair | Domain |
|---|---|---|---|
| SRC-001 to DST-001 | General Ledger | SRC-007 to DST-007 | Purchase Orders |
| SRC-002 to DST-002 | Accounts Payable | SRC-008 to DST-008 | Sales Orders |
| SRC-003 to DST-003 | Accounts Receivable | SRC-009 to DST-009 | Fixed Assets |
| SRC-004 to DST-004 | Cost Centre | SRC-010 to DST-010 | Bank Statements |
| SRC-005 to DST-005 | Profit Centre | SRC-011 to DST-011 | Budget/Actual |
| SRC-006 to DST-006 | Material Ledger | SRC-012 to DST-012 | Inventory |

Every comparison is sliced by company code (MC01, MC02, MC03), plant
(PL01 to PL07) where the domain carries one, and fiscal period, so an
exception names the smallest slice that disagrees. The join key is
the D2 natural key plus `lineage_ref`: SAP document number, fiscal
year and line item (or the domain equivalent from D2, for example
purchase order plus item) trace each FinSight record back to its SAP
source (constraint C7). A FinSight record with no lineage link is not
a rounding issue; it is ERR-RECON-003, class SYSTEM, P1 to Internal
Audit (D4 registry).

## 2. The four dimensions

### 2.1 Completeness: did everything arrive? Target >99.5%

Method: for each extraction batch and each domain slice, compare
source record count, distinct natural-key count and control totals
(debit sum, credit sum, or domain quantity sum) captured at extraction
against the same three figures for records accepted by FinSight
(loaded plus legitimately held or quarantined with an ERR code, so a
known data-quality hold is visible, not silently missing).
Completeness = matched source records / source records in scope.
Missing natural keys are listed by SAP document number in the
exception report (ERR-RECON-001), never reported as a bare count.

Tolerance (proposed design decision): zero unexplained missing
records at batch close. The >99.5% target is the monthly service
level across all batches, allowing for in-flight deltas and approved
holds; it is not permission to close a batch with unexplained gaps.
A batch with any unexplained missing key stays open, the delta is
re-extracted once automatically, and a second failure raises an
exception for a human.

### 2.2 Accuracy: do the values agree? Target >99.9%

Method: field-level comparison of every loaded record against its
transformed source image: amounts (local and transaction currency),
GST CGST/SGST/IGST components separately (constraint C8: a correct
gross with a wrong split is inaccurate), dates, fiscal period,
account/centre assignments and quantities. Accuracy = records with
every compared field within tolerance / records compared. Amount
control totals per slice must also agree, because record-level
agreement with a wrong total means the comparison itself is broken.

Tolerance (proposed design decision): exact agreement after the D3
rounding rules, allowing at most 0.01 INR per document for currency
conversion rounding, with GST components each allowed 0.01 INR and
the document gross required to equal net + CGST + SGST + IGST exactly
as loaded. Any slice total differing by more than the sum of its
per-document allowances is ERR-RECON-002 and holds period sign-off.
The >99.9% target is the monthly service level; a single document
beyond tolerance is still an exception, not absorbed by the average.

### 2.3 Timeliness: is it fresh enough? Target >98%

Method: for each record, lag = FinSight load timestamp minus SAP
posting/change timestamp; for each batch, freshness = time from the
newest source change in scope to batch completion. Timeliness =
records loaded within the freshness promise / records loaded. The
promise adopted in D1 is 4 hours (from the brief CFO template
example, 24h to 4h), bounded below by the 30-minute ODP delta
restriction and the 01:00-04:30 IST batch window: lag accrued inside
a declared blackout or maintenance window is measured but flagged
calendar-deferred, following the D4 rule that the calendar never
pages.

Tolerance (proposed design decision): >98% of records inside 4 hours
per rolling month, no domain slice stale beyond 8 hours outside
calendar deferral without an exception, and any breach that would
misstate a CFO-facing KPI is escalated the same day even if the
monthly percentage still passes. Timeliness failures raise no
ERR-RECON code of their own; they surface through the daily report
and D6 alerting (Day 10), because stale-but-correct data is an
operations problem, not a reconciliation break.

### 2.4 Consistency: do the domains agree with each other? Target 100%

Method: cross-domain tie-outs specified in D3 section 3, executed by
the Reconciliation Service: profit-centre and cost-centre totals to
GL, Budget/Actual actuals to Cost Centre actuals for the same centre,
element and period, Material Ledger stock quantity/value to Inventory
per plant and material, bank clearing document to its GL/AP/AR
document, segment totals including UNALLOCATED to company total, AP
and AR open-item totals to their GL control accounts, PO goods-receipt
value to Material Ledger movement where both exist. Consistency =
tie-outs passing / tie-outs run, and the target is 100%: there is no
acceptable rate of domains contradicting each other.

Tolerance (proposed design decision): exact to 0.01 INR per tie-out
slice after D3 rounding; quantity tie-outs exact to the unit's
decimal places as loaded. A failed tie-out is ERR-RECON-002 when an
amount differs, ERR-RECON-001 when one side is missing records, and
ERR-RECON-003 when the link between the sides (clearing document,
lineage) is absent. Consistency is checked after completeness and
accuracy pass for the involved domains, so a tie-out failure points
at transformation logic, not at missing input.

## 3. Supporting gates: validity and uniqueness

The brief lists six DAMA targets; D5 owns four dimensions above and
enforces the other two as gates inside the data-quality rules
(`docs/REC_DataQuality_Rules_v1.md`): validity >99% (records passing
format, range and business rules / records received) and uniqueness
100% (no duplicate natural key or lineage_ref ever loaded twice;
idempotent replay returning the original receipt, per D2/D4, is
success, not a duplicate). Reporting all six together in the daily
and monthly reports keeps one scoreboard; assigning validity and
uniqueness to rule enforcement rather than to reconciliation
comparison is a design decision recorded here.

## 4. When each check runs

| Check | Batch | Daily | Monthly |
|---|---|---|---|
| Completeness counts and control totals | Every batch | Rolled up | Service level vs >99.5% |
| Accuracy field comparison | Every batch | Exceptions aged | Service level vs >99.9% |
| Timeliness lag | Every batch | Freshness by domain | Service level vs >98% |
| Consistency tie-outs | Affected domains | All 12 domains | 100% attestation |
| Validity and uniqueness gates | At transform/load | Rule hit rates | Service levels >99% / 100% |

Batch checks are synchronous gates: a batch cannot be marked complete
while completeness or accuracy exceptions are unexplained. Daily and
monthly runs are detective: they re-verify from stored control totals
and lineage, independent of the load path, so a bug in the loader
cannot also hide its own evidence (separation Dr. Sanjay Kulkarni,
Head of Internal Audit, evaluates).

## 5. Worked example (D2/D3 example records)

Sales order example from D3 (MAP-SO-002): net 778,000.00 INR, CGST
0.00, SGST 0.00, IGST 140,000.00, gross 918,000.00. Accuracy passes
only if all four components match individually; gross 918,000.00
with CGST 70,000.00, SGST 70,000.00 and IGST 0.00 would pass a total
check and fail this design, correctly, because the GST split is
wrong (C8). Material
Ledger to Inventory: 45,210.000 KG and 27,973,687.50 INR agree on
both sides in the D3 examples, so that consistency tie-out passes
exactly. A hypothetical second run loading the same sales order
again under the same Idempotency-Key returns the original receipt:
uniqueness stays 100%, completeness counts it once.
