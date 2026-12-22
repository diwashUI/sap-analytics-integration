# MON Dashboard Panels v1

Day 10, Dec 22, 2026. Companion to
`docs/D6_Monitoring_Alerting_v1.md`. This file specifies the 12
dashboard panels MON-001..012. Panel titles, metric queries, refresh
intervals and alert thresholds are the brief Appendix F values;
visualisation types, label sets, drill-downs and any extra warning
band are **proposed design decisions**, labelled as such. Nothing
here changes a threshold set by D4 or D5; where Appendix F and D4/D5
word a threshold differently, the reconciliation is stated in
section 4 and raised as an open question in D6 section 8.

## 1. Dashboard conventions (proposed)

- One Grafana dashboard, "Integration Bridge Operations", 12 panels
  in MON order, two per row, so the reading order is health,
  flow, errors, then the two peers, then platform. The importable
  definition is `monitoring/MON_Grafana_Dashboard_v1.json`.
- Every panel that can be sliced carries `domain` (the 12 SRC/DST
  domains, GL to Inventory) and, where the domain has one,
  `company_code` (MC01, MC02, MC03) as template variables. SAP
  document numbers are never metric labels (cardinality and audit
  data in the wrong store); they live in logs and lineage (D5).
- Colour means one thing everywhere: green inside target, yellow
  degraded or stale, red breached. Calendar states (batch window
  01:00-04:30 IST, SAP maintenance 2nd/4th Saturday 22:00-06:00
  IST, FinSight maintenance 1st Sunday 02:00-06:00 IST, ODP
  30-minute cadence) render as a grey "deferred by calendar" band,
  never as red, per the D4 rule that the calendar never pages.
- Each panel links out instead of duplicating detail: to the ELK
  saved search filtered by domain and time range, to the DLQ
  exception queue, or to the D5 batch/daily reconciliation report.
  Meridian's existing Nagios + Grafana is retained and linked, not
  replaced (D1).

## 2. The 12 panels

### MON-001 Pipeline Health Overview (refresh 30s)

- Source: status aggregation across the Scheduler, Transformation
  Engine and Reconciliation Service freshness gauges.
- Metric (Appendix F): GREEN if all domains synced within SLA,
  YELLOW if any domain is more than 2 hours stale, RED if any
  domain is more than 4 hours stale or its last sync failed.
- Threshold: RED raises PagerDuty P1. The 4-hour bound is the D1
  freshness promise (24 hours today to 4 hours worst case); the
  2-hour yellow is the early warning inside that promise.
- Proposed display: one status tile per domain (12 tiles) plus the
  aggregate banner, so a red aggregate names its domain in one
  glance. Audience: everyone; this is the panel the CFO summary
  and Fatima Al-Hassan's operations view derive from.

### MON-002 Throughput, Records per Second (refresh 15s)

- Source: Transformation Engine and SAP Connector counters.
- Metric (Appendix F): `rate(records_processed_total[5m])` by
  domain and operation (extract, transform, load).
- Threshold: warning below 50 percent of baseline. Baseline is
  proposed as the same-domain, same-hour-of-week median over the
  trailing 4 weeks, because 2.1M transactions a month is not flat
  across the day or the month-end close; the baseline method needs
  Rajesh Venkataraman's confirmation (D6 open questions).
- Proposed display: stacked area by domain with the baseline as a
  dashed overlay; a throughput dip with green MON-001 is a volume
  question, a dip with yellow MON-009 is a pipeline question.

### MON-003 Latency Distribution (refresh 15s)

- Source: API Gateway and FinSight loader histograms.
- Metric (Appendix F): `histogram_quantile(0.95,
  rate(api_duration_seconds_bucket[5m]))`, with P50 and P99 shown
  alongside (brief Part A2.2 names P50/P95/P99).
- Threshold: P95 above 5 seconds is a warning. This matches the D1
  timeouts (5s API, 30s batch): a P95 at the timeout means the tail
  is already failing, not merely slow.
- Proposed display: heatmap by endpoint group (SAP extraction,
  FinSight load, webhook ack, admin/report API) so a slow peer is
  distinguishable from a slow Bridge.

### MON-004 Error Rate Percent (refresh 15s)

