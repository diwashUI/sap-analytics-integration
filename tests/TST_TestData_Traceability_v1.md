# Test Data and Traceability Matrix v1

Day 11, Dec 23, 2026. Companion to D7
(`docs/D7_Integration_Testing_Plan_v1.md`).

## 1. Test data requirements

All test data is synthetic or masked; no production financial data
is copied into test (proposed control, consistent with NFR-15
residency and D6 no-payload logging). Company codes MC01-MC03
and plants PL01-PL07 follow the brief Part B structure; record
volumes and field values below are proposed test shapes, not
brief facts, and must be confirmed against a SAP sandbox or
client test client before execution (open question, D7 section 7).

| ID | Data set | Shape / coverage | Used by |
|---|---|---|---|
| TD-01 | GL delta batch | MC01 documents across 2 plants, debit=credit, one reversal | TST-FNC-001/011/012, TST-NFR-001/005/006, TST-FLR-001/002/004/005, TST-SEC-001/002/004 |
| TD-02 | AP open items | Vendors with terms, due dates in every ageing bucket | TST-FNC-002, TST-SEC-002 |
| TD-03 | AR open items | Customers incl. over-credit-limit and dunning levels | TST-FNC-003 |
| TD-04 | Cost/profit centres | 3-level hierarchies, versioned snapshot | TST-FNC-004 |
| TD-05 | Material Ledger + Inventory | PL01 materials, quantity and valuation pairs | TST-FNC-005 |
| TD-06 | Purchase/sales orders | Open, partial, closed; header/item/schedule | TST-FNC-006 |
| TD-07 | Fixed assets | MC01/MC02, two depreciation areas (proposed) | TST-FNC-007 |
| TD-08 | Bank statements | Cleared and uncleared lines, balance tie-out | TST-FNC-008 |
| TD-09 | Budget/actual | One plan version, actuals per cost element | TST-FNC-009 |
| TD-10 | FX + GST invoices | Foreign currency, CGST/SGST and IGST cases, TCURR rate | TST-FNC-010, TST-SEC-003, TST-REC-003 |
| TD-11 | Fiscal boundary postings | Periods 012, 013 special, next year 001 | TST-FNC-011 |
| TD-12 | Volume/load set | Plant-mix replay toward 2.1M/month shape, burst profile | TST-NFR-002/003/004, TST-FLR-005 |
| TD-13 | Poison records | Missing field, bad currency, orphan hierarchy | TST-FLR-003 |
| TD-14 | Partial/conflict batch | Mixed accept, 409 concurrent modification | TST-FLR-006 |
| TD-15 | Reconciliation variances | Within-tolerance and beyond-tolerance amounts | TST-REC-002 |
| TD-16 | Missing-record set | Recoverable and unrecoverable withheld records | TST-REC-004 |

Data setup rules (proposed): seed via SAP test client or stub
fixtures shaped on Appendix A tables; freeze a golden copy per
run; reset FinSight test tenant and DLQ between failure tests;
record batch_id and correlation_id for every run so D5/D6
evidence joins up; destroy or re-mask fixtures after sign-off.

## 2. Traceability matrix

Every scenario maps to deliverables (D1-D6), requirements
(NFR/constraint), endpoints or mappings where relevant, and
error classes (D4 registry) or monitoring (D6) where relevant.
Extra scenarios beyond brief minimums are marked Extra.

