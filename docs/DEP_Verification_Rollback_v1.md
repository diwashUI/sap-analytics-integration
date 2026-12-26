# Post-Deployment Verification, Rollback and Escalation v1 (Day 12, supports D8)

Runs immediately after `DEP_Deployment_Steps_v1.md`. Verification
decides whether the release stays; the rollback matrix decides, in
advance and in writing, when it does not. Rollback target from the
brief: under 15 minutes (Part A7, per the project plan).

Honest limit: this rollback is designed and timed on paper and must
be rehearsed in staging before first production use (PRE-015); it
has not been executed against a real Meridian or FinSight system in
this project, and D8 does not claim otherwise.

## 1. Post-deployment verification, VER-001 to VER-014

All checks run inside hypercare, first pass within 30 minutes of
intake resuming, second pass after the next full delta cycle.

| ID | Check | Pass condition | Source |
|---|---|---|---|
| VER-001 | All bridge pods Running on the new image tag | No CrashLoopBackOff, tag equals release manifest | kubectl |
| VER-002 | Data freshness per domain | MON-001 green, trending to the 4-hour freshness promise, no domain stale over 2 hours without explanation | D6 MON-001 |
| VER-003 | First delta per SRC domain completed | 12 of 12 domains checkpoint advanced from PRE-009 values | Scheduler log |
| VER-004 | Record counts SAP vs FinSight for first batches | Inside D5 completeness tolerance, target over 99.5% | D5, MON panels |
| VER-005 | Amount totals and GST breakdown preserved | CGST/SGST/IGST splits match source, no rounding breaks | D3, D5 |
| VER-006 | Error rate and DLQ depth | Inside D6 thresholds; DLQ growth only from known poison records, each with an ERR code | D4, D6 |
| VER-007 | Circuit breakers closed for all domains | No breaker open or half-open flapping | D4 |
| VER-008 | RFC connections | At or below 47 allocated bulkheads (45 is the MON-007 critical alert threshold, not the cap), SAP dialog users unaffected (Priya confirms) | D6, SM50/SM66 |
| VER-009 | MPLS utilisation | Integration share under 112.5 Mbps in business hours | D6, network graph |
| VER-010 | First reconciliation report published | Batch report present, breaks classified, none unexplained | D5 |
| VER-011 | Audit lineage spot check | Sample SAP document numbers trace to FinSight records end to end | D1, D5 |
| VER-012 | Logs and alerts | Structured JSON with correlation_id flowing; no P1/P2 alert firing; synthetic test alert cleared | D6 |
| VER-013 | FinSight webhook callbacks | Delivery success, signature verification passing, no retry storm | D2 |
| VER-014 | Stakeholder confirmation | CFO office and plant ops see current data; Fatima confirms operational dashboards | Personas |

A single VER failure does not automatically mean rollback; it means
the matrix below is consulted and the decision, with its reason, is
written in the ticket. Silence is not a pass.

## 2. Rollback decision matrix

Decision authority during the window: Rajesh Venkataraman (or the
named deputy from PRE-020). Marcus recommends, Priya can veto on SAP
safety, Rajesh decides. Max decision time is measured from the
trigger being confirmed, not from first suspicion.

| ID | Trigger | Action | Max decision time |
|---|---|---|---|
| RB-01 | Mapping bundle checksum mismatch, or wrong mapping version live | Rollback immediately, intake still paused if possible | 5 minutes |
| RB-02 | Data corruption or wrong amounts reaching FinSight (VER-005 fail) | Pause intake at once, rollback, quarantine affected batches for Audit | 5 minutes |
| RB-03 | RFC pool breaching cap or SAP dialog users blocked (VER-008 fail) | Pause intake, Priya assesses; rollback if not clear in 10 minutes | 10 minutes |
| RB-04 | Error rate or DLQ growth beyond D6 P1 threshold for 15 minutes | Rollback unless cause is a known external outage with breaker behaving per D4 | 15 minutes |
| RB-05 | Freshness degrading, no domain checkpoint advancing after one full delta cycle | Investigate one cycle; rollback if cause is the release | 30 minutes |
| RB-06 | Reconciliation breaks unexplained (VER-010 fail) with amounts affected | Treat as RB-02 | 10 minutes |
| RB-07 | Security finding: secret exposed, scope wider than D2, data leaving India | Pause intake, rollback, incident process, inform Dr. Kulkarni same day | 5 minutes |
| RB-08 | Cosmetic or report-format defect, data correct | Fix forward in next window, no rollback | Next business day |

