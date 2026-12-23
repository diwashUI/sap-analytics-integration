# Functional Test Scenarios v1

Day 11, Dec 23, 2026. Part of D7 Integration Testing Plan
(`docs/D7_Integration_Testing_Plan_v1.md`). Brief minimum 10 (TST-FNC-001..010); TST-FNC-011..012 are extra scenarios beyond the minimum.

Standardised scenario format (proposed field list, see D7 section 2:
the plan records Appendix G categories and IDs, not its field list):
Objective, Preconditions, Test data, Steps, Expected result,
Pass/fail criteria, Traceability. Values the brief does not state
are labelled proposed.

## TST-FNC-001 — GL ODP delta happy path, SRC-001 to DST-001

- **Objective:** Prove a GL delta batch extracts, transforms and loads with full lineage.
- **Preconditions:** Scheduler outside 01:00-04:30 IST batch window; last delta token stored; FinSight token valid.
- **Test data:** TD-01 (GL delta, MC01)
- **Steps:**
  1. Post GL documents in SAP test client
  2. wait for next 30-minute ODP cycle
  3. query DST-001 and lineage store.
- **Expected result:** Each document loads once; correlation_id links SAP document number to FinSight record; MON-001 green, MON-009 age resets.
- **Pass/fail criteria:** 100% of TD-01 documents loaded once, amounts equal source, lineage complete; no DLQ entries.
- **Traceability:** D1,D2,D3,D6; SRC-001/DST-001; MAP-GL; NFR-01,NFR-13; MON-001,MON-009

## TST-FNC-002 — AP open items with vendor enrichment and ageing

- **Objective:** Prove AP extraction enriches vendor master data and assigns ageing buckets per D3.
- **Preconditions:** Vendor masters for TD-02 loaded; due dates span all ageing buckets.
- **Test data:** TD-02 (AP items, LFA1/BSIK shape)
- **Steps:**
  1. Run SRC-002 extraction
  2. inspect transformed payloads
  3. load via DST-002.
- **Expected result:** Vendor name/terms enriched; bucket derived from due date at extraction; totals unchanged.
- **Pass/fail criteria:** All 8 MAP-AP rules evidenced; bucket counts match hand calculation; no ERR-MAP-006 holds.
- **Traceability:** D2,D3; SRC-002/DST-002; MAP-AP; ERR-MAP-006; NFR-12

## TST-FNC-003 — AR items, credit limit and dunning level

- **Objective:** Prove AR sync carries credit exposure and dunning state without altering open amounts.
- **Preconditions:** Customer masters and credit limits seeded; one customer over limit (proposed test state).
- **Test data:** TD-03 (AR items, KNA1/BSID shape)
- **Steps:**
  1. Extract SRC-003
  2. transform
  3. load DST-003
  4. compare exposure totals.
- **Expected result:** Over-limit customer flagged, not blocked from analytics load; dunning level preserved.
- **Pass/fail criteria:** Amounts and flags match source; flag reason traceable to MAP-AR rule.
- **Traceability:** D2,D3; SRC-003/DST-003; MAP-AR; NFR-12,NFR-14

## TST-FNC-004 — Cost and profit centre hierarchy flattening

- **Objective:** Prove hierarchy snapshots flatten to root-to-node paths and postings keep centre assignment.
- **Preconditions:** CSKS/CEPC hierarchies seeded with 3 levels; snapshot version current.
- **Test data:** TD-04 (centres + hierarchy)
- **Steps:**
  1. Extract SRC-004 and SRC-005
  2. run flattening
  3. load DST-004/DST-005.
- **Expected result:** Every posting carries full path and snapshot version; rollup equals leaf sum.
- **Pass/fail criteria:** No orphan assignments; rollup tie-out exact; stale snapshot would raise ERR-MAP-004 (negative check in TST-FLR-003).
- **Traceability:** D3; SRC-004/005, DST-004/005; MAP-CC,MAP-PC; ERR-MAP-004

## TST-FNC-005 — Material Ledger and Inventory valuation consistency

- **Objective:** Prove ML valuation and inventory quantities agree across SRC-006 and SRC-012.
- **Preconditions:** Material masters and MBEW/MARD data seeded for PL01; period open.
- **Test data:** TD-05 (ML + inventory)
- **Steps:**
  1. Extract both domains for same period
  2. transform
  3. load DST-006/DST-012
  4. run D5 consistency check.
- **Expected result:** Valuated stock value reconciles quantity x price within D5 tolerance; plant/company code preserved.
- **Pass/fail criteria:** Consistency verdict pass; any variance itemised by material, none unexplained.
- **Traceability:** D3,D5; SRC-006/012, DST-006/012; MAP-ML,MAP-INV; NFR-12

## TST-FNC-006 — Purchase and sales order status sync

- **Objective:** Prove PO (SRC-007) and SO (SRC-008) header/item/schedule data sync with status changes.
- **Preconditions:** Open, partially delivered and closed orders seeded.
- **Test data:** TD-06 (PO/SO)
- **Steps:**
  1. Extract, transform and load DST-007/DST-008
  2. change one PO status in SAP
  3. next cycle re-extract.
