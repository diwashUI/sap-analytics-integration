# D4 Error Handling and Retry Framework v1

Day 8, Dec 20, 2026. Deliverable D4 complete. This document is the
framework; the three companion specifications carry the detail:

- `docs/ERR_Taxonomy_Classification_v1.md`: the four classes and the
  classification of every FinSight Appendix B and source-side code.
- `docs/ERR_Retry_CircuitBreaker_v1.md`: backoff with jitter, retry
  budgets, calendar guards, circuit breaker parameters.
- `docs/ERR_DLQ_Notification_v1.md`: dead letter queue, inspection,
  reprocessing rules, notification matrix with SLAs.

The failure path these specify is drawn in
`diagrams/DGM_DFD_ErrorRetry.drawio` and
`diagrams/DGM_Seq_ErrorRetryDLQ.md` (Day 3). Inputs: D1 architecture
and constraints, D2 error codes and `retryable` flags, D3 mapping
validation layers. Values the brief does not state are labelled
proposed in the companion files and collected in section 8.

## 1. Design position

Failures are normal traffic, not exceptions to the design. At
roughly 2.1M transactions a month across 7 plants, even a 0.1
percent failure rate is about 2,100 records a month that must go
somewhere deliberate. The framework rests on five commitments:

1. **No silent loss.** Every record ends loaded, dead-lettered with
   lineage, or buffered upstream. There is no fourth state.
2. **No blind retry.** Only TRANSIENT failures retry unchanged, only
   inside attempt, elapsed and rate budgets, and only because
   idempotency keys make retry safe.
3. **No poison stalls.** One bad record never blocks its domain; one
   broken domain never blocks the other eleven (bulkheads).
4. **No hand-edited money.** Corrections happen in SAP and
   re-extract, or in a mapping version and replay. DLQ payloads are
   evidence, not editable drafts.
5. **No paging for the calendar.** Batch windows, maintenance and
   ODP cadence defer work silently; pages mean something is actually
   wrong.

## 2. Taxonomy summary

Every failure classifies once, at detection, into TRANSIENT (retry
with backoff), PERMANENT (human or config change first), DATA
QUALITY (quarantine the record, fix at source) or SYSTEM (platform
broken, buffer and page). All 16 FinSight Appendix B codes and the
source-side failures (`BATCH_WINDOW`, `EXTRACTION_TOO_FREQUENT`, RFC
timeout, authorisation, delta token) are classified in the taxonomy
file, including the two judgement calls: `TOKEN_EXPIRED` is transient
exactly once, and `DUPLICATE_ENTRY` with an identical payload is
success, not error.

## 3. Retry summary

`wait = min(cap, random(base, base * 2^attempt))`, attempt from 0,
fresh jitter per record, `Retry-After` as an unbreakable floor.
Proposed profiles: FinSight load base 2 s, cap 300 s, 6 attempts,
30 minutes elapsed; SAP extraction base 30 s, cap 900 s, 6 attempts,
2 hours; token fetch base 1 s, cap 30 s, 3 attempts. A per-domain
retry budget (retries at most 20 percent of successful loads per
rolling 5 minutes, floor 10) and concurrency shrink on 429 stop
retry storms from finishing off a struggling peer or the shared
450 Mbps MPLS link. Retries respect the 01:00-04:30 IST batch
window, SAP and FinSight maintenance, and reschedule with jitter so
domains do not restart in lockstep. Exhaustion dead-letters with full
attempt history.

## 4. Circuit breaker summary

One breaker per dependency and domain. TRANSIENT failures only count:
at least 10 calls in 60 s with 50 percent or more failing, or 5
consecutive failures, opens the breaker. Open means fail fast,
buffer in Kafka, zero retry budget, P2 alert. Cool-down starts at
60 s and doubles to a 15-minute cap; half-open admits one idempotent
probe; success closes and drains oldest-first under normal
concurrency and the 25 percent MPLS cap. Timeouts are 5 s API and
30 s batch, per D1.

## 5. DLQ and notification summary

Per-domain DLQ topics `meridian.sap.<domain>.dlq.v1`, 30 days hot in
MSK Mumbai, then S3 Mumbai KMS-encrypted archive; claim-check
envelopes carry lineage, ERR code, attempt history and payload hash,
never payloads in alerts or logs. Inspection is role-based and
audit-logged. Replay rules: fix in SAP and re-extract; master-data
holds replay automatically when the master lands; mapping fixes
replay in bulk with approval; idempotency keys are reused when the
payload hash is unchanged; discarding a money record needs operator
plus Internal Audit approval. Notifications run P1 to P4 by impact
on freshness and correctness, with proposed acknowledge and resolve
SLAs, incident grouping, and calendar deferrals never paging. The
CFO receives summaries, not pages.

## 6. Error code registry (brief Appendix J)

Format per Appendix J: code, category, source, description, default
action. The taxonomy class is added as a column so the registry and
section 2 cannot drift apart. The brief minimum is
ERR-EXT-001..004, ERR-MAP-001..006, ERR-LOAD-001..005,
ERR-RECON-001..003, ERR-SYS-001..002; all 20 are defined here.

### Extraction, ERR-EXT

