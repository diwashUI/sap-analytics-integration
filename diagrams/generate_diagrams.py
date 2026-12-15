#!/usr/bin/env python3
"""Generate Draw.io XML + PNG for every architecture diagram from one data set.

Single source of truth: each diagram is defined once as boxes + edges below;
both the .drawio file (editable source) and the .png export are rendered from
that same data, so the two can never drift apart. Re-run after any edit:

    python3 diagrams/generate_diagrams.py

Coordinates are Draw.io style (origin top-left, y grows downward).
Box:  (id, x, y, w, h, title, subtitle, fill, stroke)  fill=None => boundary
Edge: (src, dst, label, src_side, dst_side, dashed, label_dx, label_dy)
      sides are 'n'/'s'/'e'/'w' or None for auto.
"""
import os
import xml.sax.saxutils as sx

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = ("#f5f5f5", "#666666")      # external system / person
SAP = ("#dae8fc", "#6c8ebf")      # SAP side
CORE = ("#d5e8d4", "#82b366")     # Integration Bridge containers
FIN = ("#ffe6cc", "#d79b00")      # FinSight side
BUS = ("#e1d5e7", "#9673a6")      # Kafka / event backbone
COMP = ("#d9e8f5", "#5b7fa6")     # components inside a container
ERR = ("#f8cecc", "#b85450")      # error / DLQ / exception paths
BND = (None, "#888888")           # boundary / zone


def B(i, x, y, w, h, t, s="", c=CORE):
    return (i, x, y, w, h, t, s, c[0], c[1])


def E(a, b, label="", sa=None, sb=None, dashed=False, dx=0, dy=0):
    return (a, b, label, sa, sb, dashed, dx, dy)


DIAGRAMS = {}

# ---------------------------------------------------------------- C4 Level 1
DIAGRAMS["DGM_C4_SystemContext"] = dict(
    title="C4 Level 1 — System Context: Integration Bridge (SAP S/4HANA to FinSight)",
    w=1460, h=960,
    boxes=[
        B("cfo", 60, 100, 260, 78, "CFO / Finance Users",
          "Ananya Krishnan · KPIs, plant P&L,\nreceivables ageing", EXT),
        B("ops", 400, 100, 260, 78, "Operations Director",
          "Fatima Al-Hassan · cost variance,\nproduction dashboards", EXT),
        B("audit", 740, 100, 260, 78, "Internal Audit",
          "Dr. Sanjay Kulkarni · lineage,\nreconciliation sign-off", EXT),
        B("it", 1080, 100, 300, 78, "Client IT / SAP Basis",
          "Rajesh Venkataraman, Priya Deshmukh\nstability, RFC limits, SLAs", EXT),
        B("meridian", 60, 250, 600, 500, "Meridian Manufacturing Ltd. — Pune DC (on-premises)", "", BND),
        B("sap", 100, 330, 250, 110, "SAP S/4HANA 2023 FPS02",
          "MC01 / MC02 / MC03 · 7 plants\n~2.1M transactions/month\nbatch delay today: 24 hours", SAP),
        B("ad", 380, 330, 240, 90, "Azure Active Directory",
          "~3,200 accounts · SSO / OIDC", EXT),
        B("nagios", 380, 500, 250, 85, "Nagios + Grafana",
          "existing monitoring (retained)", EXT),
        B("dw", 100, 500, 240, 85, "Snowflake Data Warehouse",
          "~15 TB historical · out of scope", EXT),
        B("oos", 100, 625, 520, 70, "Salesforce CRM · Siemens Opcenter MES",
          "context only — out of scope this phase", EXT),
        B("bridge", 740, 360, 320, 150, "Integration Bridge",
          "API Gateway · Kafka · Transformation Engine\nScheduler · Reconciliation Service\nMonitoring Stack\nAWS Mumbai — India only", CORE),
        B("finsight", 1140, 360, 280, 130, "Zetheta FinSight 4.2",
          "financial analytics platform\nAWS Mumbai", FIN),
        B("note", 740, 600, 680, 95, "Key constraints",
          "ODP delta max 1 / 30 min / provider · max 50 concurrent RFC\n"
          "no heavy extraction 01:00-04:30 IST (RGGBS000) · MPLS 450 Mbps,\n"
          "integration <=25% in business hours · data residency: India only", EXT),
    ],
    edges=[
        E("sap", "bridge", "ODP delta / CDS / OData / IDoc\n12 domains SRC-001..012", "s", "w", dy=36),
        E("bridge", "finsight", "REST API · OAuth 2.0\nidempotent loads DST-001..012", "e", "w", dx=-30, dy=-52),
        E("ad", "bridge", "SSO (human access)", "e", "n", dx=-40),
        E("ad", "finsight", "SSO", "n", "n", dx=120, dy=-34),
        E("bridge", "nagios", "metrics, alerts,\naudit wire-tap", "w", "e", dy=40),
        E("finsight", "cfo", "dashboards", "n", "s", dx=-210, dy=6),
        E("finsight", "ops", "dashboards", "n", "s", dx=-60, dy=26),
        E("bridge", "audit", "reconciliation\nreports", "n", "s", dx=90),
        E("it", "sap", "operates", "s", "n", dashed=True, dx=-270, dy=-12),
        E("it", "bridge", "operates", "s", "n", dashed=True, dx=80),
    ])

