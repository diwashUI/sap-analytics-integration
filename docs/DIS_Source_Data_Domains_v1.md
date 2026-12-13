# Source Data Domains — 12 SAP Domains, Tables, Extraction Frequencies

Version 1.0 · Day 1, Dec 13, 2026 · Discovery output; specified as SRC-001..012 on Day 4,
mapped on Days 6–7. Frequencies are proposed design values respecting constraint C3
(ODP delta at most once per 30 minutes per provider) and C1 (no heavy extraction
01:00–04:30 IST). Final frequencies confirmed in D1/D2.

| ID | Domain | Primary SAP tables (brief Appendix A) | Proposed extraction | Method (proposed) |
|---|---|---|---|---|
| SRC-001 | General Ledger | ACDOCA, BKPF, BSEG | Delta every 30 min | ODP via custom CDS view on ACDOCA |
| SRC-002 | Accounts Payable | BSIK, LFA1, LFC1 | Delta every 30 min | ODP delta (open items) + master data delta |
| SRC-003 | Accounts Receivable | BSID, KNA1, KNC1 | Delta every 30 min | ODP delta (open items) + master data delta |
| SRC-004 | Cost Centre Accounting | CSKS, CSKT, COSP, COSS | Delta hourly; hierarchy daily | ODP delta; hierarchy via SETNODE/SETLEAF |
| SRC-005 | Profit Centre Accounting | CEPC, CEPCT | Delta hourly; hierarchy daily | ODP delta; hierarchy via SETNODE/SETLEAF |
| SRC-006 | Material Ledger | ACDOCA (ML postings), MBEW | Delta hourly | ODP via CDS view |
| SRC-007 | Purchase Orders | EKKO, EKPO, EKET | Delta every 30 min | ODP delta / OData |
| SRC-008 | Sales Orders | VBAK, VBAP, VBEP | Delta every 30 min | ODP delta / OData |
| SRC-009 | Fixed Assets | ANLA, ANLZ, ANLP | Delta daily (post-batch) | ODP delta, low volume |
| SRC-010 | Bank Statements | FEBKO, FEBEP | On arrival + daily sweep | IDoc / file-triggered load |
| SRC-011 | Budget / Actual | COSP, COSS (plan vs actual) | Delta daily; budget on change | ODP delta |
| SRC-012 | Inventory | MBEW, MARD | Delta hourly | ODP delta |

Cross-domain reference data: TCURR (exchange rates, daily + on-demand refresh),
SETNODE/SETLEAF (cost/profit centre hierarchies).

## Notes and cautions

- ACDOCA is the Universal Journal and the preferred GL source; BSEG is retained in the
  spec only where line-item detail not present in ACDOCA is required, with justification.
- Some Appendix A key-field names appear garbled in the brief PDF (e.g. FEBEP/FEBKO
  fields, ANLP period fields). Field names will be verified against SAP documentation
  during Day 4 specification and corrections noted in D2; do not copy them blindly.
- Master data (vendor LFA1/LFC1, customer KNA1/KNC1, cost/profit centre masters) must
  sync ahead of transactional data or referential-integrity checks (D5) will route
  valid postings to the business exception queue. Extraction order per cycle:
  masters → hierarchies → transactions → reconciliation.
- Volume shape: MC01 ≈ 51% of transactions. Per-company-code bulkheads and separate
  delta subscriptions prevent one company code's backlog from delaying the others.
