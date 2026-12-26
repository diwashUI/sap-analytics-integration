# QA Day 14 Checklist v1 — Cross-Reference and Polish

Day 14, Dec 26, 2026. Scope per plan: consistency across all 9
deliverables, diagrams exported as source plus image, OpenAPI lint
clean, 60+ commits distributed across 14 days, CHANGELOG complete,
repository structure exact. Checks below were run programmatically
against the repository as committed at the start of Day 14 (69
commits, tree clean), plus a manual read of every flagged mismatch.
Day 15 work (presentation deck, submission) was not started.

## 1. Deliverable inventory

| Check | Result | Evidence |
|---|---|---|
| D1-D9 present, one compiled file each | Pass | `docs/D1_Integration_Architecture_v1.md` (2,522 words) through `docs/D9_Stakeholder_Communication_v1.md` (1,081 words); D2 1,863, D3 1,165, D4 1,522, D5 1,390, D6 1,174, D7 1,070, D8 1,097 words |
| D9 audience documents inside page targets | Pass | CFO summary 943 words (target 1-2 pp), client IT handoff 2,559 words (5-8 pp), platform review 1,596 words (3-5 pp) |
| Companion files present | Pass | 99 tracked files total: docs, diagrams, api-specs, mappings, tests, stakeholder, monitoring |
| Internal Markdown links resolve | Pass | 0 broken relative links across all Markdown files |
| Backticked path references resolve | Pass | 74 path references checked; the only non-resolving entries are 8 intentional glob patterns (for example `diagrams/DGM_Seq_*`), not files |

## 2. Architecture (D1) versus API specification (D2)

| Check | Result | Evidence |
|---|---|---|
| 12 source endpoints, in order | Pass | OpenAPI source spec: 12 GET paths, SRC-001..012, unique operationIds, uniform response sets (200 plus 400/401/403/404/409/422/429/500/503/504) |
| 12 destination endpoints mirror source | Pass | OpenAPI destination spec: 12 POST paths, DST-001..012, 202 plus the same 10 error responses, Idempotency-Key and webhook on every operation (verified Day 5, re-parsed Day 14) |
| Domain names agree across D1, D2, mappings, tests, Postman | Pass | GL, AP, AR, Cost Centre, Profit Centre, Material Ledger, PO, SO, Fixed Assets, Bank Statements, Budget/Actual, Inventory in the same SRC/DST order everywhere; both Postman collections hold 12 requests in 2 folders matching the YAML paths |
| Six containers consistent | Pass | API Gateway, Kafka, Transformation Engine, Scheduler, Reconciliation Service, Monitoring Stack named identically in D1 and the component diagrams; D2 is a contract document and correctly does not re-specify containers |
| Local `$ref`s resolve | Pass | 52 distinct local refs in source spec, 49 in destination, all resolve (Day 5 script; YAML re-parsed Day 14) |
| RFC bulkheads sum correctly | Pass after fix (section 8) | Per-domain bulkheads in the source YAML and `API_Source_Endpoints_v1.md` sum to 47 of the brief's 50 concurrent RFC cap, 3 reserved |
| Brief constraints identical everywhere | Pass | 4-hour freshness promise, 30-minute ODP cadence, 450 Mbps MPLS with 112.5 Mbps (25%) integration budget, RGGBS000 01:00-04:30 IST blackout, maintenance windows, ~2.1M transactions/month, India-only residency: same figures in D1-D9 and stakeholder docs |

## 3. Mappings (D3) versus source tables and destination schemas

