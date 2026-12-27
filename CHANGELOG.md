# Changelog

Daily progress log for Project 1B. One entry per project day (Dec 13–27, 2026).

## Day 1 — Dec 13, 2026: Discovery, Repository Setup & Requirements Analysis

- Created repository `diwashUI/sap-analytics-integration` with the documented folder
  structure (`docs/`, `diagrams/`, `api-specs/`, `mappings/`, `tests/`, `stakeholder/`,
  `presentation/`) and naming conventions from the brief.
- Studied brief Part A (FDE role, SAP S/4HANA integration interfaces: ACDOCA, ODP, CDS
  views, RFC, IDoc, BAPI, OData) and Part B (Meridian Manufacturing simulation).
- Mapped Meridian's technology landscape and plant/company-code structure
  (`docs/DIS_Technology_Landscape_v1.md`).
- Reviewed all six stakeholder personas and recorded what each evaluates
  (`docs/DIS_Stakeholder_Matrix_v1.md`).
- Documented all 12 source data domains with SAP table references and proposed
  extraction frequencies that respect the 30-minute ODP restriction and the nightly
  batch window (`docs/DIS_Source_Data_Domains_v1.md`).
- Wrote the initial requirements document: business objectives, constraints, scope,
  and measurable success criteria (`docs/REQ_Initial_Requirements_v1.md`).
- Began the C4 Level 1 system context diagram (draft in Mermaid + Draw.io XML under
  `diagrams/`; finalised with PNG export on Day 2).

## Day 2 — Dec 14, 2026: Integration Architecture Design (C4 L1-L3)

- Completed the C4 Level 1 system context diagram (Draw.io XML + PNG) and
  designed the C4 Level 2 container diagram: API Gateway, Kafka,
  Transformation Engine, Scheduler (hosting the SAP Connector adapters),
  Reconciliation Service, Monitoring Stack, plus PostgreSQL/S3 stores.
- Drew C4 Level 3 component diagrams for all six containers, each with
  interface contracts (`docs/ARCH_Component_Interfaces_v1.md`): protocols,
  topic naming, idempotency keys, correlation_id lineage.
- Selected the technology stack with alternatives rejected per decision
  (`docs/ARCH_TechStack_Justification_v1.md`): MSK, TypeScript services,
  ECS Fargate, RDS PostgreSQL, Terraform, brief-mandated monitoring stack.
- Designed network architecture (Pune DC to AWS Mumbai over the 450 Mbps
  MPLS link, integration capped at 25% in business hours, India-only
  residency) and deployment architecture (2 AZs, Multi-AZ RDS, no
  cross-region DR because of RBI localisation), diagrams + narrative.
- Began the NFR document (21 requirements: 4-hour freshness, 50-RFC cap,
  30-minute ODP cadence, batch window, data-quality and audit targets),
  with proposed targets labelled for stakeholder confirmation on Day 3.
- All 10 diagrams are generated from one box/edge data set
  (`diagrams/generate_diagrams.py`) so Draw.io XML and PNG exports match;
  XML validated by parsing, PNGs checked visually for legibility.

## Day 3 — Dec 15, 2026: Data Flow & Sequence Diagrams, D1 Complete Draft

- Drew 4 data flow diagrams (Draw.io XML + PNG via the shared generator):
  near-real-time ODP delta (30-minute cadence), batch extraction (daily
  domains, catch-up, initial load, 01:00-04:30 IST blackout), error /
  retry / circuit breaker / DLQ, and reconciliation / audit lineage.
- Wrote 3 Mermaid sequence diagrams: happy-path sync, error + retry +
  DLQ with approved replay, and reconciliation mismatch traced through
  lineage to sign-off.
- Compiled `docs/D1_Integration_Architecture_v1.md`, the first complete
  D1 draft: problem, scope, constraints C1-C8, principles, C4 L1-L3,
  data and sequence flows, network/deployment, stack justification,
  21 NFRs, risk summary, assumptions and open questions.
- Added the risk register (`docs/RISK_Risk_Register_v1.md`): 15 scored
  risks with mitigation, contingency, owner and residual score; top
  three flagged for the CFO summary on Day 13.
- Verified: all 14 Draw.io XML files parse as well-formed XML, PNGs
  rendered and checked visually, Mermaid blocks structurally validated
  (participants, alt/loop/end balance), D1 image links resolve.

