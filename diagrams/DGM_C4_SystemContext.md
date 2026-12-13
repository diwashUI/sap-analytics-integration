# C4 Level 1 — System Context (Day 1 Draft)

Draft begun Day 1, Dec 13, 2026. Finalised Day 2 with Draw.io XML + PNG export
(`DGM_C4_SystemContext.drawio` / `.png`). This Mermaid version is the
version-controlled draft.

```mermaid
flowchart LR
    CFO["CFO / Finance users<br/>KPIs, plant P&L, receivables"]
    OPS["Operations Director<br/>cost variance dashboards"]
    AUDIT["Internal Audit<br/>lineage & reconciliation"]
    IT["Client IT / SAP Basis<br/>stability, RFC limits"]

    subgraph MERIDIAN["Meridian Manufacturing Ltd."]
        SAP["SAP S/4HANA 2023 FPS02<br/>Pune DC · MC01/MC02/MC03 · 7 plants<br/>~2.1M txn/month"]
        CRM["Salesforce CRM<br/>(out of scope)"]
        MES["Siemens Opcenter MES<br/>(out of scope)"]
        DW["Snowflake DW<br/>15TB historical"]
        AD["Azure Active Directory<br/>~3,200 accounts"]
        NAGIOS["Nagios + Grafana<br/>existing monitoring"]
    end

    BRIDGE["Integration Bridge<br/>API Gateway · Kafka · Transformation<br/>Scheduler · Reconciliation · Monitoring<br/>AWS Mumbai (India only)"]

    FINSIGHT["Zetheta FinSight 4.2<br/>financial analytics platform<br/>AWS Mumbai"]

    SAP -->|"ODP delta / CDS / OData / IDoc<br/>12 domains SRC-001..012<br/>max 1 delta / 30 min / provider"| BRIDGE
    BRIDGE -->|"REST API, OAuth 2.0, idempotent loads<br/>12 endpoints DST-001..012"| FINSIGHT
    AD -->|"human access / SSO"| BRIDGE
    AD -->|"human access / SSO"| FINSIGHT
    BRIDGE -->|"metrics, alerts, audit wire-tap"| NAGIOS
    FINSIGHT --> CFO
    FINSIGHT --> OPS
    BRIDGE -->|"reconciliation reports"| AUDIT
    IT -.->|"operates"| SAP
    IT -.->|"operates"| BRIDGE
```

## Reading notes

- One integration system ("Integration Bridge") sits between SAP and FinSight; its
  internal containers are designed on Day 2 (C4 Level 2).
- CRM, MES, and Snowflake are shown for context but are out of scope this phase.
- Network constraint: Pune DC → AWS Mumbai over shared 450 Mbps MPLS; integration
  budget ≤25% in business hours. Data residency: India only.
