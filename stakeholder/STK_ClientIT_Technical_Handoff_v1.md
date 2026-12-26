# Technical Handoff for Client IT: Integration Bridge

**To:** Rajesh Venkataraman, VP IT Infrastructure (primary); Priya Deshmukh,
SAP Basis Administrator (sections 1 and 3); Dr. Sanjay Kulkarni, Head of
Internal Audit (section 4)
**From:** Forward Deployed Engineer, Integration Bridge project
**Date:** 25 December 2026 · Version 1.0 · Deliverable D9, document 2 of 3
**Companion documents:** D1 architecture, D2 API specification, D3 mappings,
D4 error handling, D5 reconciliation, D6 monitoring, D7 testing plan,
D8 deployment runbook. This handoff summarises what Meridian IT must change,
approve and operate. It does not replace those deliverables.

## 1. What changes inside SAP

The Bridge reads from SAP S/4HANA 2023 FPS02; it never writes back to SAP.
Twelve source domains (SRC-001 to SRC-012) are extracted: general ledger,
accounts payable, accounts receivable, cost centre, profit centre, material
ledger, purchase orders, sales orders, fixed assets, bank statements,
budget versus actual, and inventory. The per-domain extraction method
(ODP/CDS view, OData via SAP Gateway, RFC/BAPI or IDoc), delta parameters,
pagination and example payloads are fixed in D2 and the source API
specification (`api-specs/API_SAP_Source_v1.yaml`).

Changes Meridian Basis is asked to schedule through normal CAB process:

1. **Custom CDS views where no standard ODP delta provider exists.** This is
   the single biggest schedule risk (RSK-02, RSK-15). If a provider is
   missing for a domain such as the general ledger (ACDOCA), the fallback in
   D2 is heavier extraction or an hourly batch for that domain, with a
   CFO-visible freshness exception until the view is transported. We need
   Basis to confirm, domain by domain, which providers already exist.
2. **A dedicated technical user for extraction**, with read-only access
   scoped to the tables and views in D3 (ACDOCA, BKPF, BSEG, BSIK, LFA1,
   LFC1, BSID, KNA1, KNC1, CSKS, CSKT, COSP, COSS, CEPC, CEPCT, EKKO, EKPO,
   EKET, VBAK, VBAP, VBEP, ANLA, ANLZ, ANLP, MBEW, MARD, FEBEP, FEBKO,
   TCURR, SETNODE, SETLEAF). No dialog user, no write authorisations.
3. **RFC destination and Gateway service activation** for the domains using
   RFC/BAPI and OData, allow-listed to Bridge egress addresses only
   (section 2).
4. **ODP delta initialisation** per provider, with the initial load run
   outside business hours and outside the RGGBS000 window (01:00 to 04:30
   IST), because the first full extraction is the heaviest load the Bridge
   will ever place on SAP.

Authorisation objects: the exact object list must be confirmed by Basis
against Meridian's role design; this document deliberately does not invent
object names. The requirement to satisfy is least privilege: read-only,
company-code scoped to MC01, MC02 and MC03, plant scoped to PL01 to PL07,
no access to HR or payroll data, and every extraction logged with the
correlation ID described in section 4. Test scenario TST-SEC-002 in D7
verifies that the technical user cannot read outside its scope and that a
compromised Bridge credential cannot write to SAP.

No SAP modification, no user exit and no enhancement is required by this
design. If Basis finds that a domain cannot be extracted without one, that
is a design change to raise before build, not during deployment.

## 2. Network and firewall

Topology (full diagrams in D1): SAP sits in the Pune data centre; FinSight
runs in AWS Mumbai. The Bridge components (API Gateway, Kafka, Transformation
Engine, Scheduler, Reconciliation Service, Monitoring Stack) run on the AWS
Mumbai side, and the Scheduler reaches back to SAP over the existing
MPLS/SD-WAN link (450 Mbps average throughput, shared with plant traffic).

Firewall and network asks:

