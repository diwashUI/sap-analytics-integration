# D2 — API Specification (Source and Destination)

Version 1.0 · Complete Day 5, Dec 17, 2026 · Author: Diwash Shrestha (FDE)

Machine-readable contracts (OpenAPI 3.0.3):

- Source: `api-specs/API_SAP_Source_v1.yaml` — SRC-001..012, SAP S/4HANA
  extraction (Day 4; design narrative in `docs/API_Source_Endpoints_v1.md`).
- Destination: `api-specs/API_FinSight_Destination_v1.yaml` — DST-001..012,
  FinSight ingestion (Day 5; this document).
- Manual test collections: `api-specs/API_SAP_Source_Postman_v1.json`,
  `api-specs/API_FinSight_Destination_Postman_v1.json` (12 requests each).
- Lint: Spectral zero errors and zero warnings, `docs/API_Lint_Report_v1.md`.

## 1. Decision: destination domains mirror source domains

The brief requires 12 destination endpoints DST-001..012 but does not
enumerate their domain names. **Decision: DST-001..012 mirror the twelve
source domains SRC-001..012 one-to-one**, in the same order. Rationale: every
extracted domain needs a load target, one-to-one keeps lineage and
reconciliation per domain trivially traceable (SAP document to FinSight
record, constraint C7), and per-domain scopes/bulkheads carry across both
sides. If FinSight's real ingestion API groups domains differently, the
mapping layer (D3) absorbs the difference; the record schemas here are the
proposed FinSight-side contract for confirmation by Marcus Wei (platform
engineering), not facts stated in the brief.

## 2. Destination endpoint catalogue

All endpoints are `POST /v1/destination/<domain>`: an idempotent batch
upsert of 1-1000 transformed records, answered `202 Accepted` with an
`IngestReceipt`; final per-record outcome arrives by webhook (section 8).
Records upsert on the domain natural key; re-sending an unchanged record is
a no-op, which is what makes at-least-once extraction safe end to end.

| ID | Endpoint | Mirrors | Scope | Upsert natural key |
|---|---|---|---|---|
| DST-001 | `POST /v1/destination/general-ledger-entries` | SRC-001 | `finsight.ingest.general-ledger` | company_code + source_document_number + fiscal_year + source_line_item |
| DST-002 | `POST /v1/destination/accounts-payable-items` | SRC-002 | `finsight.ingest.accounts-payable` | company_code + vendor_id + source_document_number + fiscal_year + source_line_item |
| DST-003 | `POST /v1/destination/accounts-receivable-items` | SRC-003 | `finsight.ingest.accounts-receivable` | company_code + customer_id + source_document_number + fiscal_year + source_line_item |
| DST-004 | `POST /v1/destination/cost-centre-postings` | SRC-004 | `finsight.ingest.cost-centre` | controlling_area + cost_centre_id + cost_element + fiscal_year + fiscal_period |
| DST-005 | `POST /v1/destination/profit-centre-postings` | SRC-005 | `finsight.ingest.profit-centre` | controlling_area + profit_centre_id + gl_account + fiscal_year + fiscal_period |
| DST-006 | `POST /v1/destination/material-ledger-entries` | SRC-006 | `finsight.ingest.material-ledger` | company_code + plant + material_id + fiscal_year + fiscal_period |
| DST-007 | `POST /v1/destination/purchase-orders` | SRC-007 | `finsight.ingest.purchase-orders` | company_code + purchase_order + item |
| DST-008 | `POST /v1/destination/sales-orders` | SRC-008 | `finsight.ingest.sales-orders` | company_code + sales_order + item |
| DST-009 | `POST /v1/destination/fixed-assets` | SRC-009 | `finsight.ingest.fixed-assets` | company_code + asset_number + asset_sub_number + depreciation_area + fiscal_year + fiscal_period |
| DST-010 | `POST /v1/destination/bank-statement-lines` | SRC-010 | `finsight.ingest.bank-statements` | company_code + statement_id + line_item |
| DST-011 | `POST /v1/destination/budget-actuals` | SRC-011 | `finsight.ingest.budget-actual` | controlling_area + cost_centre_id + cost_element + fiscal_year + fiscal_period + plan_version |
| DST-012 | `POST /v1/destination/inventory-positions` | SRC-012 | `finsight.ingest.inventory` | company_code + plant + storage_location + material_id + batch |

Every record carries `lineage_ref`, the audit key back to its SAP source
record, and every batch carries `batch_id` (caller UUID), `source_run_id`
(the extraction run it came from) and optional `webhook_url`. Amounts are
decimal strings, never JSON numbers; quantities are three-place decimal
strings; dates are ISO 8601; GST CGST/SGST/IGST breakdown is preserved on
AP, AR and SO records (constraint C8). Field-level definitions, required
flags and examples are in the YAML schemas (`<Domain>Record`,
`<Domain>RecordBatch`); examples reuse the Day 4 source example values so a
record can be traced across both contracts by eye.

