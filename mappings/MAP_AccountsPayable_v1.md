# MAP Accounts Payable v1 (Domain 2 of 10)

Day 6, Dec 18, 2026. Source SRC-002
`GET /v1/source/accounts-payable-items` (BSIK open items; vendor master
LFA1, company-code vendor data LFC1), delta every 30 minutes. Target
DST-002 `POST /v1/destination/accounts-payable-items`. Natural key (D2):
`company_code + vendor_id + source_document_number + fiscal_year +
source_line_item`. 8 mappings, MAP-AP-001 to MAP-AP-008. Shared rules:
currency, ageing buckets in `MAP_TransformationRules_v1.md`.

Derived-output note: DST-002 v1 has no ageing-bucket field. MAP-AP-006
produces the derived `ageing_bucket` and `days_overdue` in the
transformation output for payables analytics; they are not sent to
DST-002 until the platform confirms the fields (open question OQ-AP-1).
Open items are state, not events: a cleared item disappears from BSIK, so
the delta must also carry clearings (see domain validation summary).

## Mapping index

| ID | Source (SRC-002) | Target (DST-002) | Rule type |
|---|---|---|---|
| MAP-AP-001 | companyCode + vendor + documentNumber + fiscalYear + lineItem | lineage_ref (+ company_code) | Composite key construction |
| MAP-AP-002 | vendor (LIFNR) + vendorName (LFA1-NAME1) | vendor_id + vendor_name | Vendor enrichment |
| MAP-AP-003 | documentNumber (BELNR) + fiscalYear (GJAHR) + lineItem (BUZEI) | source_document_number + fiscal_year + source_line_item | Composite document identity |
| MAP-AP-004 | postingDate (BUDAT) + baselineDate (ZFBDT) + netDueDate + paymentTerms (ZTERM) | posting_date + net_due_date + payment_terms | Date and terms derivation check |
| MAP-AP-005 | amount + currency (WAERS) | amount + currency | Signed decimal, currency rule |
| MAP-AP-006 | netDueDate + extraction watermark | derived ageing_bucket + days_overdue | Ageing bucket derivation |
| MAP-AP-007 | taxCode (MWSKZ) + cgstAmount + sgstAmount + igstAmount | cgst_amount + sgst_amount + igst_amount | GST split preservation |
| MAP-AP-008 | referenceDocument (XBLNR) + reconciliationAccount (HKONT) | reference_document | Direct copy, reconciliation check |

## Mapping details

### MAP-AP-001 - Composite lineage key and company code

- **Mapping ID:** MAP-AP-001
- **Source:** SRC-002 `companyCode` (BSIK-BUKRS) + `vendor` (BSIK-LIFNR) +
  `documentNumber` (BSIK-BELNR) + `fiscalYear` (BSIK-GJAHR) + `lineItem`
  (BSIK-BUZEI)