- Source: all Bridge services, classified at detection per D4.
- Metric (Appendix F): `rate(errors_total[5m]) /
  rate(requests_total[5m]) * 100` by error class (TRANSIENT,
  PERMANENT, DATA QUALITY, SYSTEM) and domain.
- Threshold: above 5 percent is Critical, P1. Proposed guard: the
  alert also requires a minimum request volume in the window, so
  three failures in a quiet maintenance-adjacent minute do not page
  as a 100 percent error rate; the volume floor is an open
  question for Marcus Wei.
- Proposed display: stacked bars by D4 class; the class split is
  the diagnosis (TRANSIENT spike means a peer, DATA QUALITY spike
  means source data or a mapping, SYSTEM means the platform).

### MON-005 DLQ Depth (refresh 30s)

- Source: Kafka DLQ topics `meridian.sap.<domain>.dlq.v1` (D4).
- Metric (Appendix F): `kafka_consumer_group_lag{topic='dlq'}` plus
  a 24-hour trend line, per domain.
- Threshold: depth above 500 is Critical, P1. D4 separately pages
  P2 when DLQ entries in a CFO-critical domain (GL, AP, AR) age
  past 24 hours and routes routine source-fix entries at P3; depth
  is the flood signal, ageing is the neglect signal, both are kept.
- Proposed supplement: an oldest-entry age gauge per domain next to
  the depth, because 499 fresh entries and 499 month-old entries
  are different incidents at the same depth. Drill-down goes to the
  exception queue, never to payloads in the dashboard.

### MON-006 Reconciliation Status (refresh 5m)

- Source: Reconciliation Service verdicts (D5).
- Metric (Appendix F): last reconciliation result per domain,
  RECONCILED / VARIANCE / BREAK, with variance amount.
- Threshold: BREAK is P2 High.
- Proposed mapping to D5 verdicts, recorded so the two vocabularies
  cannot drift: RECONCILED = PASS, VARIANCE = PASS WITH HOLDS
  (every exception explained by an ERR code), BREAK = FAIL after
  the one automatic re-extraction D5 allows. Variance amount is
  shown per domain slice; ERR-RECON-002/003 detail stays in the D5
  reports, and an ERR-RECON-003 lineage gap remains P1 to Internal
  Audit per D4, above this panel's P2.

### MON-007 SAP System Health (refresh 30s)

- Source: Scheduler concurrency governor and SAP Connector probes.
- Metrics (Appendix F): `sap_rfc_pool_utilisation`,
  `sap_response_time_ms`, `sap_work_process_available`.
- Threshold: RFC pool above 90 percent is Critical. The pool is the
  brief cap of 50 concurrent RFC connections, so 90 percent is 45
  connections; D2 allocated 47 across domains with 3 reserved, and
  the governor, not the dashboard, enforces the cap. Proposed
  yellow band at 80 percent (40 connections) to give Priya
  Deshmukh warning before dialog users are at risk.
- Proposed display: pool gauge with the 50 cap marked, response
  time line, and a calendar band for the 01:00-04:30 IST batch
  window when extraction is deliberately quiet.

### MON-008 FinSight API Health (refresh 30s)

- Source: FinSight loader response headers and OAuth token state
  (D2: `X-RateLimit-*` headers, token refresh).
- Metrics (Appendix F): `finsight_api_response_ms`,
  `finsight_rate_limit_remaining`, `finsight_token_expiry_seconds`.
- Threshold: rate-limit headroom below 10 percent is P2. Proposed
  companions: token expiry under 5 minutes without a successful
  refresh is P3 before it becomes ERR-LOAD-004, and 429 responses
  are counted here as well as in MON-004 so rate limiting is
  visible as a FinSight-side signal, not only as errors.

### MON-009 Data Freshness (refresh 60s)

- Source: loader success timestamps per domain; the synthetic
  freshness check from D1.
- Metric (Appendix F): `now() -
  max(last_successful_load_timestamp)` per domain.
- Threshold: exceeding the SLA is P3 on this panel. The SLA is the
  4-hour freshness promise, with yellow above 2 hours stale to
  match MON-001. D5 measures the same promise as timeliness
  (>98 percent of records inside 4 hours, no slice stale beyond
  8 hours outside calendar deferral); this panel is the live
  per-domain age, D5 is the monthly proof.
