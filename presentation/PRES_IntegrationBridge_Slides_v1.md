# Integration Bridge: SAP S/4HANA to FinSight (Day 15 presentation)

Slide source for the defence deck. 14 slides. Figures match deliverables
D1-D9 and the Day 14 QA checklist. No ROI figure is claimed.

## Slide 1: Integration Bridge: SAP S/4HANA to FinSight

_Zetheta Project 1B, Day 15_

- Bridge the Gap. Sync the Data. Power the Insight.
- Custom API integration for Meridian Manufacturing Ltd. (fictional client)
- 7 plants, 3 SAP company codes, about 2.1M transactions per month
- Author: Diwash Shrestha (@diwashUI), 15 days, Dec 13-27, 2026

Speaker note: Design and specification project. No real SAP system was touched.

## Slide 2: Yesterday's numbers, every morning

_The problem_

- SAP S/4HANA sends financial data to FinSight 4.2 in a nightly batch
- A Monday morning plant posting is invisible until Tuesday: 24-hour delay
- Promise: worst-case data age 4 hours, typically about 1 hour or less for GL, AP, AR
- 4 hours is a promise the SAP limits can keep, not a real-time claim
- No invented ROI: the brief gives no baseline cost, so value is stated as time and trust

Speaker note: CFO framing from D9. Freshness alerts warn before the 4-hour promise is at risk.

## Slide 3: Six containers, one audit trail

_Architecture (D1)_

- API Gateway, Kafka, Transformation Engine, Scheduler with SAP Connector adapters
- Reconciliation Service and Monitoring Stack complete the six containers
- Patterns: message broker, content-based router, dead letter channel, idempotent receiver
- Circuit breaker, polling consumer (ODP delta every 30 minutes), claim check, wire tap
- Every FinSight record traces back to its SAP document number (correlation_id lineage)

![Six containers, one audit trail](../diagrams/DGM_C4_Container.png)

Speaker note: C4 L1-L3, 4 data flow diagrams, 3 Mermaid sequence diagrams in diagrams/.

## Slide 4: Constraints shaped every choice

_Key decisions_

- No heavy extraction 01:00-04:30 IST while SAP batch RGGBS000 runs
- RFC cap 50: bulkheads allocate 47, 3 reserved, critical alert at 45
- ODP delta at most once per 30 minutes per provider (SAP Basis restriction)
- 450 Mbps shared MPLS link; integration budget 112.5 Mbps (25%) in business hours
- India only: AWS Mumbai region, RBI data localisation, no cross-region DR
- GST split (CGST, SGST, IGST) preserved in every amount transformation

Speaker note: Each constraint is traced to the brief in D1; unknowns stay open questions.

## Slide 5: 12 source + 12 destination endpoints

_API contracts (D2)_

- SRC-001..012 SAP domains: GL, AP, AR, cost and profit centres, material ledger,
- purchase and sales orders, fixed assets, bank statements, budget/actual, inventory
- DST-001..012 FinSight mirror the same 12 domains (decision recorded in D2)
- OpenAPI 3.0.3 YAML for both sides, Postman collection per side (12 requests each)
- OAuth 2.0 with refresh and per-domain scopes, Idempotency-Key on every POST
- Spectral lint: zero errors, zero warnings on both specs

Speaker note: Connector-normalised contract: SAP does not expose these exact REST paths.

## Slide 6: 56 counted mappings, 68 documented

_Data transformation (D3)_

- Brief minimum 50 across 10 domains; counted total 56 (GL 12, AP 8, AR 8, CC 6, PC 4,
- material ledger 5, PO 4, SO 3, fixed assets 3, bank statements 3)
- Plus 6 budget/actual and 6 inventory mappings so all 12 DST endpoints are documented
- Currency conversion via TCURR, fiscal-to-calendar period mapping, hierarchy flattening
- 80+ badge not claimed: grouped mappings were not split just to inflate the count

Speaker note: Every mapping carries rule, validation, error handling and business context.

## Slide 7: Fail safely, never silently

_Error handling (D4)_

