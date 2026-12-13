# Stakeholder Matrix — Who Evaluates What

Version 1.0 · Day 1, Dec 13, 2026 · Discovery output; drives D9 on Day 13.

| Persona | Role | Communication style | What they evaluate | Primary document |
|---|---|---|---|---|
| Ananya Krishnan | CFO, Meridian | No jargon; KPIs, ROI, timelines | Business value, data freshness promises, risk communication | D9 Executive Summary (1–2 pp) |
| Rajesh Venkataraman | VP IT Infrastructure | Technical detail, risk assessment, SLA focus | System stability impact, security compliance, change management | D9 Technical Handoff (5–8 pp) |
| Priya Deshmukh | SAP Basis Administrator | SAP language: transaction codes, OSS notes | Performance impact on SAP, RFC limits, transport management | D9 Technical Handoff §1, §3 |
| Marcus Wei | Zetheta Platform Engineer | API specs, JSON schemas, developer language | API contract stability, throughput, schema compatibility | D9 Design Review (3–5 pp), D2 |
| Dr. Sanjay Kulkarni | Head of Internal Audit | Control frameworks, compliance language | Data integrity, audit trail, reconciliation accuracy | D5, D9 handoff §4 |
| Fatima Al-Hassan | Manufacturing Operations Director | Operational dashboards, variance reports | Cost allocation accuracy, production variance analysis | D6 dashboard spec, D3 cost mappings |

## Implications for design work

- Every deliverable names its primary reader; CFO-facing text never carries SAP table
  names, Basis-facing text always does.
- Freshness promises made to the CFO (≤4h, ≤1h for GL/AP/AR) must be provable from the
  ODP 30-minute restriction and the monitoring panels MON-001/MON-009.
- Audit lineage (SAP document number → FinSight record) is a first-class requirement,
  not a logging afterthought: correlation IDs from extraction to load.
- Cost centre hierarchy flattening quality is judged by Operations through variance
  reports, so D3 cost mappings need worked examples, not just rules.