- Proposed display: 12 domain age bars sorted oldest first, grey
  when the age accrued inside a declared calendar window.

### MON-010 Resource Utilisation (refresh 15s)

- Source: node exporters on the Bridge containers/hosts.
- Metrics (Appendix F): `node_cpu_utilisation`,
  `node_memory_utilisation`, `node_disk_utilisation`,
  `node_network_bytes`.
- Threshold: any utilisation above 90 percent is P2 High.
  Proposed addition: network throughput is read against the
  integration budget of 25 percent of the shared 450 Mbps MPLS
  link in business hours (112.5 Mbps, D1 constraint C4), with a
  yellow band at 80 percent of that budget, because the link is a
  shared business constraint, not only a host metric.

### MON-011 Kafka Consumer Lag (refresh 15s)

- Source: MSK consumer group metrics.
- Metric (Appendix F): `kafka_consumer_group_lag` by topic and
  partition.
- Threshold: above 50K messages is P2 High. Raw topics retain
  7 days and DLQ topics 30 days (D4), so lag is a freshness risk
  long before it is a data-loss risk; the panel's job is to show
  which domain's bulkhead is backing up while the other eleven
  flow. Proposed yellow band at 10K messages sustained, to be
  tuned against month-end volumes.

### MON-012 Circuit Breaker Status (refresh 5s)

- Source: Transformation Engine and SAP Connector breakers (D4:
  one breaker per dependency and domain).
- Metric (Appendix F): `circuit_breaker_state{service}` with
  0 = Closed, 1 = Open, 2 = Half-Open.
- Threshold: any breaker Open is a P2 alert, matching D4 (open
  means fail fast, buffer in Kafka, zero retry budget, P2). D4
  also names breaker open over 30 minutes in its P2 examples; the
  alert rules file keeps one P2 on opening and escalates inside
  the same incident rather than paging twice.
- Proposed display: state timeline per dependency/domain pair,
  with retry-budget consumption (D4: retries at most 20 percent of
  successful loads per rolling 5 minutes, floor 10) as a secondary
  series, since a closed breaker with an exhausted budget is the
  next incident forming.

## 3. Panel summary table

| Panel | Title | Refresh | Alert threshold |
|---|---|---|---|
| MON-001 | Pipeline Health Overview | 30s | RED (>4h stale or last failed): P1 |
| MON-002 | Throughput (Records/Sec) | 15s | Below 50% of baseline: warning |
| MON-003 | Latency Distribution | 15s | P95 >5s: warning |
| MON-004 | Error Rate (%) | 15s | >5%: Critical P1 |
| MON-005 | DLQ Depth | 30s | >500: Critical P1 |
| MON-006 | Reconciliation Status | 5m | BREAK: P2 High |
| MON-007 | SAP System Health | 30s | RFC pool >90%: Critical |
| MON-008 | FinSight API Health | 30s | Rate-limit headroom <10%: P2 |
| MON-009 | Data Freshness | 60s | Exceeds 4h SLA: P3 (yellow >2h) |
| MON-010 | Resource Utilisation | 15s | Any >90%: P2 High |
| MON-011 | Kafka Consumer Lag | 15s | >50K messages: P2 High |
| MON-012 | Circuit Breaker Status | 5s | Any Open: P2 |

## 4. Consistency with D4 and D5

- Freshness figures are one set everywhere: yellow above 2 hours
  stale, red above 4 hours (the promise), D5 exception beyond
  8 hours outside calendar deferral, timeliness >98 percent inside
  4 hours. MON-001 and MON-009 read the same gauges.
- Appendix F labels MON-009 SLA breach P3 while MON-001 RED is P1
  for the same 4-hour breach. Proposed resolution, flagged for
  confirmation: the per-domain freshness alert fires P3 as the
  early, domain-owned signal and the aggregate MON-001 RED pages
  P1; Alertmanager grouping (alert rules file) merges them into
  one incident so nobody is paged twice for one stale domain.
- Error classes, ERR codes and DLQ ageing come from D4 unchanged;
  reconciliation verdicts and tolerances come from D5 unchanged.
  This dashboard displays and alerts; it never recomputes a verdict
  or edits a figure.
