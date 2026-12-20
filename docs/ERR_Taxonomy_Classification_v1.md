# ERR Taxonomy and Classification v1

Day 8, Dec 20, 2026. The classification contract for D4
(`docs/D4_Error_Handling_Retry_v1.md`). Every failure in the SAP to
FinSight integration is classified exactly once, at the point it is
detected, into one of the brief's four classes. The class, not the raw
HTTP status, decides what happens next: retry, dead-letter, hold, or
escalate. Values the brief does not state are labelled proposed.

## 1. The four classes

| Class | Meaning | Default action | Examples |
|---|---|---|---|
| TRANSIENT | The same request can succeed later unchanged | Retry with backoff and jitter inside a retry budget | FinSight 503, 504, 429, network timeout, SAP RFC timeout |
| PERMANENT | The request as built will never succeed; a human or a config change must intervene first | No unchanged retry; dead-letter or stop the affected flow and escalate to the owner | 403 insufficient scope, tenant locked, invalid delta token, bad credentials |
| DATA QUALITY | The record itself is wrong, incomplete or inconsistent with reference data | Quarantine the record in the DLQ with lineage; fix at source or load the missing master, then replay | Missing GST breakdown, unknown currency, missing TCURR rate, hierarchy orphan |
| SYSTEM | The integration platform itself is broken, not the data or the peer | Fail fast, buffer in Kafka, page on-call; no record is blamed | Kafka unavailable, secret store unreachable, schema registry down, disk or memory exhaustion |

Two rules keep the taxonomy honest:

1. **A record is never blamed for a platform failure.** If Kafka, the
   secret store or the transformation service is down, records wait in
   the raw topic. They are not dead-lettered as bad data.
2. **A peer outage is not a data problem.** FinSight returning 503 for
   every record in a domain is TRANSIENT at the dependency level and
   trips the circuit breaker (see
   `docs/ERR_Retry_CircuitBreaker_v1.md`); it does not create thousands
   of DLQ entries.

## 2. Classification decision order

Applied in this order, first match wins:

1. Is the integration platform itself unable to process (broker,
   storage, config, secrets, schema)? SYSTEM.
2. Did the peer ask us to wait, or fail in a way that time can heal
   (429, 500, 503, 504, timeout, connection reset)? TRANSIENT.
3. Is the credential merely expired? TRANSIENT, exactly once: refresh
   the token and retry. A second auth failure reclassifies to
   PERMANENT, because looping on credentials helps nobody and can lock
   the account.
4. Is this specific record invalid against a format, business or
   referential rule, while other records in the batch succeed?
   DATA QUALITY.
5. Everything else (scope, tenant, unknown resource, malformed request
   shape) is PERMANENT until a human changes something.

The batch is never failed as a whole because one record is bad:
per-record outcomes come back in the FinSight webhook
(`batch.partially_rejected`, D2 section 8) and only the rejected
records enter the DLQ.

## 3. FinSight Appendix B codes classified

All 16 codes from brief Appendix B, as fixed in D2 section 9:

| HTTP | Code | Class | Action |
|---|---|---|---|
| 400 | `INVALID_REQUEST` | PERMANENT | Fix payload shape; DLQ if record-level, stop flow if systemic |
| 400 | `INVALID_DATE_FORMAT` | DATA QUALITY | Quarantine record; fix mapping or source date, replay |
| 400 | `INVALID_CURRENCY_CODE` | DATA QUALITY | Quarantine record; fix at source, never guess a code |
| 401 | `TOKEN_EXPIRED` | TRANSIENT (once) | Refresh token, retry once; second failure is PERMANENT |
| 401 | `INVALID_TOKEN` | PERMANENT | Re-authenticate; check credentials and clock skew; do not loop |
| 403 | `INSUFFICIENT_SCOPE` | PERMANENT | Request the domain scope from platform engineering; no retry |
| 403 | `TENANT_LOCKED` | PERMANENT | Stop loading that tenant; escalate to platform support at once |
| 404 | `RESOURCE_NOT_FOUND` | PERMANENT | Check tenant and batch reference; a wrong reference never heals |
| 409 | `DUPLICATE_ENTRY` | Not an error if identical | Same Idempotency-Key and identical payload means already loaded: treat as success. Same key, different payload is PERMANENT and audited |
| 409 | `CONCURRENT_MODIFICATION` | TRANSIENT (deferred) | Do not force; re-read state and re-apply in the next delta cycle |
| 422 | `BUSINESS_RULE_VIOLATION` | DATA QUALITY | DLQ with reason; fix at source (for example GST split), replay |
| 422 | `REFERENTIAL_INTEGRITY` | DATA QUALITY (hold) | Hold record pending master data; load master first, then replay automatically |
| 429 | `RATE_LIMITED` | TRANSIENT | Wait at least `Retry-After`, then backoff with jitter; reduce concurrency |
| 500 | `INTERNAL_ERROR` | TRANSIENT | Backoff retry; alert if persistent across the breaker window |
| 503 | `SERVICE_UNAVAILABLE` | TRANSIENT | Retry after `Retry-After`; expect FinSight maintenance first Sunday 02:00-06:00 IST |
| 504 | `GATEWAY_TIMEOUT` | TRANSIENT | Retry with the same Idempotency-Key; the batch may already be accepted |

## 4. Source-side and transport failures classified

| Failure | Class | Action |
|---|---|---|
| 503 `BATCH_WINDOW` (01:00-04:30 IST RGGBS000) | TRANSIENT (scheduled) | Defer extraction to 04:30 IST; this is the calendar working, not an incident, and it never pages |
| 409 `EXTRACTION_TOO_FREQUENT` | TRANSIENT (scheduled) | Wait `Retry-After`; ODP delta at most once per 30 minutes per provider |
| SAP RFC timeout or gateway busy | TRANSIENT | Backoff; the 50 concurrent RFC cap and per-domain bulkheads protect SAP dialog users first |
| SAP authorisation object missing | PERMANENT | Escalate to Priya Deshmukh (SAP Basis); no retry until granted |
| Invalid or expired delta token | PERMANENT | Stop that provider, alert; re-initialisation is a planned, audited act, never automatic |
| DNS, TLS or connection failure to either peer | TRANSIENT | Backoff; counts toward the circuit breaker |
| TLS certificate expired or untrusted | PERMANENT | Escalate at once; retrying cannot fix trust |
| Response schema does not match the D2 contract | SYSTEM | Contract break: stop the domain, alert platform engineering; records buffer, none are blamed |
| Kafka, PostgreSQL or S3 unavailable | SYSTEM | Fail fast, buffer upstream, page on-call; offsets commit only after load or DLQ write |
| Mapping rule throws on one record | DATA QUALITY | Quarantine that record with the MAP id; the domain keeps flowing |
| Mapping rule throws on every record | SYSTEM | A broken deploy, not bad data: halt domain, roll back mapping version |

The last two rows are the poison-record rule: one bad record must
never stall a domain, and a domain-wide failure must never be
disguised as thousands of bad records. The proposed threshold is
50 percent of a batch or 100 consecutive records failing the same
mapping, whichever comes first (proposed, to confirm in D7 test
scenarios).

## 5. What classification writes down

Every classified failure emits one structured error event carrying:
`correlation_id`, domain, SAP document number and company code where
known, class, ERR registry code (D4 section 6), peer code if any,
attempt number, first-seen and last-seen timestamps in IST, and the
next action with its scheduled time. Payloads are referenced by
claim-check pointer, never copied into logs or alerts, so no financial
data leaks into the monitoring stack. The 12 mandatory log fields are
specified in D6 (Day 10); this event is their input.

## Open questions

- OQ-ERR-1: Does FinSight distinguish a duplicate with identical
  payload from key reuse with a different payload in the 409 body, or
  must the loader compare hashes itself? (Marcus Wei)
- OQ-ERR-2: Poison-record threshold, 50 percent of batch or 100
  consecutive, acceptable to Internal Audit as the line between data
  quality and system failure? (Dr. Sanjay Kulkarni)