- **Expected result:** Status change arrives as update, not duplicate order; schedule quantities preserved.
- **Pass/fail criteria:** Order counts stable, changed status visible within one cycle, lineage shows both versions.
- **Traceability:** D2,D3; SRC-007/008, DST-007/008; MAP-PO,MAP-SO; NFR-01

## TST-FNC-007 — Fixed asset depreciation posting sync

- **Objective:** Prove asset master and depreciation postings (SRC-009) load per depreciation area and period.
- **Preconditions:** Assets in MC01/MC02 with two depreciation areas (proposed test shape).
- **Test data:** TD-07 (fixed assets)
- **Steps:**
  1. Extract SRC-009
  2. transform MAP-FA
  3. load DST-009
  4. compare period depreciation totals.
- **Expected result:** Totals per area/period equal SAP; asset sub-numbers preserved.
- **Pass/fail criteria:** Exact tie-out; no asset loaded under wrong company code.
- **Traceability:** D3,D5; SRC-009/DST-009; MAP-FA; NFR-12,NFR-13

## TST-FNC-008 — Bank statement line sync and matching fields

- **Objective:** Prove bank statement lines (SRC-010) load with references needed for later matching.
- **Preconditions:** Statement with cleared and uncleared lines seeded; FEBKO/FEBEP shape per Appendix A.
- **Test data:** TD-08 (bank statements)
- **Steps:**
  1. Extract SRC-010
  2. transform MAP-BS
  3. load DST-010.
- **Expected result:** Line amounts, value dates and references preserved; statement balance ties to line sum.
- **Pass/fail criteria:** Balance tie-out exact; uncleared lines flagged, not dropped.
- **Traceability:** D3,D5; SRC-010/DST-010; MAP-BS; ERR-RECON-002

## TST-FNC-009 — Budget versus actual variance load

- **Objective:** Prove budget/actual (SRC-011) loads plan version, actuals and variance consistently.
- **Preconditions:** Budget version and actual postings for one cost centre seeded.
- **Test data:** TD-09 (budget/actual)
- **Steps:**
  1. Extract SRC-011
  2. transform MAP-BA
  3. load DST-011
  4. recompute variance.
- **Expected result:** Variance equals actual minus budget per cost element; plan version explicit.
- **Pass/fail criteria:** Recomputed variance matches loaded variance for every row.
- **Traceability:** D3; SRC-011/DST-011; MAP-BA; NFR-12

## TST-FNC-010 — Currency conversion with GST breakdown preserved

- **Objective:** Prove foreign-currency amounts convert via TCURR and CGST/SGST/IGST split survives transformation.
- **Preconditions:** TCURR rate for rate date maintained; intra-state and inter-state invoices seeded.
- **Test data:** TD-10 (FX + GST invoices)
- **Steps:**
  1. Extract AP/AR invoices
  2. transform
  3. load
  4. independently recompute converted amounts and GST split.
- **Expected result:** Each GST component converted independently per D3; split type unchanged; rounding per D3 rule.
- **Pass/fail criteria:** Converted totals match recomputation to 0.01 INR (D5 proposed tolerance); no component merged or lost.
- **Traceability:** D3,D5; SRC-002/003, DST-002/003; MAP-AP,MAP-AR; ERR-MAP-003,ERR-MAP-005; NFR-14

## TST-FNC-011 — Fiscal-to-calendar period mapping at year boundary

- **Objective:** Prove April-March fiscal periods and special periods 013-016 map per D3 algorithm.
- **Preconditions:** Postings in period 012, special period 013 and next fiscal year period 001 seeded.
- **Test data:** TD-11 (fiscal boundary)
- **Steps:**
  1. Extract GL
  2. transform
  3. load
  4. check calendar month/year derived for each posting.
- **Expected result:** Special periods keep fiscal identity and do not overwrite period 012; year rollover correct.
- **Pass/fail criteria:** All boundary postings in expected fiscal/calendar buckets; no duplicates.
- **Traceability:** D3; SRC-001/DST-001; MAP-GL; NFR-12

## TST-FNC-012 — Idempotent replay and webhook acknowledgement

- **Objective:** Prove resending an accepted batch with same Idempotency-Key creates no duplicate and webhook ack is verified.
- **Preconditions:** Batch already accepted by FinSight; webhook endpoint registered with signature secret.
- **Test data:** TD-01 replay
- **Steps:**
  1. Resend identical batch and key
  2. then send signed webhook
  3. then webhook with bad signature.
- **Expected result:** Duplicate returns original result (409 DUPLICATE_ENTRY handled as success if hash identical, ERR-LOAD-001); valid webhook acked; bad signature rejected.
- **Pass/fail criteria:** FinSight record count unchanged; bad-signature webhook not processed; audit log shows both attempts.
- **Traceability:** D2,D4; DST-001; ERR-LOAD-001; NFR-09,NFR-16
