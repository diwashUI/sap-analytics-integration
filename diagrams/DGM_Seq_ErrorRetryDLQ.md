# Sequence Diagram 2 — Error, Retry, Circuit Breaker and DLQ

Day 3, Dec 15, 2026. Failure paths for one record: transient FinSight
failure with backoff and jitter, circuit breaker opening, and a permanent
data-quality failure routed to the dead letter queue for approved replay.
Companion to `DGM_DFD_ErrorRetry.drawio`. Full taxonomy, retry parameters
and the ERR-* registry are specified in D4 (Day 8); error codes below are
the brief's FinSight codes (Appendix B).

Retry wait uses the brief formula:
`wait = min(cap, random(base, base * 2^attempt))`.
Retries never run inside the 01:00–04:30 IST batch window.

```mermaid
sequenceDiagram
    autonumber
    participant TRN as Transformation Engine
    participant FIN as FinSight 4.2 (DST-002 AP)
    participant CB as Circuit Breaker
    participant DLQ as DLQ Topic (Kafka)
    participant OPS as Exception Queue + Alertmanager
    participant AUD as Operator / Internal Audit

    TRN->>FIN: POST load DST-002, Idempotency-Key = ap:MC02:docno:fy
    FIN-->>TRN: 503 SERVICE_UNAVAILABLE (transient)
    TRN->>TRN: Classify TRANSIENT, schedule retry<br/>wait = min(cap, random(base, base x 2^attempt))
    Note over TRN: Retry budget per record; retry suppressed<br/>01:00-04:30 IST and in maintenance windows
    TRN->>FIN: Retry POST, same Idempotency-Key
    FIN-->>TRN: 429 RATE_LIMITED with Retry-After
    TRN->>CB: Record failure (per dependency + domain)
    CB-->>TRN: Breaker OPEN after threshold: fail fast,<br/>buffer in Kafka, page on-call (P2)
    TRN->>OPS: Alert: breaker open for DST-002<br/>(metadata only, no financial payload)
    Note over CB,FIN: Half-Open probe after cool-down;<br/>success closes breaker, traffic resumes
    TRN->>FIN: Probe load (single record)
    FIN-->>TRN: 201 Created
    CB-->>TRN: Breaker CLOSED, drain buffered events

    alt Duplicate delivery after retry
        TRN->>FIN: POST load, same Idempotency-Key
        FIN-->>TRN: 409 DUPLICATE_ENTRY
        TRN->>TRN: Treat as success: record already loaded,<br/>no duplicate analytics posting
    else Permanent data-quality failure
        TRN->>FIN: POST load (GST breakdown missing)
        FIN-->>TRN: 422 BUSINESS_RULE_VIOLATION
        TRN->>DLQ: Dead-letter record with reason code,<br/>original payload reference, correlation_id
        DLQ->>OPS: Exception raised (30-day DLQ retention)
        AUD->>OPS: Inspect with lineage link to SAP document
        AUD->>OPS: Approve corrected replay
        OPS->>DLQ: Requeue to raw topic, original correlation_id
        Note over OPS,DLQ: Replay is idempotent; a record fixed<br/>in SAP is re-extracted, never hand-edited
    end
```

## Reading notes

- Transient codes (429, 500, 503, 504, token expiry 401 after refresh)
  retry with backoff and jitter inside a retry budget; permanent and
  data-quality codes (400, 403, 404, 422) never blind-retry, they
  dead-letter with a reason.
- The circuit breaker is per dependency and per domain (bulkhead), so a
  FinSight outage in one domain cannot stall the other eleven, and SAP is
  protected the same way on the extraction side (50 RFC cap).
- Kafka buffering absorbs the outage: raw retention is 7 days, DLQ
  retention 30 days (design values, D4). Nothing is lost while the
  breaker is open; freshness alerts fire instead (D6).
- Replay requires human approval and keeps the original `correlation_id`,
  so the audit trail shows the failure, the fix and the reload as one
  chain from SAP document number to FinSight record.
