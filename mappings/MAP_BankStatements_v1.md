# MAP Bank Statements v1 (Domain 10 of 10)

Day 7, Dec 19, 2026. Source SRC-010 `GET /v1/source/bank-statement-lines`
(FEBKO statement header, FEBEP lines, IDoc/file-triggered per D2, not
ODP). Target DST-010 `POST /v1/destination/bank-statement-lines`.
Natural key: `company_code + statement_id + line_item`, with house
bank/account carried on every line. 3 mappings, MAP-BS-001 to
MAP-BS-003. Statement lines are immutable once posted; a correction
arrives as a new statement, so records upsert only to repair an
identical re-extraction, never to rewrite history.

Cautions: brief Appendix A FEBKO/FEBEP key fields look OCR-garbled
(plan open question 5), so this file maps D2 contract fields and table
names only; live verification is OQ-BS-1. Schema gaps: SRC-010 carries
`postingDate` and `businessTransactionCode`, DST-010 carries neither;
both are derived outputs below (OQ-BS-2).

## Mapping index

| ID | Source (SRC-010) | Target (DST-010) | Rule type |
|---|---|---|---|
| MAP-BS-001 | companyCode + statementId + houseBank + accountId + statementDate + lineItem | lineage_ref (+ company_code, statement_id, house_bank, account_id, statement_date, line_item) | Composite key, account identity |
| MAP-BS-002 | valueDate + postingDate + amount + currency + businessTransactionCode | value_date + amount + currency | Signed amount, dates |
| MAP-BS-003 | reference + payeePayerName + clearingDocument | reference + payee_payer_name + clearing_document | Clearing linkage |

## Mapping details

### MAP-BS-001 - Statement and account identity, line key

- **Mapping ID:** MAP-BS-001
- **Source:** SRC-010 `companyCode` + `statementId` + `houseBank` +
  `accountId` + `statementDate` (FEBKO) + `lineItem` (FEBEP)