- **Target:** DST-002 `lineage_ref` + `company_code`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-002:{companyCode}:{vendor}:{fiscalYear}:{documentNumber}:{lineItem}`,
  components verbatim, leading zeros preserved. `company_code` copies
  BUKRS after upper-case/trim, as MAP-GL-002. The composite is also the
  DST-002 upsert natural key, so a changed open item (partial payment,
  due-date shift) updates in place.
- **Validation:** All components present; companyCode in {MC01, MC02,
  MC03}; fiscalYear `^\d{4}$`; no duplicate composite in one batch.
- **Error Handling:** Missing component quarantines the item (C7 lineage);
  duplicate in batch rejects the later copy with a data-quality event.
- **Business Context:** Payables ageing and payment-run planning join on
  this identity; Audit traces any FinSight payable back to the BSIK item.

### MAP-AP-002 - Vendor identity and enrichment

- **Mapping ID:** MAP-AP-002
- **Source:** SRC-002 `vendor` (BSIK-LIFNR) + `vendorName` (LFA1-NAME1);
  LFC1 company-code vendor record as enrichment check
- **Target:** DST-002 `vendor_id` + `vendor_name`
- **Transformation Rule:** `vendor_id` copies LIFNR verbatim as a string
  (leading zeros preserved, never integer-parsed). `vendor_name` is the
  enriched legal name from LFA1-NAME1, trailing spaces trimmed, case
  preserved exactly as mastered; no fuzzy matching, abbreviation expansion
  or name-based merging of vendors. Enrichment order matters: the LFA1/
  LFC1 master delta is applied before open items in the same run, so a
  new vendor's first invoice does not arrive nameless. If the item carries
  no vendorName, the transformation looks the vendor up in the reference
  store rather than loading a blank name.
- **Validation:** vendor_id non-blank, max 10 characters; vendor must
  exist in LFA1 and have an LFC1 record for the item's company code (a
  vendor mastered centrally but not extended to MC02 cannot legitimately
  hold an MC02 payable). Name change since last load is accepted and
  versioned in the reference store, not treated as a new vendor.
- **Error Handling:** Unknown vendor or missing LFC1 extension holds the
  item in the exception queue until the master lands, then auto-releases
  (RSK-06); the item is never loaded under a guessed or placeholder
  vendor. Blank name after lookup loads the item with vendor_name omitted
  and raises a master-data quality warning.
- **Business Context:** The CFO's top-supplier and concentration views,
  and MSME payment-timeliness reporting, group by vendor; enrichment
  quality decides whether "Shree Steel Traders" is one supplier or three.

### MAP-AP-003 - Document identity

- **Mapping ID:** MAP-AP-003
- **Source:** SRC-002 `documentNumber` (BSIK-BELNR) + `fiscalYear`
  (BSIK-GJAHR) + `lineItem` (BSIK-BUZEI)
- **Target:** DST-002 `source_document_number` + `fiscal_year` +
  `source_line_item`
- **Transformation Rule:** Direct copies as strings, leading zeros
  preserved; lineItem left-padded to three characters if SAP returns it
  unpadded. Fiscal year here is the document fiscal year (GJAHR), copied
  verbatim; period derivation, if needed for grouping, follows
  `MAP_TransformationRules_v1.md` section 3 from postingDate.
- **Validation:** Document number non-blank max 10 chars; fiscalYear
  `^\d{4}$` and consistent with postingDate under the April-March variant;
  lineItem numeric 001-999.
- **Error Handling:** Malformed component quarantines the item; identity
  fields are never repaired by inference.
- **Business Context:** Three-way match (PO, goods receipt, invoice) and
  audit sampling reference the SAP document; exact identity keeps the
  match joinable from FinSight.

### MAP-AP-004 - Posting, baseline, due date and payment terms

- **Mapping ID:** MAP-AP-004
- **Source:** SRC-002 `postingDate` (BSIK-BUDAT) + `baselineDate`
  (BSIK-ZFBDT) + `netDueDate` (derived in SAP from baseline and terms) +
  `paymentTerms` (BSIK-ZTERM)
- **Target:** DST-002 `posting_date` + `net_due_date` + `payment_terms`;
  baselineDate retained in the lineage store (no DST-002 field)
- **Transformation Rule:** Dates copy verbatim in ISO `YYYY-MM-DD`, no
  timezone shift. `payment_terms` copies the ZTERM key verbatim (e.g.
  Z030); the terms text and cash-discount percentages are reference data,
  not parsed out of the key. netDueDate is taken as SAP derived it; the
  transformation does not recompute due dates from terms, because SAP's
  derivation already applies the payment-terms configuration, calendar
  and any manual override on the item.
- **Validation:** All dates valid calendar dates; netDueDate on or after
  baselineDate in the normal case; baselineDate on or after postingDate
  is expected but a baseline earlier than posting (back-dated invoice
  receipt) is a warning only. If netDueDate is absent, it is derived
  only when the ZTERM configuration is available in reference data;
  otherwise the item is held, because ageing (MAP-AP-006) is meaningless
  without a due date.
- **Error Handling:** Invalid date format quarantines the item
  (`INVALID_DATE_FORMAT` handling, no unchanged retry). Missing
  netDueDate with no derivable terms holds the item for Finance review.
- **Business Context:** Due date drives the payment run, cash-flow
  forecast and ageing; taking SAP's derived date keeps FinSight aligned
  with the payment proposal Finance actually runs.

### MAP-AP-005 - Amount and currency

- **Mapping ID:** MAP-AP-005
- **Source:** SRC-002 `amount` (BSIK open-item amount, signed) + `currency`
  (BSIK-WAERS)
- **Target:** DST-002 `amount` + `currency`
- **Transformation Rule:** Copy the signed decimal string verbatim with
  format normalisation only (optional minus, two fraction digits for
  INR), never through floating point. Sign convention: vendor credit
  (amount owed to the vendor) is negative, matching the D2 example
  (`-472000.00`); debit-balance items (advances, debit memos) are
  positive and keep their sign. Currency copies WAERS after ISO 4217
  validation. Foreign-currency payables load in transaction currency as
  posted; any INR reporting conversion is a separate derived amount per
  `MAP_TransformationRules_v1.md` section 2, never overwriting this
  field, and GST components (MAP-AP-007) convert independently so the
  split survives (constraint C8).
- **Validation:** Decimal-string pattern; currency `^[A-Z]{3}$` known ISO
  code; amount non-zero for an open item (a zero open item indicates a
  clearing that has not yet been extracted); sign checked against item
  type where available.
- **Error Handling:** Malformed amount or unknown currency quarantines the
  item (`INVALID_CURRENCY_CODE` handling for the latter). Zero-amount
  open item loads but raises a data-quality warning for D5.
- **Business Context:** Total payables and cash-out forecasting sum this
  field; sign discipline separates money owed from advances recoverable.

### MAP-AP-006 - Ageing bucket derivation

- **Mapping ID:** MAP-AP-006
- **Source:** SRC-002 `netDueDate` + extraction watermark date (IST) from
  the SRC-002 `extraction.watermark`
- **Target:** Derived `ageing_bucket` + `days_overdue` (transformation
  output only, see derived-output note above)
- **Transformation Rule:** `days_overdue` = watermark date minus
  netDueDate in whole days (negative or zero means not yet due). Bucket
  per `MAP_TransformationRules_v1.md` section 4: `current` (not due),
  `1-30`, `31-60`, `61-90`, `90+` days overdue. The as-of date is the
  extraction watermark, never the load time, so a replayed batch
  reproduces the same buckets. Buckets are recomputed on every delta run
  for still-open items, because an item ages even when nothing in SAP
  changes; the daily full open-item refresh (D1 batch flow) is what
  guarantees bucket movement for untouched items.
- **Validation:** netDueDate present (MAP-AP-004 guarantees it or holds
  the item); watermark date present and not earlier than the previous
  run's watermark for the domain.
- **Error Handling:** Missing watermark fails the batch, not the item:
  ageing against an unknown as-of date would silently misstate every
  bucket. The batch is retried from the same delta token.
- **Business Context:** Ageing is the CFO and Audit view of payment
  discipline and MSME dues; bucket boundaries and the as-of rule are
  stated once here so FinSight and SAP ageing reports can be reconciled
  bucket by bucket (D5).

### MAP-AP-007 - GST split preservation

- **Mapping ID:** MAP-AP-007
- **Source:** SRC-002 `taxCode` (BSIK-MWSKZ) + `cgstAmount` + `sgstAmount`
  + `igstAmount`
- **Target:** DST-002 `cgst_amount` + `sgst_amount` + `igst_amount`;
  taxCode retained in the lineage store (no DST-002 field)
- **Transformation Rule:** Copy each GST component verbatim as a decimal
  string; the three components are never summed into a single tax amount
  and never netted against the item amount (constraint C8). Intra-state
  items carry CGST+SGST with IGST 0.00; inter-state items carry IGST
  with CGST/SGST 0.00, as in the D2 example (36000.00 / 36000.00 / 0.00).
  Zero components load as `0.00`, not omitted, so "no IGST" is
  distinguishable from "GST not extracted". If currency conversion is
  applied for reporting, each component converts separately per the
  shared currency rule with the rounding residual assigned as that rule
  states.
- **Validation:** All three components present together; exactly one of
  the patterns (CGST+SGST, IGST only, all zero for exempt/reverse-charge
  as flagged by taxCode) holds; component signs consistent with the item
  amount sign convention; taxCode known in the tax reference extract.
- **Error Handling:** Mixed pattern (IGST and CGST both non-zero) or a
  missing component quarantines the item for tax review; GST figures are
  never corrected by the integration. Unknown taxCode loads the item with
  a data-quality warning.
- **Business Context:** Input-tax-credit reconciliation and GST return
  matching need the CGST/SGST/IGST split exactly as posted; collapsing
  it would break the tax audit trail the CFO signs off.

### MAP-AP-008 - Reference document and reconciliation account check

- **Mapping ID:** MAP-AP-008
- **Source:** SRC-002 `referenceDocument` (BSIK-XBLNR) +
  `reconciliationAccount` (BSIK-HKONT)
- **Target:** DST-002 `reference_document`; reconciliationAccount checked
  and retained in the lineage store (no DST-002 field)
- **Transformation Rule:** Copy XBLNR verbatim after trailing-space trim;
  omit when blank. XBLNR on AP items carries the vendor invoice number /
  GST reference and is not parsed. HKONT is validated against the
  expected vendor reconciliation accounts per company code and stored
  with lineage, so the AP subledger total can be tied to the GL
  reconciliation account in D5 even though DST-002 does not carry it.
- **Validation:** Reference within DST-002 length limits, control
  characters stripped. HKONT must be a known reconciliation account for
  the company code; a special G/L indicator item pointing at an alternate
  reconciliation account is valid and recorded as such.
- **Error Handling:** Unknown HKONT loads the item with a reconciliation
  warning (the payable is real even if its GL tie-out needs review);
  over-length reference quarantines rather than truncating a match key.
- **Business Context:** Duplicate-invoice detection matches on vendor +
  reference + amount; the HKONT tie-out is how Audit proves the AP
  subledger equals the GL.

## Worked example (D2 example record, end to end)

Source SRC-002: MC01, vendor 100045 Shree Steel Traders, document
1900002210, fiscalYear 2026, line 001, postingDate 2026-12-10,
baselineDate 2026-12-10, netDueDate 2027-01-09, terms Z030,
amount -472000.00 INR, reconciliationAccount 160100, taxCode I1,
CGST 36000.00, SGST 36000.00, IGST 0.00, reference GSTIN27AAKCS1234F1Z5
(as carried in the D2 example).

Target DST-002: lineage_ref `SAP:SRC-002:MC01:100045:2026:1900002210:001`,
company_code MC01, vendor_id 100045, vendor_name Shree Steel Traders,
source_document_number 1900002210, fiscal_year 2026, source_line_item
001, posting_date 2026-12-10, net_due_date 2027-01-09, payment_terms
Z030, amount `-472000.00`, currency INR, cgst_amount `36000.00`,
sgst_amount `36000.00`, igst_amount `0.00`, reference_document as above.
Derived at watermark 2026-12-16: days_overdue -24, ageing_bucket
`current`.

## Domain validation summary

- Open-item state: BSIK holds only open items. A clearing removes the
  item from the next delta, so the transformation must emit a clearing
  event (or the daily full refresh must reconcile the open set) or
  FinSight will age already-paid invoices forever. Mechanism decision is
  recorded as OQ-AP-2; until then no AP load is considered complete
  without the daily open-set reconciliation in D5.
- Subledger tie-out: sum of open amounts per company code and HKONT
  equals the GL reconciliation account balance for the same watermark
  (D5 completeness/accuracy).

## Open questions

- OQ-AP-1: Will DST-002 accept `ageing_bucket` / `days_overdue`, or does
  FinSight derive ageing from net_due_date platform-side? (Marcus Wei)
- OQ-AP-2: Clearing mechanism: delta clearing events from BSIK/BSAK, or
  daily full open-set replace per company code? Volume and Basis impact
  decide. (Priya Deshmukh)
- OQ-AP-3: Confirm ageing bucket boundaries (current / 1-30 / 31-60 /
  61-90 / 90+) against the ageing report Finance already publishes, so
  the two reports reconcile. (Ananya Krishnan / Finance)