| Scenario | Extra | Traceability (deliverables / requirements / error classes) |
|---|---|---|
| TST-FNC-001 | no | D1,D2,D3,D6; SRC-001/DST-001; MAP-GL; NFR-01,NFR-13; MON-001,MON-009 |
| TST-FNC-002 | no | D2,D3; SRC-002/DST-002; MAP-AP; ERR-MAP-006; NFR-12 |
| TST-FNC-003 | no | D2,D3; SRC-003/DST-003; MAP-AR; NFR-12,NFR-14 |
| TST-FNC-004 | no | D3; SRC-004/005, DST-004/005; MAP-CC,MAP-PC; ERR-MAP-004 |
| TST-FNC-005 | no | D3,D5; SRC-006/012, DST-006/012; MAP-ML,MAP-INV; NFR-12 |
| TST-FNC-006 | no | D2,D3; SRC-007/008, DST-007/008; MAP-PO,MAP-SO; NFR-01 |
| TST-FNC-007 | no | D3,D5; SRC-009/DST-009; MAP-FA; NFR-12,NFR-13 |
| TST-FNC-008 | no | D3,D5; SRC-010/DST-010; MAP-BS; ERR-RECON-002 |
| TST-FNC-009 | no | D3; SRC-011/DST-011; MAP-BA; NFR-12 |
| TST-FNC-010 | no | D3,D5; SRC-002/003, DST-002/003; MAP-AP,MAP-AR; ERR-MAP-003,ERR-MAP-005; NFR-14 |
| TST-FNC-011 | yes | D3; SRC-001/DST-001; MAP-GL; NFR-12 |
| TST-FNC-012 | yes | D2,D4; DST-001; ERR-LOAD-001; NFR-09,NFR-16 |
| TST-NFR-001 | no | D1,D6; NFR-01,NFR-02; MON-001,MON-009; ALT freshness rules |
| TST-NFR-002 | no | D1,D6; NFR-06; MON-002,MON-004,MON-011; ERR-LOAD-002 |
| TST-NFR-003 | no | D1,D2,D6; NFR-03; ERR-EXT-003; MON-007 |
| TST-NFR-004 | no | D1,D6; NFR-05; MON-010 |
| TST-NFR-005 | no | D2,D4; NFR-07; ERR-LOAD-003; MON-003 |
| TST-NFR-006 | yes | D1,D4,D6; NFR-04,NFR-11; ERR-EXT-002 |
| TST-FLR-001 | no | D4,D6; ERR-LOAD-003; MON-012; NFR-09 |
| TST-FLR-002 | no | D4; SRC-001; ERR-EXT-001; NFR-09 |
| TST-FLR-003 | no | D4,D6; ERR-MAP-001,ERR-MAP-002,ERR-MAP-004; MON-005; NFR-21 |
| TST-FLR-004 | no | D4,D6; ERR-SYS-002; MON-011; NFR-09,NFR-10 |
| TST-FLR-005 | no | D2,D4,D6; ERR-LOAD-002,ERR-LOAD-004; MON-008; NFR-16 |
| TST-FLR-006 | yes | D2,D4; ERR-LOAD-001,ERR-LOAD-005; NFR-09,NFR-13 |
| TST-SEC-001 | no | D2,D4; DST-001/002; ERR-LOAD-004; NFR-16,NFR-18 |
| TST-SEC-002 | no | D2,D4; ERR-LOAD-004,ERR-EXT-004; NFR-15,NFR-18 |
| TST-SEC-003 | no | D6; ERR-SYS-001; NFR-15,NFR-17; MON logging standard |
| TST-SEC-004 | yes | D2,D4,D5,D6; ERR-RECON-003; NFR-13,NFR-16 |
| TST-REC-001 | no | D5; ERR-RECON-001,ERR-RECON-002; NFR-12; MON-006 |
| TST-REC-002 | no | D5,D6; ERR-RECON-002; MON-006; NFR-12,NFR-21 |
| TST-REC-003 | yes | D3,D5; ERR-MAP-005,ERR-RECON-002; NFR-14 |
| TST-REC-004 | yes | D5,D6; ERR-RECON-001; NFR-12,NFR-21; MON-006 |

Total scenarios: 32 (brief minimum 25; 30+ earns the
Test Tactician badge per plan scoring notes). Coverage check:
all 12 source and 12 destination domains appear in functional
scenarios; every ERR registry group (EXT, MAP, LOAD, RECON, SYS)
is exercised by at least one failure, security or reconciliation
scenario; NFR-01..NFR-21 are covered directly or via the
deliverable they constrain (see D7 section 5).
