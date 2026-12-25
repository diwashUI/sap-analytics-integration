# Platform Engineering Design Review: Integration Bridge

**To:** Marcus Wei, Zetheta Platform Engineer
**From:** Forward Deployed Engineer, Integration Bridge project
**Date:** 25 December 2026 · Version 1.0 · Deliverable D9, document 3 of 3
**Companion documents:** D2 API specification with both OpenAPI contracts
(`api-specs/API_SAP_Source_v1.yaml`, `api-specs/API_FinSight_Destination_v1.yaml`),
Postman collections for both sides, and the Spectral lint report (zero
errors, zero warnings). This review states the contract decisions that need
platform agreement, the load we will place on FinSight, and the limitations
we already know about.

## 1. Contract shape and the one decision to ratify

The Bridge consumes 12 SAP source endpoints (SRC-001 to SRC-012) and loads
12 FinSight destination endpoints (DST-001 to DST-012). The brief does not
enumerate destination domain names, so D2 records the decision to mirror the
12 source domains: general ledger, accounts payable, accounts receivable,
cost centre, profit centre, material ledger, purchase orders, sales orders,
fixed assets, bank statements, budget versus actual, and inventory. Please
ratify or correct that mirroring; every mapping in D3 targets it.

Conventions on both contracts: resource-oriented URLs (nouns, not verbs),
correct HTTP methods and status codes, cursor pagination for large result
sets, URL path versioning for major versions only, `Idempotency-Key` header
on every POST, and `X-RateLimit-*` headers on responses so the loader can
pace itself instead of discovering limits by failing. Timeouts are 5 seconds
for API calls and 30 seconds for batch operations, with a retry budget so a
sick dependency is not hammered (D4).

Field-level detail lives in the OpenAPI YAML, not in this prose. Two mapping
facts platform should know: 56 field mappings are specified across the 10
counted domains (68 documented including budget/actual and inventory), each
with transformation rule, validation and error handling; and a small number
of source fields have no destination field and are listed in a derived-output
register in D3 rather than being silently dropped or forced into a wrong
field. If FinSight can accept any of those fields natively, the register is
the place to agree it.

## 2. Authentication flow

OAuth 2.0 client credentials, one client for the Bridge, with 12 per-domain
scopes so a credential leak or misconfiguration is contained to the domains
it can write. Tokens are refreshed ahead of expiry, not after a failure.
Behaviour on auth errors is fixed in D4: a 401 `TOKEN_EXPIRED` triggers one
refresh and one retry, then an alert; a 401 `INVALID_TOKEN` or 403
`INSUFFICIENT_SCOPE` is permanent until a human fixes configuration, and
must never retry-loop; a 403 `TENANT_LOCKED` halts loading and pages,
because continuing against a locked tenant helps nobody. Secrets live in a
secrets manager with rotation; no credential appears in code, logs or alert
text. Webhook callbacks from FinSight are signature-verified before
processing (TST-SEC-004).

What we need from platform: scope names as you want them issued, token
lifetime, whether refresh tokens are issued for client credentials in
FinSight 4.2 or re-issuance is the expected path, and the webhook signing
scheme (algorithm, header name, replay window).

## 3. Throughput and load profile

Meridian produces about 2.1 million SAP transactions per month across seven
plants, which averages under one transaction per second. Averages are not
the design point. Load arrives in 30-minute delta cycles (the SAP ODP
restriction), with concentration after the nightly batch window
(01:00 to 04:30 IST, no extraction), after maintenance windows, and at
month-end close, whose peak the brief does not quantify.

Loader behaviour platform can rely on:

- Per-domain bulkheads and concurrency caps, so one domain's backlog cannot
  consume the whole loader or the whole rate-limit budget.
- Delta-only transfer with compression; bulk catch-up is rate-shaped to
  stay inside 112.5 Mbps (25% of the shared 450 Mbps MPLS link) in business
  hours, with heavier catch-up deferred off-hours.
- Claim-check pattern for oversized payloads: above an agreed size
  threshold, the payload goes to object storage in AWS Mumbai and the API
  call carries a reference, instead of one giant request.
- Backoff with jitter on 429 and 5xx, honouring `Retry-After`, inside a
  retry budget, with a per-domain circuit breaker (Closed, Open, Half-Open)
  so a FinSight outage buffers in Kafka instead of generating a retry storm.
- Idempotent loads throughout: a retried or redelivered record carries the
  same `Idempotency-Key`, and a 409 `DUPLICATE_ENTRY` is treated as success,
  not an error. Offset commit happens only after load or dead-lettering.

D7 tests this profile explicitly: freshness inside 4 hours (TST-NFR-001),
throughput at a proposed 3x burst (TST-NFR-002), the 50 RFC cap on the SAP
side (TST-NFR-003), the MPLS budget (TST-NFR-004), and failure injection for
503/504, 429 and token expiry (TST-FLR-001, TST-FLR-005).