## Day 4 — Dec 16, 2026: API Specification, Source Endpoints (SAP)

- Specified all 12 source endpoints SRC-001..012 in
  `api-specs/API_SAP_Source_v1.yaml` (OpenAPI 3.0.3): GL, AP, AR, Cost
  Centre, Profit Centre, Material Ledger, PO, SO, Fixed Assets, Bank
  Statements, Budget/Actual, Inventory. Each endpoint records its SAP
  extraction mechanism (ODP/CDS, OData fallback, IDoc/file trigger),
  cadence, RFC bulkhead (47 of 50 allocated, 3 reserved), OAuth 2.0
  domain scope, cursor pagination, delta-token semantics, rate-limit
  headers and an example payload.
- Wrote `docs/API_Source_Endpoints_v1.md`: the connector-normalised
  contract decision (SAP does not expose these exact REST paths),
  endpoint catalogue, authentication, pagination, delta, rate limiting,
  the single error schema, and assumptions/open questions (Azure AD
  tenant, SAP authorisation objects, proposed limits, FEBKO/FEBEP and
  ANLP field verification, bank feed format).
- Added `api-specs/API_SAP_Source_Postman_v1.json`, a Postman v2.1
  collection with all 12 source requests generated from the YAML so
  paths and scopes match the contract exactly.
- Verified: YAML parses, 12 operations SRC-001..012 in order, all local
  $refs resolve, operationIds and scopes unique and matched, every
  endpoint carries pagination/delta parameters, documented error
  responses and an example whose fields match its schema. Postman JSON
  parses with 12 GET requests. Spectral lint is Day 5, with the
  destination endpoints.

## Day 5 — Dec 17, 2026: API Specification, Destination Endpoints (FinSight), D2 Complete

- Specified all 12 destination endpoints DST-001..012 in
  `api-specs/API_FinSight_Destination_v1.yaml` (OpenAPI 3.0.3): idempotent
  batch upsert POSTs (1-1000 records, 202 receipt, per-record outcome by
  webhook) mirroring the 12 source domains, with request/response schemas,
  natural keys, lineage_ref on every record, and examples reusing Day 4
  source values. Decision recorded in D2: the brief does not enumerate DST
  domain names, so they mirror SRC-001..012 one-to-one.
- Specified OAuth 2.0 (client credentials for the integration service,
  authorization code with rotating refresh tokens for operator tooling,
  one `finsight.ingest.*` scope per domain), rate limiting (120 req/min
  per tenant per endpoint, X-RateLimit-* headers), idempotency
  (Idempotency-Key required, 72 h retention, replay returns original
  receipt), and HMAC-signed webhook callbacks (batch.completed /
  partially_rejected / failed). Proposed values are labelled for platform
  confirmation; nothing unstated in the brief is presented as fact.
- Spectral lint (CLI 6.17.1, ruleset `.spectral.yaml` extending
  spectral:oas all): first run found 9 errors and 18 warnings in the Day 4
  source spec; all fixed (quoted flow descriptions, valid token URL,
  alphabetical described tags, 404/422 documented on every source
  operation). Final result zero errors and zero warnings on both specs,
  recorded in `docs/API_Lint_Report_v1.md`. Three documentation warnings
  (licence/contact URL) are disabled in the ruleset with justification.
- Completed `docs/D2_API_Specification_v1.md` and added the destination
  Postman collection (12 POST requests generated from the YAML).
- Began the mapping specification structure only
  (`mappings/MAP_Specification_Structure_v1.md`): template, ID
  conventions, 10-domain plan (56 mappings), file layout; no mappings yet.
- Verified: YAML parses, DST-001..012 in order, all $refs resolve, scopes
  unique and defined, all examples validate against schemas (including
  webhook), error enum matches brief Appendix B exactly, Postman JSON
  parses with 12 requests.

## Day 6 — Dec 18, 2026: Data Transformation & Mapping, Domains 1-5

