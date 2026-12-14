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