| Check | Result | Evidence |
|---|---|---|
| Counted mappings meet brief minimum | Pass | 56 counted across the brief's 10 domains (GL 12, AP 8, AR 8, CC 6, PC 4, ML 5, PO 4, SO 3, FA 3, BS 3), brief minimum 50 |
| Documented total | Pass | 68 unique mapping headings including supplementary Budget/Actual 6 and Inventory 6; 80+ badge explicitly not claimed in D3 |
| Mapping IDs unique and sequential | Pass | 68 headings, 68 unique IDs, per-domain counts as above |
| Source tables match Appendix A | Pass | Every domain file cites its Appendix A tables: GL ACDOCA/BKPF/BSEG, AP BSIK/LFA1/LFC1, AR BSID/KNA1/KNC1, CC CSKS/CSKT/COSP/COSS, PC CEPC/CEPCT, ML MBEW, PO EKKO/EKPO/EKET, SO VBAK/VBAP/VBEP, FA ANLA/ANLZ/ANLP, BS FEBKO/FEBEP, BA COSP/COSS, INV MBEW/MARD; TCURR and SETNODE/SETLEAF in shared rules. All 30 Appendix A tables appear in the repo |
| No mapping claims a DST field D2 does not define | Pass | Derived-output register in D3 covers fields DST v1 omits (verified Day 7, unchanged since); ANLP and FEBKO/FEBEP field-name uncertainty stays flagged as an open question, not copied blindly |

## 4. Error framework (D4), reconciliation (D5), monitoring (D6)

| Check | Result | Evidence |
|---|---|---|
| Appendix B codes all handled | Pass | All 16 FinSight error codes present and classified (INVALID_REQUEST through GATEWAY_TIMEOUT) |
| Appendix J registry complete | Pass | Exactly 20 codes: ERR-EXT-001..004, ERR-MAP-001..006, ERR-LOAD-001..005, ERR-RECON-001..003, ERR-SYS-001..002, no extras, no gaps |
| Taxonomy classes | Pass | TRANSIENT, PERMANENT, DATA QUALITY, SYSTEM defined in D4 with decision order; backoff formula `wait = min(cap, random(base, base*2^attempt))` as briefed |
| Data quality rules | Pass | 30 rules DQ-NUL/FMT/RNG/REF/XFD/BUS-001..005 (brief minimum 25), 4 reconciliation dimensions with DAMA targets (completeness >99.5%, accuracy >99.9%, timeliness >98%, consistency 100%) consistent D5/D6/D9 |
| Monitoring panels and alerts | Pass | MON-001..012 in spec and in `monitoring/MON_Grafana_Dashboard_v1.json` (valid JSON, 12 panels, same titles); ALT-001..020 (brief minimum 15) across P1-P4 |
| Logging standard | Pass | Exactly 12 mandatory fields including `correlation_id` |

## 5. Tests (D7) versus error classes and deliverables

| Check | Result | Evidence |
|---|---|---|
| Scenario counts | Pass | 32 total: TST-FNC-001..012, TST-NFR-001..006, TST-FLR-001..006, TST-SEC-001..004, TST-REC-001..004 (brief minimum 25, 30+ threshold met) |
| Traceability complete | Pass | Traceability matrix covers all 32 scenarios exactly once |
| Error coverage | Pass | All 20 ERR registry codes exercised in traceability; each ERR code carries its D4 taxonomy class, so all four classes are covered through the registry (class names are not repeated in test files, by design) |
| Domain coverage | Pass | Functional scenarios cover all 12 SRC and 12 DST domains |

## 6. Deployment (D8) and stakeholder (D9) cross-checks

| Check | Result | Evidence |
|---|---|---|
| Checklist and verification counts | Pass | PRE-001..020 (minimum 15), VER-001..014 (minimum 10), rollback matrix RB-01..08, all sequential with matching table rows |
| Risk and NFR references resolve | Pass | RSK-01..15 in register (minimum 10), NFR-01..21; stakeholder docs cite only existing RSK IDs |
| Figures in stakeholder docs match D1-D8 | Pass after fix (section 8) | Freshness, volume, ODP cadence, network budget, batch/maintenance windows, mapping/test/monitoring counts all match; RFC wording corrected Day 14 |

## 7. Diagrams, lint, commits, structure