# ---------------------------------------------------------------- C4 Level 2
DIAGRAMS["DGM_C4_Container"] = dict(
    title="C4 Level 2 — Container Diagram: Integration Bridge (AWS Mumbai)",
    w=1560, h=980,
    boxes=[
        B("sap", 40, 380, 230, 120, "SAP S/4HANA 2023 FPS02",
          "Pune DC · SRC-001..012\nODP / CDS / OData / RFC / IDoc", SAP),
        B("ad", 40, 130, 230, 85, "Azure Active Directory", "OIDC / SSO for humans", EXT),
        B("finsight", 1290, 380, 230, 120, "Zetheta FinSight 4.2",
          "DST-001..012 · OAuth 2.0\nwebhook callbacks", FIN),
        B("audit", 1290, 130, 230, 85, "Internal Audit / Finance",
          "reconciliation reports", EXT),
        B("pager", 1290, 640, 230, 85, "PagerDuty",
          "alerts only — no financial data", EXT),
        B("bridge", 340, 230, 900, 640,
          "Integration Bridge — AWS Mumbai (ap-south-1), India only", "", BND),
        B("apigw", 380, 320, 240, 115, "API Gateway",
          "authN/Z, rate limiting, versioning\nwebhook receiver, idempotency guard", CORE),
        B("kafka", 680, 320, 240, 115, "Kafka (Amazon MSK)",
          "event backbone · topic per domain\nraw / validated / DLQ topics", BUS),
        B("recon", 980, 320, 240, 115, "Reconciliation Service",
          "control totals\n4-dimension checks", CORE),
        B("sched", 380, 560, 240, 115, "Scheduler",
          "polling consumer · SAP connector\nbatch-window + RFC governor", CORE),
        B("transform", 680, 560, 240, 115, "Transformation Engine",
          "mapping, GST/currency/fiscal rules\nvalidation, idempotent FinSight load", CORE),
        B("monitor", 980, 560, 240, 115, "Monitoring Stack",
          "Prometheus · Grafana\nELK · Alertmanager", CORE),
        B("store", 380, 740, 600, 80, "PostgreSQL (RDS, Multi-AZ) + S3 (Mumbai)",
          "checkpoints / delta tokens · audit lineage · idempotency keys · claim-check payloads", EXT),
    ],
    edges=[
        E("sched", "sap", "extract SRC-001..012\nmax 50 RFC · ODP 1/30 min", "w", "s", dy=30),
        E("sched", "kafka", "publish raw\ndomain events", "n", "s", dx=-70),
        E("kafka", "transform", "consume raw\n(content-based routing)", "s", "n", dx=85),
        E("transform", "finsight", "load DST-001..012\nOAuth 2.0, Idempotency-Key", "e", "s", dx=155, dy=92),
        E("finsight", "apigw", "webhooks: load ack / rejection", "w", "e", dx=335, dy=-58),
        E("apigw", "kafka", "webhook events", "e", "w", dy=-34),
        E("ad", "apigw", "OIDC", "e", "n", dx=-75, dy=-8),
        E("recon", "sap", "control totals", "n", "n", dx=-430, dy=-72),
        E("recon", "finsight", "record counts / sums", "e", "n", dx=20),
        E("recon", "audit", "batch / daily /\nmonthly reports", "n", "s", dx=40),
        E("monitor", "pager", "P1-P4 alerts", "e", "w"),
        E("transform", "store", "lineage + idempotency", "s", "n", dx=95),
        E("sched", "store", "delta checkpoints", "s", "n", dx=-95),
        E("monitor", "transform", "scrape metrics / logs\n(all containers)", "w", "e", dashed=True, dy=56),
    ])

# ---------------------------------------------------------------- C4 Level 3
def l3(name, title, boxes, edges):
    DIAGRAMS[name] = dict(title=title, w=1280, h=820, boxes=boxes, edges=edges)


l3("DGM_C4_Component_APIGateway",
   "C4 Level 3 — Components: API Gateway",
   [B("fin", 40, 330, 210, 95, "FinSight 4.2", "webhook callbacks", FIN),
    B("ad", 40, 120, 210, 80, "Azure AD", "OIDC tokens (humans)", EXT),
    B("kafka", 1030, 330, 210, 95, "Kafka", "webhook / control topics", BUS),
    B("mon", 1030, 120, 210, 80, "Monitoring Stack", "access logs, metrics", EXT),
    B("bnd", 310, 210, 660, 470, "API Gateway container", "", BND),
    B("auth", 350, 290, 270, 95, "AuthN / AuthZ",
      "OAuth 2.0 scope check (machine)\nOIDC validation (human)", COMP),
    B("rate", 660, 290, 270, 95, "Rate Limiter",
      "per-client token bucket\nX-RateLimit-* headers, 429", COMP),
    B("router", 350, 470, 270, 95, "Request Router",
      "URL path versioning /v1\nresource-oriented routes", COMP),
    B("idem", 660, 470, 270, 95, "Idempotency Guard",
      "Idempotency-Key dedupe\nreplay returns stored response", COMP),
    B("hook", 350, 590, 270, 70, "Webhook Receiver",
      "signature verify, ack fast, enqueue", COMP),
    B("tap", 660, 590, 270, 70, "Audit Wire-Tap",
      "correlation_id on every request", COMP)],
   [E("fin", "hook", "POST webhook", "e", "w", dy=20),
    E("ad", "auth", "OIDC", "e", "w"),
    E("auth", "rate", "", "e", "w"), E("rate", "router", "", "s", "n", dx=60),
    E("router", "idem", "", "e", "w"), E("idem", "kafka", "accepted events", "e", "s", dy=30),
    E("hook", "kafka", "enqueue", "e", "s", dy=60),
    E("tap", "mon", "structured logs", "e", "s", dashed=True)])

