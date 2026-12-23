# Failure Injection Test Scenarios v1

Day 11, Dec 23, 2026. Part of D7 Integration Testing Plan
(`docs/D7_Integration_Testing_Plan_v1.md`). Brief minimum 5 (TST-FLR-001..005); TST-FLR-006 is an extra scenario beyond the minimum.

Standardised scenario format (proposed field list, see D7 section 2:
the plan records Appendix G categories and IDs, not its field list):
Objective, Preconditions, Test data, Steps, Expected result,
Pass/fail criteria, Traceability. Values the brief does not state
are labelled proposed.

## TST-FLR-001 — FinSight 503/504: backoff, jitter and circuit breaker

- **Objective:** Prove transient load failures retry per D4 formula and breaker opens/half-opens correctly.
- **Preconditions:** FinSight stub returns 503 then 504 then success (proposed fault injection).
- **Test data:** TD-01
- **Steps:**
  1. Submit batch
  2. record retry waits
  3. force sustained failure to open breaker
  4. restore service.
- **Expected result:** Waits follow wait=min(cap, random(base, base*2^attempt)); breaker Closed-Open-Half-Open-Closed; same Idempotency-Key reused.
- **Pass/fail criteria:** No duplicate loads; breaker transitions and MON-012/ALT P2 alert observed; recovery automatic.
- **Traceability:** D4,D6; ERR-LOAD-003; MON-012; NFR-09

## TST-FLR-002 — SAP unavailable or RFC timeout mid-extraction

- **Objective:** Prove extraction resumes from checkpoint without duplicates or gaps.
- **Preconditions:** SAP stub drops connection mid-batch (proposed fault injection).
- **Test data:** TD-01 large delta
- **Steps:**
  1. Start extraction
  2. kill RFC session mid-batch
  3. restore SAP
  4. allow retry.
- **Expected result:** ERR-EXT-001 backoff retry; delta token/checkpoint not advanced past unloaded records; resume completes batch.
- **Pass/fail criteria:** Final loaded set equals source set exactly once; lineage continuous.
- **Traceability:** D4; SRC-001; ERR-EXT-001; NFR-09

## TST-FLR-003 — Poison record quarantine, DLQ and approved replay

- **Objective:** Prove one bad record does not block batch and replays only after source fix and approval.
- **Preconditions:** Batch contains missing required field, bad currency code and orphan hierarchy assignment.
- **Test data:** TD-13 (poison records)
- **Steps:**
  1. Load batch
  2. inspect DLQ/quarantine
  3. fix source data
  4. approve replay
  5. replay.
- **Expected result:** Good records load; bad records quarantined with ERR-MAP-001/002/004 and MAP id; replay loads corrected records once.
- **Pass/fail criteria:** Batch not blocked; DLQ entries carry correlation_id and reason; no auto-replay of money records.
- **Traceability:** D4,D6; ERR-MAP-001,ERR-MAP-002,ERR-MAP-004; MON-005; NFR-21

## TST-FLR-004 — Kafka or platform store outage: buffer, no loss

- **Objective:** Prove ERR-SYS-002 path buffers upstream and recovers without DLQ pollution.
- **Preconditions:** Broker/store fault injection in test environment (proposed).
- **Test data:** TD-01 in flight
- **Steps:**
  1. Stop Kafka (or store) during sync
  2. restore
  3. observe catch-up.
- **Expected result:** Fail fast, extraction pauses/buffers, on-call paged; no records dead-lettered for platform outage; catch-up drains lag.
- **Pass/fail criteria:** Zero loss and zero duplicates after recovery; MON-011 lag alert fires and clears.
- **Traceability:** D4,D6; ERR-SYS-002; MON-011; NFR-09,NFR-10

## TST-FLR-005 — Rate limit 429 and token expiry during load

- **Objective:** Prove 429 honours Retry-After with concurrency halving and expired token refreshes once.
- **Preconditions:** FinSight stub returns 429 with Retry-After, then 401 TOKEN_EXPIRED once.
- **Test data:** TD-12 load batches
- **Steps:**
  1. Drive load into limit
  2. observe backoff and concurrency
  3. expire token mid-run.
- **Expected result:** ERR-LOAD-002 handling; one token refresh succeeds and run continues; repeated auth failure would stop per ERR-LOAD-004.
- **Pass/fail criteria:** No retry storm; headroom alert MON-008 verified; batch completes exactly once.
- **Traceability:** D2,D4,D6; ERR-LOAD-002,ERR-LOAD-004; MON-008; NFR-16

## TST-FLR-006 — Partial batch failure and concurrent modification

- **Objective:** Prove partial acceptance plus 409 CONCURRENT_MODIFICATION resolves without overwriting newer data.
- **Preconditions:** Batch where some records accept, one conflicts with newer FinSight version.
- **Test data:** TD-14 (partial/conflict)
- **Steps:**
  1. Submit batch
  2. inspect per-record outcomes
  3. retry only failed records with same keys.
- **Expected result:** Accepted records not resent as new; conflict dead-letters for audit per ERR-LOAD-001/005 path; newer version retained.
- **Pass/fail criteria:** Final state equals expected per-record outcome table; no silent overwrite.
- **Traceability:** D2,D4; ERR-LOAD-001,ERR-LOAD-005; NFR-09,NFR-13
