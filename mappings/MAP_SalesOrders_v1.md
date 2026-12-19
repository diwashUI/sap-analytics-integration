# MAP Sales Orders v1 (Domain 8 of 10)

Day 7, Dec 19, 2026. Source SRC-008 `GET /v1/source/sales-orders`
(VBAK header, VBAP items, VBEP schedule lines, ODP delta). Target
DST-008 `POST /v1/destination/sales-orders`. Natural key:
`company_code + sales_order + item`. 3 mappings, MAP-SO-001 to
MAP-SO-003. Order items restate by upsert as confirmation and delivery
progress. GST breakdown preservation (constraint C8) is this domain's
defining rule.

Schema gap: SRC-008 carries `salesOrganisation`, DST-008 does not. It
is a derived transformation output below (OQ-SO-1).

## Mapping index

| ID | Source (SRC-008) | Target (DST-008) | Rule type |
|---|---|---|---|
| MAP-SO-001 | companyCode + salesOrder + item + customer + salesOrganisation + plant + material + orderDate | lineage_ref (+ company_code, sales_order, item, customer_id, plant, material_id, order_date) | Composite key |
| MAP-SO-002 | orderQuantity + salesUnit + netValue + currency + cgstAmount + sgstAmount + igstAmount | order_quantity + sales_unit + net_value + currency + cgst_amount + sgst_amount + igst_amount | Value and GST split preserved |
| MAP-SO-003 | requestedDeliveryDate + confirmedQuantity (+ orderQuantity) | requested_delivery_date + confirmed_quantity | Confirmation progress, derived unconfirmed quantity |

## Mapping details

### MAP-SO-001 - Composite lineage key, customer, plant, material, order date

- **Mapping ID:** MAP-SO-001
- **Source:** SRC-008 `companyCode` + `salesOrder` (VBAK-VBELN) +
  `item` (VBAP-POSNR) + `customer` + `salesOrganisation` + `plant` +
  `material` + `orderDate`