- Wrote 38 field mappings across domains 1-5, each with Mapping ID,
  Source, Target, Transformation Rule, Validation, Error Handling and
  Business Context, plus a worked example from the D2 example record:
  General Ledger 12 (`mappings/MAP_GeneralLedger_v1.md`, composite
  lineage key, fiscal period derivation, S/H debit-credit translation,
  signed local/transaction amounts), Accounts Payable 8
  (`mappings/MAP_AccountsPayable_v1.md`, vendor enrichment from
  LFA1/LFC1, ageing buckets, GST split preservation), Accounts
  Receivable 8 (`mappings/MAP_AccountsReceivable_v1.md`, customer
  enrichment, credit limit/exposure/utilisation derivation, ageing,
  dunning level), Cost Centre 6 (`mappings/MAP_CostCentre_v1.md`,
  hierarchy flattening contract) and Profit Centre 4
  (`mappings/MAP_ProfitCentre_v1.md`, segment alignment with explicit
  UNALLOCATED handling).
- Wrote the shared rules every mapping references
  (`mappings/MAP_TransformationRules_v1.md`): final mapping template,
  currency conversion specification (TCURR only, rate date rules,
  direct/indirect quotation with FFACT/TFACT, half-up rounding, GST
  components converted independently, missing-rate quarantine), fiscal
  period mapping logic (April-March variant, periods 001-012 to
  calendar months, special periods 013-016 flagged, never derived from
  a date), ageing bucket rule and the hierarchy-flattening contract.
  Rate type, tolerances and bucket boundaries are labelled proposed
  with open questions, since the brief does not state them.
- Honest schema gaps recorded, not papered over: DST v1 has no
  ageing-bucket, credit-limit, fiscal-period, hierarchy-path or (AR)
  payment-terms fields, and SRC-003 carries no credit-limit source.
  Those outputs are specified as derived transformation outputs with
  open questions to the platform engineer; no mapping claims a DST
  field D2 does not define. Also flagged: DST-005 upsert key omits
  company_code, and AP/AR clearings need a mechanism decision.
- Verified programmatically: mapping counts 12/8/8/6/4 = 38, IDs
  MAP-GL/AP/AR/CC/PC sequential and unique, index tables match detail
  blocks, all seven template fields present in every mapping, every
  target field either exists in the DST-001..005 schemas or is in the
  derived-output register, fiscal derivation and ageing worked
  examples recomputed and correct. This check caught the missing AR
  payment_terms field before commit.
- No Day 7 work pulled forward: domains 6-10, the full hierarchy
  flattening algorithm and D3 compilation remain Day 7.

## Day 7 — Dec 19, 2026: Mapping Domains 6-10, Advanced Patterns, D3 Complete

- Wrote 18 counted field mappings completing the brief's 10 domains:
  Material Ledger 5 (`mappings/MAP_MaterialLedger_v1.md`, price per
  price-unit, stock value and price-difference tie-outs), Purchase
  Orders 4 (`mappings/MAP_PurchaseOrders_v1.md`, open quantity,
  fulfilment and GR/IR gap derivations), Sales Orders 3
  (`mappings/MAP_SalesOrders_v1.md`, GST CGST/SGST/IGST split
  preserved, gross derivation, confirmation coverage), Fixed Assets 3
  (`mappings/MAP_FixedAssets_v1.md`, depreciation areas never merged,
  net book value identity check) and Bank Statements 3
  (`mappings/MAP_BankStatements_v1.md`, signed amount and direction,
  value versus posting date, clearing linkage). Counted total 56,
  brief minimum 50.
- Wrote supplementary Budget/Actual 6 and Inventory 6 mappings
  (`mappings/MAP_BudgetActual_v1.md`, `mappings/MAP_Inventory_v1.md`)
  outside the counted domains, so DST-011 and DST-012 are documented
  like every other destination. Documented total 68. The 80+ Data
  Alchemist badge is explicitly not claimed in D3: splitting grouped
  mappings into single-field rows only to cross 80 would add count
  without adding rules.
- Wrote `mappings/MAP_AdvancedPatterns_v1.md`: currency conversion
  algorithm (TCURR quotation and FFACT/TFACT handling, audit tuple,
  GST components converted independently), hierarchy flattening
  algorithm (SETNODE/SETLEAF walk, cycle/orphan/depth failure
  isolation, versioned snapshots), fiscal-to-calendar algorithm
  (April-March, special periods 013-016), decimal/sign/
  absent-versus-zero rules, lineage construction, restatement and
  disappearance rules, unit fidelity.