l3("DGM_C4_Component_Kafka",
   "C4 Level 3 — Components: Kafka Event Backbone (Amazon MSK)",
   [B("sched", 40, 200, 210, 85, "Scheduler", "raw event producer", CORE),
    B("apigw", 40, 430, 210, 85, "API Gateway", "webhook producer", CORE),
    B("trans", 1030, 200, 210, 85, "Transformation Engine", "consumer group per domain", CORE),
    B("recon", 1030, 430, 210, 85, "Reconciliation Service", "audit / totals consumer", CORE),
    B("bnd", 310, 150, 660, 530, "Kafka container (MSK, 3 brokers, TLS)", "", BND),
    B("topics", 350, 230, 270, 110, "Domain Topics",
      "meridian.sap.<domain>.raw.v1\npartition: company code + doc no.", COMP),
    B("schema", 660, 230, 270, 110, "Schema Registry",
      "JSON Schema per topic\nbackward-compatible evolution", COMP),
    B("dlq", 350, 430, 270, 110, "Dead Letter Topics",
      "meridian.sap.<domain>.dlq.v1\ninspect / replay (Day 8 design)", COMP),
    B("ret", 660, 430, 270, 110, "Retention & Compaction",
      "raw 7 days · DLQ 30 days\nclaim-check for large payloads", COMP),
    B("lag", 350, 580, 580, 70, "Consumer Lag Exporter",
      "lag, throughput, DLQ depth to Prometheus", COMP)],
   [E("sched", "topics", "publish raw", "e", "w"),
    E("apigw", "topics", "publish webhook", "e", "w", dy=24),
    E("topics", "trans", "consume", "e", "w"),
    E("topics", "recon", "wire-tap copy", "e", "w", dy=30),
    E("schema", "topics", "validates produce", "w", "e", dashed=True, dy=-30),
    E("trans", "dlq", "poison / failed records", "s", "e", dy=40),
    E("lag", "recon", "lag alerts", "e", "s", dashed=True)])

l3("DGM_C4_Component_TransformationEngine",
   "C4 Level 3 — Components: Transformation Engine",
   [B("kafka", 40, 330, 210, 95, "Kafka", "raw domain topics", BUS),
    B("fin", 1030, 200, 210, 95, "FinSight 4.2", "DST-001..012 REST load", FIN),
    B("store", 1030, 450, 210, 95, "PostgreSQL + S3",
      "lineage, idempotency,\nclaim-check payloads", EXT),
    B("bnd", 310, 150, 660, 560, "Transformation Engine container", "", BND),
    B("consumer", 350, 220, 270, 90, "Domain Consumers",
      "one consumer group per domain\nbulkhead isolation", COMP),
    B("validate", 660, 220, 270, 90, "Schema Validator",
      "structure, types, mandatory fields\ninvalid -> DLQ with reason", COMP),
    B("map", 350, 370, 270, 90, "Mapping Engine",
      "50+ field mappings (D3)\ncomposite keys, hierarchies", COMP),
    B("rules", 660, 370, 270, 90, "Business Rules",
      "currency (TCURR), fiscal period\nGST CGST/SGST/IGST preserved", COMP),
    B("enrich", 350, 520, 270, 90, "Enrichment",
      "vendor / customer master\nhierarchy flattening", COMP),
    B("loader", 660, 520, 270, 90, "Idempotent Loader",
      "OAuth 2.0, Idempotency-Key\ncircuit breaker, backoff+jitter", COMP),
    B("lineage", 350, 640, 580, 55, "Audit Lineage Writer",
      "SAP document number -> FinSight record id, every record", COMP)],
   [E("kafka", "consumer", "consume raw", "e", "w", dy=-30),
    E("consumer", "validate", "", "e", "w"), E("validate", "map", "", "s", "n", dx=60),
    E("map", "rules", "", "e", "w"), E("rules", "enrich", "", "s", "n", dx=-60),
    E("enrich", "loader", "", "e", "w"), E("loader", "fin", "POST load", "e", "s"),
    E("loader", "store", "lineage + keys", "e", "w"),
    E("lineage", "store", "audit trail", "e", "s", dashed=True)])

l3("DGM_C4_Component_Scheduler",
   "C4 Level 3 — Components: Scheduler (incl. SAP Connector)",
   [B("sap", 40, 330, 210, 110, "SAP S/4HANA",
      "ODP / CDS / OData\nRFC-BAPI / IDoc", SAP),
    B("kafka", 1030, 330, 210, 95, "Kafka", "raw domain topics", BUS),
    B("store", 1030, 560, 210, 85, "PostgreSQL", "delta checkpoints", EXT),
    B("bnd", 310, 150, 660, 560, "Scheduler container", "", BND),
    B("cron", 350, 220, 270, 90, "Calendar / Trigger",
      "ODP poll every 30 min per provider\nbatch + maintenance window guard", COMP),
    B("orch", 660, 220, 270, 90, "Job Orchestrator",
      "12 domain jobs, dependencies\ncatch-up after outage", COMP),
    B("gov", 350, 370, 270, 90, "Concurrency Governor",
      "token bucket: max 50 RFC total\nMPLS budget <=25% business hrs", COMP),
    B("conn", 660, 370, 270, 90, "SAP Connector Adapters",
      "ODP/CDS delta · OData (Gateway)\nRFC/BAPI · IDoc listener", COMP),
    B("chk", 350, 520, 270, 90, "Checkpoint Manager",
      "delta tokens, last-doc markers\nresume without duplicates", COMP),
    B("retry", 660, 520, 270, 90, "Retry Scheduler",
      "backoff with jitter, retry budget\nnever inside 01:00-04:30 window", COMP)],
   [E("cron", "orch", "", "e", "w"), E("orch", "gov", "", "s", "n", dx=-60),
    E("gov", "conn", "permit", "e", "w"),
    E("conn", "sap", "extract SRC-001..012", "w", "e", dy=-40),
    E("conn", "kafka", "publish raw events", "e", "w"),
    E("chk", "store", "persist tokens", "e", "s"),
    E("retry", "orch", "requeue", "n", "s", dashed=True, dx=70)])

