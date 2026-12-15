# D1 — Integration Architecture Document

**Project:** Zetheta Project 1B, Custom API Integration Between Client's ERP
and Financial Analytics Platform ("Integration Bridge: The ERP-Analytics
Connector" — Bridge the Gap. Sync the Data. Power the Insight.)
**Client (fictional):** Meridian Manufacturing Ltd. · **Author:** Diwash
Shrestha, Forward Deployed Engineer · **Version:** 1.0, first complete
draft, Day 3, Dec 15, 2026.

This document compiles the Day 1 discovery and Day 2 architecture work
with the Day 3 data-flow diagrams, sequence diagrams and risk register
into the complete D1 draft. Working documents remain the detailed record
and are linked per section. Facts from the brief are stated plainly;
design decisions and assumptions are labelled; anything the brief does not
answer is an open question in §12, never silently invented.

| Section | Content | Detailed record |
|---|---|---|
| 1–2 | Problem, objectives, scope, constraints | `REQ_Initial_Requirements_v1.md` |
| 3–5 | Principles, C4 architecture, containers/components | `ARCH_Container_Architecture_v1.md`, `ARCH_Component_Interfaces_v1.md` |
| 6–7 | Data flows and sequence flows | `diagrams/DGM_DFD_*`, `diagrams/DGM_Seq_*` |
| 8 | Network and deployment architecture | `ARCH_Network_Deployment_v1.md` |
| 9 | Technology stack justification | `ARCH_TechStack_Justification_v1.md` |
| 10 | Non-functional requirements | `NFR_NonFunctional_Requirements_v1.md` |
| 11 | Risk register | `RISK_Risk_Register_v1.md` |

## 1. Problem and objectives

Meridian Manufacturing Ltd. (INR 2,400 crore revenue, 7 plants across
Maharashtra, Gujarat and Tamil Nadu, company codes MC01/MC02/MC03,
~2.1M SAP transactions/month) runs SAP S/4HANA 2023 FPS02 as its core ERP,
but financial data reaches the Zetheta FinSight 4.2 analytics platform in
batch mode with a **24-hour delay**. The CFO cannot see plant-level
performance, receivables exposure or cost variance until the next day.

Objectives: (1) freshness from 24 hours to **4 hours worst case** for all
12 in-scope domains (83% improvement; GL/AP/AR within 1 hour in business
hours); (2) automated, exception-based reconciliation replacing manual
effort, with complete audit lineage; (3) a view each stakeholder trusts —
CFO Ananya Krishnan (KPIs, ROI), VP IT Rajesh Venkataraman (stability,
SLA), SAP Basis Priya Deshmukh (no production impact), Platform Engineer
Marcus Wei (stable API contracts), Head of Internal Audit Dr. Sanjay
Kulkarni (controls, lineage), Operations Director Fatima Al-Hassan (cost
allocation accuracy); (4) graceful failure: no data loss, no duplicate
analytics records, automatic recovery from transient faults.

## 2. Scope and constraints

In scope: 12 source domains SRC-001..012 (General Ledger, Accounts
Payable, Accounts Receivable, Cost Centre, Profit Centre, Material
Ledger, Purchase Orders, Sales Orders, Fixed Assets, Bank Statements,
Budget/Actual, Inventory) to 12 FinSight destination endpoints
DST-001..012, across MC01/MC02/MC03 and plants PL01–PL07. Source tables,
proposed extraction method and frequency per domain are in
`DIS_Source_Data_Domains_v1.md`; the landscape (Salesforce CRM, Siemens
Opcenter MES, Snowflake, Azure AD, Nagios + Grafana, MPLS + SD-WAN) is in
`DIS_Technology_Landscape_v1.md`. Out of scope this phase: CRM/MES
integration, Snowflake historical migration, write-back into SAP, any
processing outside India. Destination endpoint names mirror the source
domains because the brief does not enumerate them (assumption, confirmed
or revised in D2 on Day 5).

| # | Constraint (brief) | Enforced by |
|---|---|---|
| C1 | SAP nightly batch RGGBS000 01:00–04:30 IST, no heavy extraction | Scheduler calendar guard; retries also suppressed in window |
| C2 | Max 50 concurrent RFC connections | Scheduler concurrency governor, shared token bucket, per-domain bulkheads |
| C3 | ODP delta max once per 30 min per provider | Scheduler polling cadence per provider; checkpoint resume, no catch-up bursts |
| C4 | MPLS 450 Mbps shared, integration ≤25% business hours (=112.5 Mbps) | Governor rate shaping + QoS; bulk catch-up off-hours |
| C5 | SAP maintenance 2nd/4th Sat 22:00–06:00; FinSight 1st Sun 02:00–06:00 IST | Calendar guards pause extraction/load; Kafka buffers; alerts silenced |
| C6 | RBI data localisation, financial data stays in India | All containers, stores, backups in AWS Mumbai (ap-south-1) or Pune DC; SaaS carries no payloads |
| C7 | Audit lineage SAP document number → FinSight record | Lineage writer + wire tap; `correlation_id` end to end |
| C8 | GST CGST/SGST/IGST breakdown preserved in amount transformations | Transformation business rules; mandatory mapping outputs (D3); accuracy reconciliation (D5) |

## 3. Architecture principles

1. **Protect SAP first.** Extraction is a guest in production: governor
   caps, calendar guards and circuit breakers exist so integration can
   never block dialog users (C2).
2. **Decouple with a log.** Kafka between extraction and transformation
   absorbs maintenance windows and link slowdowns, and makes replay
   possible without re-extracting from SAP.
3. **Exactly-once effect, not exactly-once delivery.** At-least-once
   delivery plus idempotent loads (Idempotency-Key, 409 = success) means
   retries are always safe.
4. **Masters before transactions.** Referential integrity is an ordering
   property of the pipeline, not a cleanup job afterwards.
5. **Exceptions are the interface.** Operators and auditors touch only
   reconciliation breaks and DLQ items; the happy path needs no human.
6. **India-only by construction.** Residency is a deployment property
   (Mumbai-only resources), not a policy promise.

Patterns applied (brief Part A): polling consumer (30-minute ODP delta),
message broker, content-based router (consumer group per domain), dead
letter channel, idempotent receiver, circuit breaker, claim check (large
payloads to S3, reference on Kafka), wire tap (audit copy without slowing
the main flow).

## 4. System context (C4 Level 1)

One new system, the **Integration Bridge**, sits between SAP S/4HANA
(Pune DC) and FinSight 4.2 (AWS Mumbai). Azure AD provides human SSO;
existing Nagios + Grafana is retained and fed, not replaced. Salesforce,
Opcenter and Snowflake are context only.

![C4 Level 1 system context](../diagrams/DGM_C4_SystemContext.png)

Editable source: `diagrams/DGM_C4_SystemContext.drawio`.

## 5. Containers and components (C4 Levels 2–3)

![C4 Level 2 container diagram](../diagrams/DGM_C4_Container.png)

| Container | Responsibility | Key design points |
|---|---|---|
| API Gateway | FinSight webhook receiver, admin/report APIs | OAuth 2.0 scopes (machine), OIDC via Azure AD (human), rate limiting with `X-RateLimit-*`, URL-path versioning, Idempotency-Key guard, audit wire-tap |
| Kafka (Amazon MSK) | Event backbone | Topic per domain `meridian.sap.<domain>.raw.v1`, partition key company code + document number, schema registry, DLQ topic per domain, 7-day raw / 30-day DLQ retention |
| Scheduler | Polling consumer, extraction owner, hosts SAP Connector adapters | 30-minute ODP cadence, batch/maintenance calendar guard, governor (50 RFC, MPLS 25%), delta checkpoints in PostgreSQL |
| Transformation Engine | Mapping, rules, validation, FinSight load | Consumer group per domain (bulkhead), 50+ mappings (D3), TCURR currency, fiscal period, GST preserved, idempotent loader with circuit breaker and backoff+jitter, lineage writer |
| Reconciliation Service | Proves SAP and FinSight agree | Control totals both sides, four-dimension checks, 25+ data-quality rules (D5), exception queue, batch/daily/monthly reports |
| Monitoring Stack | Operability | Prometheus, Grafana 12 panels MON-001..012 (D6), ELK JSON logs, Alertmanager to PagerDuty P1–P4, freshness synthetic check |

Supporting stores: RDS PostgreSQL Multi-AZ (checkpoints, idempotency
keys, lineage, reconciliation state) and S3 Mumbai (claim-check payloads,
DLQ archive, report exports). The SAP Connector lives inside the
Scheduler because extraction is schedule-driven; the adapters share its
calendar, permits and checkpoints instead of duplicating those controls
in a seventh deployable.

Level 3 component diagrams, one per container, with interface contracts
(protocols, topic naming, idempotency-key format
`<domain>:<company_code>:<sap_doc_no>:<fiscal_year>`, timeouts 5 s API /
30 s batch): `diagrams/DGM_C4_Component_*.drawio/.png` and
`ARCH_Component_Interfaces_v1.md`.

## 6. Data flows

Four data flow diagrams (Draw.io XML + PNG in `diagrams/`, generated from
one box/edge data set by `generate_diagrams.py` so source and image
cannot drift):

1. **Near-real-time ODP delta** (`DGM_DFD_RealtimeODPDelta`): GL/AP/AR/
   PO/SO delta every 30 minutes; cost/profit centre, material ledger and
   inventory hourly. Masters and hierarchies first, checkpoint advances
   only after broker ack, lineage written on load. "Real-time" is bounded
   by the 30-minute ODP restriction (C3); the promise is 4 hours worst
   case, typical cycle 30 minutes plus pipeline minutes.

   ![Data flow 1, ODP delta](../diagrams/DGM_DFD_RealtimeODPDelta.png)

2. **Batch extraction** (`DGM_DFD_BatchExtraction`): daily/low-volume
   domains (fixed assets, budget/actual), bank statement sweep, hierarchy
   and TCURR refresh, initial historical load, and catch-up after
   maintenance or outage. Jobs are held, not failed, during the
   01:00–04:30 blackout; staged payloads go to S3 with a manifest
   (checksum + record count) and validate fully before load; re-runs are
   idempotent.

   ![Data flow 2, batch extraction](../diagrams/DGM_DFD_BatchExtraction.png)

3. **Error and retry** (`DGM_DFD_ErrorRetry`): every failure is classified
   TRANSIENT / PERMANENT / DATA QUALITY / SYSTEM (ERR-* registry, D4).
   Transient failures retry with
   `wait = min(cap, random(base, base * 2^attempt))` inside a retry
   budget, never in the batch window; the circuit breaker (Closed / Open
   / Half-Open, per dependency and domain) stops hammering a down
   FinSight or a struggling SAP; permanent and data-quality failures
   dead-letter with reason and payload reference for inspection and
   approved, idempotent replay.

   ![Data flow 3, error and retry](../diagrams/DGM_DFD_ErrorRetry.png)

4. **Reconciliation and audit** (`DGM_DFD_ReconciliationAudit`): control
   totals (count, amount sum, hash total) collected from SAP and FinSight
   on identical dimensions (domain × company code × fiscal period),
   compared on Completeness, Accuracy, Timeliness and Consistency with
   D5 tolerances, data-quality rules applied (including GST totals
   agreeing), breaks raised to the exception queue with lineage links to
   the exact SAP documents, batch/daily/monthly reports in brief Appendix
   D format for Internal Audit sign-off.

   ![Data flow 4, reconciliation and audit](../diagrams/DGM_DFD_ReconciliationAudit.png)

## 7. Sequence flows

Three Mermaid sequence diagrams (version-controlled source in
`diagrams/`, renders on GitHub):

- `DGM_Seq_HappyPathSync.md` — one 30-minute GL delta cycle: governor
  permit, ODP delta, publish with broker ack, checkpoint advance,
  transform with GST preserved, idempotent load, lineage write, offset
  commit, signed webhook acknowledgement deduped by the Idempotency
  Guard.
- `DGM_Seq_ErrorRetryDLQ.md` — 503 then 429 with backoff+jitter, circuit
  breaker opens and pages on-call, Half-Open probe closes it; 409
  duplicate treated as success; 422 GST failure dead-letters, is
  inspected with lineage, and replays only after human approval with the
  original `correlation_id`.
- `DGM_Seq_ReconciliationMismatch.md` — daily AR reconciliation for MC01:
  paired control totals, four-dimension compare, completeness break traced
  through the lineage store to missing SAP document numbers, approved
  replay, totals re-read and agreeing, updated report signed off by
  Internal Audit.

## 8. Network and deployment architecture

Three zones: Pune DC, the MPLS/SD-WAN link, AWS Mumbai (ap-south-1).
Plants reach SAP over the existing WAN unchanged. SAP OData is TLS 1.2+;
RFC is allow-listed to Bridge egress IPs only. The 450 Mbps link carries
integration shaped to ≤112.5 Mbps in business hours (QoS-marked, bulk
catch-up off-hours, nothing heavy 01:00–04:30). In Mumbai, ALB + WAF is
the only internet-facing edge (webhook/admin); services run in private
subnets across two AZs; Kafka (TLS 9093), RDS and S3 are private-only.
Azure AD OIDC and PagerDuty alerting cross the internet carrying identity
assertions and alert metadata only, never financial payloads.

Deployment: ECS Fargate (API Gateway, Transformation, Reconciliation
scale horizontally; Scheduler leader-elected, one active one standby),
MSK 3 brokers replication factor 3, RDS PostgreSQL Multi-AZ, S3 versioned
+ KMS, Secrets Manager, Terraform, GitHub Actions to ECR with blue/green
deploys (rollback in D8). Multi-AZ within Mumbai is the availability
unit; cross-region DR is deliberately not used because replicating
financial data outside India would breach RBI localisation — a full-region
outage pauses sync and catches up losslessly from Kafka and checkpoints.
Diagrams: `DGM_Network_Architecture`, `DGM_Deployment_Architecture`;
detail in `ARCH_Network_Deployment_v1.md`. Two labelled assumptions: an
IPsec VPN over the MPLS/SD-WAN terminates in Mumbai (or Direct Connect is
procured), and FinSight supports private connectivity (VPC peering /
PrivateLink); TLS with IP allow-listing is the fallback for both, and
both are Day 13 handoff questions for Client IT.

## 9. Technology stack justification (summary)

Full table with alternatives rejected per decision:
`ARCH_TechStack_Justification_v1.md`. In short: Kafka on MSK (brief;
replayable log for audit and maintenance buffering — RabbitMQ/SQS rejected
on replay and ordering), TypeScript/Node 20 services (I/O-bound work,
shared types with OpenAPI contracts), ODP/CDS first then OData then
RFC/BAPI/IDoc (direct table reads rejected: bypasses SAP authorisations;
PI/PO/CPI rejected: new licence and skills, same design still needed),
ECS Fargate over EKS/EC2/Lambda (least platform toil for a small team),
RDS PostgreSQL over DynamoDB/MongoDB (relational lineage and
reconciliation), S3 Mumbai for claim-check payloads, own API Gateway
container for webhook/idempotency/lineage logic, JSON Schema registry
matching the REST contracts, brief-mandated Prometheus/Grafana/ELK/
PagerDuty federated with existing Nagios + Grafana, Terraform + GitHub
Actions, OpenAPI 3.0 with Spectral lint, Draw.io + Mermaid diagrams.

## 10. Non-functional requirements

21 requirements in `NFR_NonFunctional_Requirements_v1.md`, each marked
[brief] or [proposed] with a named confirmer. Headlines: freshness ≤4
hours worst case (NFR-01); ODP cadence, 50 RFC cap, batch window and
112.5 Mbps budget as hard limits (NFR-02..05); ~2.1M transactions/month
with proposed 3x month-end burst headroom (NFR-06, confirm Rajesh
Venkataraman); webhook/admin p95 <2 s proposed, timeouts 5 s/30 s from
the brief (NFR-07, confirm Marcus Wei); proposed 99.9% Bridge availability
excluding declared maintenance (NFR-08); no data loss on outage via
7-day raw / 30-day DLQ retention and checkpoint resume (NFR-09); proposed
RPO 0 for acknowledged records, RTO 4 hours for a full-region Mumbai
incident given India-only residency (NFR-10, confirm CFO/IT); maintenance
windows absorbed by buffering (NFR-11); DAMA data-quality targets
completeness >99.5%, accuracy >99.9%, consistency 100%, timeliness >98%,
validity >99%, uniqueness 100% (NFR-12); lineage and GST integrity
(NFR-13/14); India-only residency, OAuth 2.0 + OIDC, TLS 1.2+/KMS,
least-privilege SAP users (NFR-15..18); 12 panels, 15+ alerts, structured
JSON logs (NFR-19); blue/green deploy, rollback <15 min (NFR-20);
exception-based operations (NFR-21). Proposed targets stay proposals
until the named stakeholder confirms; they are not brief facts.

## 11. Risk register (summary)

15 scored risks in `RISK_Risk_Register_v1.md` (likelihood × impact,
mitigation, contingency, owner persona, residual score). Top three for
the CFO: RSK-04 month-end surge against the 25% MPLS budget (16 →
residual 8), RSK-01 SAP dialog-user protection under the 50 RFC cap
(15 → 5), RSK-09 duplicate analytics records (15 → 5). Re-scored at D4,
D5 and D8; risks resting on open questions stay amber until answered.

## 12. Assumptions and open questions

Assumptions (labelled in the working documents): FinSight supports OAuth
2.0 client credentials, idempotency keys, webhook callbacks and the
Appendix B error codes; custom Z_* CDS views can be transported through
Meridian's CAB process; company codes map to FinSight tenants or tenant
partitions (routing confirmed Day 5); exchange rates come from SAP TCURR
only; IPsec/Direct Connect termination and FinSight private connectivity
as in §8; DST-001..012 mirror the source domains.

Open questions for stakeholders (brief does not answer these):
1. CFO: is 4-hour freshness enough at month-end close, or is a GL-only
   30-minute fast lane required? RTO acceptance (NFR-10)?
2. SAP Basis: which ODP providers already exist for ACDOCA delta, what
   package-size limits apply, and which authorisation objects for the
   integration users?
3. Platform Engineering: FinSight rate limits per endpoint and maximum
   batch payload size (fixes D2 limits and the claim-check threshold)?
4. Internal Audit: retention period for audit lineage records and DLQ
   payloads? Incident disclosure policy if residency is breached?
5. Operations: cost centre hierarchy depth in production (test plan
   currently assumes 7 levels)?

## 13. Traceability to later deliverables

D2 API Specification (Days 4–5) specifies SRC/DST endpoints against §5
contracts; D3 mappings (Days 6–7) implements the Transformation Engine
rules in §6; D4 (Day 8) details the error flow in §6.3; D5 (Day 9) the
reconciliation flow in §6.4; D6 (Day 10) the monitoring stack; D7 (Day
11) tests every flow in §6–7 including failure injection; D8 (Day 12)
deploys §8 with rollback; D9 (Day 13) writes §1, §11 and §12 for the CFO,
Client IT and Platform Engineering audiences.

## References

Zetheta Project 1B brief (Parts A–F, Appendices A–J); C4 model
(c4model.com); Enterprise Integration Patterns (Hohpe & Woolf); OpenAPI
Specification 3.0; SAP Help Portal (ODP, CDS views, ACDOCA). Diagram
sources are generated by `diagrams/generate_diagrams.py`; all content is
original to this project.