What we need from platform, because the brief does not state it (RSK-07):
FinSight rate limits per endpoint and per tenant, maximum payload size,
maximum batch size if batch load endpoints exist, and whether limits are
shared across domains or per domain. Until those numbers exist, loader
concurrency defaults are proposals, and a 429 storm at go-live remains a
named risk with a mitigation (lower concurrency, split batches, graceful
freshness degradation, no data loss), not a surprise.

## 4. Error contract

All 16 FinSight error codes from brief Appendix B are classified in D4 as
transient, permanent, data quality or system, each with a default action:
400 validation errors dead-letter the record with the reason attached; 404
`RESOURCE_NOT_FOUND` and 422 referential-integrity failures hold the record
in an exception queue until the missing master data lands, then auto-release
without manual re-keying; 422 `BUSINESS_RULE_VIOLATION` dead-letters for
human review; 409 `CONCURRENT_MODIFICATION` re-reads and retries once with
the current version. The internal registry (ERR-EXT, ERR-MAP, ERR-LOAD,
ERR-RECON, ERR-SYS, 20 codes) gives every failure a stable code that appears
in logs, alerts and reconciliation reports, so platform and client are
arguing about the same identifier.

One request: error responses should carry a machine-readable code plus the
correlation ID we sent, in a stable envelope. If the current envelope
differs from the schema in the destination OpenAPI spec, tell us now and we
will align the spec; discovering it in staging costs a test cycle.

## 5. Known limitations, stated before you find them

1. **Freshness floor.** The 30-minute ODP restriction means this is
   near-real-time, not real-time. Worst case 4 hours, typical about an hour
   for ledger, payables and receivables. No contract change on your side
   moves that floor; only SAP-side change data capture would.
2. **Single region.** All processing is AWS Mumbai for RBI localisation.
   There is no cross-region failover in this design; a full-region event
   has a 4-hour recovery objective with zero loss of acknowledged records,
   and unacknowledged data remains safe in SAP and Kafka.
3. **Destination mirroring is an assumption** until you ratify it
   (section 1). If FinSight's real domain model differs, D2 and D3 change,
   not just this document.
4. **Rate limits and payload caps are unconfirmed** (section 3). Loader
   defaults are sized to be polite, which may mean freshness headroom is
   left unused until real limits are known.
5. **No live system has been touched.** Contracts are lint-clean and
   internally consistent, mappings are verified against the schemas, and
   the 32-scenario test plan is executable, but nothing has run against a
   real FinSight tenant or a real SAP system. Staging is where contract
   assumptions meet reality, and D7 is ordered so the riskiest ones
   (auth, rate limits, error envelope) are tested first.
6. **Master-data ordering.** Transactions can arrive before the vendor,
   customer or cost centre they reference. The design holds and
   auto-releases them, but a long master-data delay will show up as
   exception-queue age on MON-005, and Operations will ask why. That is
   correct behaviour, and it is better agreed now than explained later.

## 6. Observability and versioning expectations

Every load request carries a correlation ID that also appears in Bridge
logs (12 mandatory JSON fields, D6), in reconciliation reports and in any
dead-letter entry, so a single identifier joins the client, Bridge and
platform views of the same record. If FinSight can echo that ID in
responses, webhooks and its own logs, incident triage becomes a lookup
instead of a meeting. Freshness is measured end to end (SAP posting time to
FinSight visibility) on MON-001 and MON-009, with yellow above 2 hours
stale and red above 4 hours; platform-side latency inside that budget is
visible separately so neither side has to guess where time went.

Versioning follows the contract rules in D2: additive changes (new optional
fields, new endpoints) ship without a version bump and the Bridge tolerates
unknown fields; breaking changes (removed or renamed fields, changed
semantics, tightened validation) require a new major path version and a
deprecation window agreed with client IT, because the Bridge is deployed on
a client change calendar with SAP maintenance windows, not on platform's
release train. Schema changes to GST, currency or fiscal-period fields are
treated as breaking by definition, however small they look, because D3
mappings and D5 reconciliation compare those values exactly. A contract
change log entry per release, even a one-liner, would prevent the most
expensive class of integration incident: the silent semantic change.

## 7. Decisions requested from platform

1. Ratify or correct the 12 destination domains mirroring the source domains.
2. Confirm OAuth scope names, token lifetime and refresh behaviour.
3. Confirm rate limits, payload and batch size caps (RSK-07).
4. Confirm webhook signing scheme and replay window.
5. Confirm the error envelope, including correlation ID echo.
6. Confirm a staging tenant and test-data approach for the D7 scenarios,
   including permission to run failure-injection tests against it.

With those six answers, the contract stops being a proposal and becomes
buildable without guesswork. Without them, the design still degrades safely,
but go-live carries avoidable risk that neither side needs.
