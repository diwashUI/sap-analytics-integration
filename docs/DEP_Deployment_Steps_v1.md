# Deployment Steps v1 (Day 12, supports D8)

Numbered production deployment procedure for the integration bridge
(API Gateway, Kafka, Transformation Engine, Scheduler, Reconciliation
Service, Monitoring Stack, per D1). Run only after every item in
`DEP_PreDeployment_Checklist_v1.md` is green or formally waived.

Honest limit: commands are copy-pasteable against the proposed
implementation (Kubernetes on AWS Mumbai, Helm charts, kubectl), but
namespace, chart and secret names are proposed, not brief facts, and
nothing here has been executed against a real Meridian or FinSight
system. Set the variables once, then paste each block as written.
Every step states its expected result; if the result differs, stop
and use the rollback matrix in `DEP_Verification_Rollback_v1.md`
instead of improvising.

## 0. Variables (set once, 2 minutes)

```bash
export NS=integration-prod
export RELEASE=bridge-2026.12.1        # from the frozen release manifest, PRE-002
export IMAGE_TAG=2026.12.1             # pinned tag, never "latest"
export PREV_TAG=2026.11.2              # retained previous release, PRE-015
kubectl config current-context         # must be the AWS Mumbai cluster
kubectl -n "$NS" get pods              # baseline: previous release healthy
```

Expected: context is the Mumbai (ap-south-1) cluster, all pods of the
previous release Running. Data residency rule from the brief: nothing
in this procedure may target a region outside India.

## 1. Announce and pause intake (5 minutes)

Post the start notice to the stakeholder channel (PRE-005 list), then
pause the Scheduler so no new extraction starts mid-deploy. In-flight
batches finish; do not kill them.

```bash
kubectl -n "$NS" scale deploy/scheduler --replicas=0
kubectl -n "$NS" rollout status deploy/scheduler --timeout=120s
```

Expected: scheduler at 0 replicas. Record the current ODP delta
checkpoint per provider (PRE-009 values) in the deploy ticket; resume
later continues from these checkpoints, so no delta window is lost.

## 2. Snapshot state (5 minutes)

```bash
kubectl -n "$NS" get deploy,configmap,secret -o name > pre-deploy-inventory.txt
helm -n "$NS" list
helm -n "$NS" get values bridge > pre-deploy-values.yaml
```

Expected: inventory and values saved to the ticket. Together with the
PRE-014 backup this is the restore point if config must be reverted.

## 3. Deploy shared config and secrets references (5 minutes)

```bash
helm -n "$NS" upgrade bridge-config ./charts/bridge-config \
  --set image.tag="$IMAGE_TAG" --wait --timeout 5m
kubectl -n "$NS" rollout status deploy/api-gateway --timeout=180s
```

Expected: config release upgraded, API Gateway rolls without dropping
the FinSight webhook endpoint. Secret values are never in Helm
values; charts reference the secret store names checked in PRE-012.

## 4. Deploy Transformation Engine (10 minutes)

Deploy the transformation/mapping version before resuming intake, so
the first resumed delta already uses the new mappings (D3). Rolling
update, one pod at a time, readiness gate on the mapping bundle
checksum.

```bash
helm -n "$NS" upgrade transformation-engine ./charts/transformation-engine \
  --set image.tag="$IMAGE_TAG" --wait --timeout 10m
kubectl -n "$NS" rollout status deploy/transformation-engine --timeout=300s
kubectl -n "$NS" logs deploy/transformation-engine --tail=50 | grep -i "mapping bundle"
```

Expected: rollout complete, log line shows the frozen mapping version
from PRE-002. A checksum mismatch is an abort trigger, not a warning.

## 5. Deploy API Gateway and Reconciliation Service (10 minutes)

