# ERR Retry and Circuit Breaker v1

Day 8, Dec 20, 2026. Retry mechanics and circuit breaker parameters
for D4 (`docs/D4_Error_Handling_Retry_v1.md`). Only TRANSIENT failures
retry, and only inside a budget. PERMANENT and DATA QUALITY failures
never retry unchanged; they dead-letter (see
`docs/ERR_DLQ_Notification_v1.md`). Parameters the brief does not
state are labelled proposed.

## 1. Backoff with jitter, the brief formula

```text
wait = min(cap, random(base, base * 2^attempt))
```

- `attempt` starts at 0 for the first retry and increments per retry.
- `random(a, b)` is uniform in `[a, b]`, drawn fresh per record, so a
  thousand records failing together do not retry together. This is
  the thundering-herd guard: without jitter, a FinSight outage ending
  at 06:00 IST would be met by every buffered domain at the same
  second, on a shared 450 Mbps link capped at 25 percent for
  integration in business hours.
- `Retry-After` from the peer is a floor, never overridden by the cap:
  `actual_wait = max(Retry-After, wait)`. The server knows its own
  recovery time better than our formula does.
- A retry is scheduled, not slept through: the record goes back to
  its domain topic with a not-before timestamp, so a worker never
  blocks holding a connection, an RFC slot or a Kafka partition.

## 2. Parameters per dependency (proposed)

| Dependency | base | cap | Max attempts | Max elapsed | Notes |
|---|---|---|---|---|---|
| FinSight load DST-001..012 | 2 s | 300 s | 6 | 30 min | Same Idempotency-Key on every attempt |
| SAP extraction SRC-001..012 | 30 s | 900 s | 6 | 2 h | ODP 30-minute cadence and calendar guards dominate |
| OAuth token fetch | 1 s | 30 s | 3 | 2 min | One refresh-and-retry on `TOKEN_EXPIRED`, then PERMANENT |
| Webhook delivery (FinSight to us) | fixed schedule | n/a | 5 | 12 h | D2 proposal stands: 1m, 5m, 30m, 2h, 12h with jitter, then DLQ |

Worked ranges for the FinSight load profile, from the formula:

| Retry | attempt | wait range |
|---|---|---|
| 1st | 0 | exactly 2 s |
| 2nd | 1 | 2-4 s |
| 3rd | 2 | 2-8 s |
| 4th | 3 | 2-16 s |
| 5th | 4 | 2-32 s |
| 6th | 5 | 2-64 s |

The cap of 300 s binds only when `Retry-After` or a longer profile
pushes past it; for extraction, attempt 5 would span 30-960 s and the
900 s cap trims the tail. When attempts or elapsed time run out, the
record is not dropped: it dead-letters with its full attempt history
and the domain raises an exception for a human. Exhaustion is a
routing decision, not a loss.

## 3. Retry budget, the storm guard

Per-record attempts are not enough. If FinSight degrades, every
domain retrying at full rate multiplies load on a struggling peer and
on the MPLS link. Two budgets apply (proposed values):

- **Per domain:** retries in any rolling 5 minutes may not exceed
  20 percent of that domain's successful loads in the same window,
  with a floor of 10 retries so a quiet domain can still recover.
  Over budget, retries queue with longer not-before times instead of
  firing; nothing is discarded.
- **Per dependency:** when the circuit breaker is open, the retry
  budget is zero. Records buffer in Kafka (7-day raw retention) and
  freshness alerts fire (D6) rather than retry pressure building.

429 responses also shrink loader concurrency for that domain by half,
recovering one step per minute of clean responses (proposed). Rate
limiting is information, not just failure: the correct response is
to slow down, not only to wait.

## 4. Calendar guards

Retries obey the same calendar as first attempts:

- No SAP extraction retry fires inside 01:00-04:30 IST (RGGBS000
  nightly batch) or SAP maintenance (2nd and 4th Saturday
  22:00-06:00 IST). A retry that would land in the window is
  rescheduled to the window end plus jitter, so domains do not all
  restart at 04:30:00.
- FinSight load retries pause during FinSight maintenance (first
  Sunday 02:00-06:00 IST) when the 503 carries a `Retry-After`
  covering it; otherwise they back off normally and the breaker
  absorbs the window.
- The 4-hour freshness promise is measured excluding declared
  maintenance windows; D5 reconciliation reports both figures so the
  exclusion is auditable, never silent.

## 5. Circuit breaker

One breaker per dependency and domain (bulkhead): SAP extraction per
provider, FinSight load per DST endpoint, plus one each for the OAuth
token endpoint and the webhook receiver. A FinSight outage in
Inventory cannot stall General Ledger, and SAP is protected the same
way on the extraction side.

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: failure threshold met
    Open --> HalfOpen: cool-down elapsed
    HalfOpen --> Closed: probe succeeds
    HalfOpen --> Open: probe fails, cool-down doubles
    Closed --> Closed: success resets counters
```

Parameters (proposed):

| Parameter | Value |
|---|---|
| Failure definition | TRANSIENT peer failures only: 429, 500, 503, 504, timeout, connection failure. DATA QUALITY and PERMANENT record failures never count |
| Trip threshold | At least 10 calls in a rolling 60 s window and 50 percent or more failing, or 5 consecutive failures |
| Open behaviour | Fail fast: no calls to the peer, records buffer in Kafka, retry budget zero, P2 alert to on-call |
| Cool-down | 60 s, doubling per consecutive opening, capped at 15 min |
| Half-open | One probe call (a real record, idempotent); success closes and drains the buffer at governed concurrency, failure re-opens with doubled cool-down |
| Drain rate | Buffered records replay under the normal per-domain concurrency and the 25 percent MPLS cap, oldest first per document, so recovery does not create a second incident |

Timeouts stay as set in D1: 5 s for API calls, 30 s for batch
extraction pages. A timeout is a TRANSIENT failure and counts toward
the breaker; on the load side the retry carries the same
Idempotency-Key, because a 504 may mean the batch was accepted.

## 6. Idempotency, the condition that makes retry safe

Retry is only safe because every load carries an Idempotency-Key
derived from the record's natural key (D2), retained 72 hours
(proposed). `409 DUPLICATE_ENTRY` with an identical payload hash is
success. The same key with a different payload hash is PERMANENT,
dead-letters, and is flagged to Internal Audit, because it means the
same SAP document produced two different FinSight records. Kafka
offsets commit only after a confirmed load or a DLQ write, so a crash
mid-retry redelivers rather than loses.

## Open questions

- OQ-ERR-3: FinSight rate-limit values and whether `Retry-After` is
  always present on 429 and 503; the 20 percent retry budget and
  concurrency shrink assume it is. (Marcus Wei)
- OQ-ERR-4: Is a 30-minute max elapsed for load retries acceptable
  against the 4-hour freshness promise, or should exhaustion
  dead-letter sooner for CFO-critical domains (GL, AP, AR)?
  (Ananya Krishnan, Rajesh Venkataraman)