| Flow | Direction | Purpose | Control |
|---|---|---|---|
| Bridge Scheduler to SAP Gateway / RFC | AWS Mumbai to Pune DC | ODP, OData and RFC extraction | Allow-list Bridge egress IPs only; TLS where the interface supports it; SNC for RFC if Basis requires it |
| Bridge loader to FinSight API | Within AWS Mumbai | DST-001 to DST-012 loads, OAuth 2.0 | Private connectivity preferred; no public internet path for payloads |
| FinSight webhooks to Bridge | FinSight to Bridge | Load confirmations and callbacks | Signed webhooks, verified before processing (TST-SEC-004) |
| Alerts to PagerDuty | Bridge to PagerDuty | P1 to P4 notifications | Alert text only, never financial payloads or amounts |
| Dashboard access | Meridian network to Grafana | MON-001 to MON-012 panels | SSO via Azure AD, read-only roles for Operations and Finance |

Exact ports, IP ranges and certificate details are deployment-time values to
be exchanged with the network team and recorded in the D8 pre-deployment
checklist (PRE-001 to PRE-020); they are not guessed here. Two hard rules
are not negotiable: all financial data stays within India (RBI localisation,
AWS Mumbai only, no processing or log shipping outside India), and
integration traffic is capped at 25% of the MPLS link during business hours
(112.5 Mbps), enforced by the Scheduler governor with QoS, with bulk
catch-up deferred to off-hours.

## 3. Performance impact on SAP and the network

The design is built around three limits from the brief, and treats them as
hard ceilings, not targets:

- **50 concurrent RFC connections maximum.** The Bridge allocates 47
  across per-domain bulkheads and reserves 3, with a critical alert at 45,
  leaving headroom so dialog users at the seven plants are never blocked by
  integration. A shared token bucket plus per-domain bulkheads mean one
  heavy domain cannot starve the others, and a kill switch pauses extraction
  per domain if Basis sees dialog impact (RSK-01). RFC usage is a monitored
  panel with an alert before the cap is reached (D6).
- **ODP delta at most once per 30 minutes per provider.** The Scheduler
  polls on that cadence, keeps a checkpoint per provider, and resumes from
  the checkpoint after any pause. There are no catch-up bursts: after the
  nightly batch or a maintenance window, the backlog drains inside the same
  governor limits, in priority order (general ledger, payables, receivables
  first).
- **No heavy extraction 01:00 to 04:30 IST** while RGGBS000 runs, and no
  extraction during SAP maintenance (2nd and 4th Saturday 22:00 to 06:00
  IST) or FinSight maintenance (1st Sunday 02:00 to 06:00 IST). Calendar
  guards hold jobs rather than failing them, so a held job is not an error
  and does not page anyone.

Volume context: about 2.1 million SAP transactions per month across seven
plants is, on average, under one transaction per second. The risk is not
average load, it is concentration: month-end close and post-batch catch-up.
That is why D7 includes a throughput scenario with a proposed 3x burst
(TST-NFR-002, to be confirmed with real close volumes) and why low-priority
domains (inventory, fixed assets) can be shed to daily during close
(RSK-04). If Meridian can share actual month-end peak volumes, the burst
factor stops being an assumption.

Freshness consequence, stated plainly: with a 30-minute extraction cadence,
typical freshness for ledger, payables and receivables is about an hour or
less, and the worst case across all 12 domains is 4 hours. Anything tighter
would require SAP-side change data capture beyond the brief's restrictions,
which is a separate decision for the CFO and VP IT, not a silent upgrade.

## 4. Controls, audit and reconciliation (for Internal Audit)

Every record carries lineage from SAP document number to FinSight record,
written in the same step as its idempotency key, so a loaded record without
lineage cannot exist by construction (RSK-11). Structured JSON logs use 12
mandatory fields including `correlation_id`, which follows a record from
extraction through transformation to load or dead-letter queue (D6).

