# MAP General Ledger v1 (Domain 1 of 10)

Day 6, Dec 18, 2026. Source SRC-001 `GET /v1/source/general-ledger-entries`
(ACDOCA Universal Journal, BKPF/BSEG for line detail absent from ACDOCA),
delta every 30 minutes. Target DST-001
`POST /v1/destination/general-ledger-entries`. Natural key (D2):
`company_code + source_document_number + fiscal_year + source_line_item`.
12 mappings, MAP-GL-001 to MAP-GL-012. Shared rules: currency conversion
and fiscal period logic in `MAP_TransformationRules_v1.md`; every mapping
below references them rather than re-deriving them.

Derived-output note: DST-001 v1 has no `fiscal_period` field. MAP-GL-004
therefore produces `fiscal_year` for load plus a derived
`fiscal_period_key` held in the transformation output for analytics
grouping. It is not sent to DST-001 until the platform confirms the field
(open question OQ-GL-1). Nothing in this file claims a DST field that
D2 does not define.

## Mapping index

| ID | Source (SRC-001) | Target (DST-001) | Rule type |
|---|---|---|---|
| MAP-GL-001 | companyCode + documentNumber + fiscalYear + lineItem | lineage_ref | Composite key construction |
| MAP-GL-002 | companyCode (BUKRS) | company_code | Code validation, direct copy |
| MAP-GL-003 | documentNumber (BELNR) | source_document_number | Direct copy, zero-pad preserved |
| MAP-GL-004 | fiscalYear (RYEAR) + postingDate (BUDAT) | fiscal_year + derived fiscal_period_key | Fiscal period derivation |
| MAP-GL-005 | lineItem (DOCLN) | source_line_item | Direct copy, format normalised |
| MAP-GL-006 | postingDate (BUDAT), documentDate (BLDAT) | posting_date | Date copy with cross-check |
| MAP-GL-007 | glAccount (RACCT) | gl_account | Direct copy, chart-of-accounts validation |
| MAP-GL-008 | debitCreditIndicator (SHKZG) | debit_credit | Code translation S/H |
| MAP-GL-009 | amountLocalCurrency (HSL) + localCurrency (RHCUR) | amount_local_currency + local_currency | Signed decimal, currency rule |
| MAP-GL-010 | amountTransactionCurrency (TSL) + transactionCurrency (RTCUR) | amount_transaction_currency + transaction_currency | Signed decimal, currency rule |
| MAP-GL-011 | costCentre (RCNTR) + profitCentre (PRCTR) | cost_centre_id + profit_centre_id | Referential enrichment check |
| MAP-GL-012 | referenceDocument (XBLNR) + lineItemText (SGTXT) | reference_document | Direct copy, text retained in lineage store |

## Mapping details

### MAP-GL-001 - Composite lineage key

- **Mapping ID:** MAP-GL-001
- **Source:** SRC-001 `companyCode` + `documentNumber` + `fiscalYear` +
  `lineItem` (ACDOCA-BUKRS/BELNR/RYEAR/DOCLN)
- **Target:** DST-001 `lineage_ref`
- **Transformation Rule:** Concatenate with fixed separators and the domain
  tag: `SAP:SRC-001:{companyCode}:{fiscalYear}:{documentNumber}:{lineItem}`,
  e.g. `SAP:SRC-001:MC01:2026:1000001234:001`. Components are copied
  verbatim (no trimming of leading zeros) so the key is reversible to the
  SAP document line. The same composite is the DST-001 upsert natural key,
  so a re-sent delta line updates in place instead of duplicating.
- **Validation:** All four components present and non-blank; companyCode in
  {MC01, MC02, MC03}; fiscalYear matches `^\d{4}$`; lineItem numeric.
  Duplicate composite within one batch is a hard error, not a silent merge.
- **Error Handling:** Missing or malformed component quarantines the record
  (never load a journal line that cannot be traced, constraint C7);
  duplicate in batch rejects the later copy and raises a data-quality
  event for D5. ERR-MAP registry codes are assigned on Day 8 (D4).
- **Business Context:** Internal Audit (Dr. Sanjay Kulkarni) samples from
  FinSight back to the SAP document; this key is that trail and the
  idempotency anchor for the 30-minute delta.

### MAP-GL-002 - Company code

- **Mapping ID:** MAP-GL-002
- **Source:** SRC-001 `companyCode` (ACDOCA-BUKRS)
- **Target:** DST-001 `company_code`
- **Transformation Rule:** Direct copy after upper-casing and trimming.
  No translation table: Meridian codes MC01 (Pune/Nashik/Aurangabad),
  MC02 (Ahmedabad/Rajkot) and MC03 (Chennai/Coimbatore) are the FinSight
  tenant dimensions as defined in D2.
