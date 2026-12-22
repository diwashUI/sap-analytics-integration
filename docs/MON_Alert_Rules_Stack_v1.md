# MON Alert Rules and Monitoring Stack v1

Day 10, Dec 22, 2026. Companion to
`docs/D6_Monitoring_Alerting_v1.md`. This file defines 20 alerting
rules (brief minimum 15) across severities P1-P4 with notification
channels and automated actions, and the Prometheus, Grafana, ELK
and PagerDuty configuration details. Severity definitions,
channels and acknowledge/resolve SLAs are D4's notification matrix
unchanged; rule IDs (`ALT-*`), evaluation windows and stack
configuration values the brief does not state are **proposed design
decisions** for confirmation by the owners named in D6 section 8.

## 1. Severity routing (from D4, unchanged)

| Severity | Channel | Acknowledge | Resolve or escalate |
|---|---|---|---|
| P1 | PagerDuty page plus phone escalation after 15 min | 15 min | 4 h, then VP IT and platform engineering |
| P2 | PagerDuty | 1 h | 8 business hours |
| P3 | Exception queue plus daily digest email | 1 business day | 3 business days, then P2 |
| P4 | Daily digest only, nobody paged | n/a | n/a |

Recipients follow D4: on-call engineer first; Rajesh Venkataraman
(VP IT) on P1; Dr. Sanjay Kulkarni (Internal Audit) where audit
impact exists; Priya Deshmukh (SAP Basis) for SAP-side causes;
Marcus Wei (platform engineering) for FinSight-side causes; Fatima
Al-Hassan for operations domains at P3. The CFO receives summaries,
not pages. Alert payloads carry panel link, domain, error code and
correlation or batch id, never financial data (D1).

## 2. The 20 alert rules (proposed IDs and windows)

"For" is the proposed sustained duration before firing, so a single
scrape blip does not page. Automated actions are only the safe,
already-designed ones from D4/D5: grouping, calendar silencing,
governor and breaker behaviour, one token refresh, one automatic
re-extraction, exception-case creation. No alert auto-replays money
records or edits data.

| ID | Condition (panel) | Sev | Channel | Automated action |
|---|---|---|---|---|
| ALT-001 | MON-001 RED: any domain >4h stale or last sync failed, outside calendar windows, for 10m | P1 | PagerDuty + phone | Group all freshness alerts for the domain into one incident; attach last batch id and breaker state |
| ALT-002 | MON-004 error rate >5% over 5m with minimum volume (proposed floor, D6 OQ) | P1 | PagerDuty + phone | Attach error-class split; if SYSTEM class dominates, treat as platform incident per ALT-005 |
| ALT-003 | MON-005 DLQ depth >500 in any domain | P1 | PagerDuty + phone | Freeze non-essential replay for that domain; open exception case with oldest-entry age |
| ALT-004 | ERR-RECON-003 lineage gap on any loaded record (MON-006) | P1 | PagerDuty + Internal Audit | Hold period sign-off (D5); backfill task from raw/DLQ archive, no hand edit |
| ALT-005 | SYSTEM failure stopping all domains, ERR-SYS-002, or FinSight tenant locked (ERR-LOAD-004 after one refresh) | P1 | PagerDuty + phone | Fail fast and buffer upstream per D4; zero retry budget while platform is down |
| ALT-006 | MON-006 reconciliation BREAK after the one automatic re-extraction (D5 FAIL) | P2 | PagerDuty | Open human exception case naming SAP documents; second consecutive FAIL escalates inside the incident |
| ALT-007 | MON-007 SAP RFC pool >90% (45 of 50) for 5m | P2 | PagerDuty, Priya Deshmukh | Governor sheds non-critical extraction; dialog users first (ERR-EXT-003) |
| ALT-008 | MON-008 FinSight rate-limit headroom <10% for 10m | P2 | PagerDuty, Marcus Wei | Halve loader concurrency per domain (D4 429 behaviour) before the limit is hit |
| ALT-009 | MON-010 any resource utilisation >90% for 10m | P2 | PagerDuty | Attach top consumer by service; scale-out task if the Bridge owns the host |
| ALT-010 | MON-011 Kafka consumer lag >50K messages on any topic for 10m | P2 | PagerDuty | Identify the backing-up domain bulkhead; other domains keep flowing |
| ALT-011 | MON-012 any circuit breaker Open | P2 | PagerDuty | Buffer in Kafka, retry budget zero (D4); still open after 30m escalates within the same incident, no second page |
| ALT-012 | Extraction blocked outside calendar windows for 30m, or ERR-EXT-004 delta token/authorisation failure | P2 | PagerDuty, Priya Deshmukh | Stop the affected provider only; planned re-initialisation path, never silent reset |
| ALT-013 | DLQ entries in GL/AP/AR ageing past 24h (MON-005 age gauge) | P2 | PagerDuty | Exception case to domain owner; ageing list in daily digest until cleared |
| ALT-014 | MON-009 single domain >2h stale (yellow) outside calendar windows for 15m | P3 | Exception queue + digest | Domain owner task; auto-promotes to ALT-001 handling if it crosses 4h |
| ALT-015 | MON-002 throughput <50% of baseline for 30m in business hours | P3 | Exception queue + digest | Attach baseline comparison; suppressed during batch/maintenance windows |
| ALT-016 | MON-003 latency P95 >5s for 15m | P3 | Exception queue + digest | Attach endpoint-group split so peer slowness is named |
| ALT-017 | DLQ entries needing source fixes, mapping failures below poison threshold, or retry budget exhausted for single records | P3 | Exception queue, Fatima Al-Hassan for operations domains | Route by ERR code to domain owner; master-data holds auto-replay when the master lands (D4) |
| ALT-018 | MON-008 OAuth token expiry <5m without successful refresh, or MPLS integration use >80% of the 112.5 Mbps budget in business hours (MON-010) | P3 | Exception queue + digest | One automatic token refresh (D4); governor shapes bulk catch-up to off-hours |
| ALT-019 | Scheduled deferrals: batch window, SAP/FinSight maintenance, ODP cadence waits (ERR-EXT-002) | P4 | Digest only | Silence matching P1-P3 freshness/extraction alerts for the window plus jittered restart |
| ALT-020 | Duplicate-entry successes (ERR-LOAD-001 identical hash), recovered breakers, completed replays | P4 | Digest only | Record counts in daily digest; a rising duplicate rate is reviewed as a sender defect, not paged |

