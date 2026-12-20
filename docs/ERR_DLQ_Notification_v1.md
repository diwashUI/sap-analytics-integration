# ERR DLQ and Notification v1

Day 8, Dec 20, 2026. Dead letter queue design and the notification
matrix for D4 (`docs/D4_Error_Handling_Retry_v1.md`). The DLQ is
where PERMANENT and DATA QUALITY failures, and TRANSIENT failures
that exhaust their retry budget, wait for a human decision. Nothing
in the DLQ is lost, auto-deleted or hand-edited.

## 1. DLQ architecture

- **One DLQ topic per domain**, `meridian.sap.<domain>.dlq.v1`,
  mirroring the raw topics from D1, so a poison domain never blocks
  or hides inside another domain's queue. Partition key stays company
  code plus document number, preserving per-document order on replay.
- **Retention:** 30 days in Kafka (MSK, AWS Mumbai), then archived to
  S3 Mumbai, KMS-encrypted and versioned, before expiry. Raw topics
  retain 7 days; the DLQ outlives them because audit questions arrive
  after month-end close, not during the incident. All DLQ data stays
  in India under the RBI localisation constraint, like every other
  payload.
- **Claim check:** the DLQ message carries the error envelope and a
  pointer to the original payload in S3, not the payload itself, so
  inspection tooling and alerts never move financial data around.
- **Entry paths:** classification sends a record here directly
  (PERMANENT, DATA QUALITY), retry exhaustion routes it here with its
  attempt history, and a failed webhook delivery dead-letters its
  event here after the D2 schedule. SYSTEM failures never enter the
  DLQ; they buffer upstream until the platform recovers.

## 2. Error envelope

Every DLQ entry carries, as a minimum:

| Field | Purpose |
|---|---|
| `dlq_id` | Unique entry id; the handle operators and audit quote |
| `correlation_id` | Original end-to-end id, unchanged across retries and replay |
| `domain`, `company_code`, `sap_document_number`, `fiscal_year` | Lineage back to the SAP document (constraint: complete audit trail) |
| `err_code`, `error_class`, `peer_code` | Registry code (D4 section 6), taxonomy class, FinSight or SAP code if any |
| `map_id` | The D3 mapping that failed, where applicable |
| `payload_ref`, `payload_hash` | Claim-check pointer and hash; hash detects key-reuse conflicts on replay |
| `attempts[]` | Timestamp (IST), outcome and wait per attempt |
| `first_seen_at`, `last_seen_at`, `next_action` | Ageing for SLA reporting and the queued human action |
| `status` | `open`, `held_for_master`, `approved_for_replay`, `replayed`, `discarded_with_approval` |

## 3. Inspection

- Operators work from an exception queue fed by the DLQ topics,
  searchable by `correlation_id`, SAP document number, domain,
  ERR code and age. The queue shows the envelope and the lineage
  chain; opening the payload itself requires a named role, is
  audit-logged, and masks bank details by default.
- Ageing view: entries grouped by domain and ERR code with oldest
  age, because 400 entries with one code is one root cause, and the
  fix belongs at source or in the mapping, not in 400 replays.
- Internal Audit (Dr. Sanjay Kulkarni) gets read access to envelopes,
  lineage and replay decisions. Finance users get counts and ageing
  for their domains, not payloads.

## 4. Reprocessing rules

Replay is a decision, not a button press:

1. **Fix at source first.** A record wrong in SAP is corrected in
   SAP and re-extracted by the next delta; the DLQ entry is then
   closed as superseded. Payloads are never hand-edited in the DLQ,
   because an edited payload breaks lineage to the SAP document.
2. **Master-data holds replay automatically.** `held_for_master`
   entries (referential integrity) replay without human approval
   once the missing vendor, customer, material or centre lands,
   oldest first. This is the one automatic path, because the fix is
   mechanical and auditable.