- **Validation:** Must be one of MC01, MC02, MC03 (DST-001 enum). Any other
  value means extraction scope leaked a non-Meridian company code.
- **Error Handling:** Unknown code quarantines the record and alerts;
  never default to MC01, which would silently misstate plant results.
- **Business Context:** Every CFO view slices by company code and plant
  group; a wrong code corrupts the plant P&L the CFO prices from.

### MAP-GL-003 - Source document number

- **Mapping ID:** MAP-GL-003
- **Source:** SRC-001 `documentNumber` (ACDOCA-BELNR)
- **Target:** DST-001 `source_document_number`
- **Transformation Rule:** Direct copy as a string. Leading zeros are
  significant in SAP document numbers and are preserved exactly; the value
  is never parsed as an integer.
- **Validation:** Non-blank, maximum 10 characters, alphanumeric. Same
  document number may repeat across fiscal years and company codes, so
  uniqueness is only checked on the MAP-GL-001 composite.
- **Error Handling:** Blank or over-length value quarantines the record;
  the document cannot be reconciled or audited without it.
- **Business Context:** Reconciliation (D5) and audit sampling join on this
  number; preserving its exact SAP form keeps the join lossless.

### MAP-GL-004 - Fiscal year and fiscal period derivation

- **Mapping ID:** MAP-GL-004
- **Source:** SRC-001 `fiscalYear` (ACDOCA-RYEAR) + `postingDate`
  (ACDOCA-BUDAT); ACDOCA-POPER where the CDS view exposes it
- **Target:** DST-001 `fiscal_year`; derived `fiscal_period_key`
  (transformation output only, see derived-output note above)
- **Transformation Rule:** `fiscal_year` copies RYEAR verbatim.
  `fiscal_period_key` follows `MAP_TransformationRules_v1.md` section 3:
  Meridian fiscal variant is April to March (V3), so period =
  ((calendar month + 8) mod 12) + 1, zero-padded to three digits, and the
  key is `{fiscalYear}-{period}`. Example: postingDate 2026-12-15 gives
  period 009, key `2026-009`, matching the SRC-001 fiscal_period filter
  format in D2. Special periods 013-016 are never derived from a calendar
  date; they are accepted only when POPER itself carries them, and are
  keyed to the fiscal year with a `special_period` flag.
- **Validation:** Derived period must agree with POPER when POPER is
  present (periods 001-012); postingDate must fall inside the fiscal year
  (April of fiscalYear to March of fiscalYear+1), except special-period
  postings dated in March. Disagreement means a back-dated or
  period-shifted posting and is flagged, not overwritten.
- **Error Handling:** RYEAR/POPER disagreement quarantines the record for
  Finance review; a postingDate outside the fiscal year rejects the record
  as a data-quality failure. Neither value is silently corrected.
- **Business Context:** Month-end close, budget-vs-actual and the CFO
  period comparisons all group on fiscal period, not calendar month;
  deriving it wrong shifts a month of results between periods.

### MAP-GL-005 - Source line item

- **Mapping ID:** MAP-GL-005
- **Source:** SRC-001 `lineItem` (ACDOCA-DOCLN)
- **Target:** DST-001 `source_line_item`
- **Transformation Rule:** Direct copy as a zero-padded three-character
  string (`001`, `002`, ...). If SAP returns an unpadded value, left-pad
  with zeros to three characters; never strip existing zeros.
- **Validation:** Numeric, 001-999. Line 000 is invalid for a journal line
  and indicates a header row leaked into the extract.
- **Error Handling:** Non-numeric or 000 quarantines the record; line
  identity is part of the natural key, so guessing would merge lines.
- **Business Context:** Debit-equals-credit checks (D5) and audit samples
  work at line level; stable line identity keeps both exact.

### MAP-GL-006 - Posting date

- **Mapping ID:** MAP-GL-006
- **Source:** SRC-001 `postingDate` (ACDOCA-BUDAT); `documentDate`
  (ACDOCA-BLDAT) as cross-check only
- **Target:** DST-001 `posting_date`
- **Transformation Rule:** Direct copy in ISO 8601 `YYYY-MM-DD`. No
  timezone shift: BUDAT is a calendar date in IST business terms, not a
  timestamp. documentDate is not loaded to DST-001 (no field in D2); it is
  retained in the lineage store for audit and used in validation below.
- **Validation:** Valid calendar date; not in the future beyond the
  extraction watermark date; documentDate on or before postingDate in the
  normal case (a later documentDate is a warning, common with back-dated
  vendor invoices, not a rejection). Posting date must be consistent with
  MAP-GL-004 fiscal derivation.
- **Error Handling:** Invalid format maps to FinSight
  `INVALID_DATE_FORMAT` handling: quarantine, do not retry unchanged.
  Future-dated posting beyond watermark quarantines for Basis/Finance
  review.