Why asynchronous `202` plus webhook instead of synchronous per-record
results: a 1000-record batch with referential checks (cost centre, vendor,
customer existence) should not hold an HTTP connection open, and the
integration already delivers at-least-once with idempotent load, so the
caller needs a durable outcome signal, not a socket. The webhook is that
signal; reconciliation (D5) is the backstop if a webhook is ever lost.

## 3. Source endpoints (summary, Day 4)

SRC-001..012 are read-only `GET` endpoints on the SAP Connector's internal
extraction API, one per domain, with cursor pagination, delta tokens,
per-domain OAuth scopes (`sap.extract.*`), RFC bulkheads summing to 47 of
the 50 permitted connections, and the 30-minute ODP cadence enforced as
`409 EXTRACTION_TOO_FREQUENT`. Full design, catalogue and assumptions:
`docs/API_Source_Endpoints_v1.md`. Day 5 change to the source spec: every
operation now also documents `404` and `422`, and the spec is Spectral-clean
(see lint report).

## 4. Conventions shared by both contracts

- Resource-oriented noun URLs, correct HTTP methods/status codes, URL path
  versioning (`/v1/`), cursor pagination on reads, `Idempotency-Key` on
  writes, `X-RateLimit-*` headers on responses (brief Part A2.1).
- `X-Correlation-Id` (UUID) on every request and response: the lineage key
  from SAP document to FinSight record (constraint C7). Generated and echoed
  if the caller omits it.
- One error shape per side (`Error` source, `FinSightError` destination):
  `code`, `message`, `correlation_id`, `retryable`, `details[]` for
  field-level 400/422 detail. Retry policy per code is specified in D4
  (Day 8); `retryable` here is the contract D4 builds on.
- Timeouts 5 s API / 30 s batch (brief Part A2.3); expiry is
  `504 GATEWAY_TIMEOUT` and retryable, on the destination always with the
  same Idempotency-Key because the batch may already be accepted.

## 5. Authentication: OAuth 2.0, refresh, scopes

Destination security scheme `finSightOAuth` defines two flows:

- **Client credentials** for the integration service (machine-to-machine).
  One scope per destination domain (`finsight.ingest.<domain>`, table in
  section 2), so a leaked credential exposes one domain, not twelve.
  Missing scope returns `403 INSUFFICIENT_SCOPE`; a locked tenant returns
  `403 TENANT_LOCKED` and must not be retried until platform support clears
  it.
- **Authorization code** for operator tooling, with **refresh-token
  rotation**: each refresh issues a new refresh token and invalidates the
  old one; presenting an already-rotated token is treated as theft and
  revokes the whole token family, forcing re-authentication.

Proposed token lifetimes, for platform confirmation (the brief does not
state them): access token 60 minutes, refresh token 30 days. Client
credentials tokens are simply re-fetched on `401 TOKEN_EXPIRED` (refresh
once, then re-authenticate; never loop). Token, authorization and refresh
URLs in the YAML are placeholder hosts under `finsight.meridian.internal`;
real endpoints and tenant registration are an open question (section 9).
Source-side authentication (Azure AD client credentials, `sap.extract.*`
scopes) is specified in the source document, section 3.

## 6. Rate limiting

- Destination: **120 requests/minute per tenant per endpoint** (proposed).
  At the 1000-record batch maximum that is 120,000 records/minute per
  domain, far above Meridian's ~2.1M transactions/month, so the limit
  protects FinSight from a runaway retry loop without ever binding normal
  delta loads. The binding constraints remain SAP-side (ODP cadence, RFC
  bulkheads) and the 25% MPLS budget (constraint C4).
- Source: 60 requests/minute per client per endpoint (Day 4, proposed).
- Every response carries `X-RateLimit-Limit`, `X-RateLimit-Remaining`,
  `X-RateLimit-Reset` (epoch seconds). Exceeding the limit returns
  `429 RATE_LIMITED` with `Retry-After` seconds; callers must not retry
  sooner, and D4's backoff adds jitter on top.

## 7. Idempotency

- `Idempotency-Key` (UUID) is **required** on every destination POST.
  Retention 72 hours (proposed), long enough to cover a weekend outage and
  replay.
- Same key + same payload: the original `202` receipt is returned with
  `Idempotent-Replay: true`; no record is loaded twice.
- Same key + different payload: `409 DUPLICATE_ENTRY`; the caller has a
  bug and must generate a fresh key for the new batch.
- Record level: upsert on the natural key (section 2). A concurrent update
  of the same natural key returns `409 CONCURRENT_MODIFICATION` for that
  record in the webhook's `rejected_records`, not a whole-batch failure.
- Together with at-least-once extraction and delta tokens committed only
  after load, this gives exactly-once effect without distributed
  transactions.

