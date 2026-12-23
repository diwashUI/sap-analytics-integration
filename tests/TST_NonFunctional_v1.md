# Non-Functional Test Scenarios v1

Day 11, Dec 23, 2026. Part of D7 Integration Testing Plan
(`docs/D7_Integration_Testing_Plan_v1.md`). Brief minimum 5 (TST-NFR-001..005); TST-NFR-006 is an extra scenario beyond the minimum.

Standardised scenario format (proposed field list, see D7 section 2:
the plan records Appendix G categories and IDs, not its field list):
Objective, Preconditions, Test data, Steps, Expected result,
Pass/fail criteria, Traceability. Values the brief does not state
are labelled proposed.

## TST-NFR-001 — Freshness SLA: posting to FinSight within 4 hours

- **Objective:** Measure worst-case freshness against NFR-01 4-hour promise at 30-minute ODP cadence.
- **Preconditions:** All domains scheduled; clocks synchronised (proposed test control).
- **Test data:** TD-01..TD-09 timed postings
- **Steps:**
  1. Post timestamped documents per domain
  2. record FinSight visibility time
  3. compute age distribution.
- **Expected result:** Typical age one ODP cycle plus pipeline minutes; worst case under 4 hours outside calendar deferral.
- **Pass/fail criteria:** P100 age <=4h excluding declared windows; MON-009 yellow >2h and red >4h thresholds fire correctly in drill.
- **Traceability:** D1,D6; NFR-01,NFR-02; MON-001,MON-009; ALT freshness rules

## TST-NFR-002 — Throughput: monthly volume with month-end burst headroom

- **Objective:** Prove pipeline sustains ~2.1M transactions/month shape with proposed 3x burst headroom (NFR-06, proposed factor).
- **Preconditions:** Load generator seeded to Meridian plant mix; FinSight test tenant rate limits known or proposed values recorded.
- **Test data:** TD-12 (volume set)
- **Steps:**
  1. Replay one peak day at 1x, then burst profile at proposed 3x
  2. monitor lag, RFC pool and error rate.
- **Expected result:** No unbounded Kafka lag growth; error rate stays below MON-004 5% P1 threshold; freshness recovers after burst.
- **Pass/fail criteria:** Lag returns to baseline within agreed window (proposed, to confirm with Rajesh Venkataraman); zero record loss.
- **Traceability:** D1,D6; NFR-06; MON-002,MON-004,MON-011; ERR-LOAD-002

## TST-NFR-003 — SAP protection: 50 RFC cap and dialog users unaffected

- **Objective:** Prove governor never exceeds 50 concurrent RFC connections and sheds load before dialog impact.
- **Preconditions:** RFC pool instrumented; simulated dialog load present (proposed test harness).
- **Test data:** TD-12 concurrent extraction
- **Steps:**
  1. Start all domain extractions together
  2. observe pool allocation (47 allocated, 3 reserved per D2) and governor shedding.
- **Expected result:** Concurrency capped; lower-priority domains defer with ERR-EXT-003 handling; dialog response not degraded by integration.
- **Pass/fail criteria:** Peak concurrent RFC <=50; MON-007 critical threshold 45/50 alert verified; no dialog blocking attributed.
- **Traceability:** D1,D2,D6; NFR-03; ERR-EXT-003; MON-007

## TST-NFR-004 — MPLS budget: integration within 25% of 450 Mbps

- **Objective:** Prove traffic shaping keeps integration at or below 112.5 Mbps in business hours.
- **Preconditions:** Link utilisation measured Pune DC to AWS Mumbai; business-hours profile applied.
- **Test data:** TD-12 bulk transfer
- **Steps:**
  1. Run initial-load style transfer in business-hours mode
  2. sample throughput each minute.
- **Expected result:** Governor shapes to budget; batch defers or slows rather than exceeding cap.
- **Pass/fail criteria:** No 1-minute sample above 112.5 Mbps attributable to integration; MON-010 shows budget state.
- **Traceability:** D1,D6; NFR-05; MON-010

## TST-NFR-005 — Latency and timeout behaviour

- **Objective:** Verify proposed webhook/admin p95 <2s and brief timeouts 5s API / 30s batch (NFR-07).
- **Preconditions:** Latency injection available on FinSight stub (proposed harness).
- **Test data:** TD-01 small batches
- **Steps:**
  1. Call load and webhook endpoints at normal, slow (near timeout) and over-timeout latency.
- **Expected result:** Normal calls meet proposed p95; over-timeout calls abort, retry with same Idempotency-Key, no duplicate.
- **Pass/fail criteria:** p95 recorded against proposed target; timeout path yields ERR-LOAD-003 handling, zero duplicates.
- **Traceability:** D2,D4; NFR-07; ERR-LOAD-003; MON-003

## TST-NFR-006 — Calendar tolerance: batch window and maintenance absorbed

- **Objective:** Prove no heavy extraction 01:00-04:30 IST and SAP/FinSight maintenance windows buffer without manual restart.
- **Preconditions:** Scheduler calendar configured with brief windows; test clock control (proposed).
- **Test data:** TD-01 scheduled runs
- **Steps:**
  1. Advance test clock into each window
  2. observe deferral, buffering and automatic resume after window plus jitter.
- **Expected result:** Runs defer with ERR-EXT-002, no page; queued data loads after window; no manual restart.
- **Pass/fail criteria:** Zero heavy extractions inside windows; resume automatic; calendar states grey on MON-001, no P1/P2 page.
- **Traceability:** D1,D4,D6; NFR-04,NFR-11; ERR-EXT-002
