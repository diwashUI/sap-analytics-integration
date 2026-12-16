# Source API Specification — SAP S/4HANA Extraction Endpoints (SRC-001..012)

Version 1.0 · Day 4, Dec 16, 2026 · Part of deliverable D2 (completed Day 5 with the
FinSight destination endpoints). Machine-readable contract:
`api-specs/API_SAP_Source_v1.yaml` (OpenAPI 3.0.3). Manual test collection:
`api-specs/API_SAP_Source_Postman_v1.json`.

## 1. What these endpoints are (design decision, labelled)

SAP S/4HANA does not expose these exact REST paths. SRC-001..012 are the **internal
extraction API of the SAP Connector** (hosted in the Scheduler container, D1 §5): one
normalised REST contract per source domain, behind which the connector runs the real
SAP mechanism for that domain (ODP delta via CDS view, OData via SAP Gateway, RFC/BAPI,
or IDoc/file trigger). The Transformation Engine consumes only this contract, so SAP-side
mechanism changes never leak into mapping logic (D3). All endpoints are read-only `GET`;
nothing in this API writes to SAP.

Consequences honoured from the brief constraints (D1 C1-C8): ODP delta at most once per
30 minutes per provider, maximum 50 concurrent RFC connections, no heavy extraction
01:00-04:30 IST (RGGBS000 batch), SAP maintenance 2nd/4th Saturday 22:00-06:00 IST,
integration traffic within 25% of the 450 Mbps MPLS link in business hours, data stays
in India, audit lineage by `correlation_id`, GST breakdown preserved in payloads.

## 2. Endpoint catalogue

| ID | Endpoint | Extraction mechanism | Cadence | RFC bulkhead |
|---|---|---|---|---|
| SRC-001 | `GET /v1/source/general-ledger-entries` | ODP delta, custom CDS view on ACDOCA (+BKPF/BSEG detail) | Delta 30 min | 10 |
| SRC-002 | `GET /v1/source/accounts-payable-items` | ODP delta on BSIK open items; LFA1/LFC1 master delta | Delta 30 min | 5 |
| SRC-003 | `GET /v1/source/accounts-receivable-items` | ODP delta on BSID open items; KNA1/KNC1 master delta | Delta 30 min | 5 |
| SRC-004 | `GET /v1/source/cost-centre-postings` | ODP delta COSP/COSS; CSKS/CSKT masters; SETNODE/SETLEAF hierarchy | Hourly; hierarchy daily | 3 |
| SRC-005 | `GET /v1/source/profit-centre-postings` | ODP delta (ACDOCA by PRCTR); CEPC/CEPCT masters; hierarchy sets | Hourly; hierarchy daily | 2 |
| SRC-006 | `GET /v1/source/material-ledger-entries` | ODP delta, CDS view on ACDOCA material-ledger postings + MBEW | Hourly | 4 |
| SRC-007 | `GET /v1/source/purchase-orders` | ODP delta EKKO/EKPO/EKET (OData fallback via Gateway) | Delta 30 min | 4 |
| SRC-008 | `GET /v1/source/sales-orders` | ODP delta VBAK/VBAP/VBEP (OData fallback via Gateway) | Delta 30 min | 4 |
| SRC-009 | `GET /v1/source/fixed-assets` | ODP delta ANLA/ANLZ/ANLP | Daily, post-batch | 2 |
| SRC-010 | `GET /v1/source/bank-statement-lines` | IDoc/file-triggered load into FEBKO/FEBEP, then read | On arrival + daily sweep | 2 |
| SRC-011 | `GET /v1/source/budget-actuals` | ODP delta COSP/COSS plan vs actual | Daily; budget on change | 2 |
| SRC-012 | `GET /v1/source/inventory-positions` | ODP delta MBEW/MARD | Hourly | 4 |

Bulkheads sum to 47 of the 50 permitted RFC connections; 3 stay reserved for
reconciliation spot-checks and manual investigation so extraction can never block SAP
dialog users (constraint C2). Bulkhead sizes are proposed design values, weighted by
domain volume (GL heaviest), to be tuned with Priya Deshmukh (SAP Basis) in load testing.
Cross-domain reference data (TCURR exchange rates, hierarchy sets) rides with the owning
domain endpoint; it gets no SRC ID of its own in the brief.

Extraction order per cycle (Day 1 finding): masters, then hierarchies, then
transactions, then reconciliation, so referential checks never reject valid postings
for missing master data.

## 3. Authentication and authorisation

- Machine-to-machine OAuth 2.0 **client credentials** (NFR-16), tokens issued by Azure
  AD (the landscape identity provider); human access is out of scope for this API.
- One scope per domain, e.g. `sap.extract.general-ledger`, so a compromised consumer
  credential exposes one domain, not twelve. Missing scope returns 403
  `INSUFFICIENT_SCOPE`.