Count check: 20 rules, P1 x5, P2 x8, P3 x5, P4 x2. Every Appendix
F panel threshold appears in at least one rule; D4 examples
(tenant locked, breaker open, DLQ ageing, calendar deferrals,
duplicate successes) and D5 breaks (ERR-RECON-003, BREAK after
re-extraction) are covered without changing their severities.

## 3. Alert hygiene (proposed)

- **Grouping:** Alertmanager groups by domain and root-cause class;
  one incident, one notification (D4). ALT-014 and ALT-001 for the
  same domain are one incident at the higher severity.
- **Inhibition:** a firing ALT-005 (platform down) inhibits
  per-domain freshness and throughput alerts that it explains;
  calendar silences (ALT-019) inhibit extraction and freshness
  alerts inside declared windows only, never error-rate or DLQ
  alerts, because data can still break during maintenance.
- **No flapping pages:** resolve notifications go to the incident
  thread, and a rule must stay clear for its full "for" window
  before auto-resolving.
- **Runbook link per rule:** each alert links to the panel, the ELK
  saved search and the D8 runbook section (Day 12) that owns the
  response; a rule without a runbook link does not ship.

## 4. Monitoring stack configuration (proposed details)

Brief-mandated stack: Prometheus, Grafana, ELK, PagerDuty, with
Alertmanager between Prometheus and PagerDuty (D1) and Meridian's
existing Nagios + Grafana retained and linked.

### Prometheus

- Scrape interval 15s for Bridge services (matching the fastest
  panel refreshes; MON-012 breaker state is scraped at 5s from the
  breaker exporter, proposed), evaluation interval 15s.
- Metric naming follows the Appendix F queries:
  `records_processed_total`, `api_duration_seconds_bucket`,
  `errors_total`, `requests_total`, `sap_rfc_pool_utilisation`,
  `finsight_rate_limit_remaining`, `last_successful_load_timestamp`,
  `kafka_consumer_group_lag`, `circuit_breaker_state`. Labels are
  bounded: `domain`, `company_code`, `service`, `operation`,
  `error_class`. Document numbers and correlation ids are banned
  as labels.
- Recording rules precompute the panel expressions (error-rate
  ratio, freshness age, throughput baseline deviation) so Grafana
  and alert rules read identical numbers.
- Proposed retention 30 days at full resolution in the India
  region, aligned with DLQ/log hot windows; long-term trend for
  the monthly reconciliation service levels comes from D5 reports,
  not from raw metrics.

### Grafana

- Dashboard provisioned from `monitoring/MON_Grafana_Dashboard_v1.json`
  (12 panels, MON-001..012), version-controlled with this repo;
  manual edits in the UI are overwritten by provisioning, so the
  repo stays the source of truth.
- Datasources: Prometheus for metrics, Elasticsearch for log
  drill-down links. Template variables: domain, company_code.
- Existing Meridian Grafana is federated/linked for Nagios-era
  infrastructure panels; Bridge panels are not duplicated there
  (D1 decision).

### ELK

- As specified in `docs/MON_Logging_Standard_v1.md` section 6:
  ingest validation of the 12 mandatory fields, quarantine index
  for malformed lines, daily indices in the India region, Kibana
  saved searches by correlation_id, SAP document, batch and error
  code, role-based access audit-logged.

### Alertmanager and PagerDuty

- Alertmanager routes by severity label to PagerDuty (P1/P2),
  exception queue plus digest (P3) and digest only (P4), with the
  grouping, inhibition and calendar silences of section 3.
  Maintenance silences are created from the same calendar the
  Scheduler uses (batch window, SAP and FinSight maintenance), so
  the two cannot disagree about what "declared" means.
- PagerDuty services mirror the routing table in section 1 (Bridge
  on-call, SAP Basis, platform engineering, Internal Audit for
  ALT-004); escalation follows D4 SLAs. No personal contact details
  are recorded in this repo; schedules live in PagerDuty.
- Data residency: metrics and logs stay in India; PagerDuty
  receives only the payload-free alert summary (D1), consistent
  with SaaS touchpoints carrying no payloads (NFR-15).