- **Business Context:** Freshness and period reporting hang off posting
  date; the CFO's near-real-time view is only trusted if dates are the
  SAP posting dates, unshifted.

### MAP-GL-007 - G/L account

- **Mapping ID:** MAP-GL-007
- **Source:** SRC-001 `glAccount` (ACDOCA-RACCT)
- **Target:** DST-001 `gl_account`
- **Transformation Rule:** Direct copy as a string, leading zeros preserved.
  No account renumbering: FinSight uses Meridian's chart of accounts as
  the reporting dimension (account grouping is a FinSight-side report
  definition, not a transformation).
- **Validation:** Non-blank, maximum 10 characters; account must exist in
  the chart-of-accounts reference extract. A new account appearing before
  its master data is held, not dropped (master-before-transaction order,
  risk RSK-06).
- **Error Handling:** Unknown account quarantines the record and triggers
  a master-data refresh request; auto-release when the account lands.
  Blank account rejects the record.
- **Business Context:** Trial balance and P&L lines in FinSight are only
  as complete as the account dimension; held-not-dropped protects
  completeness above 99.5 percent (DAMA target).

### MAP-GL-008 - Debit/credit indicator

- **Mapping ID:** MAP-GL-008
- **Source:** SRC-001 `debitCreditIndicator` (ACDOCA-SHKZG)
- **Target:** DST-001 `debit_credit`
- **Transformation Rule:** Code translation: `S` (Soll) to `debit`,
  `H` (Haben) to `credit`. The indicator and the amount sign are kept
  consistent by MAP-GL-009: debit lines carry a positive signed amount,
  credit lines a negative signed amount, matching the D2 example
  (H with `-125000.00`).
- **Validation:** Value must be exactly `S` or `H`. Cross-field: sign of
  amountLocalCurrency must agree with the indicator (S positive or zero,
  H negative or zero); a zero-amount line keeps its indicator.
- **Error Handling:** Any other code quarantines the record. Sign/indicator
  disagreement quarantines the whole document's lines together, because
  one flipped line breaks the document balance.
- **Business Context:** Debit-equals-credit per document is the core
  reconciliation control (D5); this translation is where a sign error
  would first become visible.

### MAP-GL-009 - Amount in local currency

- **Mapping ID:** MAP-GL-009
- **Source:** SRC-001 `amountLocalCurrency` (ACDOCA-HSL) + `localCurrency`
  (ACDOCA-RHCUR)
- **Target:** DST-001 `amount_local_currency` + `local_currency`
- **Transformation Rule:** Copy the signed decimal string verbatim; amounts
  are never converted through binary floating point and never re-signed
  (sign already encodes debit/credit per MAP-GL-008). Normalise only the
  format: optional leading minus, digits, decimal point, exactly two
  fraction digits for INR. `local_currency` copies RHCUR after ISO 4217
  validation. Local currency is the company-code currency (INR for
  MC01-MC03); if a future company code reports in another currency, the
  conversion to group reporting currency follows
  `MAP_TransformationRules_v1.md` section 2 and is recorded as a separate
  derived amount, never overwriting this field.
- **Validation:** Decimal-string pattern; currency matches `^[A-Z]{3}$`
  and is a known ISO 4217 code; sign agrees with MAP-GL-008; absolute
  value within the sanity ceiling agreed with Finance (open question
  OQ-GL-2, no ceiling is invented here).
- **Error Handling:** Malformed amount quarantines the record. Unknown
  currency code follows FinSight `INVALID_CURRENCY_CODE`: quarantine, fix
  at source, do not retry unchanged. No rounding is applied at this step;
  SAP HSL is already at currency precision.
- **Business Context:** This is the amount the trial balance, P&L and
  balance sheet in FinSight sum; paise-exact decimal handling is what
  makes zero-break reconciliation possible.

### MAP-GL-010 - Amount in transaction currency

- **Mapping ID:** MAP-GL-010
- **Source:** SRC-001 `amountTransactionCurrency` (ACDOCA-TSL) +
  `transactionCurrency` (ACDOCA-RTCUR)
- **Target:** DST-001 `amount_transaction_currency` +
  `transaction_currency`
- **Transformation Rule:** Copy signed decimal string and ISO code
  verbatim, same format normalisation as MAP-GL-009. When transaction
  currency differs from local currency, both amounts are loaded as SAP
  posted them; the implied rate (local divided by transaction) is checked
  against TCURR per `MAP_TransformationRules_v1.md` section 2 but the
  posted amounts are never recalculated, because SAP's posted conversion
  is the audited value. When the pair is absent (pure local-currency
  posting), both target fields are omitted, not zero-filled.