l3("DGM_C4_Component_ReconciliationService",
   "C4 Level 3 — Components: Reconciliation Service",
   [B("sap", 40, 200, 210, 90, "SAP S/4HANA", "control totals per domain", SAP),
    B("fin", 40, 430, 210, 90, "FinSight 4.2", "loaded counts / sums", FIN),
    B("audit", 1030, 200, 210, 90, "Internal Audit", "Dr. Sanjay Kulkarni", EXT),
    B("kafka", 1030, 430, 210, 90, "Kafka / DLQ", "exception reprocessing", BUS),
    B("bnd", 310, 150, 660, 530, "Reconciliation Service container", "", BND),
    B("collect", 350, 230, 270, 100, "Control Total Collector",
      "counts, amount sums, hash totals\nper company code / period", COMP),
    B("compare", 660, 230, 270, 100, "Comparator",
      "Completeness · Accuracy\nTimeliness · Consistency", COMP),
    B("dq", 350, 420, 270, 100, "Data Quality Rules",
      "25+ rules (D5): null, format,\nrange, referential, business", COMP),
    B("exc", 660, 420, 270, 100, "Exception Queue",
      "mismatches with lineage links\nexception-based human review", COMP),
    B("report", 350, 570, 580, 70, "Report Generator",
      "batch / daily / monthly reconciliation reports (Appendix D format)", COMP)],
   [E("sap", "collect", "SAP totals", "e", "w"),
    E("fin", "collect", "FinSight totals", "e", "w", dy=26),
    E("collect", "compare", "", "e", "w"), E("compare", "exc", "breaks", "s", "n", dx=60),
    E("dq", "compare", "rule results", "n", "s", dashed=True, dx=-60),
    E("report", "audit", "signed reports", "e", "s"),
    E("exc", "kafka", "approved replay", "e", "w")])

l3("DGM_C4_Component_MonitoringStack",
   "C4 Level 3 — Components: Monitoring Stack",
   [B("all", 40, 330, 210, 110, "All Bridge Containers",
      "metrics, structured logs,\ncorrelation_id traces", CORE),
    B("pager", 1030, 200, 210, 90, "PagerDuty", "P1-P4 escalation", EXT),
    B("nagios", 1030, 430, 210, 90, "Nagios + Grafana",
      "existing Meridian monitoring", EXT),
    B("bnd", 310, 150, 660, 530, "Monitoring Stack container", "", BND),
    B("prom", 350, 230, 270, 100, "Prometheus",
      "scrape: throughput, lag, RFC use\nfreshness, error rates", COMP),
    B("graf", 660, 230, 270, 100, "Grafana",
      "12 panels MON-001..012 (D6)\n>2h stale yellow, >4h red", COMP),
    B("elk", 350, 420, 270, 100, "ELK Log Pipeline",
      "JSON logs, 12 mandatory fields\nsearch by correlation_id", COMP),
    B("alert", 660, 420, 270, 100, "Alertmanager",
      "15+ rules P1-P4 (D6)\ndedupe, silence in maint. windows", COMP),
    B("synth", 350, 570, 580, 70, "Freshness / Synthetic Checks",
      "end-to-end probe record; data-age SLO vs 4-hour promise", COMP)],
   [E("all", "prom", "scrape", "e", "w", dy=-30),
    E("all", "elk", "ship logs", "e", "w", dy=30),
    E("prom", "graf", "", "e", "w"), E("prom", "alert", "firing alerts", "s", "n", dx=60),
    E("alert", "pager", "page / notify", "e", "w"),
    E("graf", "nagios", "federate / link", "e", "w", dashed=True)])

# ------------------------------------------------------------------- network
DIAGRAMS["DGM_Network_Architecture"] = dict(
    title="Network Architecture — Pune DC (SAP) to AWS Mumbai (FinSight)",
    w=1520, h=980,
    boxes=[
        B("plants", 40, 120, 250, 90, "7 Plants PL01-PL07",
          "Pune · Nashik · Aurangabad · Ahmedabad\nRajkot · Chennai · Coimbatore", EXT),
        B("dc", 40, 280, 380, 470, "Meridian Pune Data Centre (on-premises)", "", BND),
        B("sapapp", 80, 360, 300, 95, "SAP S/4HANA App Servers",
          "MC01 / MC02 / MC03\nRFC + dialog users (protect: 50 cap)", SAP),
        B("sapgw", 80, 500, 300, 85, "SAP Gateway / ODP",
          "OData services, ODP providers\nTLS 1.2+", SAP),
        B("fw1", 80, 625, 300, 80, "Perimeter Firewall",
          "allow-list: Bridge egress IPs only\nRFC 33xx, HTTPS 443 (assumption)", EXT),
        B("mpls", 520, 430, 300, 130, "MPLS + SD-WAN Link",
          "450 Mbps shared, Pune DC to AWS Mumbai\nintegration budget <=25% business hours\n= 112.5 Mbps; bulk catch-up off-hours", BUS),
        B("aws", 920, 150, 560, 700, "AWS Mumbai (ap-south-1) — India only, RBI localisation", "", BND),
        B("alb", 960, 230, 220, 80, "ALB + WAF",
          "public subnet · webhook ingress", CORE),
        B("apigw", 1220, 230, 220, 80, "API Gateway", "private subnet", CORE),
        B("svc", 960, 370, 480, 110, "Bridge Services (private subnets, 2 AZs)",
          "Scheduler · Transformation · Reconciliation\nKafka (MSK, TLS 9093) · Monitoring", CORE),
        B("data", 960, 530, 480, 90, "Data Tier (private subnets)",
          "RDS PostgreSQL Multi-AZ · S3 + KMS (Mumbai)\nno data leaves India", EXT),
        B("fin", 960, 670, 480, 100, "Zetheta FinSight 4.2",
          "private connectivity (VPC peering / PrivateLink — assumption)\nREST DST-001..012, OAuth 2.0", FIN),
        B("ad", 520, 150, 300, 85, "Azure Active Directory",
          "OIDC over internet — identity only,\nno financial data", EXT),
        B("pager", 520, 680, 300, 85, "PagerDuty (SaaS)",
          "alert metadata only —\nno financial payloads", EXT),
    ],
    edges=[
        E("plants", "sapapp", "plant transactions", "s", "n", dx=-40),
        E("sapapp", "sapgw", "", "s", "n"),
        E("sapgw", "fw1", "", "s", "n"),
        E("fw1", "mpls", "IPsec VPN over MPLS\n(assumption)", "e", "w", dy=30),
        E("mpls", "svc", "extraction + control traffic\nQoS-marked, rate-shaped", "e", "w", dy=-40),
        E("alb", "apigw", "", "e", "w"),
        E("apigw", "svc", "", "s", "n", dx=80),
        E("svc", "data", "", "s", "n"),
        E("svc", "fin", "", "s", "n"),
        E("ad", "apigw", "OIDC", "e", "n", dx=40),
        E("svc", "pager", "alerts", "w", "e", dashed=True, dy=30),
    ])

