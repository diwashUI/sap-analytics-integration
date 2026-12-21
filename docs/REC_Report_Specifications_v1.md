# Reconciliation Report Specifications v1

Day 9, Dec 21, 2026. Companion to
`docs/D5_Reconciliation_DataQuality_v1.md`. Three report
specifications, batch, daily and monthly, implementing the brief
Appendix D reconciliation report template purpose: prove, per domain,
that SAP and FinSight agree, and list every exception by lineage so a
human can act without re-running anything. The plan references the
Appendix D template without printing its field list, so the field
lists below are a **proposed design decision** implementing that
template, not a claim about fields the brief enumerates. Audiences
follow the personas: Dr. Sanjay Kulkarni (Internal Audit) owns
sign-off, Rajesh Venkataraman (VP IT) owns operations response,
Ananya Krishnan (CFO) receives summaries, never exception dumps.

Common rules for all three reports: every figure is sliced by domain
pair (SRC-001..012 to DST-001..012), company code MC01/MC02/MC03 and
fiscal period; amounts in INR decimal strings with GST CGST/SGST/IGST
shown separately wherever amounts appear; every exception carries
`lineage_ref`, SAP document number, ERR-RECON code and DLQ reference
where one exists (D4); reports are generated from stored control
totals and the lineage store, stored immutably in S3 Mumbai with the
report hash recorded, and never hand-edited. A corrected figure
produces a new report version that supersedes, and links to, the old
one. Retention period is an open question for Internal Audit (D5
section 8), aligned with DLQ archive retention from D4.

## 1. Batch reconciliation report (every extraction batch)

Purpose: the gate record. A batch is complete only when this report
shows zero unexplained exceptions. Generated automatically at batch
close; no human writes or approves the clean case.

| Field | Content |
|---|---|
| Report ID / batch ID / domain pair | Unique IDs, SRC and DST endpoint, extraction window and delta token range |
| Source control totals | Record count, distinct natural keys, debit/credit or quantity sums, GST component sums where applicable |
| FinSight outcome totals | Loaded, held pending master, quarantined (by ERR code), duplicate-suppressed counts |
| Completeness result | Matched / in scope, missing SAP document numbers listed (ERR-RECON-001) |
| Accuracy result | Records compared, records within tolerance, beyond-tolerance documents with field, source value, loaded value, difference (ERR-RECON-002) |
| Timeliness result | Newest source change, batch completion time, lag, calendar-deferred flag |
| Uniqueness result | Duplicate natural keys or lineage_refs detected; idempotent replays counted separately as success |
| Verdict | PASS, PASS WITH HOLDS (all exceptions explained by ERR codes), or FAIL (unexplained exception; batch stays open) |

Exception-based intervention: PASS closes silently. PASS WITH HOLDS
notifies the domain owner queue only. FAIL triggers one automatic
re-extraction of the missing delta; a second FAIL opens an exception
case for a human with the missing document list attached, and the
next batch for that domain still runs (bulkhead: one domain's break
never stalls the other eleven, per D4).

## 2. Daily reconciliation report (once per day, all 12 domains)

Purpose: the operations and audit morning picture: yesterday's
batches rolled up, cross-domain consistency, and exception ageing.
Proposed timing (design decision): generated after the 01:00-04:30
IST SAP batch window closes and the first morning delta lands, so it
never competes with RGGBS000 and never reports a half-finished night
as a break.

| Section | Content |
|---|---|
| Scoreboard | Six DAMA figures for the day and rolling month: completeness >99.5%, accuracy >99.9%, consistency 100%, timeliness >98%, validity >99%, uniqueness 100%, each PASS or BREACH |
| Domain table | One row per SRC to DST pair: batches run, records in, loaded, held, quarantined, freshness lag, verdict |
| Consistency tie-outs | Each D3 section 3 tie-out, both sides' totals, difference, PASS/FAIL (ERR-RECON-001/002/003 as applicable) |
| Exception ageing | Open exceptions by ERR-RECON code and age bucket (under 4h, 4-24h, over 24h proposed), owner, next action |
| Data-quality rule hits | Top rules by hit count from `docs/REC_DataQuality_Rules_v1.md`, validity rate per domain |
| DLQ summary | Depth and oldest age per domain, replayed and discarded counts (discards name the approvers, per D4) |

Distribution (proposed): full report to Internal Audit and VP IT;
one-line summary to the CFO only when a scoreboard figure breaches
or a tie-out fails, in plain language with the business impact first.
A clean day sends no CFO message at all: exception-based reporting
means silence is the good news, stated explicitly in the report
itself so silence is never ambiguous with a missing report. If the
report itself fails to generate, that failure alerts as SYSTEM
(ERR-SYS-002 path in D4), because a missing control report is a
control failure.

## 3. Monthly reconciliation report (period close)

Purpose: the sign-off artefact for the fiscal period, the document
Internal Audit attests and the CFO summary cites. Generated at period
close and again after any restatement, versioned, never overwritten.

| Section | Content |
|---|---|
| Period attestation | Fiscal period, company codes, statement that SAP and FinSight agree within D5 tolerances, or the exact list of why not |
| Service levels | Six DAMA figures for the month against targets, per domain and overall, with breach explanations |
| Control-total proof | Per domain slice: SAP totals, FinSight totals, GST CGST/SGST/IGST totals, differences and their disposition |
| Consistency proof | All tie-outs at period end, including UNALLOCATED segment, AP/AR control accounts, ML to Inventory |
| Exception disposition | Every exception opened in the period: resolved by re-extraction, source fix, mapping fix and replay, approved discard, or still open with owner and date |
| Lineage completeness | Percentage of FinSight records with intact SAP document lineage; any gap is ERR-RECON-003 and blocks attestation |
| Restatements | Records changed after first load, old and new values by lineage_ref, reason |
| Sign-off block | Prepared by (system), reviewed by Internal Audit, accepted by VP IT; sign-off is blocked while any ERR-RECON-002 or ERR-RECON-003 is open |

Sign-off rule: monthly attestation requires consistency 100%,
uniqueness 100%, lineage completeness 100%, and zero open
ERR-RECON-002/003. Completeness, accuracy, timeliness and validity
may attest with a documented breach only if Internal Audit records
the business impact and the remediation date in the report; the
breach is never rounded away. This asymmetry is deliberate: a late
record is an operations miss, a contradicting or untraceable record
is a trust failure.

## 4. How the three reports relate

Batch reports are evidence, the daily report is supervision, the
monthly report is attestation. Figures must reconcile upward: daily
totals equal the sum of that day's batch reports plus documented
replays, monthly totals equal the sum of daily reports plus
restatements, and any upward mismatch is itself an ERR-RECON-002
exception against the reporting pipeline. D6 (Day 10) dashboards read
the same stored control totals these reports use, so a panel and a
report can never disagree because they computed differently.
D7 scenarios TST-REC-001..002 (Day 11) will test a planted count
mismatch and a planted amount/GST mismatch end to end through these
three reports.
