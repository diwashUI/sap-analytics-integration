# MAP Accounts Receivable v1 (Domain 3 of 10)

Day 6, Dec 18, 2026. Source SRC-003
`GET /v1/source/accounts-receivable-items` (BSID open items; customer
master KNA1, company-code customer data KNC1), delta every 30 minutes.
Target DST-003 `POST /v1/destination/accounts-receivable-items`.
Natural key (D2): `company_code + customer_id + source_document_number +
fiscal_year + source_line_item`. 8 mappings, MAP-AR-001 to MAP-AR-008.
Shared rules: currency, ageing buckets in
`MAP_TransformationRules_v1.md`.

Derived-output note: DST-003 v1 has no ageing-bucket, credit-limit or
payment-terms fields (DST-002 carries payment_terms, DST-003 does not;
verified against the D2 YAML on Day 6), and SRC-003 v1 carries no
credit-limit source field. MAP-AR-002, MAP-AR-004 and MAP-AR-006
therefore specify the derived outputs and the enrichment lookup they
need, flagged for confirmation (OQ-AR-1, OQ-AR-2); nothing here claims
a field D2 does not define. As with AP, open items are state:
clearings must reach FinSight or paid invoices age forever (OQ-AR-3,
same mechanism decision as OQ-AP-2).

## Mapping index

| ID | Source (SRC-003) | Target (DST-003) | Rule type |
|---|---|---|---|
| MAP-AR-001 | companyCode + customer + documentNumber + fiscalYear + lineItem | lineage_ref (+ company_code) | Composite key construction |
| MAP-AR-002 | customer (KUNNR) + customerName (KNA1-NAME1) + credit master lookup | customer_id + customer_name + derived credit fields | Customer enrichment, credit limit |
| MAP-AR-003 | documentNumber (BELNR) + fiscalYear (GJAHR) + lineItem (BUZEI) + referenceDocument (XBLNR) | source_document_number + fiscal_year + source_line_item + reference_document | Composite document identity |
| MAP-AR-004 | postingDate (BUDAT) + netDueDate + paymentTerms (ZTERM) | posting_date + net_due_date + derived payment_terms | Date and terms derivation check |
| MAP-AR-005 | amount + currency (WAERS) | amount + currency | Signed decimal, currency rule |
| MAP-AR-006 | netDueDate + extraction watermark | derived ageing_bucket + days_overdue | Ageing bucket derivation |
| MAP-AR-007 | dunningLevel (MANST) | dunning_level | Direct copy with range check |
| MAP-AR-008 | taxCode (MWSKZ) + cgstAmount + sgstAmount + igstAmount | cgst_amount + sgst_amount + igst_amount | GST split preservation |

## Mapping details

### MAP-AR-001 - Composite lineage key and company code

- **Mapping ID:** MAP-AR-001
- **Source:** SRC-003 `companyCode` (BSID-BUKRS) + `customer`
  (BSID-KUNNR) + `documentNumber` (BSID-BELNR) + `fiscalYear`
  (BSID-GJAHR) + `lineItem` (BSID-BUZEI)