# ---------------------------------------------------------------- deployment
DIAGRAMS["DGM_Deployment_Architecture"] = dict(
    title="Deployment Architecture — Integration Bridge on AWS Mumbai (ap-south-1)",
    w=1460, h=980,
    boxes=[
        B("cicd", 60, 110, 300, 90, "CI/CD",
          "GitHub Actions -> ECR image scan\n-> ECS deploy (blue/green)", EXT),
        B("alb", 560, 110, 340, 90, "Application Load Balancer + WAF",
          "webhook + admin ingress · TLS 1.2+", CORE),
        B("ad", 1100, 110, 300, 90, "Azure AD / Secrets Manager",
          "OIDC · OAuth client secrets · KMS keys", EXT),
        B("aza", 60, 280, 640, 420, "Availability Zone A (private subnets)", "", BND),
        B("azb", 760, 280, 640, 420, "Availability Zone B (private subnets)", "", BND),
        B("svca", 100, 360, 560, 110, "ECS Fargate Services (replicas)",
          "API Gateway · Scheduler (leader-elected) · Transformation\nReconciliation · Monitoring agents", CORE),
        B("svcb", 800, 360, 560, 110, "ECS Fargate Services (replicas)",
          "API Gateway · Scheduler (standby) · Transformation\nReconciliation · Monitoring agents", CORE),
        B("mska", 100, 510, 260, 90, "MSK Broker 1", "Kafka, replication factor 3", BUS),
        B("rdsa", 400, 510, 260, 90, "RDS PostgreSQL Primary",
          "checkpoints · lineage · idempotency", EXT),
        B("mskb", 800, 510, 260, 90, "MSK Brokers 2-3", "min.insync.replicas = 2", BUS),
        B("rdsb", 1100, 510, 260, 90, "RDS Standby (Multi-AZ)",
          "automatic failover", EXT),
        B("s3", 60, 760, 640, 100, "S3 (Mumbai) + AWS Backup",
          "claim-check payloads · DLQ archive · report exports\nversioned, KMS-encrypted, India only", EXT),
        B("obs", 760, 760, 640, 100, "Observability",
          "Prometheus · Grafana (MON-001..012) · ELK · Alertmanager -> PagerDuty", CORE),
        B("dr", 60, 890, 1340, 60, "Resilience note",
          "Multi-AZ within Mumbai only: cross-region DR would breach India data residency. "
          "Backups stay in ap-south-1; RTO/RPO targets in NFR draft (to confirm).", EXT),
    ],
    edges=[
        E("cicd", "svca", "deploy", "s", "n", dx=-80),
        E("alb", "svca", "", "s", "n", dx=-140),
        E("alb", "svcb", "", "s", "n", dx=140),
        E("ad", "svcb", "secrets / OIDC", "s", "n", dx=60, dashed=True),
        E("svca", "mska", "", "s", "n"), E("svcb", "mskb", "", "s", "n"),
        E("svca", "rdsa", "", "s", "n", dx=80),
        E("rdsa", "rdsb", "sync replication", "e", "w", dashed=True, dy=-30),
        E("svca", "s3", "payloads", "s", "n", dx=-160),
        E("svcb", "obs", "metrics / logs", "s", "n", dashed=True, dx=80),
    ])


