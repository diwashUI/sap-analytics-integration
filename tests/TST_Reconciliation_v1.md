# Reconciliation Test Scenarios v1

Day 11, Dec 23, 2026. Part of D7 Integration Testing Plan
(`docs/D7_Integration_Testing_Plan_v1.md`). Brief minimum 2 (TST-REC-001..002); TST-REC-003..004 are extra scenarios beyond the minimum.

Standardised scenario format (proposed field list, see D7 section 2:
the plan records Appendix G categories and IDs, not its field list):
Objective, Preconditions, Test data, Steps, Expected result,
Pass/fail criteria, Traceability. Values the brief does not state
are labelled proposed.

## TST-REC-001 — Batch reconciliation zero-break across domains

- **Objective:** Prove D5 batch reconciliation passes completeness and accuracy for a clean multi-domain batch.
- **Preconditions:** Clean TD-01..TD-09 loaded; D5 tolerances configured.
- **Test data:** TD-01..TD-09
- **Steps:**
  1. Run batch reconciliation
  2. inspect report against Appendix D style fields in D5.
- **Expected result:** Counts and amount totals agree source vs FinSight; verdict pass; report issued.
- **Pass/fail criteria:** Completeness >99.5% and accuracy >99.9% DAMA targets met; zero unexplained breaks.
- **Traceability:** D5; ERR-RECON-001,ERR-RECON-002; NFR-12; MON-006

## TST-REC-002 — Daily and monthly reports: variance vs BREAK escalation

- **Objective:** Prove within-tolerance variance reports as variance and beyond-tolerance as BREAK with P2 alert.
- **Preconditions:** Seeded small rounding variance and one large amount variance.
- **Test data:** TD-15 (recon variances)
- **Steps:**
  1. Run daily then monthly reconciliation
  2. observe verdicts, alerts and exception cases.
- **Expected result:** Small variance itemised, sign-off allowed per D5; large variance BREAK, period sign-off held, P2 raised.
- **Pass/fail criteria:** Verdicts match D5 tolerance table; exception case carries lineage to source documents.
- **Traceability:** D5,D6; ERR-RECON-002; MON-006; NFR-12,NFR-21

## TST-REC-003 — GST accuracy break detection

- **Objective:** Prove a corrupted GST split is caught even when gross total matches.
- **Preconditions:** Invoice loaded with CGST/SGST swapped in test copy; gross unchanged.
- **Test data:** TD-10 variant
- **Steps:**
  1. Run accuracy reconciliation
  2. trace break to SAP document via lineage.
- **Expected result:** ERR-RECON-002 raised on component mismatch; sign-off held pending tax/finance review.
- **Pass/fail criteria:** Break detected on components, not just gross; no auto-correction of tax amounts.
- **Traceability:** D3,D5; ERR-MAP-005,ERR-RECON-002; NFR-14

## TST-REC-004 — Missing records: one auto re-extraction, then exception

- **Objective:** Prove completeness break triggers D5 one automatic re-extraction and escalates residue to humans.
- **Preconditions:** Delete/withhold a subset of records in test load; one subset recoverable, one not.
- **Test data:** TD-16 (missing records)
- **Steps:**
  1. Run completeness reconciliation
  2. allow auto re-extraction
  3. inspect exception queue.
- **Expected result:** Recoverable records load on re-extraction; unrecoverable listed by document number as ERR-RECON-001 exception.
- **Pass/fail criteria:** No repeated auto-retries beyond one; residue fully itemised, uniqueness stays 100%.
- **Traceability:** D5,D6; ERR-RECON-001; NFR-12,NFR-21; MON-006