Reconciliation (D5) runs per batch, daily and monthly across four dimensions:
completeness, accuracy, timeliness and consistency, with stated tolerances.
GST breakdowns (CGST, SGST, IGST) are mandatory mapping outputs (D3) and
are compared in accuracy reconciliation, so a tax split error is a break,
not a rounding difference (RSK-05). Records that fail validation are parked
in a per-domain dead-letter queue with 30-day retention and an approved
replay procedure (D4); they are never loaded and never silently dropped.
Duplicate delivery cannot double-count: idempotency keys plus treating a
409 duplicate response as success give a 100% uniqueness target (RSK-09).

What Audit is asked to confirm: the auto-clear tolerance per dimension, the
daily report recipient, and the retention period for lineage and DLQ
archives beyond the proposed 30 days.

## 5. Security summary

OAuth 2.0 client credentials with per-domain scopes on the FinSight side
(D2), token refresh ahead of expiry, secrets in a secrets manager with
rotation, encryption in transit, and log redaction so amounts and personal
data do not appear in alert paths. A 401 triggers one refresh-and-retry,
then an alert, never a silent halt (RSK-08). Tenant isolation and scope
enforcement are tested in TST-SEC-001. PagerDuty and any ticketing tool
receive alert text only, which keeps the RBI localisation boundary intact
even when an alert leaves the data plane (RSK-10).

## 6. Deployment, rollback and change management

Deployment follows D8: a 20-item pre-deployment checklist with named owners,
numbered steps totalling about 75 minutes inside a proposed 4-hour Saturday
window (avoiding both maintenance windows and the nightly batch), 14
post-deployment verification checks, and a rollback decision matrix
(RB-01 to RB-08) with named authority and maximum decision times. Timed
rollback is about 12 minutes against the brief's under-15-minute target.
Rollback never rewinds extraction checkpoints and never deletes the DLQ, so
a rollback cannot lose or duplicate financial records; re-sending is
idempotent by design.

Honest status: the runbook commands use proposed Kubernetes and Helm names
on AWS Mumbai and are designed for rehearsal in staging. Nothing in this
package has been executed against Meridian's real SAP, network or FinSight
tenant, because no such access exists in this project. The first staging
rehearsal is where proposed names become real ones.

## 7. Support model after go-live

Monitoring is specified in D6: 12 dashboard panels (MON-001 to MON-012),
20 alert rules across P1 to P4 with channels and automated actions, and
freshness thresholds (yellow above 2 hours stale, red above 4 hours) that
warn before the CFO promise breaks. Suggested ownership, to be confirmed:
P1 (freshness breach, reconciliation break, SAP impact) pages the Bridge
on-call and informs VP IT; P2 goes to the platform team in business hours;
P3 and P4 are ticketed. Escalation contacts for the six stakeholder personas
are listed in D8 with contact details marked TBC, because inventing phone
numbers would be worse than admitting they are needed.

Day-to-day operations Meridian IT should expect: a daily reconciliation
report to review by exception, a DLQ queue that should normally be empty
and is inspected before any replay, monthly review of freshness and break
trends, and certificate and secret rotation on the schedule agreed at
deployment. SAP Basis effort after go-live is mainly watching RFC usage
during the first two month-ends and approving any new CDS view transports.

## 8. Initial load and cutover sequence

Go-live is not one switch. The recommended sequence, detailed in D8, is:
first, master data and hierarchies (vendors, customers, cost and profit
centre trees from SETNODE and SETLEAF), because transactions that reference
missing masters are held in the exception queue by design; second, opening
balances and the current fiscal period for the ledger domains, reconciled
to zero unexplained breaks before anything else loads; third, transactional
delta for general ledger, payables and receivables, watched for one full
business day including a nightly batch cycle; fourth, the remaining domains
in the priority order fixed in D1, with inventory and fixed assets last
because they tolerate daily cadence if the link is busy. Historical backfill
beyond the current period is a separate, off-hours exercise with its own
reconciliation, and should not be allowed to delay the freshness promise
for current data. Each stage has a stop point: if reconciliation breaks
cannot be explained, the next stage does not start, and the CFO summary's
freshness promise applies only to domains that have passed their stage.
That staging is also the answer to a delayed CDS transport (RSK-15): domains
that can extract through OData or RFC go first, and CDS-dependent domains
join when Basis transports land, without re-planning the whole programme.