3. **Mapping fixes replay in bulk, with approval.** After a mapping
   version fix, an operator selects by ERR code and domain, sees the
   count and a sample, and approves. Bulk replay is rate-governed
   under the same concurrency and MPLS caps as normal load, and
   pauses in the batch and maintenance windows.
4. **Idempotent replay.** Replay reuses the original
   Idempotency-Key when the payload hash is unchanged, so a record
   that secretly loaded before failing returns `DUPLICATE_ENTRY` and
   closes as success. A changed payload gets a new key linked to the
   original `correlation_id`, and both hashes stay on the envelope.
5. **Discard needs two names.** Discarding a money record requires
   the operator plus Internal Audit approval recorded on the
   envelope, with a reason. There is no silent delete and no
   auto-expiry discard: entries reaching 30 days archive to S3 and
   stay open in the exception queue until decided.
6. **Replay outcome closes the loop.** Success marks the entry
   `replayed` with the FinSight record reference; failure re-enters
   classification as a new attempt on the same envelope, so a record
   can never loop invisibly.

## 5. Notification matrix

Severity follows impact on the 4-hour freshness promise and on
financial correctness, not raw error count. Channels are PagerDuty
for paging, the exception queue for work items, and email for
summaries; alert rules and thresholds that feed this matrix are
specified in D6 (Day 10). SLAs are proposed.

| Severity | Trigger examples | Notify | Channel | Acknowledge | Resolve or escalate |
|---|---|---|---|---|---|
| P1 | Tenant locked; SYSTEM failure stopping all domains; lineage gap on loaded records | On-call engineer, Rajesh Venkataraman (VP IT), Dr. Sanjay Kulkarni if audit impact | PagerDuty page plus phone escalation after 15 min | 15 min | 4 h, then escalate to VP IT and platform engineering |
| P2 | Circuit breaker open over 30 min; extraction blocked outside calendar windows; DLQ ageing past 24 h in a CFO-critical domain (GL, AP, AR) | On-call engineer, Priya Deshmukh if SAP-side, Marcus Wei if FinSight-side | PagerDuty | 1 h | 8 business hours |
| P3 | DLQ entries needing source fixes; mapping failure below poison threshold; retry budget exhausted for single records | Domain owner via exception queue; Fatima Al-Hassan for operations domains | Exception queue plus daily digest email | 1 business day | 3 business days, then P2 |
| P4 | Scheduled deferrals (batch window, maintenance, ODP cadence); duplicate-entry successes; recovered breakers | Nobody paged; recorded for the daily digest | Digest only | n/a | n/a |

Rules that keep notifications trustworthy:

- **Calendar deferrals never page.** The 01:00-04:30 IST batch
  window and declared maintenance are the design working. Paging for
  them trains operators to ignore pages.
- **One incident, one notification.** Breaker openings, retry storms
  and DLQ surges with the same root cause group under one incident
  keyed by dependency and domain; updates append, they do not
  re-page. Recovery sends one all-clear with duration and records
  affected.
- **No financial payloads in notifications.** Alerts carry domain,
  counts, ERR codes, ages and lineage references only.
- **The CFO is not an alert channel.** Ananya Krishnan receives the
  freshness and reconciliation summaries (D5, D9), and a P1 that
  threatens the freshness promise is summarised to her by VP IT in
  business terms, not forwarded as a page.

## Open questions

- OQ-ERR-5: DLQ archive retention in S3 beyond 30 days hot; Internal
  Audit to set against the lineage retention decision already open
  in D1. (Dr. Sanjay Kulkarni)
- OQ-ERR-6: Who holds the second name for discard approval outside
  Internal Audit hours, and is a money-record discard ever acceptable
  before month-end close? (Dr. Sanjay Kulkarni, Rajesh Venkataraman)
- OQ-ERR-7: Exception queue tooling: build on the monitoring stack
  (D6) or a small internal UI on the admin API from D1? Decided with
  the D6 dashboard specification. (Rajesh Venkataraman)