## 8. Webhook callbacks

Each batch may set `webhook_url`; omitted means the registered tenant
default. FinSight POSTs one final event per batch (OpenAPI `callbacks`,
`BatchStatus` in the YAML):

- Events: `batch.completed` (all records accepted),
  `batch.partially_rejected` (some records rejected; `rejected_records[]`
  capped at 100 entries with `lineage_ref`, error code, field and issue;
  the full list surfaces in the reconciliation report, D5),
  `batch.failed` (nothing accepted).
- Payload: `event_id`, `event_type`, `batch_id`, `domain`,
  `correlation_id`, `accepted_count`, `rejected_count`,
  `rejected_records`, `occurred_at`.
- Authenticity: `X-FinSight-Signature` carries
  `sha256=<HMAC-SHA256 of timestamp + "." + raw body>` under the tenant
  webhook secret; `X-FinSight-Timestamp` must be within 5 minutes;
  `X-FinSight-Event-Id` deduplicates at-least-once delivery. The receiver
  verifies before acting and returns `2xx` within 5 s; `410 Gone` stops
  retries to that URL permanently.
- Delivery retries (proposed): 1m, 5m, 30m, 2h, 12h with jitter, then
  dead-lettered for operator replay (D4). A lost webhook never loses data:
  D5 reconciliation compares source and destination counts per run.

## 9. Error codes (brief Appendix B) and recommended actions

The destination `FinSightError.code` enum is exactly the 16 FinSight codes
from Appendix B. Recommended caller action per code (retry mechanics in
D4):

| HTTP | Code | Action |
|---|---|---|
| 400 | `INVALID_REQUEST` | Fix payload; do not retry unchanged |
| 400 | `INVALID_DATE_FORMAT` | Fix to ISO 8601 date; do not retry unchanged |
| 400 | `INVALID_CURRENCY_CODE` | Fix to ISO 4217 code; do not retry unchanged |
| 401 | `TOKEN_EXPIRED` | Refresh/re-fetch token once, retry |
| 401 | `INVALID_TOKEN` | Re-authenticate; check credentials, do not loop |
| 403 | `INSUFFICIENT_SCOPE` | Request the domain scope; do not retry |
| 403 | `TENANT_LOCKED` | Stop; escalate to platform support |
| 404 | `RESOURCE_NOT_FOUND` | Check tenant/batch reference; do not retry |
| 409 | `DUPLICATE_ENTRY` | Already loaded or key reuse; treat as success only if payload identical |
| 409 | `CONCURRENT_MODIFICATION` | Re-read state, re-apply in next delta cycle |
| 422 | `BUSINESS_RULE_VIOLATION` | Route record to data-quality queue (D5) |
| 422 | `REFERENTIAL_INTEGRITY` | Load missing master data first, then replay record |
| 429 | `RATE_LIMITED` | Wait `Retry-After`, retry with jitter |
| 500 | `INTERNAL_ERROR` | Retry with backoff (D4); alert if persistent |
| 503 | `SERVICE_UNAVAILABLE` | Retry after `Retry-After`; expect FinSight maintenance first Sunday 02:00-06:00 IST |
| 504 | `GATEWAY_TIMEOUT` | Retry with same Idempotency-Key; batch may already be accepted |

## 10. Assumptions and open questions

1. DST domains mirror SRC domains (section 1 decision); destination field
   names, natural keys and the `202` + webhook model are the proposed
   contract for Marcus Wei to confirm against FinSight 4.2's real
   ingestion API. Nothing here is presented as a brief-stated fact.
2. Proposed values needing confirmation: 120 req/min destination limit,
   1000-record batch maximum, 72 h idempotency retention, access/refresh
   token lifetimes, webhook retry schedule and 100-entry rejection cap.
3. Real FinSight host, OAuth endpoints, tenant registration and webhook
   secret provisioning are unknown; YAML hosts are placeholders fixed in
   the Day 12 runbook.
4. Whether FinSight offers a batch-status read endpoint as a webhook
   backstop is not stated in the brief; none is specified here (it would
   be a 13th destination operation). D5 reconciliation covers the gap
   until confirmed.
5. Source-side open questions (Azure AD tenant, SAP authorisation objects,
   FEBKO/FEBEP and ANLP field verification, bank feed format) remain as
   recorded in `docs/API_Source_Endpoints_v1.md` section 8.

## 11. What D2 hands to later deliverables

- D3 (Days 6-7): source record fields and destination record fields per
  domain are now both fixed; mappings connect them field by field.
  Structure begun in `mappings/MAP_Specification_Structure_v1.md`.
- D4 (Day 8): `retryable` flags, error codes and webhook retry schedule
  are the inputs to the retry/circuit-breaker/DLQ design.
- D5 (Day 9): `batch_id`, `source_run_id`, `lineage_ref` and webhook
  accepted/rejected counts are the reconciliation anchors.