## 9. Operating calendar Meridian IT will live with

| Rhythm | Event | Bridge behaviour | Human action |
|---|---|---|---|
| Every 30 minutes | ODP delta cycle per provider | Extract, transform, load, reconcile per batch | None unless alerted |
| Nightly 01:00 to 04:30 IST | SAP batch RGGBS000 | Extraction held by calendar guard, then prioritised catch-up | None; freshness alerts account for the hold |
| Daily, morning | Daily reconciliation report | Completeness, accuracy, timeliness, consistency verdicts | Finance/Audit review by exception |
| 2nd and 4th Saturday 22:00 to 06:00 IST | SAP maintenance | Held, buffered, auto-resume from checkpoints | Basis confirms window end if it overruns |
| 1st Sunday 02:00 to 06:00 IST | FinSight maintenance | Loads buffered in Kafka, breaker open, auto-resume | Platform confirms window end if it overruns |
| Month-end close | Volume surge, close reporting | Priority lanes for ledger domains, low-priority domains may shed to daily | VP IT and CFO agree any freshness exception in advance |
| Monthly | Operations review | Freshness, break, DLQ and alert trends from D6 panels | Client IT, Finance, platform |

The point of the calendar is that almost everything is automatic, and the
human moments are predictable: a morning report, a monthly review, and
exceptions that arrive with a correlation ID and a named owner instead of a
vague complaint that the numbers look wrong.

## 10. Training and handover artifacts

Handover includes this document set (D1 to D9), the OpenAPI contracts and
Postman collections, the Grafana dashboard JSON for MON-001 to MON-012, the
32-scenario test plan with its traceability matrix, and the D8 runbook with
checklists and rollback matrix. Suggested enablement, to be scheduled with
VP IT: a half-day session for Basis on extraction behaviour, governor limits
and the kill switch; a half-day for the operations team on the dashboard,
alert severities and DLQ inspection and replay rules; and a one-hour session
for Finance and Internal Audit on reading the reconciliation reports and
walking lineage from a FinSight record back to its SAP document. Nobody
should need to read all nine deliverables; each persona's primary document
is named in the stakeholder matrix, and this handoff points to the section
that matters for each reader.

## 11. Open questions for Meridian IT

1. Which ODP delta providers already exist for the 12 domains, and which
   need custom CDS views? (Owner: Priya Deshmukh. Blocks schedule, RSK-15.)
2. Exact authorisation object list and role design for the extraction
   technical user. (Owner: Priya Deshmukh with Security.)
3. Real month-end peak volumes, to replace the proposed 3x burst factor.
   (Owner: Rajesh Venkataraman with Finance.)
4. Firewall change lead time and the egress IP ranges to allow-list.
   (Owner: network team via Rajesh Venkataraman.)
5. Reconciliation auto-clear tolerances and report recipients.
   (Owner: Dr. Sanjay Kulkarni with the CFO.)
6. On-call rota, PagerDuty service ownership and escalation phone numbers.
   (Owner: Rajesh Venkataraman.)
7. Whether SNC is required for RFC, and certificate ownership if so.
   (Owner: Priya Deshmukh.)

## 12. What success looks like at handover

Handover is complete when: the 32 D7 test scenarios pass in staging
(including failure injection and security), the D8 verification checks pass
in production, two consecutive daily reconciliations show zero unexplained
breaks, freshness stays inside 4 hours for a full week including a nightly
batch cycle, and the open questions above have named owners and dates.
Until then, this handoff should be read as a design ready to build and
rehearse, not as a system already running.