# ------------------------------------------------------- data flow diagrams
# Day 3: four DFDs. Same box/edge data set renders Draw.io XML + PNG.
DIAGRAMS["DGM_DFD_RealtimeODPDelta"] = dict(
    title="Data Flow 1 — Near-Real-Time ODP Delta Sync (30-Minute Cadence)",
    w=1560, h=980,
    boxes=[
        B("sap", 40, 360, 250, 130, "SAP S/4HANA (Pune DC)",
          "ACDOCA / BSIK / BSID / EKKO / VBAK\nMC01 · MC02 · MC03 · 7 plants", SAP),
        B("odp", 40, 140, 250, 95, "ODP Providers / CDS Views",
          "delta queue per provider\nmax 1 extraction / 30 min", SAP),
        B("masters", 40, 620, 250, 95, "Master Data + Hierarchies",
          "LFA1 / KNA1 / CSKS / CEPC\nSETNODE / SETLEAF · TCURR", SAP),
        B("sched", 390, 360, 270, 130, "Scheduler + SAP Connector",
          "polling consumer · calendar guard\nno heavy extraction 01:00-04:30 IST\ngovernor: max 50 RFC, MPLS <=25%", CORE),
        B("kafka", 760, 360, 260, 130, "Kafka Raw Topics",
          "meridian.sap.<domain>.raw.v1\nkey: company code + doc no.\ncorrelation_id in header", BUS),
        B("transform", 1120, 360, 280, 130, "Transformation Engine",
          "validate · map (D3) · enrich\ncurrency / fiscal period rules\nGST CGST/SGST/IGST preserved", CORE),
        B("fin", 1120, 140, 280, 95, "FinSight 4.2 (AWS Mumbai)",
          "DST-001..012 REST load\nOAuth 2.0 · Idempotency-Key", FIN),
        B("store", 760, 620, 260, 95, "PostgreSQL + S3 (Mumbai)",
          "delta checkpoints · lineage\nclaim-check payloads", EXT),
        B("ack", 1120, 620, 280, 95, "Webhook Ack / Rejection",
          "via API Gateway, signature-checked\nload outcome per record", FIN),
        B("mon", 390, 620, 270, 95, "Monitoring Wire-Tap",
          "data age vs 4-hour promise\n>2h yellow · >4h red (D6)", CORE),
        B("note", 390, 140, 630, 95, "Cadence and freshness",
          "GL/AP/AR/PO/SO delta every 30 min; cost/profit centre, material\n"
          "ledger, inventory hourly (Day 1 domain plan). Worst-case freshness\n"
          "promise 4 hours; typical cycle = 30 min poll + pipeline minutes.", EXT),
    ],
    edges=[
        E("sap", "odp", "postings feed\ndelta queue", "n", "s", dx=-60),
        E("odp", "sched", "delta package\nSRC-001..012", "e", "n", dy=-30),
        E("masters", "sched", "masters first,\nthen transactions", "e", "s", dy=30),
        E("sched", "kafka", "publish raw events\n(one per SAP document)", "e", "w", dy=-48),
        E("kafka", "transform", "consume per domain\n(bulkhead isolation)", "e", "w", dy=-48),
        E("transform", "fin", "idempotent load", "n", "s"),
        E("fin", "ack", "async outcome", "e", "e", dx=55),
        E("ack", "store", "lineage: SAP doc no.\nto FinSight record id", "w", "e", dy=42),
        E("sched", "store", "checkpoint after\nbroker ack only", "s", "w", dx=40, dy=-60),
        E("kafka", "mon", "lag + throughput", "s", "e", dashed=True, dx=60, dy=-25),
        E("transform", "store", "idempotency keys", "s", "e", dashed=True, dx=-90, dy=10),
    ])

DIAGRAMS["DGM_DFD_BatchExtraction"] = dict(
    title="Data Flow 2 — Batch Extraction (Daily Domains, Catch-Up, Initial Load)",
    w=1560, h=980,
    boxes=[
        B("batch", 40, 130, 290, 100, "SAP Nightly Batch RGGBS000",
          "01:00-04:30 IST every night\nheavy extraction blackout", ERR),
        B("sap", 40, 360, 290, 130, "SAP S/4HANA (Pune DC)",
          "daily domains: fixed assets ANLA,\nbudget/actual COSP/COSS,\nhierarchies, TCURR, bank FEBKO/FEBEP", SAP),
        B("maint", 40, 620, 290, 95, "Maintenance Windows",
          "SAP 2nd/4th Sat 22:00-06:00 IST\nFinSight 1st Sun 02:00-06:00 IST", EXT),
        B("sched", 430, 360, 280, 130, "Scheduler Batch Jobs",
          "post-04:30 daily window\ncalendar guard + catch-up plan\nno burst past 50 RFC / MPLS 25%", CORE),
        B("stage", 810, 360, 260, 130, "Staging + Claim Check",
          "S3 Mumbai payload store\nKafka reference events\nchecksum + record count", BUS),
        B("transform", 1170, 360, 280, 130, "Transformation Engine",
          "full-file validation before load\ncontrol totals computed\nGST breakdown preserved", CORE),
        B("fin", 1170, 130, 280, 95, "FinSight 4.2 (AWS Mumbai)",
          "DST loads, idempotent\nre-runs never duplicate", FIN),
        B("recon", 810, 620, 260, 95, "Reconciliation Service",
          "batch control totals\nSAP vs FinSight (D5)", CORE),
        B("store", 430, 620, 280, 95, "PostgreSQL (Mumbai)",
          "batch checkpoints, run ledger\nresume point per domain", EXT),
        B("note", 430, 130, 640, 95, "When batch flow is used",
          "Daily/low-volume domains, bank statement sweep, hierarchy and\n"
          "exchange-rate refresh, initial historical load, and catch-up after\n"
          "maintenance or outage. Bulk transfer shaped off-hours, never in\n"
          "the 01:00-04:30 window.", EXT),
    ],
    edges=[
        E("batch", "sched", "blackout: jobs\nheld, not failed", "e", "n", dy=-35),
        E("sap", "sched", "batch extract\nSRC-009/010/011 + refs", "e", "w", dy=-52),
        E("maint", "sched", "pause + buffer,\nauto catch-up", "e", "s", dy=30),
        E("sched", "stage", "staged payload\n+ manifest", "e", "w", dy=-52),
        E("stage", "transform", "reference event", "e", "w", dy=-52),
        E("transform", "fin", "load after\nvalidation", "n", "s"),
        E("transform", "recon", "batch totals", "s", "e", dy=40),
        E("sched", "store", "run ledger +\nresume point", "s", "n"),
        E("recon", "store", "batch result\n+ breaks", "w", "e", dashed=True, dy=-42),
    ])

