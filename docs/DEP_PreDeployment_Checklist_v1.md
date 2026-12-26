# Deployment Pre-Deployment Checklist v1 (Day 12, supports D8)

Scope: go-live and every later production release of the Meridian
Manufacturing SAP S/4HANA to FinSight 4.2 integration bridge
(D1 architecture). This checklist is the gate before the numbered
steps in `DEP_Deployment_Steps_v1.md` start. Every item needs an
owner and evidence; "done" without evidence does not count.

Honest limit: no real SAP, FinSight or AWS account is available to
this project, so tool names, namespaces and secret names below are a
proposed implementation consistent with D1/D6, to be confirmed with
Meridian IT and the FinSight platform team before first use. Figures
that come from the brief (RFC cap, batch window, MPLS budget,
maintenance windows) are marked as brief facts; everything else is
labelled proposed.

## 1. Choosing the deployment window

Brief facts that constrain the window:

- SAP nightly batch RGGBS000 runs 01:00-04:30 IST; no heavy
  extraction in that window.
- SAP maintenance every 2nd and 4th Saturday 22:00-06:00 IST.
- FinSight maintenance first Sunday of the month 02:00-06:00 IST.
- ODP delta extraction at most once per 30 minutes per provider.
- At most 50 concurrent RFC connections for integration; the design
  allocates 47 across per-domain bulkheads with 3 reserved (D2), and
  45 is the MON-007 critical alert threshold, not the pool cap (D6).
- Integration traffic at most 25% of the shared 450 Mbps MPLS link
  in business hours, i.e. 112.5 Mbps (D6).

Proposed default window: a Saturday that is not a 2nd or 4th
Saturday, 10:00-14:00 IST, with hypercare until 18:00 IST. Rationale:
outside the SAP batch and both maintenance windows, plant office
traffic is low so the MPLS budget has headroom for the initial delta
catch-up, and SAP Basis plus platform engineers are reachable in
daytime hours if rollback is needed. A first go-live that needs a
large historical backfill is split: schema and services deploy in
this window, backfill runs as a separate throttled job outside
business hours under the same RFC and bandwidth caps. Never deploy
inside a maintenance window of either side; a half-finished deploy
meeting a maintenance shutdown is how checkpoints get corrupted.

## 2. Checklist, PRE-001 to PRE-020

Owners use the brief personas: Rajesh Venkataraman (VP IT
Infrastructure), Priya Deshmukh (SAP Basis Admin), Marcus Wei
(Zetheta Platform Engineer), Dr. Sanjay Kulkarni (Head of Internal
Audit), Ananya Krishnan (CFO), Fatima Al-Hassan (Manufacturing
Operations Director). Contact details are not in the brief and stay
TBC in the escalation table in `DEP_Verification_Rollback_v1.md`.

### Change control and scope

| ID | Check | Owner | Evidence required |
|---|---|---|---|
| PRE-001 | Change request approved with scope, window and rollback plan attached | Rajesh | Change record ID in the deploy ticket |
| PRE-002 | Release contents frozen: image digests, mapping version, OpenAPI version pinned, no "latest" tags | Marcus | Release manifest committed and tagged |
| PRE-003 | D7 exit criteria met for this release: required scenarios passed or waived in writing | Marcus | Test report linked, waivers named |
| PRE-004 | Known-issues list reviewed; no open P1 or P2 defect without a workaround | Rajesh | Defect list snapshot in ticket |
| PRE-005 | Stakeholders notified of window and expected data-freshness impact | Rajesh | Notice sent to CFO office and plant ops |

### SAP side (Priya)

| ID | Check | Owner | Evidence required |
|---|---|---|---|
| PRE-006 | SAP transport(s) for CDS views / RFC functions imported to production and activated, or confirmed not needed for this release | Priya | Transport log screenshot or "none" note |
| PRE-007 | Integration RFC user exists with least-privilege authorisations per SRC domain, password not expiring inside the window | Priya | SU01 validity screenshot, role list |
| PRE-008 | RFC destination and gateway rules tested from the integration subnet; concurrent connection limit set to the 47 allocated bulkheads (3 of 50 reserved; critical alert at 45) | Priya | SM59 connection test result |
| PRE-009 | ODP providers for the 12 SRC domains active, delta queues healthy, last delta timestamp recorded per provider | Priya | ODQMON / provider status export |
| PRE-010 | No SAP batch overrun forecast into the window; RGGBS000 previous run finished before 04:30 IST | Priya | Batch log for the previous night |

### FinSight and platform side (Marcus)

| ID | Check | Owner | Evidence required |
|---|---|---|---|
| PRE-011 | FinSight tenant ready: 12 DST endpoints reachable, OAuth client and scopes provisioned, webhook endpoint registered | Marcus | Token fetch + scope list in ticket |
| PRE-012 | Secrets present in the secret store (SAP credentials, OAuth client secret, webhook signing key) with rotation dates beyond the window | Marcus | Secret names and expiry dates, never values |
| PRE-013 | Kafka topics, DLQ topics and retention created per D4; consumer groups empty or at known offsets | Marcus | Topic list with partition counts |
| PRE-014 | Database / checkpoint store backup taken and restore point verified within the last 24 hours | Marcus | Backup job ID and restore test note |
| PRE-015 | Previous release images and config retained for rollback; rollback rehearsed in staging for this release type | Marcus | Image digests listed, rehearsal date |

### Network, monitoring and audit

| ID | Check | Owner | Evidence required |
|---|---|---|---|
| PRE-016 | Firewall rules Pune DC to AWS Mumbai open for the required ports only; MPLS utilisation baseline recorded | Rajesh | Rule IDs and baseline graph |
| PRE-017 | Grafana dashboard MON-001..012 imported, Prometheus scraping, PagerDuty routing tested with a synthetic alert | Marcus | Dashboard link, test alert ID |
| PRE-018 | Log pipeline receiving structured JSON with all 12 mandatory fields incl. correlation_id (D6) | Marcus | Sample log line in ticket |
| PRE-019 | Audit lineage store writable; reconciliation service scheduled; Dr. Kulkarni's team aware of first report timing | Dr. Kulkarni | Scheduler entry, acknowledgement |
| PRE-020 | Rollback decision authority named for the window and reachable; abort criteria from the rollback matrix read out in the go/no-go call | Rajesh | Named person and phone TBC confirmed |

## 3. Go / no-go rule

All 20 items green, or a red item formally waived by Rajesh with the
risk written in the ticket. PRE-006 to PRE-010 (SAP), PRE-011,
PRE-014 and PRE-015 (rollback readiness) cannot be waived: deploying
without a tested RFC path, a backup or a retained previous release
removes the rollback option the brief requires (rollback under
15 minutes, Part A7 per the plan). If the window is missed, the
release waits for the next valid window; it does not slide into the
SAP batch or a maintenance window.

## 4. Freeze rules during the window

- No mapping, schema or OpenAPI changes after PRE-002 freeze; a
  needed change means abort and reschedule, not a hot edit.
- No other production change on SAP or FinSight in the same window.
- Extraction stays paused until the deployment steps say to resume;
  the 30-minute ODP delta cadence resumes from the recorded
  checkpoint, not from "now", so no delta window is skipped.
