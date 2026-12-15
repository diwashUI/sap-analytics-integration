# Risk Register — Integration Bridge (SAP S/4HANA to FinSight)

Version 1.0 · Day 3, Dec 15, 2026 · Part of deliverable D1
(`D1_Integration_Architecture_v1.md`).

Scoring: Likelihood (L) and Impact (I) each 1–5, Score = L × I.
15–25 red, 8–12 amber, 1–6 green. Residual score assumes the mitigation is
implemented as designed. Owners are the brief's stakeholder personas;
"open" items are questions the brief does not answer, recorded here rather
than assumed away.

| ID | Risk (cause → event → impact) | L | I | Score | Mitigation in design | Contingency | Owner | Residual |
|---|---|---|---|---|---|---|---|---|
| RSK-01 | Extraction load exceeds the 50 concurrent RFC cap → SAP dialog users blocked at plants → production and trust damage | 3 | 5 | 15 | Scheduler concurrency governor (shared token bucket, per-domain bulkheads), ODP delta first, circuit breaker on SAP side, RFC usage panel + alert (D6) | Kill switch pauses extraction per domain; dialog users recover first, catch-up delta after | Priya Deshmukh (SAP Basis) | 5 |
| RSK-02 | No ODP delta provider exists for a domain (e.g. ACDOCA) or package limits bite → fallback extraction is heavier → freshness promise slips | 3 | 4 | 12 | Per-domain method fixed in D2 (Day 4): ODP/CDS, OData, RFC/BAPI or IDoc; custom Z_* CDS views via CAB; open question to Basis recorded in D1 | Hourly batch for that domain with CFO-visible freshness exception until provider is built | Priya Deshmukh | 6 |
| RSK-03 | Nightly batch RGGBS000 overruns past 04:30 IST → morning delta backlog → stale dashboards at business start | 3 | 3 | 9 | Calendar guard holds jobs (not fails them) 01:00–04:30; catch-up plan drains backlog inside governor limits; freshness alerts >2h/>4h | Prioritised catch-up order GL/AP/AR first; CFO comms template in D9 | Rajesh Venkataraman (VP IT) | 4 |
| RSK-04 | Month-end close volume surge (~2.1M txn/month baseline, close spike unquantified in brief) → MPLS 25% budget (112.5 Mbps) saturated → other plant traffic hurt | 4 | 4 | 16 | Delta-only transfer, compression, governor rate shaping + QoS, bulk catch-up off-hours, 3x burst headroom proposed (NFR-06, to confirm) | Shed low-priority domains (inventory, fixed assets) to daily; GL/AP/AR fast lane only | Rajesh Venkataraman | 8 |
| RSK-05 | GST mapping error (CGST/SGST/IGST split lost or swapped) → FinSight tax analytics wrong → compliance exposure | 2 | 5 | 10 | GST fields mandatory mapping outputs (D3), validation on load, accuracy reconciliation compares GST totals (D5), 422 dead-letters instead of loading bad tax data | Replay corrected records from DLQ; restate affected period reports with audit note | Dr. Sanjay Kulkarni (Internal Audit) | 5 |
| RSK-06 | Master data arrives after transactions (vendor/customer/cost centre) → referential-integrity breaks → valid postings stuck in exception queue | 4 | 3 | 12 | Extraction order masters → hierarchies → transactions → reconciliation; hierarchy daily sync; consistency dimension in D5 | Exception queue holds, auto-releases when master lands; no manual re-keying | Fatima Al-Hassan (Operations) | 6 |
| RSK-07 | FinSight rate limits / max payload unknown (brief does not state them) → 429 storms or oversized loads at go-live | 4 | 3 | 12 | Open question to Marcus Wei recorded Day 1; claim-check to S3 above size threshold; loader honours Retry-After; limits fixed in D2 (Day 5) before build | Lower loader concurrency per domain; split batches; freshness degrades gracefully, no data loss | Marcus Wei (Platform Eng.) | 6 |
| RSK-08 | OAuth token expiry or scope misconfiguration (401/403) → loads halt silently → freshness breach | 3 | 4 | 12 | Token refresh ahead of expiry, scoped client credentials, 401 retry once after refresh then alert, secrets in Secrets Manager with rotation (NFR-16/17) | Manual credential rotation runbook (D8); Kafka buffers meanwhile | Marcus Wei | 4 |
| RSK-09 | Duplicate FinSight records from retries/redelivery → double-counted analytics → CFO decisions on wrong numbers | 3 | 5 | 15 | Idempotency-Key per record, 409 treated as success, offset commit only after load/DLQ, uniqueness target 100% (NFR-12) | Reconciliation accuracy break triggers dedupe report; source of duplicate traced by correlation_id | Dr. Sanjay Kulkarni | 5 |
| RSK-10 | Financial data leaks outside India via SaaS/logs/support → RBI localisation breach | 2 | 5 | 10 | All processing/storage AWS Mumbai + Pune DC; PagerDuty/GitHub carry no payloads; logs structured without amounts in alert path; residency review gate in D8 | Incident process: revoke, purge, disclose per client policy (policy itself is an open question) | Rajesh Venkataraman | 5 |
| RSK-11 | Audit lineage gap (record loaded without SAP doc link) → Internal Audit cannot sign off → go-live blocked | 2 | 5 | 10 | Lineage written in same transaction as idempotency key; wire-tap capture; reconciliation traces breaks to doc numbers | Backfill lineage from Kafka raw retention (7 days) / DLQ archive; gap report to Audit | Dr. Sanjay Kulkarni | 4 |
| RSK-12 | SAP and FinSight maintenance windows overlap a close period → multi-hour sync pause → close reporting delayed | 2 | 4 | 8 | Calendar guards both windows (SAP 2nd/4th Sat 22:00–06:00, FinSight 1st Sun 02:00–06:00 IST); Kafka buffering; alerts silenced, not paging | Pre-close freeze checklist in D8; manual priority sync after window | Ananya Krishnan (CFO) | 4 |
| RSK-13 | Currency rates stale or missing in TCURR for a posting date → wrong converted amounts | 3 | 3 | 9 | TCURR daily + on-demand refresh; mapping rule (D3) defines rate date logic; validation dead-letters missing-rate records instead of guessing | Replay after rate maintenance in SAP; accuracy reconciliation confirms | Fatima Al-Hassan | 4 |
| RSK-14 | Hierarchy restructure (cost/profit centre) mid-period → flattened reporting tree wrong for the period | 3 | 3 | 9 | Daily hierarchy sync with effective dating (SETNODE/SETLEAF); hierarchy version stamped on loaded records (D3) | Re-flatten and replay affected period; variance report for Operations | Fatima Al-Hassan | 6 |
| RSK-15 | Custom CDS view transport delayed by CAB/change freeze → extraction design cannot go live as planned | 3 | 4 | 12 | Assumption recorded Day 1; D9 handoff lists SAP changes early (Day 13) for CAB scheduling; OData fallback per domain in D2 | Phase go-live by domain: OData/RFC domains first, CDS domains when transport lands | Priya Deshmukh | 6 |

## Top risks for the CFO summary (D9, Day 13)

1. **RSK-04** month-end surge vs the 25% MPLS budget (score 16, residual 8).
2. **RSK-01** SAP dialog-user protection / 50 RFC cap (15 → 5).
3. **RSK-09** duplicate analytics records (15 → 5).

## Review cadence

Re-score at D4 (error framework, Day 8), D5 (reconciliation, Day 9) and
D8 (deployment runbook, Day 12). Risks whose mitigation is an open
question (RSK-02, RSK-07, RSK-10 policy, RSK-15) stay amber until the
named owner answers; the questions are listed in D1 §12.