Fix-forward is allowed only for RB-08 class issues or pure config
errors corrected inside 10 minutes before intake resumes. Anything
touching amounts, lineage or SAP safety rolls back first and is
diagnosed after; the bridge can always re-extract, it cannot
un-send wrong financial data.

## 3. Rollback procedure (target under 15 minutes)

```bash
export NS=integration-prod
export PREV_TAG=2026.11.2   # retained previous release, PRE-015

# 1. Pause intake first, always (1 minute)
kubectl -n "$NS" scale deploy/scheduler --replicas=0

# 2. Roll back each chart to the previous revision (5 minutes)
helm -n "$NS" rollback transformation-engine --wait --timeout 5m
helm -n "$NS" rollback api-gateway --wait --timeout 5m
helm -n "$NS" rollback reconciliation --wait --timeout 5m
helm -n "$NS" rollback scheduler --wait --timeout 5m
helm -n "$NS" rollback bridge-config --wait --timeout 5m

# 3. Confirm previous version healthy (3 minutes)
kubectl -n "$NS" rollout status deploy/transformation-engine \
  deploy/api-gateway deploy/reconciliation --timeout=180s
kubectl -n "$NS" get pods

# 4. Resume intake on the previous release (3 minutes)
kubectl -n "$NS" scale deploy/scheduler --replicas=1
kubectl -n "$NS" logs deploy/scheduler -f --tail=20
```

Data rules during rollback:

- Checkpoints are not rewound. The previous release resumes from the
  current checkpoint; records already loaded to FinSight stay, and
  idempotency keys (D2) make any re-sent batch safe.
- Batches transformed by the bad release are quarantined by batch ID
  and listed for Dr. Kulkarni's team; correction is a compensating
  reload after the fix, never a silent edit in FinSight.
- DLQ contents are preserved untouched for diagnosis and approved
  replay per D4; rollback never purges the DLQ.
- If config or checkpoint store restore is needed, use the PRE-014
  backup and the pre-deploy inventory from deployment step 2; this
  extends rollback beyond 15 minutes and is declared as an incident,
  not hidden inside the rollback clock.

After rollback: announce to the PRE-005 list, keep hypercare in
place, write the trigger ID (RB-xx) and decision time in the ticket,
and schedule the post-incident review before any second attempt.

## 4. Escalation contacts

Contact details are not in the brief; names and roles are brief
personas, phone/email stay TBC and must be filled before first
production use. Inventing them here would be worse than the gap.

| Order | Role | Person | When | Contact |
|---|---|---|---|---|
| 1 | Deployment lead / platform | Marcus Wei | Any step failure, rollback recommendation | TBC |
| 2 | SAP Basis | Priya Deshmukh | RFC, batch, transport, SAP performance | TBC |
| 3 | Decision authority, VP IT | Rajesh Venkataraman | Go/no-go, rollback decision, window changes | TBC |
| 4 | Internal Audit | Dr. Sanjay Kulkarni | Amount, lineage or reconciliation breaks | TBC |
| 5 | Manufacturing Operations | Fatima Al-Hassan | Plant dashboard impact, operational data gaps | TBC |
| 6 | CFO office | Ananya Krishnan | Freshness promise at risk, business impact notice | TBC |

Escalation timing follows D4/D6: P1 pages immediately, P2 within
30 minutes, P3 next business day, P4 weekly review. During the
deployment window and hypercare, P2 is treated as P1 for paging
purposes; a quiet dashboard with stale data is still a failure.

## 5. Maintenance windows reference

- SAP maintenance: every 2nd and 4th Saturday 22:00-06:00 IST.
- FinSight maintenance: first Sunday of the month 02:00-06:00 IST.
- SAP nightly batch RGGBS000: 01:00-04:30 IST, no heavy extraction.
- Deployment window: proposed Saturday 10:00-14:00 IST on a
  non-maintenance Saturday, hypercare to 18:00 IST (see checklist).
- No deployment, rollback rehearsal or backfill may be scheduled
  inside any window above; conflicts move the work, not the window.
