# D6 Monitoring and Alerting Dashboard Specification v1

Day 10, Dec 22, 2026. Deliverable D6 complete. This document is the
framework; the three companion specifications carry the detail:

- `docs/MON_Dashboard_Panels_v1.md`: the 12 panels MON-001..012
  with data sources, metrics, refresh intervals and alert
  thresholds (brief Appendix F values).
- `docs/MON_Logging_Standard_v1.md`: structured JSON logging
  standard, 12 mandatory fields including `correlation_id`.
- `docs/MON_Alert_Rules_Stack_v1.md`: 20 alerting rules P1-P4 with
  channels and automated actions, plus Prometheus, Grafana, ELK and
  PagerDuty configuration details.
- Bonus artifact: `monitoring/MON_Grafana_Dashboard_v1.json`, an
  importable Grafana dashboard definition with the same 12 panels,
  provisioned from this repo so the dashboard cannot drift from
  this specification.

The monitoring components these specify are drawn in
`diagrams/DGM_C4_Component_MonitoringStack.drawio` (Day 2). Inputs:
D1 constraints and NFR-19, D4 error classes, breaker and DLQ
behaviour and the P1-P4 notification matrix, D5 reconciliation
verdicts and freshness measurement. Values the brief does not state
are labelled proposed in the companion files and collected in
section 8.

## 1. Design position

Monitoring exists to protect two promises: the CFO's 4-hour
freshness promise and Internal Audit's correctness proof. Five
commitments follow:

1. **Watch the promises, not just the machines.** The first panel
   is pipeline health against the freshness SLA, not CPU. Resource
   panels exist (MON-010), but they explain incidents; MON-001,
   MON-006 and MON-009 declare them.
2. **One number, one definition.** Panel queries, recording rules
   and alert rules read the same expressions, and D5 verdicts are
   displayed, never recomputed, so the dashboard and the daily
   reconciliation report cannot disagree.
3. **The calendar never pages, again.** Batch window, maintenance
   and ODP cadence render grey and silence only the alerts they
   explain. A page always means something is actually wrong (D4).
4. **Every alert is actionable or it is digest.** P1 and P2 page a
   named role with a runbook link; P3 queues work for a domain
   owner; P4 records what the system handled itself. Alert payloads
   carry no financial data.
5. **Logs narrate lineage, metrics never label it.** Document
   numbers and correlation ids live in ELK and the lineage store;
   Prometheus labels stay bounded to domain, company code, service,
   operation and error class.

## 2. Dashboard summary

Twelve panels in reading order: health (MON-001), flow (MON-002
throughput, MON-003 latency), failure (MON-004 error rate by D4
class, MON-005 DLQ depth with 24-hour trend), proof (MON-006
reconciliation status per domain), peers (MON-007 SAP RFC pool,
MON-008 FinSight rate-limit headroom and token expiry), freshness
(MON-009 per-domain age), platform (MON-010 resources including
the 112.5 Mbps MPLS budget, MON-011 Kafka lag, MON-012 circuit
breaker state). Refresh intervals and thresholds are Appendix F:
30s/15s/15s/15s/30s/5m/30s/30s/60s/15s/15s/5s; freshness yellow
above 2 hours stale and red above 4 hours, error rate above
5 percent P1, DLQ depth above 500 P1, reconciliation BREAK P2,
RFC pool above 90 percent (45 of 50) Critical, FinSight headroom
below 10 percent P2, resources above 90 percent P2, Kafka lag
above 50K P2, any breaker Open P2. Full per-panel sources, queries
and drill-downs are in the panels companion file.

## 3. Logging summary

Every Bridge container emits one JSON object per event with 12
mandatory fields: `timestamp`, `level`, `service`, `environment`,
`event`, `message`, `correlation_id`, `domain`, `batch_id`,
`sap_document_ref`, `error_code`, `duration_ms`. The brief mandates
12 fields including `correlation_id`; the other 11 are a proposed
list derived from D1 lineage, D2 error schema and D4/D5 reporting,
with a closed optional-field list (`company_code`, `plant`,
`lineage_ref`, `finsight_record_id`, `attempt`, `http_status`,
`records_count`, `mapping_id`, `dlq_id`, `payload_hash`,
`trace_id`, `span_id`). No payloads, amounts, GST components or
secrets are logged. `WARN` and above are never sampled. ELK ingest
validates the 12 fields and quarantines malformed lines.

