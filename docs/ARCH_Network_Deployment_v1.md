# Network and Deployment Architecture (Day 2)

**Status:** Day 2 working document, Dec 14, 2026; folded into D1 on Day 3.
Diagrams: `diagrams/DGM_Network_Architecture.*`,
`diagrams/DGM_Deployment_Architecture.*` (Draw.io XML + PNG).

## 1. Network architecture

Three zones: Meridian Pune DC (on-premises), the MPLS/SD-WAN link, and AWS
Mumbai (ap-south-1). All financial data stays inside India at every hop.

| Hop | Path | Controls |
|---|---|---|
| Plants PL01-PL07 to SAP | Existing plant WAN into Pune DC | Unchanged by this project; SAP dialog users protected by the 50-RFC cap |
| SAP app servers / Gateway / ODP | Pune DC LAN | TLS 1.2+ on OData; RFC only from Bridge egress IPs (allow-list) |
| Pune DC to AWS Mumbai | MPLS + SD-WAN, 450 Mbps shared; IPsec VPN termination in Mumbai (assumption, see below) | Integration shaped to <=25% (112.5 Mbps) in business hours by the Scheduler governor, QoS-marked; bulk catch-up off-hours; no heavy extraction 01:00-04:30 IST |
| Bridge ingress | ALB + WAF in public subnet, services in private subnets across 2 AZs | Only webhook/admin traffic is internet-facing; Kafka (TLS 9093), RDS and S3 are private-only |
| Bridge to FinSight | Private connectivity, VPC peering or PrivateLink (assumption) | REST DST-001..012 with OAuth 2.0; fallback is TLS to FinSight's public endpoint with IP allow-listing |
| Identity | Azure AD OIDC over internet | Identity assertions only, no financial data |
| Alerting | Alertmanager to PagerDuty SaaS | Alert metadata only, no financial payloads, so residency is not breached |

Ports (design values, to confirm with Rajesh Venkataraman / Priya Deshmukh):
HTTPS 443 for OData and FinSight REST, SAP RFC gateway 33xx (system-number
dependent), Kafka TLS 9093 inside the VPC, PostgreSQL 5432 inside the VPC.

**Assumptions labelled:** (1) IPsec VPN over the existing MPLS/SD-WAN
terminates in AWS Mumbai, or a Direct Connect partner link is procured; the
brief gives the link and bandwidth, not the AWS termination. (2) FinSight
supports private connectivity from a customer VPC. Both are Day 13 handoff
questions for Client IT, with the TLS fallbacks above if either answer is no.

## 2. Deployment architecture

- **Compute:** ECS Fargate services in private subnets across two Mumbai AZs.
  API Gateway, Transformation Engine and Reconciliation scale horizontally;
  the Scheduler runs leader-elected (one active, one standby) so extraction
  cadence and the RFC governor have a single owner.
- **Event backbone:** MSK, 3 brokers across AZs, replication factor 3,
  min.insync.replicas=2, TLS in transit, KMS at rest.
- **State:** RDS PostgreSQL Multi-AZ (synchronous standby, automatic
  failover) for checkpoints, idempotency keys, lineage, reconciliation
  state. S3 Mumbai (versioned, KMS) for claim-check payloads, DLQ archive,
  report exports; AWS Backup vault in Mumbai.
- **Edge:** ALB + WAF for webhook/admin ingress; Secrets Manager for OAuth
  client secrets and SAP credentials; KMS keys in Mumbai.
- **Delivery:** Terraform for infrastructure; GitHub Actions builds, scans
  and pushes images to ECR, then blue/green ECS deploys. Rollback procedure
  is specified in D8 (Day 12); deploys avoid SAP/FinSight maintenance
  windows and the nightly batch window.
- **Environments:** dev/test/prod separation with synthetic SAP-shaped test
  data in non-prod (test data spec in D7, Day 11); no production financial
  data outside the prod Mumbai account.

## 3. Resilience posture

Multi-AZ within Mumbai is the availability unit. Cross-region disaster
recovery is deliberately **not** used: replicating financial data outside
India would breach RBI localisation. The accepted trade-off is that a
full-region Mumbai outage pauses sync (Kafka and checkpoints make catch-up
lossless) rather than failing over abroad. RTO/RPO targets are proposed in
the NFR draft for stakeholder confirmation. Maintenance windows (SAP 2nd/4th
Saturday 22:00-06:00 IST, FinSight first Sunday 02:00-06:00 IST) are handled
by calendar guards plus Kafka buffering, not by downtime of the Bridge.
