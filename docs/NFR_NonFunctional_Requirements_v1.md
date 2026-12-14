# Non-Functional Requirements — Draft Begun Day 2

**Status:** DRAFT, begun Dec 14, 2026 (Day 2). Finalised inside D1 on Day 3
with the risk register. Targets marked **[brief]** come from the project
brief; targets marked **[proposed]** are FDE proposals needing stakeholder
confirmation (owner named). Nothing here invents a brief fact.

## 1. Freshness and performance

| ID | Requirement | Target | Source / verify by |
|---|---|---|---|
| NFR-01 | Data freshness, SAP posting to FinSight visibility | <=4 hours worst case (from 24-hour batch today); typical ODP cycle 30 min + pipeline minutes | [brief] CFO template 24h to 4h; dashboard alert >2h yellow, >4h red (D6) |
| NFR-02 | Extraction cadence | ODP delta at most once per 30 min per provider, 12 domains | [brief] SAP Basis restriction; Scheduler calendar audit |
| NFR-03 | SAP protection | Max 50 concurrent RFC connections; zero dialog-user blocking attributable to integration | [brief]; governor metrics MON panels |
| NFR-04 | Batch window | No heavy extraction 01:00-04:30 IST (RGGBS000) | [brief]; Scheduler calendar guard log |
| NFR-05 | Network budget | Integration <=25% of 450 Mbps MPLS (112.5 Mbps) in business hours | [brief]; governor shaping + link utilisation panel |
| NFR-06 | Throughput headroom | Design for ~2.1M transactions/month today with 3x burst headroom for month-end close catch-up | [brief] volume; [proposed] 3x factor, confirm with Rajesh Venkataraman |
| NFR-07 | API latency | Webhook ack and admin API p95 < 2 s; load calls timeout 5 s API / 30 s batch | [brief] timeouts; [proposed] p95, confirm with Marcus Wei |

## 2. Availability and resilience

| ID | Requirement | Target | Source / verify by |
|---|---|---|---|
| NFR-08 | Bridge availability | 99.9% monthly excluding declared SAP/FinSight maintenance windows | [proposed], confirm with Rajesh Venkataraman |
| NFR-09 | No data loss on outage | Kafka retention 7 days raw / 30 days DLQ; checkpoints resume extraction without duplicates (idempotent load) | Design, D4; failure tests TST-FLR (D7) |
| NFR-10 | RTO / RPO | RPO 0 for acknowledged records; RTO 4 hours for full-region Mumbai incident (no cross-region failover, residency) | [proposed], confirm with CFO/IT; see deployment doc |
| NFR-11 | Maintenance tolerance | SAP 2nd/4th Sat 22:00-06:00 and FinSight 1st Sun 02:00-06:00 IST absorbed by buffering, no manual restart | [brief] windows; calendar guard tests |

## 3. Data quality and audit

| ID | Requirement | Target | Source / verify by |
|---|---|---|---|
| NFR-12 | Completeness / Accuracy / Consistency / Timeliness / Validity / Uniqueness | >99.5% / >99.9% / 100% / >98% / >99% / 100% | [brief] Part A4 DAMA targets; reconciliation D5 |
| NFR-13 | Audit lineage | Every FinSight record traceable to SAP document number via `correlation_id`; lineage retained with the record | [brief]; Internal Audit sampling (Dr. Sanjay Kulkarni) |
| NFR-14 | GST integrity | CGST/SGST/IGST breakdown preserved exactly in every amount transformation | [brief]; mapping rules D3 + accuracy reconciliation |

## 4. Security and compliance

| ID | Requirement | Target | Source / verify by |
|---|---|---|---|
| NFR-15 | Data residency | All financial data processed and stored in India only (AWS Mumbai / Pune DC); SaaS touchpoints carry no payloads | [brief] RBI localisation; architecture review |
| NFR-16 | Authentication | OAuth 2.0 client credentials (machine, scoped), OIDC via Azure AD (human), token refresh without downtime | [brief] D2 scope; security tests TST-SEC (D7) |
| NFR-17 | Encryption | TLS 1.2+ in transit, KMS at rest (MSK, RDS, S3), secrets in Secrets Manager, rotation supported | [proposed] standard, confirm with Client IT |
| NFR-18 | SAP authorisations | Least-privilege integration user per domain; no direct table access | [proposed], confirm with Priya Deshmukh (Day 13 handoff) |

## 5. Operability

| ID | Requirement | Target | Source / verify by |
|---|---|---|---|
| NFR-19 | Observability | 12 dashboard panels MON-001..012, 15+ alerts P1-P4, structured JSON logs with `correlation_id` | [brief] D6; dashboard review |
| NFR-20 | Deployability | Blue/green deploy, rollback <15 min, no deploys in batch/maintenance windows | [brief] rollback bar; runbook D8 |
| NFR-21 | Supportability | Exception-based human intervention: operators touch only reconciliation breaks and DLQ items, not the happy path | Design; D5 exception queue |

## Open confirmations for Day 3

1. NFR-06 burst factor and NFR-08 availability target (Rajesh Venkataraman).
2. NFR-07 latency and FinSight rate limits (Marcus Wei) — also fixes D2 limits.
3. NFR-10 RTO acceptance given India-only residency (Ananya Krishnan).
4. NFR-17/18 security standards and SAP authorisation objects (Priya Deshmukh).