- On the SAP side the connector runs under a dedicated technical user per company code
  (MC01/MC02/MC03); its SAP authorisation objects are an open question for SAP Basis
  (see §8) and are deliberately not invented here.
- Every request carries `X-Correlation-Id` (UUID); if absent the connector generates
  one and echoes it. It is the lineage key from SAP document to FinSight record (C7).

## 4. Pagination

Cursor pagination (brief Part A2.1), never offset: delta result sets change under the
reader, and offsets would skip or repeat rows.

- `limit`: page size, default 500, maximum 2000 (proposed values; page payload at
  2000 GL lines stays well inside the MPLS budget, D1 §7).
- `cursor`: opaque token from the previous page's `pagination.next_cursor`; absent on
  the first page. Cursors are bound to the extraction run and expire with it (24 h,
  proposed), after which the caller restarts from its last committed delta token.
- Response envelope: `data[]`, `pagination {next_cursor, has_more, page_size}`,
  `extraction {run_id, extracted_at, mode, next_delta_token, watermark}`.

## 5. Delta extraction semantics

- `mode=delta` (default): requires `delta_token` from the previous run, except the
  bootstrap call, which omits it and receives the first token. The connector translates
  the token into the ODP delta pointer; callers never see SAP-internal pointers.
- `mode=full`: initial load and catch-up only; requires `date_from`/`date_to`
  (maximum 31-day window per call, proposed) and is rejected with 503 `BATCH_WINDOW`
  during 01:00-04:30 IST and SAP maintenance windows. Delta calls continue in the
  batch window but are throttled to the lowest bulkhead share (assumption, §8).
- A new delta run for a provider inside its 30-minute ODP restriction returns 409
  `EXTRACTION_TOO_FREQUENT` with `Retry-After`; paging through an existing run is not
  a new extraction and is never throttled this way.
- Tokens are committed by the caller only after the full run is loaded downstream
  (at-least-once delivery; duplicates are absorbed by idempotent load, D4/D5).
- `company_code` (MC01/MC02/MC03) filters every endpoint; omitted means all three,
  extracted as separate per-company-code subscriptions behind one response stream.

## 6. Rate limiting

- API request rate: 60 requests/minute per client per endpoint (proposed), reported on
  every response via `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.
- Exceeding it returns 429 `RATE_LIMITED` with `Retry-After` seconds. The binding
  limits in practice are the SAP-side ones (30-minute ODP cadence, RFC bulkheads),
  not the HTTP rate; the HTTP limit exists to protect the connector itself.
- Timeouts: 5 s to first byte for a page, 30 s for a full-mode window open
  (brief Part A2.3); expiry returns 504 `GATEWAY_TIMEOUT` and is retryable.

## 7. Error schema

One error shape for all twelve endpoints (RFC 7807 style plus machine fields):
`code`, `message`, `correlation_id`, `retryable`, `details[]` (field-level, for 400/422).
Codes: 400 `INVALID_REQUEST` / `INVALID_DATE_FORMAT`, 401 `TOKEN_EXPIRED` /
`INVALID_TOKEN`, 403 `INSUFFICIENT_SCOPE`, 404 `RESOURCE_NOT_FOUND`, 409
`EXTRACTION_TOO_FREQUENT` / `DELTA_TOKEN_EXPIRED`, 422 `BUSINESS_RULE_VIOLATION`,
429 `RATE_LIMITED`, 500 `INTERNAL_ERROR`, 503 `SERVICE_UNAVAILABLE` / `BATCH_WINDOW`,
504 `GATEWAY_TIMEOUT`. Retry/backoff policy per code is specified in D4 (Day 8);
`retryable` here is the contract D4 builds on. Amounts are decimal strings, never JSON
numbers, so paise-level precision survives every hop; dates are ISO 8601.

## 8. Assumptions and open questions

1. Connector-normalised REST contract (above) vs exposing native SAP OData services:
   chosen for one pagination/delta/error model; confirm with Marcus Wei on Day 5.
2. Azure AD tenant and app registration details unknown; token URL in the YAML is a
   placeholder. SAP technical-user authorisation objects: Priya Deshmukh to confirm.
3. Proposed values needing stakeholder confirmation: page sizes, 60 req/min, bulkhead
   split, cursor/token lifetimes, 31-day full-mode window, delta behaviour inside the
   batch window.
4. Appendix A field names for FEBKO/FEBEP and ANLP look garbled in the brief PDF
   (plan open question 5); SRC-009/SRC-010 fields below use standard SAP naming and
   must be verified against the live system before build.
5. Whether bank statements arrive as MT940 files or IDoc FINSTA is not stated in the
   brief; SRC-010 is specified mechanism-agnostic (read after load) until confirmed.