DIAGRAMS["DGM_DFD_ErrorRetry"] = dict(
    title="Data Flow 3 — Error Handling, Retry and Dead Letter Flow",
    w=1560, h=980,
    boxes=[
        B("src", 40, 140, 280, 100, "Extraction Errors",
          "SAP timeout, RFC limit,\nODP provider unavailable", ERR),
        B("val", 40, 360, 280, 110, "Validation / Mapping Errors",
          "schema, mandatory field,\nGST or currency rule break", ERR),
        B("load", 40, 620, 280, 110, "FinSight Load Errors",
          "429 / 500 / 503 / 504 transient\n409 duplicate · 422 business rule", ERR),
        B("classify", 420, 360, 270, 130, "Error Classifier",
          "TRANSIENT · PERMANENT\nDATA QUALITY · SYSTEM\nERR-* registry (D4, Day 8)", CORE),
        B("retry", 790, 140, 280, 110, "Retry Scheduler",
          "wait = min(cap, random(base,\nbase x 2^attempt)) jitter\nretry budget, never 01:00-04:30", CORE),
        B("breaker", 790, 360, 280, 110, "Circuit Breaker",
          "Closed / Open / Half-Open\nper dependency + domain\nprotects SAP dialog users", CORE),
        B("dlq", 790, 620, 280, 110, "Dead Letter Topics",
          "meridian.sap.<domain>.dlq.v1\n30-day retention, reason +\noriginal payload reference", ERR),
        B("ops", 1170, 360, 280, 130, "Exception Queue + Alerts",
          "operator inspection (D5/D6)\nP1-P4 via Alertmanager\nto PagerDuty, no payloads", EXT),
        B("replay", 1170, 620, 280, 110, "Approved Replay",
          "human approval, original\ncorrelation_id retained\nidempotent re-load", CORE),
        B("fin", 1170, 140, 280, 95, "FinSight 4.2",
          "409 = already loaded:\ntreat as success, no duplicate", FIN),
    ],
    edges=[
        E("src", "classify", "", "e", "n", dy=-40),
        E("val", "classify", "", "e", "w"),
        E("load", "classify", "", "e", "s", dy=40),
        E("classify", "retry", "transient:\nschedule retry", "n", "w", dy=-40),
        E("classify", "breaker", "failure rate\ntrips breaker", "e", "w"),
        E("classify", "dlq", "permanent / data quality:\nno blind retry", "s", "w", dy=45),
        E("retry", "fin", "retry load /\nre-extract", "e", "w"),
        E("breaker", "ops", "open breaker\npages on-call", "e", "w"),
        E("dlq", "ops", "inspect with\nlineage links", "e", "s", dx=-75, dy=15),
        E("ops", "replay", "approve fix\n+ replay", "s", "n"),
        E("replay", "dlq", "requeue to\nraw topic", "w", "e", dashed=True, dy=42),
    ])

DIAGRAMS["DGM_DFD_ReconciliationAudit"] = dict(
    title="Data Flow 4 — Reconciliation and Audit Lineage Flow",
    w=1560, h=980,
    boxes=[
        B("sap", 40, 140, 280, 100, "SAP Control Totals",
          "counts, amount sums, hash totals\nper company code / period / domain", SAP),
        B("fin", 40, 360, 280, 100, "FinSight Loaded Totals",
          "same dimensions as SAP side\nDST-001..012 read-back", FIN),
        B("lineage", 40, 620, 280, 110, "Audit Lineage Store",
          "PostgreSQL Mumbai: SAP doc no.\nto FinSight record id,\ncorrelation_id every hop", EXT),
        B("collect", 420, 250, 270, 130, "Control Total Collector",
          "batch / daily / monthly runs\nscheduled outside 01:00-04:30\nlightweight reads, RFC-capped", CORE),
        B("compare", 790, 250, 280, 130, "Comparator (D5)",
          "Completeness · Accuracy\nTimeliness · Consistency\ntolerances per dimension", CORE),
        B("dq", 790, 520, 280, 110, "Data Quality Rules",
          "25+ rules: null, format, range,\nreferential, cross-field, business\nGST totals must agree", CORE),
        B("exc", 1170, 250, 280, 120, "Exception Queue",
          "breaks with lineage links\nclassified, owned, aged\nexception-based human review", ERR),
        B("report", 1170, 520, 280, 110, "Reconciliation Reports",
          "batch / daily / monthly\nAppendix D format\nInternal Audit sign-off", EXT),
        B("audit", 1170, 760, 280, 90, "Internal Audit",
          "Dr. Sanjay Kulkarni\nsampling by correlation_id", EXT),
        B("replay", 420, 620, 270, 95, "Approved Replay",
          "missing / corrected records\nrequeued via DLQ path", CORE),
    ],
    edges=[
        E("sap", "collect", "", "e", "n", dy=-30),
        E("fin", "collect", "", "e", "w"),
        E("collect", "compare", "paired totals", "e", "w", dy=-38),
        E("compare", "exc", "breaks beyond\ntolerance", "e", "w", dy=-38),
        E("dq", "compare", "rule results", "n", "s", dashed=True),
        E("lineage", "exc", "trace each break\nto SAP document", "e", "s", dx=-190, dy=-45),
        E("compare", "report", "clean dimensions\n+ break summary", "e", "n", dy=45),
        E("report", "audit", "signed reports", "s", "n"),
        E("exc", "replay", "approved\ncorrection", "s", "e", dx=-270, dy=125),
        E("lineage", "report", "lineage evidence\npack", "e", "s", dashed=True, dx=260, dy=48),
    ])


