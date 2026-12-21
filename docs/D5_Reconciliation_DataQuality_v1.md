# D5 Reconciliation Logic and Data Quality Checks v1

Day 9, Dec 21, 2026. Deliverable D5 complete. This document is the
framework; the three companion specifications carry the detail:

- `docs/REC_Dimensions_Tolerances_v1.md`: the four dimensions
  (Completeness, Accuracy, Timeliness, Consistency), measurement
  methods, tolerances, and the validity/uniqueness supporting gates.
- `docs/REC_Report_Specifications_v1.md`: batch, daily and monthly
  report specifications implementing the brief Appendix D template
  purpose.
- `docs/REC_DataQuality_Rules_v1.md`: 30 data quality rules across
  null, format, range, referential, cross-field and business
  categories (brief minimum 25).

The reconciliation flow these specify is drawn in
`diagrams/DGM_DFD_ReconciliationAudit.drawio` and
`diagrams/DGM_Seq_ReconciliationMismatch.md` (Day 3). Inputs: D1
constraints C7 (audit lineage SAP document number to FinSight record)
and C8 (GST CGST/SGST/IGST breakdown preserved), D2 natural keys and
`lineage_ref`, D3 mappings and cross-domain tie-outs, D4 ERR-RECON
registry codes and DLQ design. Values the brief does not state are
labelled proposed design decisions in the companion files and
collected in section 8.

## 1. Design position

Reconciliation is the proof, not a report about the proof. Loading
data into FinSight is a claim; D5 is how Meridian, and specifically
Dr. Sanjay Kulkarni as Head of Internal Audit, verifies the claim
independently of the code that made it. Five commitments:

1. **Independent evidence.** Checks run from stored control totals,
   the lineage store and FinSight read-back, never from the loader's
   own success flags. A loader bug cannot grade its own homework.
2. **Per-domain, per-slice verdicts.** All 12 SRC to DST pairs are
   reconciled separately by company code, plant and fiscal period.
   Aggregate-only reconciliation is how one broken domain hides
   behind eleven healthy ones.
3. **Exceptions name documents.** Every break lists SAP document
   numbers and `lineage_ref` values. A count without names is not an
   exception report, it is a rumour.
4. **Automation first, humans on exceptions only.** Clean batches
   close with no human touch. People see FAIL verdicts, ageing
   holds and sign-off, never routine success.
5. **No hand-edited money, again.** Reconciliation never fixes a
   figure. Fixes happen in SAP and re-extract, or in a mapping
   version and replay, per D4; D5 then re-proves the result.

## 2. Dimension summary

Targets are the brief Part A4 DAMA values; methods and tolerances
are specified in the dimensions companion file.

| Dimension | Target | Question it answers | Break code |
|---|---|---|---|
| Completeness | >99.5% | Did every source record arrive, loaded or explained? | ERR-RECON-001 |
| Accuracy | >99.9% | Do loaded values, GST components included, agree with source? | ERR-RECON-002 |
| Timeliness | >98% | Is data inside the 4-hour freshness promise, calendar deferrals flagged? | Daily report, D6 alerts |
| Consistency | 100% | Do the 12 domains agree with each other (D3 tie-outs)? | ERR-RECON-001/002/003 |
| Validity (gate) | >99% | Do records pass format, range and business rules? | ERR-MAP codes per rule |
| Uniqueness (gate) | 100% | Is any natural key or lineage loaded twice? | ERR-LOAD-001 |

Tolerances in one line each (proposed where the brief is silent):
zero unexplained missing records at batch close; amounts exact after
D3 rounding with at most 0.01 INR per document of currency rounding,
GST gross identity exact; freshness 4 hours with an 8-hour stale
exception outside calendar deferral; tie-outs exact to 0.01 INR per
slice. Monthly percentages are service levels, never a licence to
absorb an individual unexplained break.

## 3. Automated reconciliation workflow

1. **Capture.** At extraction, the SAP Connector stores control
   totals per batch and slice: counts, distinct natural keys,
   debit/credit or quantity sums, GST component sums, delta token
   range. At load, FinSight receipts and webhook outcomes
   (batch.completed / partially_rejected / failed, D2) are stored
   against the same batch ID.
2. **Compare.** The Reconciliation Service joins source image,
   transformed image and FinSight read-back on natural key plus
   `lineage_ref`, runs completeness and accuracy for the batch, the
   affected consistency tie-outs, and records timeliness lag.
3. **Verdict.** PASS closes the batch silently. PASS WITH HOLDS
   (every exception explained by an ERR code: master-data hold,
   quarantined record) notifies the domain owner queue. FAIL
   (unexplained missing or mismatched records) triggers one
   automatic re-extraction of the delta; most FAILs are expected to
   be timing, a record changed mid-extraction, and to clear here.