```bash
helm -n "$NS" upgrade api-gateway ./charts/api-gateway \
  --set image.tag="$IMAGE_TAG" --wait --timeout 10m
helm -n "$NS" upgrade reconciliation ./charts/reconciliation \
  --set image.tag="$IMAGE_TAG" --wait --timeout 10m
kubectl -n "$NS" rollout status deploy/api-gateway deploy/reconciliation --timeout=300s
```

Expected: both rollouts complete. Reconciliation stays in
report-only mode until verification step VER-010 passes, so a bad
first report cannot raise false breaks to Audit.

## 6. Deploy Scheduler, still paused (5 minutes)

```bash
helm -n "$NS" upgrade scheduler ./charts/scheduler \
  --set image.tag="$IMAGE_TAG" --set replicaCount=0 --wait --timeout 5m
kubectl -n "$NS" get deploy scheduler
```

Expected: new scheduler image present at 0 replicas. Intake resumes
only in step 8, after smoke checks, in a controlled order.

## 7. Smoke checks before intake resumes (10 minutes)

```bash
# FinSight OAuth token + scope check (no data written)
curl -s -o /dev/null -w "%{http_code}\n" https://finsight.internal/health
# SAP RFC path from inside the cluster (read-only ping function)
kubectl -n "$NS" exec deploy/transformation-engine -- \
  ./bin/rfc-ping --destination SAP_PROD
# Kafka and DLQ topics reachable
kubectl -n "$NS" exec deploy/transformation-engine -- \
  ./bin/kafka-topics --list | grep -E "delta|dlq"
```

Expected: health 200, RFC ping OK within the 47-connection allocated pool (critical alert at 45),
delta and DLQ topics listed. Any failure here is fixed forward only
if it is config-level and inside 10 minutes; otherwise rollback
while intake is still paused and no new data has flowed, which is
the cheapest rollback point in the whole procedure.

## 8. Resume intake in domain order (15 minutes)

Resume one domain group at a time, watching MON-001 freshness and
MON-003 error rate (D6) between groups: finance core first (GL, AP,
AR), then cost/profit centre and material ledger, then the remaining
SRC-007..012 domains. Each group waits for one successful delta
cycle; remember ODP delta is at most once per 30 minutes per
provider, so "no new data yet" inside 30 minutes is normal, not a
failure.

```bash
kubectl -n "$NS" scale deploy/scheduler --replicas=1
kubectl -n "$NS" rollout status deploy/scheduler --timeout=120s
kubectl -n "$NS" logs deploy/scheduler -f --tail=20   # watch first delta per domain
```

Expected: first delta per domain completes, checkpoints advance from
the PRE-009 values, error rate stays inside D6 thresholds, RFC
connections stay at or below the 47 allocated bulkheads (any sustained
reading above the 45 critical threshold investigated), MPLS utilisation stays
under the 112.5 Mbps integration budget.

## 9. Enable reconciliation reporting and alerts (5 minutes)

```bash
helm -n "$NS" upgrade reconciliation ./charts/reconciliation \
  --set image.tag="$IMAGE_TAG" --set reportOnly=false --wait --timeout 5m
```

Expected: reconciliation publishes its first batch report for the
resumed deltas; alert rules ALT-001..020 (D6) are active, including
the synthetic-alert test from PRE-017 now cleared.

## 10. Close-out (5 minutes)

- Post the completion notice with actual start/finish times and the
  first-delta results per domain.
- Attach to the ticket: release manifest, pre-deploy inventory,
  checkpoint before/after, smoke results, dashboard link.
- Start hypercare: named engineer watching MON-001..012 until 18:00
  IST, then normal PagerDuty rotation (D6).
- Keep the previous release images and values until the next release
  passes its own verification; deleting them early deletes rollback.

Total planned duration: about 75 minutes inside the 10:00-14:00 IST
window, leaving buffer for one rollback (under 15 minutes) and a
second attempt only if the abort cause is understood and the window
still allows it. If the buffer is gone, stop; the next valid window
is the plan, not an overrun into business traffic or the SAP batch.