- **Target:** DST-010 `lineage_ref` + `company_code` + `statement_id`
  + `house_bank` + `account_id` + `statement_date` + `line_item`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-010:{companyCode}:{houseBank}:{accountId}:{statementId}:{lineItem}`,
  verbatim including leading zeros in lineItem (0007). House bank and
  account are part of lineage even though the D2 natural key omits
  them, because statement IDs are only unique within an account; if
  DST-010 upserts without account, two accounts could collide, which
  is OQ-BS-3 to confirm before go-live (same pattern as OQ-PC-2).
  Statement date copies verbatim. No bank account number is loaded:
  houseBank/accountId are SAP internal keys, and the brief supplies
  no account-number field, so none is invented.
- **Validation:** Company code in {MC01, MC02, MC03}; statement,
  house bank, account and line non-blank; statementDate valid ISO
  date; no duplicate lineage in one batch; line items for one
  statement arrive complete or the batch is held (completeness rule
  needs the expected line count, which SRC-010 does not carry,
  OQ-BS-4).
- **Error Handling:** Missing key component quarantines the line.
  Duplicate lineage with different amount quarantines both copies for
  Treasury review; identical re-extraction upserts harmlessly.
- **Business Context:** Cash position by house bank and account is a
  daily Treasury control; statement identity is what makes a bank
  line auditable back to the bank's own statement.

### MAP-BS-002 - Value date, posting date, signed amount and transaction code

- **Mapping ID:** MAP-BS-002
- **Source:** SRC-010 `valueDate` + `postingDate` + `amount` +
  `currency` + `businessTransactionCode`
- **Target:** DST-010 `value_date` + `amount` + `currency`; derived
  `posting_date`, `business_transaction_code`, `direction`
- **Transformation Rule:** Amount copies as a signed decimal string
  verbatim; sign convention is as extracted (D2 example +918000.00
  for a customer receipt), and the connector must confirm SAP debit/
  credit sign mapping once, in writing, before go-live (OQ-BS-5),
  because a flipped sign inverts cash. Derived `direction` is
  `credit` when amount is positive, `debit` when negative, and
  `zero` when exactly zero; direction never replaces the signed
  amount. Value date loads; posting date is a derived output because
  DST-010 omits it, and the gap between the two dates is float that
  Treasury reporting needs. Business transaction code is likewise
  derived-only; its code list is bank-specific and not in the brief,
  so no meaning is asserted per code.
- **Validation:** Amount decimal string, zero allowed but flagged;
  currency ISO 4217 known code; valueDate and postingDate valid ISO
  dates; value date far from statement date (proposed bound 31 days,
  confirm OQ-BS-5) is flagged.
- **Error Handling:** Malformed amount/date or unknown currency
  quarantines the line. Sign-convention uncertainty blocks go-live
  for this domain, it is not a per-record error.
- **Business Context:** Value-dated cash movement is the true
  liquidity picture; posting date alone overstates available cash
  when value dating lags.

### MAP-BS-003 - Reference, payee/payer and clearing document linkage

- **Mapping ID:** MAP-BS-003
- **Source:** SRC-010 `reference` + `payeePayerName` +
  `clearingDocument`
- **Target:** DST-010 `reference` + `payee_payer_name` +
  `clearing_document`; derived `clearing_status`
- **Transformation Rule:** All three copy verbatim, trimmed only.
  Reference (for example NEFT-KAVERI-8841) is never parsed into
  structured parts by the integration: bank reference formats vary
  and parsing would invent meaning. Derived `clearing_status` is
  `cleared` when clearingDocument is present, `uncleared` when
  absent; the clearing document number links the bank line to the
  SAP accounting document that cleared it, which is the lineage
  auditors follow from bank to GL/AP/AR (C7). Payee/payer name is
  personal/financial data: it loads because D2 defines the field,
  and access control on it is a D6/D8 concern recorded here, not
  solved by transformation.
- **Validation:** Clearing document, when present, is non-blank and
  matches the SAP document-number format agreed with Finance;
  reference and name length within D2 limits.
- **Error Handling:** A clearing document that resolves to no loaded
  GL/AP/AR document loads with an unmatched-clearing flag for D5
  reconciliation, the bank line itself is still true and is not
  quarantined.
- **Business Context:** Uncleared bank lines are unreconciled cash;
  ageing them is a month-end close control Dr. Kulkarni will test.

## Worked example (D2 example record, end to end)

Source SRC-010: MC01, statementId 20261215-0042, houseBank HDFC1,
accountId CURR1, statementDate 2026-12-15, lineItem 0007, valueDate
2026-12-15, postingDate 2026-12-15, amount 918000.00 INR,
businessTransactionCode 051, reference NEFT-KAVERI-8841,
payeePayerName Kaveri Auto Systems, clearingDocument 1400007781.

Target DST-010: lineage_ref `SAP:SRC-010:MC01:HDFC1:CURR1:20261215-0042:0007`,
company_code MC01, statement_id 20261215-0042, house_bank HDFC1,
account_id CURR1, statement_date 2026-12-15, line_item 0007,
value_date 2026-12-15, amount 918000.00, currency INR, reference
NEFT-KAVERI-8841, payee_payer_name Kaveri Auto Systems,
clearing_document 1400007781; derived posting_date 2026-12-15,
business_transaction_code 051, direction credit, clearing_status
cleared.

## Domain validation summary

- Per statement, summed line amounts are checked in D5 against the
  statement header movement; SRC-010 carries no header total, so
  that check needs OQ-BS-4 resolved or a control total added.
- Uncleared lines age by value date; cleared lines trace to GL/AP/AR
  documents at the same watermark.
- Duplicate statement extraction is idempotent by lineage_ref.

## Open questions

- OQ-BS-1: Verify FEBKO/FEBEP fields against the live system.
  (Priya Deshmukh)
- OQ-BS-2: DST-010 omits posting_date and business_transaction_code;
  extend D2 or derived-only. (Marcus Wei)
- OQ-BS-3: DST-010 upsert key omits house bank/account; confirm.
  (Marcus Wei)
- OQ-BS-4: Statement completeness/control total source. (Treasury)
- OQ-BS-5: Written sign convention and value-date bound confirmation.
  (Treasury / Priya Deshmukh)