- Compiled `docs/D3_Data_Transformation_v1.md`: mapping inventory,
  shared-rule index, cross-domain tie-outs, derived-output register
  for source fields DST schemas omit (valuation area, price unit,
  net price, purchasing/sales organisation, capitalisation date,
  posting date, business transaction code), validation layers and
  consolidated open questions by owner. No mapping claims a DST
  field D2 does not define; Appendix A garbling for ANLP and
  FEBKO/FEBEP stays flagged for live verification.
- Verified programmatically over all 12 domain files: counts
  12/8/8/6/4/5/4/3/3/3 counted plus 6/6 supplementary, IDs sequential
  and unique, index tables match detail blocks, all seven template
  fields in every mapping, every loaded target field exists in its
  DST schema or the derived-output register, and worked-example
  arithmetic recomputed exact (ML stock value and price difference,
  PO net value and open quantity, SO gross 918000.00, FA net book
  value identity, BA variance 5.43 percent and utilisation 110.91
  percent, INV total 45210.000 KG tying to Material Ledger,
  restricted share 11.86 percent, fiscal derivations).
- No Day 8 work pulled forward: D4 error taxonomy, retry, circuit
  breaker, DLQ and the ERR registry remain Day 8.

## Day 8 — Dec 20, 2026: Error Handling & Retry Framework, D4 Complete

- Wrote `docs/ERR_Taxonomy_Classification_v1.md`: the brief's four
  classes (TRANSIENT, PERMANENT, DATA QUALITY, SYSTEM), classification
  decision order, all 16 FinSight Appendix B codes classified, plus
  source-side and transport failures (batch window, ODP cadence, RFC
  timeout, authorisation, delta token). Judgement calls recorded:
  token expiry is transient exactly once, duplicate entry with an
  identical payload is success, one bad record never stalls a domain
  and a domain-wide mapping failure is a system fault, not bad data.
- Wrote `docs/ERR_Retry_CircuitBreaker_v1.md`: the brief backoff
  formula `wait = min(cap, random(base, base * 2^attempt))` with
  Retry-After as a floor, proposed per-dependency profiles (FinSight
  load base 2 s cap 300 s, SAP extraction base 30 s cap 900 s), retry
  budgets and 429 concurrency shrink as storm guards, calendar guards
  for the batch and maintenance windows, and a per-dependency,
  per-domain circuit breaker (Closed, Open, Half-Open) with trip
  threshold, doubling cool-down and governed drain.
- Wrote `docs/ERR_DLQ_Notification_v1.md`: per-domain DLQ topics with
  30-day retention and S3 Mumbai archive, claim-check error envelope
  with lineage and attempt history, role-based inspection, replay
  rules (fix in SAP and re-extract, master-data holds auto-replay,
  bulk replay with approval, discard needs Internal Audit), and a
  P1-P4 notification matrix with proposed SLAs where calendar
  deferrals never page and the CFO gets summaries, not pages.
- Compiled `docs/D4_Error_Handling_Retry_v1.md` with the full
  Appendix J error registry: ERR-EXT-001..004, ERR-MAP-001..006,
  ERR-LOAD-001..005, ERR-RECON-001..003, ERR-SYS-001..002, each with
  category, source, description, taxonomy class and default action.
- Verified programmatically: 16 of 16 Appendix B codes classified,
  registry exactly the 20 Appendix J codes in order, backoff ranges
  recomputed from the formula for both profiles, all cross-referenced
  files exist. Proposed values (retry profiles, breaker thresholds,
  SLAs) are labelled as such with open questions OQ-ERR-1..7 by owner.
- No Day 9 work pulled forward: D5 reconciliation and data quality
  rules remain Day 9. 1C and 1D rest today per the staggered map.

## Day 9 — Dec 21, 2026: Reconciliation Logic & Data Quality, D5 Complete

- Wrote `docs/REC_Dimensions_Tolerances_v1.md`: the four D5
  dimensions measured per SRC-001..012 to DST-001..012 domain pair,
  sliced by company code, plant and fiscal period, joined on natural
  key plus lineage_ref. Completeness >99.5% (zero unexplained missing
  records at batch close), Accuracy >99.9% (GST CGST/SGST/IGST
  components compared separately, 0.01 INR per-document rounding
  allowance proposed), Timeliness >98% inside the 4-hour freshness
  promise with calendar deferrals flagged, Consistency 100% across
  the D3 cross-domain tie-outs. Validity >99% and uniqueness 100%
  are enforced as supporting gates through the data quality rules,
  a design decision recorded in the file.