4. **Exception case.** A second FAIL, any ERR-RECON-003 lineage gap,
   or a hold ageing past its proposed threshold opens a human case
   with document list, lineage links, DLQ references and the exact
   differing fields. The case owner is Internal Audit for
   ERR-RECON-002/003, VP IT operations for ERR-RECON-001 and
   timeliness, SAP Basis (Priya Deshmukh) where extraction is the
   suspected cause.
5. **Resolution and re-proof.** Resolution follows D4 replay rules
   (fix in SAP and re-extract, master lands and hold auto-replays,
   mapping fix and approved bulk replay, approved discard for
   non-money records only with Internal Audit). The batch or slice
   is then re-reconciled in full; a case closes only on a PASS
   re-run, never on an operator assertion.
6. **Roll up.** Daily and monthly reports aggregate batch evidence
   upward, and upward figures must equal the sum of the evidence
   below them plus documented replays and restatements, or the
   reporting pipeline itself raises ERR-RECON-002.

## 4. Exception-based human intervention

Humans are paged or tasked only for: a second consecutive batch FAIL
in a domain, any lineage gap (ERR-RECON-003, P1 to Internal Audit
per D4), a consistency tie-out failure, an exception ageing beyond
24 hours (proposed), a scoreboard breach that misstates a CFO-facing
KPI, or monthly sign-off. Everything else is queue work visible in
the daily report. This is what makes the design operable at roughly
2.1M transactions a month: at the completeness target, up to about
10,500 records a month may be in flight or on explained hold, and the
system must absorb that without a human reading a list; the human
list is only the unexplained residue, which the tolerances above
drive to zero at batch close.

## 5. Report summary

Batch report: the gate record per extraction batch, verdict PASS,
PASS WITH HOLDS or FAIL, exceptions by document number. Daily
report: six-figure scoreboard, 12-domain table, all consistency
tie-outs, exception ageing, rule hit rates, DLQ summary; CFO gets a
plain-language line only on breach. Monthly report: period
attestation with control-total and GST proof, service levels,
exception disposition, lineage completeness and a sign-off block
that stays blocked while any ERR-RECON-002 or ERR-RECON-003 is open.
Field-level specifications are in the reports companion file. The
Appendix D template field list is not printed in the material
available to this project, so those field lists are labelled a
proposed implementation of the template, not brief fact.

## 6. Data quality rule summary

30 rules, five per category: DQ-NUL-001..005, DQ-FMT-001..005,
DQ-RNG-001..005, DQ-REF-001..005, DQ-XFD-001..005, DQ-BUS-001..005.
Each carries severity (Critical, High, Medium, Low) and an action
mapped to a D4 registry code: quarantine (ERR-MAP-001/002/005), hold
pending master with auto-replay (ERR-MAP-006), assignment-only
quarantine with amount loaded flagged (ERR-MAP-004), duplicate
handling (ERR-LOAD-001), or load with quality flag where suppressing
the record would hide a business fact, for example a credit-limit
breach. Critical rules include natural-key presence, GST component
presence and gross identity, document debit-credit balance, and the
closed-period restatement guard. Full definitions, domain scope and
governance (versioning, hit-rate trending, no operator disable) are
in the rules companion file.

## 7. How D5 is verified later

D6 (Day 10) specifies dashboard panels and alerts reading the same
control totals: reconciliation verdicts, exception ageing, freshness
and rule hit rates. D7 (Day 11) turns this framework into scenarios
TST-REC-001..002: a planted record-count mismatch traced to missing
SAP document numbers (ERR-RECON-001) and a planted amount/GST
mismatch holding sign-off (ERR-RECON-002), plus lineage-gap coverage
under the failure scenarios. D9 gives Internal Audit and the CFO
their readings of these reports. Until then, today's checks are
structural: dimension and target coverage against Part A4, report
specification completeness, rule count, ID uniqueness and category
coverage, and cross-reference resolution.

## 8. Assumptions and open questions

Proposed values needing confirmation, with owners: per-document
0.01 INR accuracy tolerance and tie-out exactness (Dr. Sanjay
Kulkarni); 8-hour stale exception and 24-hour ageing escalation
(Rajesh Venkataraman); daily report generation time after the batch
window (Priya Deshmukh, Rajesh Venkataraman); report and lineage
retention period aligned with DLQ archive (Dr. Sanjay Kulkarni);
DQ-RNG-004 exchange-rate sanity band and DQ-RNG-005 ageing threshold
(finance, via Ananya Krishnan); Appendix D template field list to
confirm against the portal brief if it enumerates fields this design
omits (Marcus Wei). None blocks D6; the framework is implementable as
written once these values are confirmed.
