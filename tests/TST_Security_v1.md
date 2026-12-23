# Security Test Scenarios v1

Day 11, Dec 23, 2026. Part of D7 Integration Testing Plan
(`docs/D7_Integration_Testing_Plan_v1.md`). Brief minimum 3 (TST-SEC-001..003); TST-SEC-004 is an extra scenario beyond the minimum.

Standardised scenario format (proposed field list, see D7 section 2:
the plan records Appendix G categories and IDs, not its field list):
Objective, Preconditions, Test data, Steps, Expected result,
Pass/fail criteria, Traceability. Values the brief does not state
are labelled proposed.

## TST-SEC-001 — OAuth scope enforcement and invalid token rejection

- **Objective:** Prove least-scope tokens cannot call other domains and invalid/expired tokens are rejected.
- **Preconditions:** Tokens issued per domain scope finsight.ingest.*; one expired, one forged (test only).
- **Test data:** TD-01 payloads
- **Steps:**
  1. Call DST-002 with GL-scope token
  2. call DST-001 with expired then invalid token.
- **Expected result:** 403 INSUFFICIENT_SCOPE for wrong scope; 401 for expired/invalid; one refresh path only for legitimate expiry.
- **Pass/fail criteria:** No record loaded in any negative case; attempts logged without payload; ERR-LOAD-004 raised.
- **Traceability:** D2,D4; DST-001/002; ERR-LOAD-004; NFR-16,NFR-18

## TST-SEC-002 — Tenant isolation and SAP least-privilege user

- **Objective:** Prove tenant-locked/cross-tenant access fails and SAP integration user cannot read beyond its domain.
- **Preconditions:** Second test tenant and per-domain SAP users provisioned (proposed test setup).
- **Test data:** TD-01, TD-02
- **Steps:**
  1. Attempt cross-tenant load
  2. attempt AP extraction with GL SAP user
  3. check 403 TENANT_LOCKED handling.
- **Expected result:** All cross-boundary attempts denied; flow stops and escalates rather than retrying.
- **Pass/fail criteria:** Zero cross-tenant or cross-domain data movement; denials auditable by correlation_id.
- **Traceability:** D2,D4; ERR-LOAD-004,ERR-EXT-004; NFR-15,NFR-18

## TST-SEC-003 — Encryption, secret rotation, log redaction and residency

- **Objective:** Prove TLS 1.2+, KMS at rest, rotation without downtime, logs carry no payloads/secrets, data stays in India.
- **Preconditions:** Test certs/secrets rotatable; ELK ingest validation on (D6).
- **Test data:** TD-10 GST invoices
- **Steps:**
  1. Load invoices
  2. rotate secret/cert
  3. inspect logs, storage config and region placement.
- **Expected result:** Load continues after rotation; 12 mandatory log fields present, no amounts/GST/secrets; stores in AWS Mumbai/Pune only.
- **Pass/fail criteria:** Log scan finds zero payload/secret strings; ERR-SYS-001 path verified by bad-cert negative check; residency evidence recorded.
- **Traceability:** D6; ERR-SYS-001; NFR-15,NFR-17; MON logging standard

## TST-SEC-004 — Webhook signature, replay and audit lineage tamper check

- **Objective:** Prove forged/replayed webhooks rejected and lineage gaps raise P1 (ERR-RECON-003).
- **Preconditions:** Webhook secret set; one loaded record with lineage link removed in test copy (proposed).
- **Test data:** TD-01 webhook + lineage
- **Steps:**
  1. Send valid, replayed and forged webhooks
  2. run lineage audit on tampered copy.
- **Expected result:** Valid processed once; replay/forgery rejected; lineage gap raises ERR-RECON-003 P1 to Internal Audit.
- **Pass/fail criteria:** No double processing; tamper detected, affected record identified by SAP document number.
- **Traceability:** D2,D4,D5,D6; ERR-RECON-003; NFR-13,NFR-16