- Wrote `docs/REC_Report_Specifications_v1.md`: batch report as the
  gate record (PASS, PASS WITH HOLDS, FAIL with one automatic
  re-extraction before a human case opens), daily report with the
  six-figure scoreboard, 12-domain table, tie-outs and exception
  ageing, and monthly period attestation whose sign-off stays
  blocked while any ERR-RECON-002 or ERR-RECON-003 is open. The
  Appendix D template field list is not printed in the available
  brief material, so the field lists are labelled a proposed
  implementation of the template, not brief fact.
- Wrote `docs/REC_DataQuality_Rules_v1.md`: 30 rules, five each in
  null, format, range, referential, cross-field and business
  categories (brief minimum 25), each with ID, domain scope,
  severity and an action mapped to a D4 registry code (quarantine,
  master-data hold with auto-replay, assignment-only quarantine,
  load with quality flag where suppressing the record would hide a
  business fact). Rule governance: versioned with mappings, hit
  rates trended in the daily report, no operator disable.
- Compiled `docs/D5_Reconciliation_DataQuality_v1.md`: design
  position (independent evidence, per-slice verdicts, exceptions
  name SAP documents, automation first), automated workflow from
  control-total capture to re-proof after resolution, and
  exception-based human intervention thresholds with owners.
- Verified programmatically: 30 DQ rules with unique IDs, five per
  category, severity and action on every rule; four dimensions and
  all six DAMA targets present and consistent across D5 and
  companions; three report specifications present; all referenced
  files resolve; SRC-001..012, ERR-RECON-001..003 and GST/lineage
  coverage present; worked-example arithmetic recomputed against
  D3 (778,000.00 + 140,000.00 IGST = 918,000.00 gross; ML to
  Inventory 45,210.000 KG and 27,973,687.50 INR). Proposed values
  are labelled with open questions by owner in D5 section 8.
- No Day 10 work pulled forward: D6 monitoring panels, logging
  standard and alert rules remain Day 10.

## Day 10 — Dec 22, 2026: Monitoring & Alerting Dashboard Specification, D6 Complete

- Wrote `docs/MON_Dashboard_Panels_v1.md`: the 12 panels
  MON-001..012 with the brief Appendix F titles, metric queries,
  refresh intervals (30s/15s/15s/15s/30s/5m/30s/30s/60s/15s/15s/5s)
  and thresholds, plus proposed visualisations, label sets and
  drill-downs. Freshness stays one figure set with D1/D5: yellow
  above 2 hours stale, red above 4 hours against the 4-hour
  promise, D5 exception beyond 8 hours outside calendar deferral.
  Calendar states render grey and never page, per D4.
- Wrote `docs/MON_Logging_Standard_v1.md`: structured JSON logging
  with 12 mandatory fields including `correlation_id` (the other
  11 labelled a proposed list derived from D1 lineage, D2 error
  schema and D4/D5 reporting), a closed optional-field list, level
  and sampling rules (WARN and above never sampled), and ELK ingest
  validation with a quarantine index for malformed lines. No
  payloads, amounts or secrets are logged.
- Wrote `docs/MON_Alert_Rules_Stack_v1.md`: 20 alert rules
  (brief minimum 15), P1 x5, P2 x8, P3 x5, P4 x2, each with
  condition, channel and automated action limited to the safe
  D4/D5 behaviours (grouping, calendar silencing, governor
  shedding, concurrency halving, one token refresh, one automatic
  re-extraction, exception-case creation). Channels and SLAs are
  D4's matrix unchanged. Includes Prometheus, Grafana, ELK,
  Alertmanager and PagerDuty configuration details, with metrics
  and logs staying in India and alert payloads carrying no
  financial data.
- Added the bonus artifact
  `monitoring/MON_Grafana_Dashboard_v1.json`: importable Grafana
  dashboard definition with the same 12 panels, queries and
  thresholds, provisioned from the repo so the dashboard cannot
  drift from the specification. README repository structure
  updated for the new `monitoring/` folder.
