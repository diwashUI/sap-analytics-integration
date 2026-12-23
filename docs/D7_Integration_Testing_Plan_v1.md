# D7 Integration Testing Plan v1

Day 11, Dec 23, 2026. Deliverable D7 complete. This document is
the framework; the scenario files under `tests/` carry the detail:

- `tests/TST_Functional_v1.md`: 12 scenarios TST-FNC-001..012.
- `tests/TST_NonFunctional_v1.md`: 6 scenarios TST-NFR-001..006.
- `tests/TST_FailureInjection_v1.md`: 6 scenarios
  TST-FLR-001..006.
- `tests/TST_Security_v1.md`: 4 scenarios TST-SEC-001..004.
- `tests/TST_Reconciliation_v1.md`: 4 scenarios
  TST-REC-001..004.
- `tests/TST_TestData_Traceability_v1.md`: test data sets
  TD-01..TD-16 and the traceability matrix for all 32 scenarios.

Brief minimum is 25 scenarios (Appendix G: 10 functional,
5 non-functional, 5 failure, 3 security, 2 reconciliation).
This plan specifies 32, with the 7 extra scenarios numbered
beyond each category minimum and marked Extra in the matrix,
aiming at the 30+ Test Tactician threshold in the plan scoring
notes. Inputs: D1 constraints and NFR-01..NFR-21, D2 endpoints
SRC-001..012 / DST-001..012 and Appendix B error codes, D3
mappings (68), D4 taxonomy, retry, breaker, DLQ and the
20-code ERR registry, D5 dimensions, tolerances and DQ rules,
D6 panels MON-001..012 and alert rules. Values the brief does
not state are labelled proposed and collected in section 7.

## 1. Test strategy

This is a design and specification project with no real SAP
system available (plan core task), so D7 is an executable plan,
not a claim that tests have run. Execution assumes a SAP test
client or sandbox, a FinSight test tenant, and stub/fault-
injection harnesses for FinSight errors, SAP disconnects and
platform outages (all proposed test infrastructure, section 7).
Five commitments:

1. **Test the promises.** Freshness (4 hours, NFR-01), SAP
   protection (50 RFC cap, batch window), GST and lineage
   integrity, and zero unexplained reconciliation breaks are
   first-class scenarios, not afterthoughts.
2. **Every error class is exercised.** Each D4 registry group
   (ERR-EXT, ERR-MAP, ERR-LOAD, ERR-RECON, ERR-SYS) has at
   least one failure, security or reconciliation scenario
   that forces it and checks the designed action.
3. **Negative tests prove denial.** Security scenarios pass
   only when nothing loads, nothing leaks into logs, and the
   denial is auditable by correlation_id.
4. **Evidence joins up.** Every run records batch_id and
   correlation_id so D5 reconciliation verdicts, D6 panels
   and ELK logs can be checked against the same run.
5. **No silent correction.** Tests assert the system never
   guesses a corrected money, GST or date value; bad records
   quarantine or dead-letter for human decision (D4, D5).

## 2. Standardised scenario format

Appendix G categories and ID ranges are recorded in the plan;
its field list is not in the available brief material, so the
following standard format is proposed and applied uniformly
to all 32 scenarios: Objective, Preconditions, Test data
(TD reference), numbered Steps, Expected result, Pass/fail
criteria, Traceability (deliverables, requirements, endpoints,
error classes). A scenario passes only if every pass criterion
holds; partial passes are recorded as failures with the
unexplained residue itemised, mirroring D5 exception handling.

## 3. Scenario summary

| Category | IDs | Count | Brief minimum | Extra |
|---|---|---|---|---|
| Functional | TST-FNC-001..012 | 12 | 10 | 011 fiscal boundary, 012 idempotency/webhook |
| Non-functional | TST-NFR-001..006 | 6 | 5 | 006 calendar tolerance |
| Failure injection | TST-FLR-001..006 | 6 | 5 | 006 partial batch/conflict |
| Security | TST-SEC-001..004 | 4 | 3 | 004 webhook/lineage tamper |
| Reconciliation | TST-REC-001..004 | 4 | 2 | 003 GST break, 004 missing records |
| Total | | 32 | 25 | 7 |