| Code | Category | Source | Description | Class | Default action |
|---|---|---|---|---|---|
| ERR-EXT-001 | Extraction | SAP Connector | SAP unavailable or RFC timeout | TRANSIENT | Backoff retry; counts toward SAP breaker |
| ERR-EXT-002 | Extraction | Scheduler | Batch window or SAP maintenance deferral | TRANSIENT (scheduled) | Reschedule past window end plus jitter; no alert |
| ERR-EXT-003 | Extraction | SAP Connector | ODP cadence or RFC concurrency limit hit | TRANSIENT | Wait `Retry-After`; governor sheds load, dialog users first |
| ERR-EXT-004 | Extraction | SAP Connector | Delta token invalid or authorisation object missing | PERMANENT | Stop provider, alert Priya Deshmukh; planned re-initialisation only |

### Mapping, ERR-MAP

| Code | Category | Source | Description | Class | Default action |
|---|---|---|---|---|---|
| ERR-MAP-001 | Mapping | Transformation Engine | Required source field missing or empty | DATA QUALITY | Quarantine record with MAP id; fix at source |
| ERR-MAP-002 | Mapping | Transformation Engine | Format invalid: date, currency code, decimal string | DATA QUALITY | Quarantine; never guess a corrected value |
| ERR-MAP-003 | Mapping | Transformation Engine | TCURR rate missing for rate date | DATA QUALITY | Quarantine until rate maintenance, then replay |
| ERR-MAP-004 | Mapping | Transformation Engine | Hierarchy cycle, orphan or stale snapshot | DATA QUALITY | Quarantine assignment only; amount still loads with flag |
| ERR-MAP-005 | Mapping | Transformation Engine | Business tie-out failed, including GST CGST/SGST/IGST split | DATA QUALITY | Quarantine; tax and finance review before replay |
| ERR-MAP-006 | Mapping | Transformation Engine | Referential master missing (vendor, customer, material, centre) | DATA QUALITY (hold) | Hold pending master; auto-replay when master lands |

### Load, ERR-LOAD

| Code | Category | Source | Description | Class | Default action |
|---|---|---|---|---|---|
| ERR-LOAD-001 | Load | FinSight loader | Duplicate entry or idempotency-key conflict | Success if identical, else PERMANENT | Identical hash closes as loaded; different hash dead-letters for audit |
| ERR-LOAD-002 | Load | FinSight loader | Rate limited, HTTP 429 | TRANSIENT | Honour `Retry-After`, backoff, halve domain concurrency |
| ERR-LOAD-003 | Load | FinSight loader | FinSight 500, 503, 504 or timeout | TRANSIENT | Backoff with same Idempotency-Key; breaker counts it |
| ERR-LOAD-004 | Load | FinSight loader | Auth, scope or tenant failure (401, 403) | PERMANENT after one refresh | Refresh once on expiry; otherwise stop and escalate |
| ERR-LOAD-005 | Load | FinSight loader | Business rule or referential rejection, HTTP 422 | DATA QUALITY | DLQ or master-data hold per peer code |

### Reconciliation, ERR-RECON

| Code | Category | Source | Description | Class | Default action |
|---|---|---|---|---|---|
| ERR-RECON-001 | Reconciliation | Reconciliation Service | Record count mismatch, source versus FinSight | DATA QUALITY | Exception report with missing document numbers (D5) |
| ERR-RECON-002 | Reconciliation | Reconciliation Service | Amount or GST total mismatch beyond tolerance | DATA QUALITY | Hold period sign-off; trace by lineage (D5) |
| ERR-RECON-003 | Reconciliation | Reconciliation Service | Lineage gap: loaded record without SAP document link | SYSTEM | P1 to Internal Audit; backfill from raw or DLQ archive |

### System, ERR-SYS

| Code | Category | Source | Description | Class | Default action |
|---|---|---|---|---|---|
| ERR-SYS-001 | System | Platform | Config, secret or certificate failure | PERMANENT | Stop affected flow, page on-call; fix and redeploy |
| ERR-SYS-002 | System | Platform | Kafka, PostgreSQL, S3 or schema registry unavailable | SYSTEM | Fail fast, buffer upstream, page on-call; no DLQ entries |

## 7. How D4 is verified later

D7 (Day 11) turns this framework into failure-injection scenarios
TST-FLR-001..005: FinSight outage and breaker behaviour, 429 storm,
poison record isolation, DLQ replay after source fix, and duplicate
delivery. D6 (Day 10) specifies the panels and alert rules that watch
breaker state, retry rates, DLQ depth and ageing. D5 (Day 9) consumes
ERR-RECON codes and DLQ references in its exception reports. Until
those land, the checks for today are structural: registry completeness
against Appendix J, Appendix B coverage, and formula ranges recomputed
from the brief formula.

## 8. Assumptions and open questions

Proposed values needing confirmation: retry profiles and budgets,
breaker thresholds and cool-down, poison-record threshold, DLQ
retention beyond 30 days, notification SLAs. Open questions OQ-ERR-1
to OQ-ERR-7 sit in the companion files with owners: Marcus Wei
(duplicate semantics, rate limits), Dr. Sanjay Kulkarni (poison
threshold, retention, discard approval), Ananya Krishnan and Rajesh
Venkataraman (retry elapsed versus freshness), Rajesh Venkataraman
(exception queue tooling, with D6). None blocks D5; the framework is
implementable as written once these values are confirmed.
