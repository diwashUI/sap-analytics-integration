# Technology Stack Selection and Justification (Day 2)

**Status:** Day 2 working document, Dec 14, 2026; folded into D1 on Day 3.
Each decision states the choice, why it fits Meridian's constraints, and the
alternatives rejected. Brief-mandated items (Kafka, Prometheus/Grafana/ELK/
PagerDuty, OpenAPI 3.0, Draw.io, Mermaid) are marked **[brief]**; the rest are
design decisions by the FDE, with assumptions labelled.

## Decisions

| # | Area | Choice | Why | Alternatives rejected |
|---|---|---|---|---|
| 1 | Message broker **[brief]** | Apache Kafka on Amazon MSK (3 brokers, RF=3, min.insync.replicas=2) | Replayable log suits audit lineage and maintenance-window buffering; per-domain topics + partition keys give ordering per document; managed MSK keeps data in Mumbai with less ops | RabbitMQ: queue semantics delete on consume, weaker replay/audit. SQS: no ordering per key at this granularity, 14-day cap, no log replay. EventBridge: event routing, not a data pipeline backbone |
| 2 | Service runtime | TypeScript on Node.js 20 (Fastify), one codebase, per-container entrypoints | I/O-bound integration work; shared mapping/validation types with the OpenAPI contracts; single language keeps a small FDE team productive | Java/Spring: stronger SAP JCo story but slower delivery for this team; kept only as an optional RFC sidecar (assumption). Python: fine for ETL, weaker long-running service ergonomics here. Go: good performance, smaller hiring pool for this client context |
| 3 | SAP connectivity | ODP/CDS delta first, OData via SAP Gateway second, RFC/BAPI and IDoc where the domain requires it | ODP delta respects the 30-min Basis rule and minimises SAP load; OData is firewall-friendly HTTPS; RFC reserved for domains with no ODP provider, capped by the 50-connection governor | Direct table reads (ACDOCA etc.): bypasses SAP authorisations and delta logic, unacceptable to Basis/audit. SAP PI/PO or CPI: capable, but new licence + skills at Meridian and still needs the same transformation/reconciliation design |
| 4 | Compute | ECS Fargate, services across 2 AZs in Mumbai | No node patching for a small team; per-container scaling (Transformation scales, Scheduler leader-elected single active) | EKS: more control, more operational surface than this workload needs. EC2: patching and capacity toil. Lambda: 15-min limit and cold starts fight long extractions and Kafka consumers |
| 5 | State store | RDS PostgreSQL Multi-AZ | Checkpoints, idempotency keys, lineage and reconciliation state are relational and need transactions (exactly-once effect with the loader) | DynamoDB: awkward joins for reconciliation/lineage queries. MongoDB: no benefit for this schema, another system to run. Redis alone: not durable enough for checkpoints/lineage |
| 6 | Object storage | S3 (Mumbai), KMS-encrypted, versioned | Claim-check payloads, DLQ archive, report exports; stays in India | EBS/EFS: tied to compute, worse durability story for audit artefacts |
| 7 | API layer | API Gateway container (own service behind ALB + WAF) | Webhook signature verification, idempotency guard and wire-tap are custom logic; one container keeps them with the domain code | AWS API Gateway alone: good edge, but idempotency/lineage logic would scatter into Lambdas. Kong/Apigee: capable, extra platform to operate or licence |
| 8 | Schema governance | JSON Schema in a schema registry, backward-compatible evolution | Matches REST/JSON contracts in D2; producers/consumers deploy independently | Avro: compact, but adds a second schema language beside OpenAPI JSON. No registry: silent breaking changes, rejected |
| 9 | Monitoring **[brief]** | Prometheus + Grafana + ELK + Alertmanager to PagerDuty | Brief-specified; federates with Meridian's existing Nagios + Grafana instead of replacing it | CloudWatch only: weaker dashboards/alert routing for 12-panel spec. Datadog/New Relic: SaaS data-residency questions for financial telemetry |
| 10 | IaC / CI-CD | Terraform + GitHub Actions to ECR, blue/green ECS deploys | Reviewable infrastructure, reproducible Mumbai-only deployment, rollback in D8 | Console-built infra: unreviewable, unrepeatable. CloudFormation: viable, Terraform chosen for module reuse (assumption: team preference) |
| 11 | API specification **[brief]** | OpenAPI 3.0 YAML, Spectral lint zero errors, Postman collection | Contract-first for Marcus Wei (platform) and Priya Deshmukh (Basis); lint gate in CI | Hand-written Word/PDF specs: drift from implementation, not testable |
| 12 | Diagrams **[brief]** | Draw.io XML + PNG (C4/network/deployment), Mermaid (sequences, Day 3) | Editable source + rendered image from one data set (`generate_diagrams.py`), version-controlled | PNG-only screenshots: uneditable. Visio: licence + poor diff story |

## Cross-cutting rules

- **Residency:** every choice above runs in AWS Mumbai (ap-south-1) or
  on-premises Pune. SaaS touchpoints (PagerDuty, GitHub) carry no financial
  payloads, only alert metadata and code.
- **Security:** TLS 1.2+ everywhere, OAuth 2.0 client credentials for
  machine-to-machine (FinSight), OIDC via Azure AD for humans, secrets in
  AWS Secrets Manager, KMS encryption at rest.
- **Resilience defaults (brief Part A):** timeouts 5 s API / 30 s batch,
  exponential backoff with jitter, circuit breaker per dependency, bulkhead
  per domain, retry budget. Detailed in D4 (Day 8).
- **Cost posture:** managed services (MSK, RDS, Fargate) trade a higher unit
  price for near-zero platform toil, right for a mid-sized manufacturer
  without a dedicated platform team. No cloud spend is incurred by this
  design project itself; sizing is validated in the NFR draft.