- **Target:** DST-008 `lineage_ref` + `company_code` + `sales_order`
  + `item` + `customer_id` + `plant` + `material_id` + `order_date`;
  derived `sales_organisation`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-008:{companyCode}:{salesOrder}:{item}`, verbatim including
  leading zeros (order 0000012345, item 000010); leading zeros are
  part of SAP document identity and are never stripped, because
  stripping would break lineage back to the SAP document (C7).
  Customer, plant and material copy verbatim; customer name enrichment
  follows MAP-AR-002 from KNA1. Plant may be absent on a non-delivery
  item and then stays absent. Order date copies verbatim; fiscal
  period is derived at reporting time, not stored.
- **Validation:** Company code in {MC01, MC02, MC03}; plant, when
  present, belongs to that company code; order and item non-blank;
  orderDate valid ISO date.
- **Error Handling:** Missing key component or plant/company mismatch
  quarantines the record. Unknown customer holds the record until the
  KNA1 master lands, as in AR.
- **Business Context:** Order book by customer, plant and product is
  the revenue pipeline; exact document identity lets any FinSight
  figure be traced to the SAP order in audit.

### MAP-SO-002 - Order quantity, net value and GST breakdown

- **Mapping ID:** MAP-SO-002
- **Source:** SRC-008 `orderQuantity` + `salesUnit` + `netValue` +
  `currency` + `cgstAmount` + `sgstAmount` + `igstAmount` (VBAP)
- **Target:** DST-008 `order_quantity` + `sales_unit` + `net_value` +
  `currency` + `cgst_amount` + `sgst_amount` + `igst_amount`;
  derived `gross_value`
- **Transformation Rule:** All amounts copy as decimal strings
  verbatim. CGST, SGST and IGST are loaded as three separate fields
  and never merged into a single tax amount (C8). Derived
  `gross_value` = netValue + cgstAmount + sgstAmount + igstAmount in
  decimal arithmetic; D2 example 778000.00 + 0.00 + 0.00 + 140000.00
  = 918000.00. The integration does not infer a GST rate from these
  figures (140000 / 778000 is not a clean rate) and never recomputes
  tax: SAP tax determination is the truth. Quantity and unit copy
  verbatim with no conversion (as MAP-ML-003). Reporting-currency
  derivation, if ever needed, converts net and each GST component
  independently with the same rate per Transformation Rules section 2.
- **Validation:** Quantity positive for a normal item (returns and
  credit-memo requests need a sign decision, OQ-SO-2); amounts
  non-negative decimal strings; currency ISO 4217 known code;
  proposed check, to confirm with Tax: IGST greater than zero together
  with CGST or SGST greater than zero on one item is flagged, because
  place-of-supply determination normally yields one pattern or the
  other (OQ-SO-3).
- **Error Handling:** Malformed amount or unknown currency
  quarantines the record. Mixed GST pattern loads with a tax-review
  flag until OQ-SO-3 is decided; it is never auto-corrected by
  zeroing a component.
- **Business Context:** Net order value is revenue pipeline, GST split
  is statutory reporting. Preserving both keeps sales analytics and
  tax reconciliation on the same record.

### MAP-SO-003 - Requested delivery date and confirmed quantity

- **Mapping ID:** MAP-SO-003
- **Source:** SRC-008 `requestedDeliveryDate` (VBEP) +
  `confirmedQuantity` + `orderQuantity`
- **Target:** DST-008 `requested_delivery_date` + `confirmed_quantity`;
  derived `unconfirmed_quantity`, `confirmation_pct`
- **Transformation Rule:** Date and confirmed quantity copy verbatim,
  quantity in salesUnit. Derived in decimal:
  `unconfirmed_quantity` = orderQuantity - confirmedQuantity;
  `confirmation_pct` = confirmedQuantity / orderQuantity x 100,
  half-up to 2 decimals, absent when orderQuantity is zero. D2
  example: confirmed 1,200.000 of 1,200.000 EA, unconfirmed 0.000,
  confirmation 100.00 percent. SRC-008 exposes one requested date per
  item; which VBEP schedule line it represents is the same open
  question as PO delivery date (OQ-PO-4 pattern, recorded as OQ-SO-4).
  A requested date in the past on an unconfirmed item is preserved;
  lateness is derived against the watermark at reporting time.
- **Validation:** Confirmed quantity non-negative; confirmed greater
  than ordered is flagged; date valid ISO when present.
- **Error Handling:** Malformed quantity/date quarantines the record.
  Over-confirmation loads with a quality flag for order-management
  review.
- **Business Context:** Confirmation coverage against requested dates
  is the delivery-promise KPI Operations and customers judge Meridian
  by; unconfirmed quantity is revenue at risk.

## Worked example (D2 example record, end to end)

Source SRC-008: MC03, order 0000012345 item 000010, customer 200118,
salesOrganisation MS03, plant PL06, material FG-ECU-220, orderDate
2026-12-12, orderQuantity 1200.000 EA, netValue 778000.00 INR,
requestedDeliveryDate 2026-12-22, confirmedQuantity 1200.000,
cgstAmount 0.00, sgstAmount 0.00, igstAmount 140000.00.

Target DST-008: lineage_ref `SAP:SRC-008:MC03:0000012345:000010`,
company_code MC03, sales_order 0000012345, item 000010, customer_id
200118, plant PL06, material_id FG-ECU-220, order_date 2026-12-12,
order_quantity 1200.000, sales_unit EA, net_value 778000.00, currency
INR, requested_delivery_date 2026-12-22, confirmed_quantity 1200.000,
cgst_amount 0.00, sgst_amount 0.00, igst_amount 140000.00; derived
sales_organisation MS03, gross_value 918000.00, unconfirmed_quantity
0.000, confirmation_pct 100.00.

## Domain validation summary

- Order-book net value by plant/period reconciles to sales reporting
  at the same watermark; GST components sum separately, never netted.
- Customer and material masters land before order items each run.
- Rejected or cancelled items: SRC-008 carries no rejection flag, so
  restatement of a cancelled item is OQ-SO-5, same family as OQ-PO-5.

## Open questions

- OQ-SO-1: DST-008 omits sales_organisation; extend D2 or derived-only.
  (Marcus Wei)
- OQ-SO-2: Returns/credit-memo sign convention and scope. (Sales Ops)
- OQ-SO-3: Confirm mixed IGST + CGST/SGST flag rule with Tax.
- OQ-SO-4: Which VBEP schedule date requestedDeliveryDate represents.
  (Priya Deshmukh)
- OQ-SO-5: Cancellation/rejection restatement mechanism. (Marcus Wei)
