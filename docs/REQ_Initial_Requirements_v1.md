# Initial Requirements — SAP S/4HANA to FinSight Integration

Version 1.0 · Day 1, Dec 13, 2026 · Discovery output, refined through Days 2–3 into D1.

## 1. Business problem

Meridian Manufacturing Ltd. (INR 2,400 crore revenue, 7 plants, ~2.1M SAP transactions
per month) runs SAP S/4HANA 2023 FPS02 as its core ERP, but financial data reaches the
Zetheta FinSight analytics platform in batch mode with a **24-hour delay**. The CFO
cannot see plant-level financial performance, receivables exposure, or cost variance
until the next day, which slows pricing, credit, and production decisions across
Maharashtra, Gujarat, and Tamil Nadu operations.

## 2. Business objectives

1. Reduce financial data freshness lag from 24 hours to **4 hours or better** for all
   12 in-scope domains (83% improvement; tighter per-domain targets in §6).
2. Eliminate manual reconciliation effort between SAP and FinSight through automated,
   exception-based reconciliation with a complete audit trail.
3. Give each stakeholder group a view they trust: CFO (KPIs, ROI), VP IT (stability,
   SLA), SAP Basis (no production impact), Platform Engineering (stable API contracts),
   Internal Audit (lineage and controls), Operations (cost allocation accuracy).
4. Build the integration so it survives failure gracefully: no data loss, no duplicate
   postings in analytics, automatic recovery from transient faults.

## 3. Scope

In scope — 12 source domains from SAP S/4HANA to 12 FinSight destination endpoints:
General Ledger, Accounts Payable, Accounts Receivable, Cost Centre Accounting, Profit
Centre Accounting, Material Ledger, Purchase Orders, Sales Orders, Fixed Assets, Bank
Statements, Budget/Actual, Inventory. Three company codes (MC01, MC02, MC03), seven
plants (PL01–PL07).

Out of scope for this phase: CRM (Salesforce) and MES (Siemens Opcenter) integration,
Snowflake historical migration, write-back from FinSight into SAP, and any processing
outside the Indian AWS region. These are noted as extensibility paths in D1.

## 4. Constraints (non-negotiable, from client environment)

| # | Constraint | Design consequence |
|---|---|---|
| C1 | SAP nightly batch RGGBS000, 01:00–04:30 IST; no heavy extraction | Scheduler blackout window; catch-up deltas after 04:30 |
| C2 | Max 50 concurrent RFC connections for integration | Connection pool cap with bulkheads per domain |
| C3 | ODP delta extraction max once per 30 min per provider | Freshness floor of ~30 min; polling consumer pattern |
| C4 | 450 Mbps MPLS Pune→AWS Mumbai shared; integration ≤25% in business hours | Payload compression, delta-only transfer, bandwidth budget ~112 Mbps peak |
| C5 | SAP maintenance 2nd/4th Sat 22:00–06:00 IST; FinSight 1st Sun 02:00–06:00 IST | Maintenance-aware scheduling, buffered queues, no data loss |
| C6 | RBI data localisation: financial data stays in India | AWS Mumbai only; no cross-border processing or support access |
| C7 | Full audit lineage SAP document number → FinSight record | Correlation IDs and wire-tap audit capture at every stage |
| C8 | GST breakdown (CGST/SGST/IGST) preserved in amount transformations | Tax fields are mandatory mapping outputs, validated on load |

## 5. Functional requirements (summary, detailed in D2/D3)

- FR1: Delta extraction per domain via ODP/CDS views where available; RFC/BAPI, IDoc,
  or OData where the domain requires it. Delta token advances only on confirmed load.
- FR2: 50+ field-level mappings with transformation, validation, and error handling per
  field, including currency conversion (TCURR), Indian fiscal period mapping
  (Apr–Mar, special periods 13–16), and hierarchy flattening.
- FR3: Idempotent loading into FinSight (Idempotency-Key on POST) so retries never
  duplicate analytics records.
- FR4: Error handling per class (transient, permanent, data quality, system) with
  exponential backoff + jitter, circuit breakers, and a dead-letter queue with
  inspection and reprocessing.
- FR5: Reconciliation on four dimensions (completeness, accuracy, timeliness,
  consistency) at batch, daily, and monthly cadence, exception-based human review.
- FR6: Monitoring dashboard (12 panels) and 15+ alerting rules with P1–P4 severities;
  structured JSON logs with correlation IDs.
- FR7: OAuth 2.0 authentication to FinSight with automatic token refresh; Azure AD as
  the identity source for human access.

## 6. Success criteria (measurable)

| Criterion | Target | Source |
|---|---|---|
| Data freshness, GL/AP/AR | ≤ 1 hour lag in business hours | C3 floor + load time |
| Data freshness, all domains | ≤ 4 hours lag | CFO promise (83% better than 24h) |
| Completeness | > 99.5% non-null mandatory fields | DAMA targets, brief Part A4 |
| Accuracy | > 99.9% source/target value match | Part A4 |
| Consistency | 100% cross-references resolve | Part A4 |
| Timeliness | > 98% batches inside SLA window | Part A4 |
| Validity | > 99% records pass all validation rules | Part A4 |
| Uniqueness | 100% unique business keys in target | Part A4 |
| Reconciliation | Zero unexplained breaks; debit = credit per document | Double-entry rule |
| SAP production impact | Zero dialog-user blocking; RFC pool ≤ 50 | C2 |
| Bandwidth | ≤ 25% of 450 Mbps in business hours | C4 |
| Recovery | Automatic recovery from transient failure; rollback < 15 min | Part A7 |

## 7. Assumptions

- FinSight API supports OAuth 2.0 client credentials, idempotency keys, and the error
  codes listed in brief Appendix B.
- Custom CDS views (Z_*) can be transported into SAP production through Meridian's
  normal change process (CAB approval).
- Company codes MC01/MC02/MC03 map to separate FinSight tenants or tenant partitions;
  routing rule confirmed on Day 5 (multi-company test TST-FNC-004).
- Exchange rates come from SAP TCURR; no external rate feed in this phase.

## 8. Open questions for stakeholders

1. CFO: is a 4-hour freshness promise sufficient for month-end close, or is a
   close-period fast lane (30-minute cycle for GL only) required?
2. SAP Basis: which ODP providers already exist for ACDOCA delta, and what package
   size limits apply?
3. Platform Engineering: FinSight rate limits per endpoint and maximum batch payload
   size (drives claim-check threshold)?
4. Internal Audit: retention period for audit lineage records and DLQ payloads?
5. Operations: cost centre hierarchy depth in production (test plan assumes 7 levels)?