- **Validation:** Both fields present together or both absent; currency
  ISO 4217; sign agrees with MAP-GL-008 and with MAP-GL-009 sign; implied
  rate within tolerance of the TCURR rate for the posting date (tolerance
  in the shared currency rule).
- **Error Handling:** Half-present pair quarantines the record. Implied
  rate outside tolerance loads the record but raises a data-quality
  warning for D5 accuracy checks, since SAP remains the system of record
  for the posted amount.
- **Business Context:** Export and import postings (aerospace fasteners,
  electronic control units) are analysed in transaction currency for
  margin and forex exposure; keeping both amounts preserves that view.

### MAP-GL-011 - Cost centre and profit centre references

- **Mapping ID:** MAP-GL-011
- **Source:** SRC-001 `costCentre` (ACDOCA-RCNTR) + `profitCentre`
  (ACDOCA-PRCTR)
- **Target:** DST-001 `cost_centre_id` + `profit_centre_id`
- **Transformation Rule:** Direct copy of each code when present; omit the
  target field when the source is blank (balance-sheet lines legitimately
  carry neither). No hierarchy expansion here: hierarchy flattening is
  owned by MAP-CC-006 and MAP-PC-004 so the tree is defined once.
- **Validation:** When present, each code must exist in the cost centre /
  profit centre master reference (CSKS / CEPC extracts) and be valid on
  the posting date. A code valid today but not on the posting date is a
  warning, reflecting reorganisations.
- **Error Handling:** Unknown code quarantines the record pending master
  refresh (FinSight `REFERENTIAL_INTEGRITY` is the load-side equivalent);
  blank source is not an error and loads with the field omitted.
- **Business Context:** Operations (Fatima Al-Hassan) reads production
  variance by cost centre and segment margin by profit centre; these two
  references join the journal to both views.

### MAP-GL-012 - Reference document and line text

- **Mapping ID:** MAP-GL-012
- **Source:** SRC-001 `referenceDocument` (ACDOCA-XBLNR) + `lineItemText`
  (ACDOCA-SGTXT)
- **Target:** DST-001 `reference_document`; line text retained in the
  lineage store only (no DST-001 field in D2)
- **Transformation Rule:** Copy XBLNR verbatim after trimming trailing
  spaces (SAP pads text fields); omit when blank. SGTXT is not loaded to
  FinSight but is stored with the lineage record so an auditor drilling
  from FinSight to SAP sees the line explanation without a second SAP
  query. Neither field is parsed for amounts or dates; free text is never
  a data source.
- **Validation:** Length within DST-001 limits; control characters
  stripped. XBLNR uniqueness is not required (one vendor invoice can span
  lines).
- **Error Handling:** Over-length reference is truncated only in the
  lineage display copy, never in the loaded field; if it exceeds the
  DST-001 limit the record quarantines rather than loading a cut key.
- **Business Context:** XBLNR carries the vendor invoice / GST reference
  that Finance and Audit match against; preserving it keeps the
  three-way match traceable from FinSight.

## Worked example (D2 example record, end to end)

Source SRC-001: MC01, document 1000001234, fiscalYear 2026, line 001,
postingDate 2026-12-15, glAccount 400100, H, -125000.00 INR local and
transaction, costCentre CC-PL01-100, profitCentre PC-AUTO,
referenceDocument INV-2026-8841.

Target DST-001: lineage_ref `SAP:SRC-001:MC01:2026:1000001234:001`,
company_code MC01, source_document_number 1000001234, fiscal_year 2026
(derived fiscal_period_key `2026-009`), source_line_item 001,
posting_date 2026-12-15, gl_account 400100, debit_credit `credit`,
amount_local_currency `-125000.00`, local_currency INR,
amount_transaction_currency `-125000.00`, transaction_currency INR,
cost_centre_id CC-PL01-100, profit_centre_id PC-AUTO,
reference_document INV-2026-8841.

## Domain validation summary

- Per document (company + fiscal year + document number): sum of signed
  amount_local_currency over all lines equals zero within 0.01; checked
  in D5, flagged here because MAP-GL-008/009 sign discipline is what
  makes it checkable.
- Masters before transactions: gl_account, cost_centre_id and
  profit_centre_id reference checks assume the daily master/hierarchy
  refresh has landed; held records auto-release (RSK-06).

## Open questions

- OQ-GL-1: Will FinSight DST-001 accept a `fiscal_period` field, or is
  period grouping derived platform-side from posting_date? (Marcus Wei)
- OQ-GL-2: Sanity ceiling for a single journal line amount, per company
  code, for MAP-GL-009 validation. (Ananya Krishnan / Finance)
- OQ-GL-3: Confirm the CDS view exposes ACDOCA-POPER so MAP-GL-004 can
  cross-check the derived period instead of deriving blind. (Priya
  Deshmukh, SAP Basis)