- Four classes: TRANSIENT, PERMANENT, DATA QUALITY, SYSTEM
- All 16 FinSight error codes classified; registry of 20 ERR codes (EXT, MAP, LOAD, RECON, SYS)
- Backoff with jitter: wait = min(cap, random(base, base x 2^attempt)), with retry budgets
- Per-domain circuit breaker and dead letter queue, 30-day retention, approved replay only
- P1-P4 notification matrix: bad records are parked for a person, never dropped

Speaker note: Idempotency means a retried delivery can never double-book an invoice.

## Slide 8: Proof, not hope

_Reconciliation (D5)_

- Four dimensions: Completeness, Accuracy, Timeliness, Consistency, each with tolerances
- Targets: completeness above 99.5%, accuracy above 99.9%, consistency 100%, timeliness above 98%
- 30 data quality rules (brief minimum 25) across null, format, range, referential, cross-field, business
- Batch, daily and monthly proof reports; differences above tolerance stop and escalate
- Exception-based human intervention: people see breaks, not routine passes

Speaker note: Daily proof report is the artefact Internal Audit signs off.

## Slide 9: 12 panels, 20 alerts, one log standard

_Monitoring (D6)_

- MON-001..012 dashboard panels, specified and shipped as Grafana dashboard JSON
- ALT-001..020 alert rules across P1-P4 (brief minimum 15), channels and automated actions
- Structured JSON logging: 12 mandatory fields including correlation_id
- Stack: Prometheus, Grafana, ELK, PagerDuty
- Freshness alerting protects the 4-hour promise before it breaks

Speaker note: Panel titles in the spec and the Grafana JSON match one for one.

## Slide 10: 32 scenarios, fully traced

_Testing (D7)_

- Brief minimum 25; plan holds 32: functional 12, non-functional 6, failure injection 6,
- security 4, reconciliation 4
- Traceability matrix covers all 32 exactly once; all 20 ERR codes exercised
- 16 synthetic test data sets; all 12 SRC and 12 DST domains covered
- Honest limit: this is an executable plan, tests were not run against a real SAP

Speaker note: Failure scenarios include DLQ replay and reconciliation mismatch paths.

## Slide 11: Controlled go-live, rehearsed rollback

_Deployment (D8)_

- 20-item pre-deployment checklist (brief minimum 15), numbered steps with durations
- About 75 minutes inside a 4-hour Saturday window, clear of SAP and FinSight maintenance
- 14 post-deployment verification checks (brief minimum 10)
- Rollback decision matrix RB-01..08 with named authority and maximum decision times
- Timed rollback about 12 minutes against the brief target of under 15 minutes

Speaker note: Rollback is designed for staging rehearsal; it was not executed live.

## Slide 12: Three audiences, three documents

_Stakeholder communication (D9)_

- CFO executive summary: no jargon, 24h to 4h freshness, top 3 risks, decisions needed
- Client IT technical handoff: SAP changes, firewall, RFC limits, authorisations, support
- Platform design review: API contracts, OAuth flow, throughput, open contract decisions
- Six personas from the brief each get the detail level they evaluate on
- Same figures in all three documents, cross-checked on Day 14

Speaker note: Bridge Builder approach: one truth, three reading levels.

## Slide 13: What could still bite

_Risks and open questions_

- 15 scored risks in the register (RSK-01..15) with mitigation, contingency and owner
- Top risks: month-end link surge, GST mapping error, maintenance-window staleness
- Open: DST domain naming assumed as a mirror of source domains (brief does not enumerate)
- Open: a few Appendix A field names look garbled (ANLP, FEBKO/FEBEP), flagged, not copied
- Open: repository privacy and collaborator setup decided at submission via the portal flow

Speaker note: Gaps are recorded as open questions with owners, never filled with invented facts.

## Slide 14: Nine deliverables, QA gate passed

_Package and close_

- D1-D9 complete, 14 Draw.io + PNG diagram pairs, 3 Mermaid sequence diagrams
- Day 14 QA: 0 broken internal links, Spectral zero errors, counts cross-verified
- 72 commits across 14 days before Day 15, all attributed to @diwashUI
- Honest limits: design-stage package for a fictional client; no real SAP, FinSight or network
- Next: portal submission, then certificate depends on Zetheta scoring

Speaker note: Repository: github.com/diwashUI/sap-analytics-integration