- Compiled `docs/D6_Monitoring_Alerting_v1.md`: design position
  (watch the freshness and correctness promises, one definition
  per number, calendar never pages, actionable alerts or digest,
  lineage in logs not metric labels), summaries, D4/D5 consistency
  including the recorded RECONCILED/VARIANCE/BREAK mapping to D5
  verdicts, and open questions by owner. The Appendix F MON-009
  P3 versus MON-001 P1 freshness wording is flagged with a
  proposed grouped-incident resolution, not silently harmonised.
- Verified programmatically: MON-001..012 headings and summary
  rows complete, unique and in order; 20 alert rules with P1-P4
  all present (5/8/5/2); exactly 12 mandatory logging fields with
  `correlation_id` among them and both JSON examples parsing with
  all 12 present; Grafana JSON valid with 12 panels MON-001..012;
  every referenced file resolves; freshness, RFC pool (45 of 50),
  MPLS budget (112.5 Mbps) and ERR-RECON-003 figures consistent
  with D4/D5.
- No Day 11 work pulled forward: D7 integration testing scenarios
  remain Day 11.

## Day 11 — Dec 23, 2026: Integration Testing Plan, D7 Complete

- Wrote `tests/TST_Functional_v1.md`: 12 functional scenarios
  TST-FNC-001..012 (brief minimum 10) covering all 12 source
  and 12 destination domains, currency conversion with GST
  breakdown preserved, plus extra fiscal-boundary and
  idempotency/webhook scenarios numbered beyond the minimum.
- Wrote `tests/TST_NonFunctional_v1.md` (6 scenarios
  TST-NFR-001..006, minimum 5: freshness 4 hours, throughput
  with proposed 3x burst, 50 RFC cap, 112.5 Mbps MPLS budget,
  latency/timeouts, extra calendar-tolerance scenario) and
  `tests/TST_FailureInjection_v1.md` (6 scenarios
  TST-FLR-001..006, minimum 5: FinSight 503/504 backoff and
  breaker, SAP disconnect resume, poison-record DLQ replay,
  platform outage, 429/token expiry, extra partial-batch and
  concurrent-modification scenario).
- Wrote `tests/TST_Security_v1.md` (4 scenarios
  TST-SEC-001..004, minimum 3: OAuth scopes, tenant and SAP
  least-privilege isolation, encryption/rotation/log
  redaction/residency, extra webhook signature and lineage
  tamper scenario) and `tests/TST_Reconciliation_v1.md`
  (4 scenarios TST-REC-001..004, minimum 2: zero-break batch,
  daily/monthly variance versus BREAK, extra GST-break and
  missing-record recovery scenarios). All 32 scenarios use one
  standardised format; the Appendix G field list is not in the
  available brief material, so the format is labelled proposed.
- Wrote `tests/TST_TestData_Traceability_v1.md`: 16 synthetic
  test data sets TD-01..TD-16 (proposed shapes, no production
  data) and a traceability matrix mapping all 32 scenarios to
  deliverables D1-D6, NFRs, endpoints/mappings and D4 error
  classes, with extra scenarios marked.
- Compiled `docs/D7_Integration_Testing_Plan_v1.md`: strategy,
  scenario summary (32 total, 7 extra, 30+ Test Tactician
  threshold), test data/environment, traceability coverage,
  proposed execution order and entry/exit criteria, open
  questions by owner. Honest limit stated: executable plan,
  tests not run, no real SAP system available.
- Verified programmatically: 32 scenario IDs complete, unique
  and sequential per category (12/6/6/4/4); standard format
  fields present in every scenario; traceability matrix rows
  cover all 32 scenarios exactly once; all 12 SRC and 12 DST
  domains covered functionally; all 20 ERR registry codes
  exercised; internal file references resolve; existing
  OpenAPI YAML and JSON artifacts still parse.
- No Day 12 work pulled forward: D8 deployment runbook remains
  Day 12.

## Day 12 — Dec 24, 2026: Deployment Runbook & Rollback, D8 Complete

