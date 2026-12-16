# Changelog

Daily progress log for Project 1B. One entry per project day (Dec 13–27, 2026).

## Day 1 — Dec 13, 2026: Discovery, Repository Setup & Requirements Analysis

- Created repository `diwashUI/sap-analytics-integration` with the documented folder
  structure (`docs/`, `diagrams/`, `api-specs/`, `mappings/`, `tests/`, `stakeholder/`,
  `presentation/`) and naming conventions from the brief.
- Studied brief Part A (FDE role, SAP S/4HANA integration interfaces: ACDOCA, ODP, CDS
  views, RFC, IDoc, BAPI, OData) and Part B (Meridian Manufacturing simulation).
- Mapped Meridian's technology landscape and plant/company-code structure
  (`docs/DIS_Technology_Landscape_v1.md`).
- Reviewed all six stakeholder personas and recorded what each evaluates
  (`docs/DIS_Stakeholder_Matrix_v1.md`).
- Documented all 12 source data domains with SAP table references and proposed
  extraction frequencies that respect the 30-minute ODP restriction and the nightly
  batch window (`docs/DIS_Source_Data_Domains_v1.md`).
- Wrote the initial requirements document: business objectives, constraints, scope,
  and measurable success criteria (`docs/REQ_Initial_Requirements_v1.md`).
- Began the C4 Level 1 system context diagram (draft in Mermaid + Draw.io XML under
  `diagrams/`; finalised with PNG export on Day 2).

## Day 2 — Dec 14, 2026: Integration Architecture Design (C4 L1-L3)

- Completed the C4 Level 1 system context diagram (Draw.io XML + PNG) and
  designed the C4 Level 2 container diagram: API Gateway, Kafka,
  Transformation Engine, Scheduler (hosting the SAP Connector adapters),
  Reconciliation Service, Monitoring Stack, plus PostgreSQL/S3 stores.
- Drew C4 Level 3 component diagrams for all six containers, each with
  interface contracts (`docs/ARCH_Component_Interfaces_v1.md`): protocols,
  topic naming, idempotency keys, correlation_id lineage.
- Selected the technology stack with alternatives rejected per decision
  (`docs/ARCH_TechStack_Justification_v1.md`): MSK, TypeScript services,
  ECS Fargate, RDS PostgreSQL, Terraform, brief-mandated monitoring stack.
- Designed network architecture (Pune DC to AWS Mumbai over the 450 Mbps
  MPLS link, integration capped at 25% in business hours, India-only
  residency) and deployment architecture (2 AZs, Multi-AZ RDS, no
  cross-region DR because of RBI localisation), diagrams + narrative.
- Began the NFR document (21 requirements: 4-hour freshness, 50-RFC cap,
  30-minute ODP cadence, batch window, data-quality and audit targets),
  with proposed targets labelled for stakeholder confirmation on Day 3.
- All 10 diagrams are generated from one box/edge data set
  (`diagrams/generate_diagrams.py`) so Draw.io XML and PNG exports match;
  XML validated by parsing, PNGs checked visually for legibility.

## Day 3 — Dec 15, 2026: Data Flow & Sequence Diagrams, D1 Complete Draft

- Drew 4 data flow diagrams (Draw.io XML + PNG via the shared generator):
  near-real-time ODP delta (30-minute cadence), batch extraction (daily
  domains, catch-up, initial load, 01:00-04:30 IST blackout), error /
  retry / circuit breaker / DLQ, and reconciliation / audit lineage.
- Wrote 3 Mermaid sequence diagrams: happy-path sync, error + retry +
  DLQ with approved replay, and reconciliation mismatch traced through
  lineage to sign-off.
- Compiled `docs/D1_Integration_Architecture_v1.md`, the first complete
  D1 draft: problem, scope, constraints C1-C8, principles, C4 L1-L3,
  data and sequence flows, network/deployment, stack justification,
  21 NFRs, risk summary, assumptions and open questions.
- Added the risk register (`docs/RISK_Risk_Register_v1.md`): 15 scored
  risks with mitigation, contingency, owner and residual score; top
  three flagged for the CFO summary on Day 13.
- Verified: all 14 Draw.io XML files parse as well-formed XML, PNGs
  rendered and checked visually, Mermaid blocks structurally validated
  (participants, alt/loop/end balance), D1 image links resolve.

## Day 4 — Dec 16, 2026: API Specification, Source Endpoints (SAP)

- Specified all 12 source endpoints SRC-001..012 in
  `api-specs/API_SAP_Source_v1.yaml` (OpenAPI 3.0.3): GL, AP, AR, Cost
  Centre, Profit Centre, Material Ledger, PO, SO, Fixed Assets, Bank
  Statements, Budget/Actual, Inventory. Each endpoint records its SAP
  extraction mechanism (ODP/CDS, OData fallback, IDoc/file trigger),
  cadence, RFC bulkhead (47 of 50 allocated, 3 reserved), OAuth 2.0
  domain scope, cursor pagination, delta-token semantics, rate-limit
  headers and an example payload.
- Wrote `docs/API_Source_Endpoints_v1.md`: the connector-normalised
  contract decision (SAP does not expose these exact REST paths),
  endpoint catalogue, authentication, pagination, delta, rate limiting,
  the single error schema, and assumptions/open questions (Azure AD
  tenant, SAP authorisation objects, proposed limits, FEBKO/FEBEP and
  ANLP field verification, bank feed format).
- Added `api-specs/API_SAP_Source_Postman_v1.json`, a Postman v2.1
  collection with all 12 source requests generated from the YAML so
  paths and scopes match the contract exactly.
- Verified: YAML parses, 12 operations SRC-001..012 in order, all local
  $refs resolve, operationIds and scopes unique and matched, every
  endpoint carries pagination/delta parameters, documented error
  responses and an example whose fields match its schema. Postman JSON
  parses with 12 GET requests. Spectral lint is Day 5, with the
  destination endpoints.
