# Integration Architecture — Containers and Patterns (Day 2)

**Status:** Day 2 working document, Dec 14, 2026. Compiled into
`D1_Integration_Architecture_v1.md` on Day 3 with data-flow/sequence diagrams
and the risk register. Diagrams: `diagrams/DGM_C4_SystemContext.*` (Level 1),
`diagrams/DGM_C4_Container.*` (Level 2), `diagrams/DGM_C4_Component_*.*`
(Level 3, one per container). Draw.io XML is the editable source; PNGs are
rendered from the same box/edge data by `diagrams/generate_diagrams.py`.

## 1. System context (C4 Level 1)

One new system, the **Integration Bridge**, sits between Meridian's SAP
S/4HANA 2023 FPS02 (Pune DC, company codes MC01/MC02/MC03, 7 plants,
~2.1M transactions/month) and Zetheta FinSight 4.2 (AWS Mumbai). It replaces
the 24-hour batch delay with a polling, event-driven pipeline whose freshness
promise is **4 hours worst case** (see NFR draft). Salesforce CRM, Siemens
Opcenter MES and the Snowflake warehouse are context only, out of scope.
Azure AD provides human SSO; existing Nagios + Grafana is retained and fed by
the Bridge monitoring stack, not replaced.

## 2. Containers (C4 Level 2)

| Container | Responsibility | Key design points |
|---|---|---|
| API Gateway | North-south API surface: FinSight webhook receiver, admin/report APIs | OAuth 2.0 scope checks (machine), OIDC via Azure AD (human), per-client rate limiting with `X-RateLimit-*` headers, URL-path versioning, Idempotency-Key guard, audit wire-tap with `correlation_id` |
| Kafka (Amazon MSK) | Event backbone decoupling extraction from transformation | Topic per domain (`meridian.sap.<domain>.raw.v1`), partition key company code + document number (ordering per document), schema registry, DLQ topic per domain, 7-day raw / 30-day DLQ retention |
| Scheduler | Polling consumer and extraction owner; hosts the SAP Connector adapters | ODP delta poll at most once per 30 min per provider, calendar guard for the 01:00-04:30 IST batch window and maintenance windows, concurrency governor (max 50 RFC total, MPLS budget), delta checkpoints in PostgreSQL |
| Transformation Engine | Mapping, business rules, validation, FinSight load | One consumer group per domain (bulkhead), 50+ mappings (D3), currency via TCURR, fiscal-period mapping, GST CGST/SGST/IGST breakdown preserved, idempotent loader with circuit breaker and backoff+jitter, audit lineage writer |
| Reconciliation Service | Proves SAP and FinSight agree | Control totals from both sides, four-dimension checks (Completeness, Accuracy, Timeliness, Consistency), 25+ data-quality rules (D5), exception queue, batch/daily/monthly reports |
| Monitoring Stack | Operability | Prometheus scrape, Grafana 12 panels MON-001..012 (D6), ELK structured JSON logs, Alertmanager to PagerDuty (P1-P4), freshness synthetic check against the 4-hour promise |

Supporting stores (not separate containers): RDS PostgreSQL Multi-AZ
(checkpoints, idempotency keys, audit lineage, reconciliation state) and S3
in Mumbai (claim-check payloads, DLQ archive, report exports).

**Why the SAP Connector lives inside the Scheduler container:** extraction is
schedule-driven (30-minute ODP cadence, batch-window and RFC governors), so
the adapters share the Scheduler's calendar, permits and checkpoints instead
of becoming a seventh deployable that would need the same controls duplicated.
If extraction volume later justifies it, the adapters can be split out behind
the same Kafka contract without touching downstream containers.

## 3. Integration patterns applied

| Pattern | Where | Why |
|---|---|---|
| Polling consumer | Scheduler ODP delta every 30 min | SAP Basis restriction: max one delta per 30 min per provider; push from SAP is not available for all 12 domains |
| Message broker | Kafka between extraction and transformation | Absorbs SAP/FinSight maintenance windows and MPLS slowdowns; replay without re-extracting from SAP |
| Content-based router | Transformation consumer groups per domain | GL, AP, AR etc. scale and fail independently (bulkhead per domain) |
| Dead letter channel | Per-domain DLQ topics | Poison records never block a domain; inspect/replay design in D4 |
| Idempotent receiver | Loader + API Gateway Idempotency-Key | Retries and Kafka redelivery cannot double-post to FinSight |
| Circuit breaker | FinSight loader, SAP connector | Stops hammering a down FinSight or a struggling SAP; protects dialog users |
| Claim check | Large payloads to S3, reference on Kafka | Keeps broker messages small; payload stays in Mumbai |
| Wire tap | API Gateway + Kafka audit copy to Reconciliation | Complete lineage SAP document number to FinSight record, without slowing the main flow |

## 4. Constraint traceability

| Brief constraint | Enforced by |
|---|---|
| No heavy extraction 01:00-04:30 IST (RGGBS000) | Scheduler calendar guard; retries also suppressed in window |
| Max 50 concurrent RFC connections | Scheduler concurrency governor token bucket, shared across all 12 domain jobs |
| ODP delta max 1 per 30 min per provider | Scheduler trigger cadence per provider; checkpoint resume, no catch-up bursts |
| MPLS 450 Mbps, integration <=25% business hours (=112.5 Mbps) | Governor rate shaping + QoS marking; bulk catch-up scheduled off-hours |
| SAP maintenance 2nd/4th Sat 22:00-06:00; FinSight 1st Sun 02:00-06:00 IST | Calendar guard pauses extraction/load; Kafka buffers; alerts silenced |
| Data residency India only (RBI) | All containers, stores and backups in AWS Mumbai (ap-south-1); PagerDuty receives alert metadata only, no financial payloads |
| Audit lineage SAP doc to FinSight record | Lineage writer + wire tap; `correlation_id` end to end |
| GST CGST/SGST/IGST preserved | Transformation business-rules component; mapping rules in D3; reconciliation accuracy check |

## 5. Assumptions (labelled, to confirm)

1. FinSight offers private connectivity from the Bridge VPC (VPC peering or
   PrivateLink) and webhook callbacks for load acknowledgement/rejection.
   If not, loads go over TLS to its public endpoint with IP allow-listing.
2. An IPsec VPN over the existing MPLS/SD-WAN link terminates in AWS Mumbai
   (or a Direct Connect partner link exists). The brief states the MPLS link
   and its bandwidth, not the AWS termination mechanism.
3. SAP RFC access uses a licensed connector (e.g. SAP JCo) or is replaced by
   OData/ODP where Basis prefers; per-domain method is fixed in D2 (Day 4).
4. Destination endpoints DST-001..012 mirror the 12 source domains (brief
   does not enumerate them); confirmed or revised in D2 on Day 5.