- Wrote `docs/DEP_PreDeployment_Checklist_v1.md`: deployment window
  rules (proposed non-maintenance Saturday 10:00-14:00 IST, hypercare
  to 18:00, avoiding SAP batch RGGBS000 01:00-04:30 and both
  maintenance windows) and a 20-item checklist PRE-001..020
  (brief minimum 15) across change control, SAP readiness, FinSight
  and platform readiness, and network/monitoring/audit, each with a
  persona owner and evidence required, plus go/no-go and freeze rules.
- Wrote `docs/DEP_Deployment_Steps_v1.md`: numbered steps 0-10 with
  durations (about 75 minutes total) and copy-pasteable commands
  against a proposed Kubernetes/Helm implementation on AWS Mumbai:
  pause intake, snapshot, deploy config, Transformation Engine, API
  Gateway and Reconciliation, Scheduler still paused, smoke checks,
  resume intake in domain order from recorded ODP checkpoints,
  enable reconciliation and alerts, close out. Proposed names are
  labelled proposed; nothing has run against a real system.
- Wrote `docs/DEP_Verification_Rollback_v1.md`: 14 post-deployment
  checks VER-001..014 (brief minimum 10), rollback decision matrix
  RB-01..08 with triggers, actions, named authority and maximum
  decision times, a timed rollback procedure at about 12 minutes
  against the brief under-15-minute target, data rules (checkpoints
  not rewound, idempotent re-send, quarantine by batch ID, DLQ
  preserved), escalation contacts for the six brief personas with
  contact details honestly TBC, and the maintenance windows
  reference. Rollback is designed and to be rehearsed in staging,
  not claimed as executed live.
- Compiled `docs/D8_Deployment_Runbook_v1.md`: design position,
  window/checklist, deployment, verification, rollback, escalation
  and maintenance summaries, consistency with D1-D7, open questions
  by owner.
- Verified programmatically: PRE-001..020, VER-001..014 and
  RB-01..08 complete, unique and sequential with matching table
  rows; referenced files resolve; brief figures consistent
  (45 RFC pool of 50 cap, 112.5 Mbps budget, batch and maintenance
  windows, 4-hour freshness, correlation_id logging).
- No Day 13 work pulled forward: D9 stakeholder documents remain
  Day 13.

## Day 13 — Dec 25, 2026: Stakeholder Communication Documents, D9 Complete

- Wrote `stakeholder/STK_CFO_Executive_Summary_v1.md` (943 words, about
  2 pages, target 1-2): 24-hour to 4-hour freshness promise (83%
  improvement, typical about 1 hour for GL/AP/AR), quantified value
  with no invented ROI figure, simplified Mermaid visual, trust
  controls in plain words, top 3 risks with mitigations, three
  decisions requested. No SAP table names or endpoint IDs, checked.
- Wrote `stakeholder/STK_ClientIT_Technical_Handoff_v1.md` (2,559
  words, about 5.4 pages, target 5-8): SAP changes and CAB items,
  least-privilege authorisation requirements with exact objects left
  to Basis, network/firewall flows, performance impact against the
  50 RFC / 30-minute ODP / 112.5 Mbps limits, audit and reconciliation
  controls, security, deployment and rollback, support model, staged
  cutover, operating calendar, training artifacts, open questions
  with owners, handover success criteria.
- Wrote `stakeholder/STK_Platform_Design_Review_v1.md` (1,596 words,
  about 3.4 pages, target 3-5): destination-mirroring decision to
  ratify, OAuth 2.0 flow and auth error behaviour, throughput and
  loader behaviour, Appendix B error contract, six known limitations
  stated up front, observability and versioning expectations, six
  decisions requested from platform.
- Compiled `docs/D9_Stakeholder_Communication_v1.md`: communication
  approach, document index, cross-reference review table checking
  figures and IDs across D1 to D9, honest limits, consolidated open
  questions. Appendix H templates not in available brief material,
  labelled as such.
- Verified programmatically: word counts inside page targets, CFO
  document free of table names/endpoint IDs/jargon list, all cited
  RSK IDs exist in the risk register, all six personas named, key
  figures consistent (4-hour freshness, 112.5 Mbps, 50 RFC, 30-minute
  ODP, 2.1M transactions/month).
- No Day 14 work pulled forward: QA and polish remain Day 14.

## Day 14 — Dec 26, 2026: QA, Polish & Cross-Reference Check

