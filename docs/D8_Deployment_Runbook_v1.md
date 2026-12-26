# D8 Deployment Runbook and Rollback Procedure v1

Deliverable D8 of the Meridian Manufacturing SAP S/4HANA to FinSight
4.2 integration bridge. Day 12, Dec 24, 2026. This document compiles
the runbook; the executable detail lives in three supporting files:

- `DEP_PreDeployment_Checklist_v1.md`: window selection, 20-item
  checklist PRE-001..020, go/no-go and freeze rules.
- `DEP_Deployment_Steps_v1.md`: numbered deployment steps with
  durations and copy-pasteable commands, about 75 minutes total.
- `DEP_Verification_Rollback_v1.md`: 14 post-deployment checks
  VER-001..014, rollback decision matrix RB-01..08, timed rollback
  procedure, escalation contacts, maintenance windows.

## 1. Design position

Deployment is treated as a data-safety operation, not a software
release with data attached. Three rules drive the whole runbook:

1. Intake pauses before anything changes and resumes last, in domain
   order, from recorded ODP checkpoints, so no delta window is ever
   skipped or double-extracted.
2. Rollback is decided by a written matrix with named authority and
   maximum decision times, agreed before the window, not negotiated
   during an incident.
3. Anything touching amounts, GST breakdown, audit lineage or SAP
   dialog-user safety rolls back first and is diagnosed after.
   The bridge can always re-extract; it cannot un-send wrong
   financial data.

Honest limits, stated once and applying throughout: no real SAP,
FinSight or AWS system is available to this project. Commands target
a proposed Kubernetes/Helm implementation on AWS Mumbai consistent
with D1, with proposed names; brief facts (batch window, maintenance
windows, RFC cap, MPLS budget, residency) are used exactly as given.
Rollback is timed on paper against the brief target of under
15 minutes and must be rehearsed in staging before first production
use; D8 does not claim it has been executed live.

## 2. Window and checklist summary

Proposed default window: a Saturday that is not a 2nd or 4th
Saturday, 10:00-14:00 IST, hypercare to 18:00 IST. It avoids the SAP
nightly batch RGGBS000 (01:00-04:30 IST), SAP maintenance (2nd and
4th Saturday 22:00-06:00 IST) and FinSight maintenance (first Sunday
02:00-06:00 IST), and keeps SAP Basis and platform engineers
reachable in daytime hours. The 20-item checklist covers change
control (PRE-001..005), SAP readiness (PRE-006..010), FinSight and
platform readiness (PRE-011..015) and network, monitoring and audit
(PRE-016..020), each with an owner from the brief personas and
evidence required. SAP readiness, FinSight readiness, backup and
retained previous release cannot be waived, because waiving them
removes the rollback option itself.

## 3. Deployment summary

Numbered steps 0 to 10: set variables, announce and pause intake,
snapshot state, deploy shared config, deploy Transformation Engine,
deploy API Gateway and Reconciliation Service, deploy Scheduler
still paused, smoke checks, resume intake in domain order (finance
core GL/AP/AR first, then cost/profit centre and material ledger,
then SRC-007..012), enable reconciliation reporting and alerts,
close out. Planned duration about 75 minutes inside a 4-hour window,
leaving buffer for one rollback and, only if the cause is understood,
a second attempt. Every step states its expected result; a different
result means stop and consult the rollback matrix, not improvise.
Resume respects the brief constraints throughout: ODP delta at most
once per 30 minutes per provider, RFC extraction allocated 47 of the 50
connection limit across per-domain bulkheads with 3 reserved (critical
alert at 45), integration traffic under 112.5 Mbps (25% of the
450 Mbps MPLS link) in business hours, all processing in AWS Mumbai
for RBI data localisation.

## 4. Verification summary

Fourteen checks VER-001..014 run in hypercare, first pass within
30 minutes of intake resuming and again after the next full delta
cycle: pod health and image tag, freshness against the 4-hour
promise (MON-001), all 12 domain checkpoints advanced, completeness
over 99.5% (D5), GST breakdown preserved (D3), error rate and DLQ
inside D6 thresholds with ERR codes on poison records (D4), circuit
breakers closed, RFC at or below the 47 allocated bulkheads (critical
alert at 45) with SAP dialog users
unaffected, MPLS inside budget, first reconciliation report
published with no unexplained breaks, audit lineage spot check from
SAP document number to FinSight record, structured logs with
correlation_id and no firing P1/P2, webhook delivery healthy, and
stakeholder confirmation from the CFO office and plant operations.

## 5. Rollback summary

Eight triggers RB-01..08 with action and maximum decision time:
mapping version wrong, amounts wrong, SAP safety, P1 error rate,
stalled freshness, unexplained reconciliation breaks, security
finding, and cosmetic defects (the only fix-forward class). Decision
authority is Rajesh Venkataraman or the named deputy; Marcus Wei
recommends, Priya Deshmukh can veto on SAP safety. The rollback
procedure pauses intake, rolls back five Helm releases, confirms
health and resumes intake on the previous release, timed at about
12 minutes against the under-15-minute brief target. Checkpoints are
not rewound and idempotency keys (D2) make re-sent batches safe;
bad-release batches are quarantined by ID for Audit and corrected by
compensating reload, never silent edit; DLQ contents are preserved
for approved replay per D4.

## 6. Escalation and maintenance summary

Escalation order: Marcus Wei (platform), Priya Deshmukh (SAP Basis),
Rajesh Venkataraman (decision authority), Dr. Sanjay Kulkarni
(audit), Fatima Al-Hassan (operations), Ananya Krishnan (CFO
office). Names and roles are brief personas; contact details are not
in the brief and remain TBC, to be filled before first production
use rather than invented. Paging follows D4/D6 severities, with P2
treated as P1 during the window and hypercare. Maintenance windows
are listed in one place in the verification file and are hard
constraints: work moves, windows do not.

## 7. Consistency with earlier deliverables

- D1: component set and deployment topology unchanged; runbook
  deploys exactly the D1 containers.
- D2: OAuth scopes, idempotency keys and webhook checks reused in
  PRE-011, VER-013 and the rollback data rules.
- D3: mapping version freeze (PRE-002) and GST verification
  (VER-005) come straight from the transformation spec.
- D4: circuit breaker, DLQ and notification severities reused in
  VER-006/007 and escalation timing.
- D5: completeness tolerance, reconciliation report and lineage
  checks VER-004/010/011.
- D6: MON-001..012, ALT-001..020, RFC critical alert at 45 of 50
  (47 allocated across bulkheads per D2), 112.5 Mbps budget
  and the 12-field logging standard reused without new numbers.
- D7: release gate PRE-003 uses the testing plan exit criteria;
  failure scenarios TST-FLR-001..006 are the rehearsal basis for
  rollback before first production use.

## 8. Assumptions and open questions

1. Proposed implementation names (namespace, Helm charts, secret
   names, internal hostnames) need confirmation with Meridian IT and
   the FinSight platform team; the brief does not specify them.
2. Escalation phone/email for all six personas: TBC, owner Rajesh.
3. Whether Meridian change control allows a Saturday daytime window
   or requires a formal CAB slot: owner Rajesh.
4. Backfill volume and duration for first go-live historical data:
   not stated in the brief; runbook splits it from deployment and
   throttles it under the same caps, sizing still open.
5. Staging environment parity for rollback rehearsal: assumed
   available per D7; if not, rehearsal scope must be agreed with
   Marcus before go-live.
