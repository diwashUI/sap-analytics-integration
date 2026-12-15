# Sequence Diagram 3 — Reconciliation Run and Mismatch Handling

Day 3, Dec 15, 2026. Daily reconciliation for one domain and company code,
with a completeness break traced through audit lineage to an approved
replay. Companion to `DGM_DFD_ReconciliationAudit.drawio`. Dimensions,
tolerances, report formats and the 25+ data-quality rules are specified in
D5 (Day 9); report layout follows brief Appendix D.

Reconciliation reads are lightweight and RFC-capped like extraction, and
never run as heavy queries inside the 01:00–04:30 IST batch window.

```mermaid
sequenceDiagram
    autonumber
    participant REC as Reconciliation Service
    participant SAP as SAP S/4HANA (Pune DC)
    participant FIN as FinSight 4.2
    participant DB as Lineage Store (PostgreSQL)
    participant EXC as Exception Queue
    participant AUD as Internal Audit (Dr. Kulkarni)
    participant KAF as Kafka Raw / DLQ Topics

    Note over REC: Daily run after batch window,<br/>per domain x company code x fiscal period
    REC->>SAP: Control totals SRC-003 AR, MC01<br/>(count, amount sum, hash total)
    SAP-->>REC: SAP totals (BSID open items)
    REC->>FIN: Loaded totals DST-003, MC01<br/>(same dimensions)
    FIN-->>REC: FinSight totals
    REC->>REC: Compare 4 dimensions: Completeness,<br/>Accuracy, Timeliness, Consistency
    REC->>REC: Run data-quality rules (D5),<br/>incl. CGST/SGST/IGST totals agree

    alt All dimensions within tolerance
        REC->>AUD: Daily reconciliation report (Appendix D)<br/>zero unexplained breaks
        AUD-->>REC: Sign-off recorded
    else Completeness break: SAP count greater than FinSight
        REC->>EXC: Raise break with dimensions,<br/>amount difference, ageing clock
        REC->>DB: Trace by correlation_id:<br/>which SAP documents have no FinSight record?
        DB-->>REC: Missing doc numbers + DLQ references
        EXC->>AUD: Exception with lineage links<br/>(exception-based human review)
        AUD->>EXC: Approve replay of missing records
        EXC->>KAF: Requeue original payloads,<br/>original correlation_id retained
        KAF-->>REC: Replay loaded (idempotent)
        REC->>FIN: Re-read loaded totals DST-003, MC01
        FIN-->>REC: Totals now agree with SAP
        REC->>AUD: Updated report: break closed,<br/>root cause and replay evidence attached
        AUD-->>REC: Sign-off recorded
    end
```

## Reading notes

- Control totals are compared on identical dimensions (domain, company
  code, fiscal period) so a break is always attributable to a named slice
  of data, never a vague global difference.
- The lineage store answers "which SAP documents are missing?" directly,
  because every FinSight record carries its SAP document number and
  `correlation_id`. No manual spreadsheet matching.
- Breaks are classified by dimension: Completeness (missing/extra
  records), Accuracy (amount or GST mismatch), Timeliness (loaded outside
  the freshness SLA), Consistency (broken cross-references, for example a
  posting whose vendor master never arrived).
- Humans touch only exceptions. The happy path (totals agree) produces a
  signed report with no operator action, which is the CFO objective of
  eliminating manual reconciliation effort.
- Retention period for lineage records and DLQ payloads is an open
  question for Internal Audit (recorded in D1), not assumed here.