## 4. Alerting summary

20 rules (brief minimum 15): P1 x5 (pipeline RED, error rate,
DLQ depth, lineage gap, platform/tenant failure), P2 x8
(reconciliation BREAK, SAP pool, FinSight headroom, resources,
Kafka lag, breaker open, extraction blocked, DLQ ageing past
24 hours in GL/AP/AR), P3 x5 (domain stale past 2 hours,
throughput, latency, source-fix queue, token/MPLS warnings),
P4 x2 (calendar deferrals, duplicate successes and recoveries).
Channels and SLAs are D4's matrix unchanged: P1 PagerDuty plus
phone escalation after 15 minutes, acknowledge 15 minutes, resolve
or escalate in 4 hours; P2 PagerDuty, 1 hour / 8 business hours;
P3 exception queue plus daily digest, 1 / 3 business days; P4
digest only. Automated actions are limited to the safe designed
behaviours: incident grouping, calendar silencing, governor load
shedding, concurrency halving, one token refresh, D5's one
automatic re-extraction, exception-case creation. Nothing
auto-replays or edits money records.

## 5. Stack summary

Prometheus scrapes Bridge `/metrics` at 15s (breaker exporter 5s,
proposed), recording rules precompute panel expressions, proposed
30-day retention in India. Grafana is provisioned from the repo
JSON; Meridian's existing Nagios + Grafana is linked, not replaced.
ELK holds structured logs with daily India-region indices and
Kibana saved searches by correlation_id, SAP document, batch and
error code. Alertmanager groups, inhibits and calendar-silences,
then routes by severity to PagerDuty, the exception queue or the
digest; PagerDuty receives payload-free summaries only, keeping
financial data inside India (NFR-15). Configuration details are in
the alert rules companion file, section 4.

## 6. Consistency with D4 and D5

Freshness is one figure set across D1, D5 and D6: 4-hour promise,
yellow above 2 hours stale, red above 4 hours, D5 exception beyond
8 hours outside calendar deferral, timeliness >98 percent inside
4 hours. Error classes, ERR codes, breaker states (0 Closed,
1 Open, 2 Half-Open), DLQ topics and ageing, and the P1-P4 matrix
come from D4 unchanged. Reconciliation panel states map to D5
verdicts by the recorded mapping RECONCILED = PASS, VARIANCE =
PASS WITH HOLDS, BREAK = FAIL after automatic re-extraction, and
ERR-RECON-003 stays P1 to Internal Audit above the panel's P2.
Appendix F labels MON-009 SLA breach P3 while MON-001 RED is P1;
the proposed resolution (domain P3 early signal, aggregate P1
page, one grouped incident) is recorded in the panels file and
flagged below for confirmation rather than silently harmonised.

## 7. How D6 is verified later

D7 (Day 11) failure scenarios TST-FLR-001..005 must each light the
expected panel and fire the expected alert: FinSight outage opens
the breaker (MON-012, ALT-011) and ages freshness (MON-009/001),
a 429 storm consumes FinSight headroom (MON-008, ALT-008), a poison
record grows one domain's DLQ (MON-005, ALT-017), replay drains it,
duplicate delivery stays P4 (ALT-020). D8 (Day 12) supplies the
runbook sections every alert links to. Until then today's checks
are structural: MON-001..012 complete and unique, 20 alert rules
with P1-P4 all present, 12 mandatory logging fields, Grafana JSON
valid with 12 panels, thresholds consistent with D4/D5, and every
referenced file resolving.

## 8. Assumptions and open questions

Proposed values needing confirmation, with owners: throughput
baseline method and error-rate minimum-volume floor (Rajesh
Venkataraman, Marcus Wei); MON-009 P3 versus MON-001 P1 freshness
routing (Rajesh Venkataraman); the 11 logging fields beyond
`correlation_id` and any INFO sampling (Marcus Wei, Dr. Sanjay
Kulkarni); log/metric retention aligned to the 30-day DLQ window
(Dr. Sanjay Kulkarni); alert evaluation windows and yellow bands
(Priya Deshmukh for SAP pool, Marcus Wei for FinSight); PagerDuty
schedules and exception-queue tooling (Rajesh Venkataraman, carried
from D4 OQ-ERR items). None blocks D7; the specification is
implementable as written once these values are confirmed.
