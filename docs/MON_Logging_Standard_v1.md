# MON Logging Standard v1

Day 10, Dec 22, 2026. Companion to
`docs/D6_Monitoring_Alerting_v1.md`. This file is the structured
JSON logging standard: 12 mandatory fields including
`correlation_id`, as the brief requires. The brief does not
enumerate the other 11 fields, so the field list below is a
**proposed design decision** built from D1 lineage (constraint C7),
D2 error schema, D4 DLQ envelope and D5 exception reporting; it is
labelled proposed wherever it goes beyond the brief.

## 1. Principles

1. **One event, one JSON object, one line.** No multi-line stack
   traces as separate records; the trace rides inside the object.
2. **Searchable from either end.** Given a SAP document number or a
   `correlation_id`, an operator or auditor can reconstruct the
   record's path: extraction, transformation, load or DLQ,
   reconciliation verdict. This is the log-side half of D1
   constraint C7 (audit lineage SAP document number to FinSight
   record); the lineage store remains the proof, logs are the
   narration.
3. **No payloads, no secrets, no money.** D4 already bars payloads
   from alerts and logs. Amounts, GST components, tokens,
   credentials and personal data never appear; a payload hash may,
   because D4 replay decisions compare hashes.
4. **Logs explain, metrics count, traces connect.** Counts and
   rates belong to Prometheus (MON panels file); logs carry the
   per-record context a metric must never carry as a label.

## 2. The 12 mandatory fields (proposed list)

Every log record from every Bridge container (API Gateway, Kafka
consumers, Transformation Engine, Scheduler/SAP Connector,
Reconciliation Service, Monitoring Stack jobs) carries all 12
fields. A field with no value for that event is present with
`null`, never omitted, so ELK mappings and saved searches never
guess at shape.

| # | Field | Type | Rule |
|---|---|---|---|
| 1 | `timestamp` | string | UTC ISO 8601 with milliseconds, e.g. `2026-12-22T04:45:00.123Z`. IST is a display conversion in Kibana, never stored twice. |
| 2 | `level` | string | One of `DEBUG`, `INFO`, `WARN`, `ERROR`, `FATAL`. Production default `INFO`; `DEBUG` per service by config change only. |
| 3 | `service` | string | Emitting container, e.g. `sap-connector`, `transformation-engine`, `finsight-loader`, `reconciliation-service`, `api-gateway`, `scheduler`. |
| 4 | `environment` | string | `prod`, `staging` or `dev`. Prevents a staging replay being read as production evidence. |
| 5 | `event` | string | Stable machine name in dot notation, e.g. `extraction.batch.completed`, `load.record.rejected`, `breaker.opened`, `recon.batch.verdict`. Renaming an event is a breaking change for saved searches. |
| 6 | `message` | string | One human sentence, no interpolated payload values. The structured fields carry the facts; the message carries the reading. |
| 7 | `correlation_id` | string (UUID) | Created at extraction, carried in Kafka headers, HTTP headers and the DLQ envelope, unchanged across retries and approved replay (D1, D4). Batch-level events use the batch correlation id; record-level events use the record's. |
| 8 | `domain` | string or null | One of the 12 domains (`general-ledger`, `accounts-payable`, `accounts-receivable`, `cost-centre`, `profit-centre`, `material-ledger`, `purchase-orders`, `sales-orders`, `fixed-assets`, `bank-statements`, `budget-actual`, `inventory`), matching SRC/DST numbering in D5. Null only for platform events with no domain. |
| 9 | `batch_id` | string or null | Extraction/load batch identifier joining the log line to D5 control totals and the batch reconciliation report. Null for non-batch events. |
| 10 | `sap_document_ref` | string or null | SAP document number with fiscal year and line item where the domain has them (domain equivalent from D2 otherwise, e.g. purchase order plus item). Null for batch and platform events. This is an identifier for audit search, not a metric label. |
| 11 | `error_code` | string or null | D4 registry code (`ERR-EXT-*`, `ERR-MAP-*`, `ERR-LOAD-*`, `ERR-RECON-*`, `ERR-SYS-*`) or FinSight Appendix B code where the peer raised it. Null on success. A `WARN`/`ERROR` line without an error code is a defect in the emitting code. |
| 12 | `duration_ms` | number or null | Elapsed time for the operation the event closes (extraction call, transform, load attempt). Null for instantaneous events such as `breaker.opened`. Feeds latency investigation behind MON-003, never replaces the histogram. |

## 3. Optional fields (proposed, closed list)

Optional fields come from a fixed list so the schema stays
governable; adding one is a reviewed change to this file, not a
developer improvisation.

