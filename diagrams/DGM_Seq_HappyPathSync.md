# Sequence Diagram 1 — Happy-Path Sync (ODP Delta to FinSight Load)

Day 3, Dec 15, 2026. One 30-minute delta cycle for a transactional domain
(example: SRC-001 General Ledger). Companion to
`DGM_DFD_RealtimeODPDelta.drawio`. Mermaid source below is the editable
original; it renders on GitHub and in any Mermaid viewer.

Key constraints shown: ODP delta at most once per 30 minutes per provider,
max 50 concurrent RFC connections, no heavy extraction 01:00–04:30 IST,
integration traffic at most 25% of the 450 Mbps MPLS link in business
hours, GST breakdown preserved, audit lineage SAP document number to
FinSight record.

```mermaid
sequenceDiagram
    autonumber
    participant SAP as SAP S/4HANA (Pune DC)
    participant SCH as Scheduler + SAP Connector
    participant KAF as Kafka (MSK, Mumbai)
    participant TRN as Transformation Engine
    participant FIN as FinSight 4.2 (DST-001)
    participant GW as API Gateway
    participant DB as PostgreSQL (Mumbai)

    Note over SCH: Calendar guard: not in 01:00-04:30 IST batch window,<br/>not in SAP/FinSight maintenance window
    SCH->>SCH: Acquire governor permit (RFC pool <= 50, MPLS <= 25%)
    SCH->>SAP: ODP delta request SRC-001 (last delta token)
    SAP-->>SCH: Delta package (ACDOCA postings, MC01/MC02/MC03)
    Note over SCH,SAP: Masters and hierarchies extracted<br/>before transactions in the same cycle
    loop Per SAP document
        SCH->>KAF: Publish raw event meridian.sap.gl.raw.v1<br/>key = company code + doc no., correlation_id header
        KAF-->>SCH: Broker ack (replication factor 3)
    end
    SCH->>DB: Advance delta checkpoint (only after broker ack)
    KAF->>TRN: Consume raw events (GL consumer group, bulkhead)
    TRN->>TRN: Validate schema and mandatory fields
    TRN->>TRN: Map fields (D3), currency via TCURR,<br/>fiscal period, preserve CGST/SGST/IGST
    TRN->>FIN: POST load DST-001, OAuth 2.0,<br/>Idempotency-Key = gl:MC01:docno:fiscalyear
    FIN-->>TRN: 201 Created (FinSight record id)
    TRN->>DB: Write lineage SAP doc no. to FinSight record id<br/>+ idempotency key (same transaction)
    TRN-->>KAF: Commit offset (only after load or DLQ)
    FIN->>GW: Webhook load acknowledgement (signed)
    GW->>KAF: Enqueue webhook event meridian.bridge.webhook.v1
    Note over GW,KAF: Duplicate webhook delivery is deduped<br/>by the Idempotency Guard
```

## Reading notes

- The delta checkpoint advances only after the broker acknowledges the raw
  events, so a crash mid-cycle re-extracts the same delta instead of losing
  it. Re-extraction is safe because the FinSight load is idempotent.
- The Kafka offset commits only after a confirmed load (or a DLQ write), so
  at-least-once delivery plus the idempotent receiver gives an
  exactly-once effect in FinSight.
- `correlation_id` is created at extraction and carried in Kafka headers,
  HTTP headers and every log line; it is the audit lineage key.
- Typical freshness: 30-minute poll cadence plus pipeline minutes. The
  committed promise is 4 hours worst case (NFR-01); monitoring alerts at
  more than 2 hours stale (yellow) and more than 4 hours (red), D6.