- Ran the full Day 14 QA pass across all 9 deliverables and recorded
  it in `docs/QA_Day14_Checklist_v1.md` with evidence numbers:
  D1-D9 present (1,070-2,522 words each), D9 audience documents
  inside page targets (943 / 2,559 / 1,596 words), 0 broken internal
  Markdown links, 99 tracked files.
- Architecture versus API spec: 12 SRC + 12 DST endpoints in order
  with uniform response sets, domain names and order identical across
  D1, D2, mappings, tests and both Postman collections (12 requests
  each), all local $refs resolve (52 source, 49 destination), brief
  constraints (4-hour freshness, 30-minute ODP, 112.5 Mbps budget,
  RGGBS000 blackout, ~2.1M transactions/month) identical in D1-D9.
- Mappings versus source tables: 56 counted mappings across the
  brief's 10 domains (minimum 50), 68 documented including
  Budget/Actual and Inventory, IDs unique and sequential, every
  domain citing its Appendix A tables (all 30 tables present in the
  repo), derived-output register still covering DST schema gaps.
- Error, reconciliation, monitoring, tests: all 16 Appendix B codes
  classified, exactly 20 ERR registry codes, 30 DQ rules, MON-001..012
  matching the Grafana JSON panel for panel, ALT-001..020, 12
  mandatory log fields including correlation_id, 32 test scenarios
  traced exactly once with all 20 ERR codes exercised, PRE-001..020,
  VER-001..014, RB-01..08, RSK-01..15, NFR-01..21 all sequential.
- Diagrams: 14 Draw.io XML + 14 PNG in exact one-to-one pairs, XML
  well-formed, PNG signatures valid; 3 Mermaid sequence diagrams
  plus the C4 context draft present.
- Re-ran Spectral CLI 6.17.1 on both OpenAPI specs: exit code 0,
  zero errors and zero warnings (JSON output []), recorded in
  `docs/API_Lint_Report_v1.md`.
- Found and fixed one genuine inconsistency: D8 companions, D8, D9
  and the client IT handoff called 45 the RFC pool cap, but D2
  allocates bulkheads summing to 47 of 50 with 3 reserved and D6
  defines 45 as the MON-007 critical alert threshold. Aligned all
  six files to 47 allocated / 3 reserved / alert at 45. No other
  inconsistencies found; cleared apparent mismatches are listed in
  the QA checklist.
- Verified commits: 69 at start of Day 14 (brief minimum 60+),
  spread over all 13 work days Dec 13-25 at 5-6 per day, all
  authored as Diwash Shrestha
  <198419566+diwashUI@users.noreply.github.com>, largest commit 498
  insertions, none over 500 lines. Day 14 adds 3 commits, 72 total
  across 14 days. Repository structure matches the README layout
  (README tree now also lists .spectral.yaml and .gitignore;
  presentation/ stays empty and untracked until Day 15).
- No Day 15 work pulled forward: presentation deck and submission
  remain Dec 27.

## Day 15 — Dec 27, 2026: Final Review, Presentation Deck, Submission Package

- Re-verified the certificate gate before packaging: D1-D9 present,
  README and CHANGELOG complete, 14 Draw.io + 14 PNG diagram pairs,
  Mermaid sequence diagrams present, both OpenAPI specs parse (12
  paths each) and Spectral 6.17.1 lint again reports zero errors,
  both Postman collections and the Grafana dashboard JSON parse
  (12 panels), 56 counted / 68 documented mappings, 20 ERR registry
  codes, 32 test scenarios, 0 broken internal Markdown links.
  No gate failures and no fixes needed.
- Built the 14-slide defence deck in `presentation/` from one slide
  source (`generate_deck.py`): Markdown slides, HTML deck, PPTX and
  PDF. Slides cover architecture, key decisions, API contracts,
  mappings, error handling, reconciliation, monitoring, testing,
  deployment, stakeholder communication, risks and open questions.
  Figures match D1-D9 exactly (4-hour freshness, 12 SRC / 12 DST,
  56/68 mappings, RFC 47 allocated / 3 reserved / alert at 45,
  450 Mbps link with 112.5 Mbps budget, RGGBS000 01:00-04:30 IST,
  about 2.1M transactions per month). No ROI figure claimed.
- Updated README status to Day 15 final, ready for submission, with
  the presentation linked. Portal submission is the next step and is
  not claimed as done here.
