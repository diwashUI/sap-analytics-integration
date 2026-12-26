# D9 Stakeholder Communication Plan

Version 1.0 · Day 13, Dec 25, 2026 · Deliverable D9 of 9
Audience documents in `stakeholder/`; this file is the plan, the index and
the cross-reference review. Persona definitions and reading styles come
from `docs/DIS_Stakeholder_Matrix_v1.md` (Day 1).

## 1. Communication approach

One design, three tellings. Each document is written for its reader's
decisions, in that reader's language, and every number in all three comes
from the same source deliverables, so the CFO, client IT and platform
engineering never hear different versions of the truth.

| Document | Reader | Length target | Style rule | Asks the reader to |
|---|---|---|---|---|
| `stakeholder/STK_CFO_Executive_Summary_v1.md` | Ananya Krishnan, CFO | 1-2 pages (943 words) | No jargon, no SAP table names; KPIs, risk, timelines | Confirm freshness need, tolerances, report owner |
| `stakeholder/STK_ClientIT_Technical_Handoff_v1.md` | Rajesh Venkataraman, VP IT; Priya Deshmukh, SAP Basis; Dr. Sanjay Kulkarni, Internal Audit | 5-8 pages | Technical detail, SAP language where Basis reads, controls where Audit reads | Schedule SAP changes, firewall, owners, tolerances |
| `stakeholder/STK_Platform_Design_Review_v1.md` | Marcus Wei, Platform Engineer | 3-5 pages | API contracts, schemas, throughput, limitations first | Ratify domains, scopes, limits, webhook and error contracts |

Fatima Al-Hassan (Manufacturing Operations) is served by the D6 dashboard
specification and D3 cost mappings rather than a fourth D9 document, as
recorded in the stakeholder matrix; the IT handoff operating calendar and
the CFO summary both name the variance and cost-allocation value she
evaluates.

Page counts are estimated from word counts at roughly 450 to 500 words per
printed page and are checked programmatically on Day 13; the Markdown
sources are the deliverable, and pagination will settle in the Day 15
consolidated submission document.

## 2. What each document contains

**CFO executive summary.** The 24-hour to 4-hour freshness promise (83%
improvement, typical about an hour for ledger, payables and receivables),
quantified value without inventing an ROI figure the brief cannot support,
a simplified three-box visual, why the numbers can be trusted
(reconciliation proof, no double-counting, audit lineage, India-only data,
plant protection), the top three risks with mitigations, what the design
does not claim, and three decisions needed.

**Client IT technical handoff.** SAP changes and CAB items (custom CDS views
where ODP providers are missing, read-only technical user, RFC/Gateway
activation, delta initialisation), authorisation requirements stated as
least-privilege rules with exact objects left to Basis rather than invented,
network and firewall flows, performance impact against the three hard limits
(50 RFC connections, 47 allocated across bulkheads with critical alert
at 45, 30-minute ODP cadence, 112.5 Mbps MPLS
budget, batch and maintenance calendar guards), controls and reconciliation
for Internal Audit, security summary, deployment and rollback, support
model, staged initial load and cutover, operating calendar, training and
handover artifacts, open questions with owners, and handover success
criteria.

**Platform design review.** Contract shape and the destination-mirroring
decision to ratify, OAuth 2.0 flow and error behaviour, throughput and load
profile with loader behaviour platform can rely on, the Appendix B error
contract and internal ERR registry, six known limitations stated up front,
observability and versioning expectations, and six decisions requested.

## 3. Cross-reference review (Day 13)

Figures and identifiers were checked across D1 to D9 so no stakeholder
document contradicts the deliverable it summarises:

| Figure or claim | Value used everywhere | Source |
|---|---|---|
| Freshness promise | 24 hours to 4 hours worst case, about 1 hour typical for GL/AP/AR, yellow above 2 hours stale, red above 4 | D1, D5, D6 |
| Volume | About 2.1 million SAP transactions per month, 7 plants, company codes MC01 to MC03 | Brief Part B, D1 |
| RFC ceiling | 50 concurrent maximum, 47 allocated across per-domain bulkheads, 3 reserved, critical alert at 45 | Brief, D2, D6 |
| ODP cadence | At most once per 30 minutes per provider, checkpoint resume, no catch-up bursts | Brief, D1, D2 |
| Network budget | 450 Mbps MPLS, integration at most 25% in business hours = 112.5 Mbps | Brief, D1 |
| Batch and maintenance | RGGBS000 01:00 to 04:30 IST; SAP 2nd/4th Saturday 22:00 to 06:00; FinSight 1st Sunday 02:00 to 06:00 | Brief, D8 |
| Domains and endpoints | 12 source SRC-001..012, 12 destination DST-001..012 mirroring source | D2 |
| Mappings | 56 counted across 10 domains, 68 documented including budget/actual and inventory; 80+ badge not claimed | D3 |
| Error handling | 16 Appendix B codes classified, 20 ERR registry codes, DLQ 30-day retention, backoff with jitter, circuit breaker | D4 |
| Reconciliation | 4 dimensions, 30 data quality rules, batch/daily/monthly reports | D5 |
| Monitoring | 12 panels MON-001..012, 20 alerts ALT-001..020 P1 to P4, 12 mandatory log fields incl. correlation_id | D6 |
| Testing | 32 scenarios (FNC 12, NFR 6, FLR 6, SEC 4, REC 4), 16 synthetic data sets | D7 |
| Deployment | 20-item checklist PRE-001..020, steps 0-10 about 75 minutes, 14 checks VER-001..014, rollback RB-01..08 about 12 minutes vs under-15 target | D8 |
| Risks cited | RSK-01, 02, 04, 05, 07, 08, 09, 10, 11, 15 as used in stakeholder docs | Risk register, D1 |

Consistency rules enforced while writing: the CFO document contains no SAP
table names and no endpoint IDs; the Basis-facing sections name tables and
limits exactly as D1 and D2 do; the platform document names the same error
codes as D4; no document invents contact details, authorisation object
names, FinSight rate limits, month-end peak volumes or ROI savings, each
such gap is an open question with a named owner instead.

## 4. Honest limits

These are design-stage communications for a fictional client, written from
the brief. No real SAP system, FinSight tenant or Meridian network has been
touched, deployment commands use proposed names for staging rehearsal, and
several answers (ODP provider availability, FinSight limits, tolerances,
on-call details) can only come from the named owners. The documents say so
where it matters, in the reader's own terms, rather than hiding it in a
footnote.

## 5. Assumptions and open questions (consolidated)

1. Destination domains mirror source domains until platform ratifies (D2).
2. Appendix H templates are not in the available brief material; document
   structures follow the plan's page and content targets and are labelled
   as this project's structure, not the brief's template.
3. Page lengths are word-count estimates; final pagination is set in the
   Day 15 consolidated submission document.
4. All owner questions are listed inside each stakeholder document with the
   persona who must answer; none is answered by invention here.