| Field | When present |
|---|---|
| `company_code`, `plant` | Record or batch belongs to MC01/MC02/MC03, PL01-PL07 |
| `lineage_ref` | Load, DLQ and reconciliation events (D2/D5 join key) |
| `finsight_record_id` | Successful load and read-back events |
| `attempt` | Retry and replay events, counting from 0 per D4 backoff |
| `http_status` | FinSight or SAP Gateway HTTP outcomes |
| `records_count` | Batch events: extracted, transformed, loaded, held, dead-lettered counts |
| `mapping_id` | Transformation failures, naming the D3 MAP rule that fired |
| `dlq_id` | Dead-letter write, inspection and replay events (D4 envelope id) |
| `payload_hash` | Where D4 hash comparison decides replay or duplicate handling |
| `trace_id`, `span_id` | When tracing is sampled (brief Part A2.2 third pillar); correlation_id remains the audit key regardless |

## 4. Example records

Successful load (record level):

```json
{"timestamp":"2026-12-22T04:45:00.123Z","level":"INFO","service":"finsight-loader","environment":"prod","event":"load.record.succeeded","message":"Record loaded to FinSight","correlation_id":"3f9c1e2a-0000-4000-8000-000000000001","domain":"general-ledger","batch_id":"GL-20261222-1015","sap_document_ref":"1900001234/2026/001","error_code":null,"duration_ms":184,"company_code":"MC01","lineage_ref":"GL-MC01-1900001234-001","finsight_record_id":"FS-GL-884120","http_status":201}
```

Quarantined record (D4 DATA QUALITY, D5 rule hit):

```json
{"timestamp":"2026-12-22T04:45:31.456Z","level":"WARN","service":"transformation-engine","environment":"prod","event":"transform.record.quarantined","message":"Record quarantined, GST component missing","correlation_id":"3f9c1e2a-0000-4000-8000-000000000002","domain":"accounts-payable","batch_id":"AP-20261222-1015","sap_document_ref":"5100000456/2026/002","error_code":"ERR-MAP-001","duration_ms":12,"company_code":"MC02","mapping_id":"MAP-AP-003","dlq_id":"DLQ-AP-20261222-0007"}
```

Example identifiers above are illustrative shapes, not real Meridian
documents; no real SAP system exists in this project.

## 5. Level and sampling rules (proposed)

- `ERROR` means a record or batch failed and D4 handling engaged
  (retry, DLQ, breaker). `FATAL` means the service cannot continue
  (ERR-SYS-001/002 territory) and is always paired with an alert.
- `WARN` covers quarantines, holds, retry attempts and calendar
  deferrals that operators may need to see without being paged.
- No sampling of `WARN` and above, ever: at roughly 2.1M
  transactions a month the failure lines are the audit evidence.
  `INFO` success lines may be sampled per record only if volume
  forces it, and batch summary lines are never sampled; any
  sampling decision is an open question for Rajesh Venkataraman
  and Dr. Sanjay Kulkarni, because sampled logs weaken lineage
  narration.
- Calendar deferrals log at `INFO` with `error_code` ERR-EXT-002
  where extraction was rescheduled, so a quiet batch window reads
  as designed behaviour, not missing logs.

## 6. Pipeline, retention and access (proposed configuration)

- Containers write JSON to stdout; the ELK log pipeline (Filebeat
  or Fluent Bit shipper, Logstash parsing) validates the 12 fields
  at ingest and routes non-conforming lines to a quarantine index
  with a P3 alert, because a malformed log line during an incident
  is a second incident.
- Index naming `bridge-logs-YYYY.MM.DD` in the India region only
  (RBI localisation, D1 constraint C5); Kibana saved searches are
  provisioned for correlation_id, SAP document, domain plus error
  code, and batch id.
- Proposed retention: 30 days hot searchable, aligned with the D4
  DLQ hot window, then archived with the DLQ/lineage evidence in
  S3 Mumbai (KMS-encrypted). Final retention is Internal Audit's
  call (D5 open question) and is not asserted here as agreed.
- Access is role-based and audit-logged, matching DLQ inspection
  rules in D4: operators see operational fields, Internal Audit
  sees the full lineage narration, nobody sees payloads because
  none are logged.

## 7. How this is verified

Day 11 test scenarios exercise the standard: a planted failure must
be reconstructable from logs by `correlation_id` alone, and a
malformed line must land in the quarantine index. Until then the
check is structural: 12 mandatory fields, `correlation_id` among
them, examples parse as JSON and carry all 12 fields.
