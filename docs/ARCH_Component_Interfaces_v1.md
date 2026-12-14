# Component Diagrams and Interface Contracts (Day 2)

**Status:** Day 2 working document, Dec 14, 2026; folded into D1 on Day 3.
One C4 Level 3 diagram per container (`diagrams/DGM_C4_Component_*.drawio/.png`).
Contracts below are the interface promises between containers; payload schemas
are specified in D2 (OpenAPI, Days 4-5) and D3 (mappings, Days 6-7).

## Conventions for every interface

- `correlation_id` (UUID) created at extraction, carried in Kafka headers,
  HTTP headers and every log line; the lineage key from SAP document number
  to FinSight record.
- Idempotency-Key on every POST load: `<domain>:<company_code>:<sap_doc_no>:<fiscal_year>`.
- Timeouts 5 s (API) / 30 s (batch); retries only via the D4 backoff+jitter
  policy, never inside the 01:00-04:30 IST batch window.
- Errors use the brief's FinSight codes (Appendix B) outbound and the
  ERR-* registry inbound (D4, Day 8).

## 1. API Gateway — `DGM_C4_Component_APIGateway`

Components: AuthN/AuthZ, Rate Limiter, Request Router, Idempotency Guard,
Webhook Receiver, Audit Wire-Tap.

| Interface | Protocol | Contract |
|---|---|---|
| FinSight webhooks in | HTTPS POST `/v1/webhooks/finsight` | Signature verified, ack 202 within 5 s, event enqueued to Kafka; duplicate delivery deduped by Idempotency Guard |
| Admin / report API | HTTPS REST `/v1/...` | OIDC (Azure AD) for humans, OAuth 2.0 scopes for machines; `X-RateLimit-*` on every response, 429 with `Retry-After` |
| Events out | Kafka produce | `meridian.bridge.webhook.v1`, key = FinSight record id |

## 2. Kafka — `DGM_C4_Component_Kafka`

Components: Domain Topics, Schema Registry, Dead Letter Topics, Retention &
Compaction, Consumer Lag Exporter.

| Interface | Protocol | Contract |
|---|---|---|
| Raw domain events | Kafka produce/consume, TLS 9093 | Topic `meridian.sap.<domain>.raw.v1` (12 domains), key company code + document number, JSON Schema validated, at-least-once |
| Dead letters | Kafka | `meridian.sap.<domain>.dlq.v1` with failure reason + original payload reference; 30-day retention; replay only via Reconciliation approval |
| Health | Prometheus exporter | Consumer lag, throughput, DLQ depth per topic |

## 3. Transformation Engine — `DGM_C4_Component_TransformationEngine`

Components: Domain Consumers, Schema Validator, Mapping Engine, Business
Rules, Enrichment, Idempotent Loader, Audit Lineage Writer.

| Interface | Protocol | Contract |
|---|---|---|
| Raw events in | Kafka consume, group per domain | Bulkhead: one domain's poison records cannot stall others; offset committed only after load or DLQ |
| FinSight load out | HTTPS REST DST-001..012 | OAuth 2.0 client credentials with token refresh, Idempotency-Key per record, circuit breaker on 5xx/429, GST breakdown preserved in payload |
| Lineage out | PostgreSQL write | SAP doc no. -> FinSight record id + `correlation_id`, written in the same transaction as the idempotency key |

## 4. Scheduler — `DGM_C4_Component_Scheduler`

Components: Calendar/Trigger, Job Orchestrator, Concurrency Governor, SAP
Connector Adapters (ODP/CDS, OData, RFC/BAPI, IDoc), Checkpoint Manager,
Retry Scheduler.

| Interface | Protocol | Contract |
|---|---|---|
| SAP extraction | ODP delta / OData HTTPS / RFC / IDoc, SRC-001..012 | Max 1 ODP delta per 30 min per provider; governor caps total RFC at 50 and shapes MPLS use to <=25% in business hours; no heavy extraction 01:00-04:30 IST |
| Raw events out | Kafka produce | One event per SAP document (claim-check to S3 above size threshold), checkpoint advanced only after broker ack |
| Control | Internal API via API Gateway | Pause/resume per domain, maintenance-window calendar, catch-up plan after outage (no burst beyond governor limits) |

## 5. Reconciliation Service — `DGM_C4_Component_ReconciliationService`

Components: Control Total Collector, Comparator, Data Quality Rules,
Exception Queue, Report Generator.

| Interface | Protocol | Contract |
|---|---|---|
| SAP control totals | ODP/OData read | Counts, amount sums, hash totals per company code / fiscal period / domain |
| FinSight totals | HTTPS REST read | Same dimensions as SAP side; differences classified Completeness/Accuracy/Timeliness/Consistency with D5 tolerances |
| Reports out | PDF/CSV export + API | Batch, daily, monthly reports (Appendix D format) for Internal Audit sign-off |
| Approved replay | Kafka produce | Exception records requeued only after human approval, original `correlation_id` retained |

## 6. Monitoring Stack — `DGM_C4_Component_MonitoringStack`

Components: Prometheus, Grafana, ELK Log Pipeline, Alertmanager,
Freshness/Synthetic Checks.

| Interface | Protocol | Contract |
|---|---|---|
| Metrics in | Prometheus scrape `/metrics` | Every container exposes throughput, lag, RFC usage, error rate, data age |
| Logs in | Structured JSON to ELK | 12 mandatory fields incl. `correlation_id` (D6, Day 10); searchable SAP doc to FinSight record |
| Alerts out | Alertmanager to PagerDuty | 15+ rules P1-P4 (D6); silenced during declared maintenance windows; alert payloads carry no financial data |
| Existing monitoring | Grafana federation/link | Meridian Nagios + Grafana retained; Bridge panels MON-001..012 linked, not duplicated |