- **Target:** DST-003 `lineage_ref` + `company_code`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-003:{companyCode}:{customer}:{fiscalYear}:{documentNumber}:{lineItem}`,
  components verbatim, leading zeros preserved. `company_code` copies
  BUKRS after upper-case/trim, as MAP-GL-002. The composite is the
  DST-003 upsert natural key, so part-payments and due-date changes
  update the open item in place.
- **Validation:** All components present; companyCode in {MC01, MC02,
  MC03}; fiscalYear `^\d{4}$`; no duplicate composite in one batch.
- **Error Handling:** Missing component quarantines the item (C7 lineage);
  duplicate in batch rejects the later copy with a data-quality event.
- **Business Context:** Collections worklists and Audit traceability join
  on this identity; it is also what a clearing event references.

### MAP-AR-002 - Customer identity, enrichment and credit limit

- **Mapping ID:** MAP-AR-002
- **Source:** SRC-003 `customer` (BSID-KUNNR) + `customerName`
  (KNA1-NAME1); credit limit from the customer credit master (KNKK,
  credit control area level) via enrichment lookup, with KNC1
  company-code totals as cross-check. SRC-003 v1 does not carry the
  credit fields; the lookup is a required source extension (OQ-AR-2).
- **Target:** DST-003 `customer_id` + `customer_name`; derived
  `credit_limit`, `credit_exposure`, `credit_utilisation_pct`
  (transformation output only, see derived-output note)
- **Transformation Rule:** `customer_id` copies KUNNR verbatim as a
  string; `customer_name` is the enriched KNA1-NAME1, trimmed, case
  preserved, no fuzzy merging, master delta applied before open items as
  in MAP-AP-002. Credit enrichment: `credit_limit` is the KNKK limit for
  the customer's credit control area in limit currency;
  `credit_exposure` is the sum of open AR amounts for the customer
  across company codes in that credit control area at the extraction
  watermark, converted to limit currency per
  `MAP_TransformationRules_v1.md` section 2 when currencies differ;
  `credit_utilisation_pct` = exposure / limit x 100, one decimal. A
  limit of zero or a missing credit record means "no limit maintained",
  so utilisation is null with a `credit_status` of `no-limit`, never
  reported as 0 percent or infinite. Exposure is recomputed per run from
  the open set, not accumulated from deltas, so clearings reduce it.
- **Validation:** customer_id non-blank max 10 chars; customer exists in
  KNA1 with a KNC1 record for the item's company code; credit limit, when
  present, is non-negative with a known ISO currency; exposure sum
  reconciles to the open-item total for the customer (D5).
- **Error Handling:** Unknown customer or missing KNC1 extension holds
  the item until the master lands, then auto-releases (RSK-06). Missing
  credit record does not block the item: it loads with derived credit
  fields null and a credit-master quality warning, because receivables
  reporting must not wait on credit master maintenance.
- **Business Context:** The CFO and sales leadership watch concentration
  and credit risk by customer (automotive and electronics buyers are
  large exposures); utilisation against limit is the early-warning number
  for order holds and collections priority.

### MAP-AR-003 - Document identity and reference

- **Mapping ID:** MAP-AR-003
- **Source:** SRC-003 `documentNumber` (BSID-BELNR) + `fiscalYear`
  (BSID-GJAHR) + `lineItem` (BSID-BUZEI) + `referenceDocument`
  (BSID-XBLNR)
- **Target:** DST-003 `source_document_number` + `fiscal_year` +
  `source_line_item` + `reference_document`
- **Transformation Rule:** Direct copies as strings, leading zeros
  preserved, lineItem left-padded to three characters if needed.
  `reference_document` copies XBLNR after trailing-space trim, omitted
  when blank; on AR items it carries the billing/invoice reference the
  customer quotes when paying, and is not parsed. Fiscal year copies
  GJAHR verbatim; period grouping follows the shared fiscal rule.
- **Validation:** Document number non-blank max 10 chars; fiscalYear
  `^\d{4}$` consistent with postingDate under April-March; lineItem
  numeric 001-999; reference within DST-003 length limits.
- **Error Handling:** Malformed identity component quarantines the item;
  over-length reference quarantines rather than truncating a match key.
- **Business Context:** Cash application matches customer payments to
  invoice references; exact identity keeps unapplied-cash investigation
  joinable from FinSight.

### MAP-AR-004 - Posting, due date and payment terms

- **Mapping ID:** MAP-AR-004
- **Source:** SRC-003 `postingDate` (BSID-BUDAT) + `netDueDate` (derived
  in SAP from baseline date and terms) + `paymentTerms` (BSID-ZTERM)
- **Target:** DST-003 `posting_date` + `net_due_date`; derived
  `payment_terms` (transformation output only, DST-003 v1 has no such
  field, see derived-output note)
- **Transformation Rule:** Dates copy verbatim ISO `YYYY-MM-DD`, no
  timezone shift. Derived `payment_terms` copies the ZTERM key verbatim
  (e.g. Z030) and is held in the transformation/lineage output until
  DST-003 is extended; discount terms are reference data, not parsed
  from the key.
  netDueDate is SAP's derived date and is not recomputed by the
  integration, for the same reason as MAP-AP-004: SAP already applied
  terms configuration, calendar and manual overrides.
- **Validation:** Valid calendar dates; netDueDate on or after
  postingDate in the normal case (an earlier due date indicates an
  advance/down-payment item and is flagged, not rejected). Missing
  netDueDate is derived only if ZTERM configuration is in reference
  data; otherwise the item is held, since ageing and dunning analytics
  need the due date.
- **Error Handling:** Invalid date format quarantines the item
  (`INVALID_DATE_FORMAT` handling). Missing, underivable due date holds
  the item for Finance review.
- **Business Context:** Due date drives DSO, collections priority and
  cash-in forecasting; SAP's date keeps FinSight aligned with the
  dunning run.

### MAP-AR-005 - Amount and currency

- **Mapping ID:** MAP-AR-005
- **Source:** SRC-003 `amount` (BSID open-item amount, signed) + `currency`
  (BSID-WAERS)
- **Target:** DST-003 `amount` + `currency`
- **Transformation Rule:** Copy the signed decimal string verbatim with
  format normalisation only, never through floating point. Sign
  convention: customer debit (amount owed by the customer) is positive,
  matching the D2 example (`918000.00`); credit-balance items (advances,
  credit memos) are negative and keep their sign. Currency copies WAERS
  after ISO 4217 validation. Export receivables load in transaction
  currency as posted; INR reporting conversion is a separate derived
  amount per the shared currency rule, with GST components converting
  independently (C8).
- **Validation:** Decimal-string pattern; currency `^[A-Z]{3}$` known ISO
  code; non-zero amount for an open item; sign consistent with item type
  where available.
- **Error Handling:** Malformed amount or unknown currency quarantines
  the item (`INVALID_CURRENCY_CODE` handling for the latter).
  Zero-amount open item loads with a data-quality warning.
- **Business Context:** Receivables total, DSO and credit exposure sum
  this field; sign discipline separates money owed by customers from
  advances held.

### MAP-AR-006 - Ageing bucket derivation

- **Mapping ID:** MAP-AR-006
- **Source:** SRC-003 `netDueDate` + extraction watermark date (IST)
- **Target:** Derived `ageing_bucket` + `days_overdue` (transformation
  output only, see derived-output note)
- **Transformation Rule:** Identical rule to MAP-AP-006, stated once in
  `MAP_TransformationRules_v1.md` section 4: days_overdue = watermark
  date minus netDueDate; buckets `current`, `1-30`, `31-60`, `61-90`,
  `90+`. As-of is the extraction watermark so replays reproduce buckets;
  the daily full open-item refresh moves buckets for untouched items.
  Credit-balance items (negative amount) bucket by the same date rule
  but are reported separately from debit ageing, never netted into a
  bucket total.
- **Validation:** netDueDate present (MAP-AR-004); watermark present and
  monotonic per domain.
- **Error Handling:** Missing watermark fails the batch for retry from
  the same delta token; buckets are never computed against load time.
- **Business Context:** Receivables ageing is the collections and
  provisioning view; identical bucket rules on AP and AR let the CFO
  read working capital from one page and let D5 reconcile both to SAP.

### MAP-AR-007 - Dunning level

- **Mapping ID:** MAP-AR-007
- **Source:** SRC-003 `dunningLevel` (BSID-MANST)
- **Target:** DST-003 `dunning_level`
- **Transformation Rule:** Direct copy as an integer. Null or absent
  source (item never dunned) maps to 0, so "not dunned" is explicit and
  filterable rather than indistinguishable from missing data. The level
  is SAP's dunning state at extraction; the integration does not advance,
  reset or interpret levels against a dunning procedure, because the
  procedure configuration (levels, intervals, charges) is SAP-side
  reference data not in the brief.
- **Validation:** Integer 0-9 (SAP dunning levels are single digit);
  a level above 0 on an item not yet due (netDueDate after watermark)
  is a warning, since dunning normally follows the due date.
- **Error Handling:** Non-integer or out-of-range value loads the item
  with dunning_level omitted and a data-quality warning; the receivable
  itself is never quarantined over a collections attribute.
- **Business Context:** Collections analytics segment overdue debt by
  dunning stage, showing whether reminders are escalating or stalling;
  combined with ageing (MAP-AR-006) it separates "old and chased" from
  "old and ignored".

### MAP-AR-008 - GST split preservation

- **Mapping ID:** MAP-AR-008
- **Source:** SRC-003 `taxCode` (BSID-MWSKZ) + `cgstAmount` + `sgstAmount`
  + `igstAmount`; `reconciliationAccount` (BSID-HKONT) as check
- **Target:** DST-003 `cgst_amount` + `sgst_amount` + `igst_amount`;
  taxCode and HKONT retained in the lineage store (no DST-003 fields)
- **Transformation Rule:** Copy each GST component verbatim as a decimal
  string, never summed or netted (constraint C8). Intra-state sales carry
  CGST+SGST, inter-state sales IGST only, as in the D2 example
  (0.00 / 0.00 / 140000.00 for a Chennai-company sale). Zero components
  load as `0.00`, not omitted. HKONT is validated against expected
  customer reconciliation accounts and stored with lineage for the
  subledger-to-GL tie-out in D5.
- **Validation:** All three components present; exactly one pattern
  (CGST+SGST, IGST only, all zero for exempt/export as flagged by
  taxCode) holds; signs consistent with item amount; taxCode known in
  the tax reference extract; HKONT a known reconciliation account.
- **Error Handling:** Mixed GST pattern or missing component quarantines
  the item for tax review; GST figures are never corrected by the
  integration. Unknown taxCode or HKONT loads with a warning.
- **Business Context:** Output-tax liability and GST return matching
  (GSTR-1 against books) need the split exactly as billed; preserving it
  keeps FinSight usable for tax reconciliation, not just collections.

## Worked example (D2 example record, end to end)

Source SRC-003: MC03, customer 200118 Kaveri Auto Systems, document
1400007781, fiscalYear 2026, line 001, postingDate 2026-11-28,
netDueDate 2026-12-28, terms Z030, amount 918000.00 INR,
reconciliationAccount 140100, dunningLevel 1, taxCode O1, CGST 0.00,
SGST 0.00, IGST 140000.00, reference INV-2026-8841.

Target DST-003: lineage_ref `SAP:SRC-003:MC03:200118:2026:1400007781:001`,
company_code MC03, customer_id 200118, customer_name Kaveri Auto Systems,
source_document_number 1400007781, fiscal_year 2026, source_line_item
001, posting_date 2026-11-28, net_due_date 2026-12-28, amount
`918000.00`, currency INR, dunning_level 1, cgst_amount
`0.00`, sgst_amount `0.00`, igst_amount `140000.00`, reference_document
INV-2026-8841. Derived at watermark 2026-12-16: days_overdue -12,
ageing_bucket `current`; credit fields await the KNKK lookup (OQ-AR-2).
Note the dunning_level 1 on a not-yet-due item would raise the
MAP-AR-007 warning; the D2 example values are illustrative.

## Domain validation summary

- Open-item state and clearings: same requirement as AP; mechanism
  decision OQ-AR-3 shared with OQ-AP-2, daily open-set reconciliation
  in D5 until then.
- Subledger tie-out: open amounts per company code and HKONT equal the
  GL reconciliation balance at the same watermark (D5).
- Credit exposure recomputed from the open set each run; never
  delta-accumulated.

## Open questions

- OQ-AR-1: Will DST-003 accept `ageing_bucket` / `days_overdue`,
  `payment_terms` and the derived credit fields, or derive them
  platform-side? (Marcus Wei)
- OQ-AR-2: Credit master source: confirm KNKK access and credit control
  area structure, and extend SRC-003 or add a reference extract for
  limits. The brief does not state Meridian's credit configuration.
  (Priya Deshmukh / Finance)
- OQ-AR-3: Clearing mechanism, shared with OQ-AP-2. (Priya Deshmukh)