Functional scenarios cover all 12 source and 12 destination
domains: GL, AP, AR, cost centre, profit centre, Material
Ledger, PO, SO, fixed assets, bank statements, budget/actual
and inventory, plus currency/GST, fiscal mapping and
idempotency. Non-functional scenarios measure freshness,
throughput, RFC cap, MPLS budget (112.5 Mbps), latency/timeouts
and calendar tolerance. Failure scenarios inject FinSight
503/504, SAP disconnect, poison records, platform outage,
429/token expiry and partial-batch conflict. Security covers
OAuth scopes, tenant and SAP least-privilege isolation,
encryption/rotation/log redaction/residency, and webhook
signature/replay plus lineage tamper. Reconciliation covers
zero-break batch, daily/monthly variance versus BREAK, GST
component break and missing-record recovery.

## 4. Test data and environment

Sixteen synthetic data sets TD-01..TD-16 are specified in
`tests/TST_TestData_Traceability_v1.md` with shape, coverage
and consuming scenarios. Company codes MC01-MC03 and plants
PL01-PL07 follow brief Part B; volumes and field values are
proposed test shapes, not brief facts. No production financial
data is copied into test (proposed control). Proposed
environment: SAP test client or sandbox shaped on Appendix A
tables, FinSight test tenant in AWS Mumbai, Bridge deployed
per D1, fault-injection stubs for FinSight/SAP/platform errors,
test-clock control for calendar scenarios, and D6 monitoring
live so panel and alert behaviour is asserted, not assumed.
Entry criteria (proposed): D2 specs lint-clean, mappings frozen
for the run, test tenant rate limits recorded. Exit criteria
(proposed): all 32 scenarios pass or have signed-off exceptions,
zero unexplained reconciliation breaks, no open P1/P2 defects.

## 5. Traceability

The matrix in `tests/TST_TestData_Traceability_v1.md` maps
every scenario to deliverables, NFRs, endpoints/mappings and
error classes. Coverage highlights: NFR-01 freshness
(TST-NFR-001), NFR-03/NFR-04/NFR-05 SAP and network protection
(TST-NFR-003/004/006), NFR-09 no data loss (TST-FLR-001..006),
NFR-12 data quality targets (TST-REC-001..004), NFR-13 lineage
(TST-FNC-001, TST-SEC-004), NFR-14 GST (TST-FNC-010,
TST-REC-003), NFR-15 residency (TST-SEC-002/003), NFR-16/NFR-18
auth (TST-SEC-001/002), NFR-19 observability asserted through
MON panels in failure and NFR scenarios. Remaining NFRs are
covered via the deliverable they constrain (for example
NFR-20 deployability is verified by the D8 runbook on Day 12,
not by D7 scenarios; recorded here so the gap is explicit).

## 6. Execution order and defect handling (proposed)

Run functional first (happy paths per domain), then
reconciliation on the loaded data, then failure injection,
security negatives, and non-functional load/calendar last
(they need the full harness). Defects are classified with the
D4 taxonomy (TRANSIENT / PERMANENT / DATA QUALITY / SYSTEM)
and severity P1-P4 from D4/D6; a defect that would lose,
duplicate or silently alter a financial record is P1 by
definition. Retest includes the failed scenario plus its
traceability neighbours (same endpoint or error class).

## 7. Assumptions and open questions

Proposed values needing owner confirmation before execution:

1. Appendix G scenario field list not in available brief
   material; section 2 format proposed (Marcus Wei).
2. SAP sandbox/test client and FinSight test tenant
   availability, rate limits and stub/fault-injection support
   (Priya Deshmukh, Marcus Wei).
3. NFR-06 3x burst factor and burst recovery window, NFR-07
   p95 latency target (Rajesh Venkataraman, Marcus Wei), as
   already flagged in the NFR document.
4. Test data volumes per TD set and golden-copy/reset process
   (proposed shapes in traceability file).
5. Entry/exit criteria and defect severity mapping in
   section 6 (proposed).

No Day 12 work pulled forward: D8 deployment runbook remains
Day 12.