| Check | Result | Evidence |
|---|---|---|
| Draw.io source plus PNG pairs | Pass | 14 `.drawio` and 14 `.png`, exact one-to-one pairing, no orphans either way; all 14 XML files parse as well-formed; all PNGs carry a valid PNG signature (146-289 KB each) |
| Mermaid diagrams present | Pass | 3 sequence diagrams (`DGM_Seq_HappyPathSync`, `DGM_Seq_ErrorRetryDLQ`, `DGM_Seq_ReconciliationMismatch`) plus C4 system context Mermaid draft, each with one fenced mermaid block |
| OpenAPI lint clean | Pass | Spectral CLI 6.17.1 re-run Day 14 on both YAML specs: exit code 0, "No results with a severity of 'error' found!", JSON output `[]`, zero errors and zero warnings. Recorded in `docs/API_Lint_Report_v1.md` |
| JSON artifacts parse | Pass | Both Postman collections and the Grafana dashboard JSON parse |
| Commit count and distribution | Pass | 69 commits at start of Day 14 (brief: 60+ by Day 14), spread over all 13 work days Dec 13-25 (5-6 per day, none missing); Day 14 commits bring the total across 14 days, see CHANGELOG |
| Commit authorship | Pass | All 69 commits authored `Diwash Shrestha <198419566+diwashUI@users.noreply.github.com>` so GitHub attributes them to @diwashUI |
| Commit size | Pass | Largest single commit 498 insertions; none over the 500-line limit |
| Repository structure | Pass | Tracked layout matches README: `docs/`, `diagrams/`, `api-specs/`, `mappings/`, `monitoring/`, `tests/`, `stakeholder/`, plus README, CHANGELOG, `.spectral.yaml`, `.gitignore`. `presentation/` exists locally but is empty and therefore untracked until the Day 15 deck lands; README tree updated Day 14 to list the two dotfiles |
| CHANGELOG complete | Pass | Entries for Days 1-13 present in order; Day 14 entry added today |

## 8. Inconsistency found and fixed Day 14

**RFC pool: 47 allocated versus "45 pool cap".** D2 allocates
per-domain RFC bulkheads summing to 47 of the brief's 50 concurrent
cap, with 3 reserved. D6 correctly defines 45 (90% of 50) as the
MON-007 critical alert threshold and says so explicitly. But the D8
companion files, D8 itself, D9 and the client IT handoff had turned
the alert threshold into a pool cap ("design pool is 45", "45 pool
cap", "Bridge pools at 45"), which contradicts the D2 allocation: a
fully loaded but healthy system at 46-47 connections would have
failed its own deployment verification. Fixed in 6 files
(`DEP_PreDeployment_Checklist_v1.md`, `DEP_Deployment_Steps_v1.md`,
`DEP_Verification_Rollback_v1.md`, `D8_Deployment_Runbook_v1.md`,
`D9_Stakeholder_Communication_v1.md`,
`STK_ClientIT_Technical_Handoff_v1.md`): 47 allocated across
bulkheads, 3 reserved, 45 is the critical alert threshold. No other
figure changed; D6/MON/ALT wording was already correct and is
untouched. Earlier CHANGELOG entries still describe the 45 figure as
written on their day; they are a historical log and were not
rewritten.

No other genuine inconsistencies were found. Apparent mismatches
checked and cleared: 45 as alert threshold in D6/MON/ALT/TST-NFR
(correct), mapping counts 56 counted versus 68 documented (both
stated with the distinction in D3/D9), RECONCILED/VARIANCE/BREAK
versus PASS/PASS WITH HOLDS/FAIL (mapping recorded in D6).

## 9. Open questions carried to Day 15 (not invented away)

- Brief repo-privacy/naming requirement (private `FDE-9B-...` repo,
  @ZethetaIntern admin) versus the portal-created org repo flow used
  on 1A; BatchID still unknown. Decide at submission.
- DST domain names mirror SRC by recorded decision; platform to ratify.
- Appendix A field names for ANLP and FEBKO/FEBEP need live SAP
  verification; flagged in D2/D3.
- Proposed values (bulkhead sizes, retry profiles, alert thresholds,
  page sizes, SLAs) remain labelled proposed with named confirmers.
- Presentation deck (10-15 slides) and submission package are Day 15
  work and were deliberately not started today.

## 10. Verdict

QA gate for Day 14: **pass**, with the one RFC wording fix above
applied and committed. The package is ready for Day 15 final review,
presentation and submission. Honest limit unchanged: this is a
design and specification package for a fictional client; no real
SAP, FinSight or network system was touched, and tests are an
executable plan, not executed runs.
