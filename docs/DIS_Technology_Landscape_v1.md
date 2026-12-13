# Meridian Manufacturing — Technology Landscape Map

Version 1.0 · Day 1, Dec 13, 2026 · Discovery output feeding D1 (Day 2–3).

## 1. Systems

| System | Product | Version | Role | Data volume | In integration scope |
|---|---|---|---|---|---|
| ERP | SAP S/4HANA | 2023 FPS02 | Core financial and operational data | ~2.1M transactions/month | **Source** |
| CRM | Salesforce Enterprise | Winter '24 | Customer orders and pipeline | ~45K records/month | No (future phase) |
| MES | Siemens Opcenter | 2023.1 | Shop floor production data | ~8.5M events/month | No (future phase) |
| Analytics | Zetheta FinSight | 4.2 | Financial analytics and reporting | Destination platform | **Destination** |
| Data warehouse | Snowflake Enterprise | Latest | Historical data storage | ~15TB cumulative | No (historical only) |
| Identity | Azure Active Directory | Latest | Authentication and authorisation | ~3,200 user accounts | Yes (human access) |
| Monitoring | Nagios + Grafana | — | Existing infrastructure monitoring | Client IT standard | Yes (feed into it) |
| Network | MPLS + SD-WAN | — | Inter-site connectivity | Avg 450 Mbps throughput | Yes (constraint C4) |

## 2. Plants and company codes

| Plant | Location | Company code | Primary products | Monthly transactions |
|---|---|---|---|---|
| PL01 | Pune, Maharashtra | MC01 | Automotive engine components | 480,000 |
| PL02 | Nashik, Maharashtra | MC01 | Transmission parts | 320,000 |
| PL03 | Aurangabad, Maharashtra | MC01 | Precision bearings | 280,000 |
| PL04 | Ahmedabad, Gujarat | MC02 | Aerospace fasteners | 190,000 |
| PL05 | Rajkot, Gujarat | MC02 | Industrial valves | 220,000 |
| PL06 | Chennai, Tamil Nadu | MC03 | Electronic control units | 340,000 |
| PL07 | Coimbatore, Tamil Nadu | MC03 | Hydraulic systems | 270,000 |

Total ~2.1M transactions/month. MC01 carries ~51% of volume, so extraction scheduling
and tenant routing must not let MC01 starve MC02/MC03 (bulkhead per company code).

## 3. SAP integration surface (Part A)

- **ACDOCA Universal Journal** — single source of truth for financial postings,
  replacing legacy BSEG/BSIS/BSIK reporting paths.
- **ODP (Operational Data Provisioning)** — delta extraction with change tracking and
  subscription model; delta token advances only on success. Restricted to one delta
  per 30 minutes per provider by SAP Basis.
- **CDS Views** — consumption views (C_*), interface views (I_*), custom views (Z_*/Y_*)
  with OData exposure annotations; preferred over direct table access.
- **RFC / BAPI** — synchronous programmatic interfaces; pool capped at 50 connections.
- **IDoc** — asynchronous standard format, e.g. bank statement and master data flows.
- **SAP Gateway / OData** — RESTful exposure of SAP data and operations.
- India localisation: GST (GSTR-1/2B/3B), Schedule III chart of accounts, TDS under
  Section 194, FEMA reporting, April–March fiscal year (variant V3, special periods
  13–16).

## 4. Network and residency

SAP production sits in the Pune data centre; FinSight runs in AWS Mumbai. The shared
MPLS link is 450 Mbps; integration budget is 25% (~112 Mbps) during business hours.
All financial data must remain in India (RBI localisation), so the integration layer
itself is hosted in AWS Mumbai and no payload, log, or DLQ record leaves the region.

## 5. Operational windows

- SAP batch RGGBS000: 01:00–04:30 IST nightly — extraction blackout.
- SAP maintenance: 2nd and 4th Saturday 22:00–06:00 IST.
- FinSight maintenance: first Sunday monthly 02:00–06:00 IST.
- Design consequence: scheduler knows all three windows; queues buffer during
  maintenance; catch-up deltas run after windows close, still inside freshness SLA
  for the next business morning.