# ------------------------------------------------------------------- render
def anchor(box, side):
    _, x, y, w, h = box[:5]
    return {"n": (x + w / 2, y), "s": (x + w / 2, y + h),
            "e": (x + w, y + h / 2), "w": (x, y + h / 2)}[side]


def auto_sides(a, b):
    ax, ay = a[1] + a[3] / 2, a[2] + a[4] / 2
    bx, by = b[1] + b[3] / 2, b[2] + b[4] / 2
    if abs(bx - ax) >= abs(by - ay):
        return ("e", "w") if bx > ax else ("w", "e")
    return ("s", "n") if by > ay else ("n", "s")


def render_png(name, d):
    fig, ax = plt.subplots(figsize=(d["w"] / 100, d["h"] / 100), dpi=150)
    ax.set_xlim(0, d["w"]); ax.set_ylim(d["h"], 0); ax.axis("off")
    ax.set_title(d["title"], fontsize=15, fontweight="bold", pad=14)
    boxes = {b[0]: b for b in d["boxes"]}
    def fit(text, width, cap, floor):
        longest = max(len(line) for line in text.split("\n"))
        return max(floor, min(cap, width * 0.58 / (0.62 * max(longest, 1))))

    for b in d["boxes"]:
        i, x, y, w, h, t, s, fill, stroke = b
        if fill is None:  # boundary
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=12",
                                        fc="none", ec=stroke, lw=1.4, linestyle=(0, (6, 4)), zorder=1))
            ax.text(x + 14, y + 24, t, fontsize=fit(t, w - 28, 10.5, 7.5),
                    fontweight="bold", color="#444444", zorder=2)
        else:
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=10",
                                        fc=fill, ec=stroke, lw=1.4, zorder=3))
            tlines, slines = t.count("\n") + 1, (s.count("\n") + 1 if s else 0)
            block = tlines * 16 + (6 + slines * 13 if s else 0)
            ty = y + (h - block) / 2 + tlines * 8
            ax.text(x + w / 2, ty, t, ha="center", va="center",
                    fontsize=fit(t, w - 16, 11, 7.5), fontweight="bold", zorder=4, linespacing=1.3)
            if s:
                ax.text(x + w / 2, ty + tlines * 8 + 6 + slines * 6.5, s, ha="center",
                        va="center", fontsize=fit(s, w - 16, 8.5, 6.8), color="#333333",
                        zorder=4, linespacing=1.35)
    for src, dst, label, sa, sb, dashed, dx, dy in d["edges"]:
        a, b = boxes[src], boxes[dst]
        da, db = auto_sides(a, b)
        p1, p2 = anchor(a, sa or da), anchor(b, sb or db)
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=13,
                                     color="#555555", lw=1.2, zorder=2,
                                     linestyle=(0, (5, 4)) if dashed else "solid",
                                     shrinkA=2, shrinkB=4))
        if label:
            ax.text((p1[0] + p2[0]) / 2 + dx, (p1[1] + p2[1]) / 2 + dy, label,
                    ha="center", va="center", fontsize=7.8, color="#222222", zorder=5,
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5), linespacing=1.25)
    fig.savefig(os.path.join(HERE, name + ".png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def render_drawio(name, d):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    cells.append(
        f'<mxCell id="title" value="{sx.escape(d["title"])}" '
        'style="text;html=1;fontSize=18;fontStyle=1;align=center;" vertex="1" parent="1">'
        f'<mxGeometry x="40" y="20" width="{d["w"] - 80}" height="30" as="geometry"/></mxCell>')
    for i, x, y, w, h, t, s, fill, stroke in d["boxes"]:
        val = sx.escape(t + ("\n" + s if s else "")).replace("\n", "&#xa;")
        if fill is None:
            style = (f"rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor=none;"
                     f"strokeColor={stroke};verticalAlign=top;align=left;fontStyle=1;")
        else:
            style = (f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};"
                     f"strokeColor={stroke};fontSize=12;")
        cells.append(f'<mxCell id="{i}" value="{val}" style="{style}" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    for n, (src, dst, label, sa, sb, dashed, dx, dy) in enumerate(d["edges"]):
        style = "edgeStyle=orthogonalEdgeStyle;html=1;fontSize=11;" + ("dashed=1;" if dashed else "")
        val = sx.escape(label).replace("\n", "&#xa;")
        cells.append(f'<mxCell id="e{n}" value="{val}" style="{style}" edge="1" parent="1" '
                     f'source="{src}" target="{dst}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    xml = ('<mxfile host="app.diagrams.net" modified="2026-12-14T00:00:00.000Z" '
           'agent="Diwash Shrestha" version="24.0.0" type="device">\n'
           f'  <diagram id="{name}" name="{sx.escape(d["title"])}">\n'
           f'    <mxGraphModel dx="{d["w"]}" dy="{d["h"]}" grid="1" gridSize="10" guides="1" '
           f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
           f'pageWidth="{d["w"]}" pageHeight="{d["h"]}" math="0" shadow="0">\n'
           '      <root>\n        ' + "\n        ".join(cells) +
           '\n      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n')
    with open(os.path.join(HERE, name + ".drawio"), "w") as f:
        f.write(xml)


if __name__ == "__main__":
    for name, d in DIAGRAMS.items():
        render_drawio(name, d)
        render_png(name, d)
        print("generated", name)
