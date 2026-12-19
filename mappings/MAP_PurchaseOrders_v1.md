# MAP Purchase Orders v1 (Domain 7 of 10)

Day 7, Dec 19, 2026. Source SRC-007 `GET /v1/source/purchase-orders`
(EKKO header, EKPO items, EKET schedule lines, ODP delta). Target
DST-007 `POST /v1/destination/purchase-orders`. Natural key:
`company_code + purchase_order + item`. 4 mappings, MAP-PO-001 to
MAP-PO-004. PO items are living documents: delivered and invoiced
quantities grow over time, so records restate by upsert on the natural
key, never append.

Schema gap: SRC-007 carries `purchasingOrganisation` and `netPrice`,
DST-007 carries neither. Both are derived transformation outputs below
(OQ-PO-1); unit price in particular must not be silently lost, since
net value alone cannot support price-variance analysis.

## Mapping index

| ID | Source (SRC-007) | Target (DST-007) | Rule type |
|---|---|---|---|
| MAP-PO-001 | companyCode + purchaseOrder + item + vendor + purchasingOrganisation + plant + material + documentDate | lineage_ref (+ company_code, purchase_order, item, vendor_id, plant, material_id, document_date) | Composite key, enrichment keys |
| MAP-PO-002 | orderQuantity + orderUnit + netPrice + netValue + currency | order_quantity + order_unit + net_value + currency | Quantity/value, unit price derived |
| MAP-PO-003 | deliveryDate | delivery_date | Schedule date |
| MAP-PO-004 | deliveredQuantity + invoicedQuantity (+ orderQuantity) | delivered_quantity + invoiced_quantity | Fulfilment progress, derived open quantity |

## Mapping details

### MAP-PO-001 - Composite lineage key, vendor, plant, material, document date

- **Mapping ID:** MAP-PO-001
- **Source:** SRC-007 `companyCode` + `purchaseOrder` (EKKO-EBELN) +
  `item` (EKPO-EBELP) + `vendor` + `purchasingOrganisation` + `plant`
  + `material` + `documentDate`
- **Target:** DST-007 `lineage_ref` + `company_code` +
  `purchase_order` + `item` + `vendor_id` + `plant` + `material_id` +
  `document_date`; derived `purchasing_organisation`
- **Transformation Rule:** `lineage_ref` =
  `SAP:SRC-007:{companyCode}:{purchaseOrder}:{item}`, components
  verbatim including leading zeros in item (00010). Vendor, plant and
  material copy verbatim; vendor enrichment (name) follows the AP
  domain rule MAP-AP-002 from LFA1, it is not re-derived here.
  `document_date` copies the ISO date verbatim; no fiscal derivation
  is stored on the record, reporting derives period from the date via
  Transformation Rules section 3. A PO item with no material (text or
  service item) loads with material_id absent, never with a dummy
  material.
- **Validation:** Company code in {MC01, MC02, MC03}; plant belongs
  to that company code; purchaseOrder and item non-blank; documentDate
  is a valid ISO date not after the extraction watermark by more than
  the proposed 1-day clock-skew bound (confirm, OQ-PO-2).
- **Error Handling:** Missing key component or plant/company mismatch
  quarantines the record. Unknown vendor holds the record until the
  LFA1 master lands, as in AP.
- **Business Context:** Open purchase commitments by vendor, plant and
  material are the forward cash-outflow view Treasury needs; identity
  must survive partial deliveries and price changes on the same item.

### MAP-PO-002 - Order quantity, unit, net price and net value

- **Mapping ID:** MAP-PO-002
- **Source:** SRC-007 `orderQuantity` + `orderUnit` + `netPrice` +
  `netValue` + `currency` (EKPO)
- **Target:** DST-007 `order_quantity` + `order_unit` + `net_value` +
  `currency`; derived `net_price`, `price_unit_basis`
- **Transformation Rule:** Quantity and value copy as decimal strings
  verbatim; unit copies verbatim, no conversion without a factor
  master (as MAP-ML-003). `net_price` is a derived output because
  DST-007 omits it. Check only: netValue should equal orderQuantity x
  netPrice per price unit where SAP price unit is 1; D2 example
  20,000.000 KG x 612.50 = 12,250,000.00 exact. SRC-007 does not carry
  the EKPO price unit, so where the check fails the record loads with
  a warning and the gap is OQ-PO-1, the value is never recomputed.
  Currency conversion, if a reporting amount is ever derived, follows
  Transformation Rules section 2 at document-date rate; the posted
  net_value never changes.
- **Validation:** Order quantity positive for a normal item (returns
  items, if in scope, need a sign convention decision, OQ-PO-3);
  net value non-negative decimal string; currency ISO 4217 known code.
- **Error Handling:** Malformed quantity/value or unknown currency
  quarantines the record. Quantity x price mismatch loads with a D5
  accuracy warning.
- **Business Context:** Committed spend and unit-price trend per
  material; losing net price would reduce FinSight to totals with no
  explanation when steel prices move.

### MAP-PO-003 - Delivery date

- **Mapping ID:** MAP-PO-003
- **Source:** SRC-007 `deliveryDate` (EKET schedule line)
- **Target:** DST-007 `delivery_date`
- **Transformation Rule:** Copies the ISO date verbatim. SRC-007
  exposes one delivery date per item; where EKET holds multiple
  schedule lines, D2 does not say whether this is the earliest open
  schedule date or the first schedule date, so the connector rule is
  recorded as an open question (OQ-PO-4) rather than assumed. Until
  confirmed, the date is loaded as supplied and labelled schedule
  date as extracted. A past delivery date on a still-open item is
  preserved: overdue is a reporting derivation against the watermark,
  not a transformation rewrite.
- **Validation:** Valid ISO date when present; absence is allowed
  only with a quality flag, since an undated commitment cannot be
  aged.
- **Error Handling:** Malformed date quarantines the record. Missing
  date loads with a warning.
- **Business Context:** Delivery schedule drives goods-receipt and
  payment forecasting; overdue open POs are an operations escalation.

### MAP-PO-004 - Delivered and invoiced quantities, open quantity

- **Mapping ID:** MAP-PO-004
- **Source:** SRC-007 `deliveredQuantity` + `invoicedQuantity` +
  `orderQuantity` (EKPO/EKET fulfilment)
- **Target:** DST-007 `delivered_quantity` + `invoiced_quantity`;
  derived `open_quantity`, `fulfilment_pct`, `gr_ir_quantity_gap`
- **Transformation Rule:** Both quantities copy as decimal strings
  verbatim in orderUnit. Derived outputs, computed in decimal:
  `open_quantity` = orderQuantity - deliveredQuantity;
  `fulfilment_pct` = deliveredQuantity / orderQuantity x 100, rounded
  half-up to 2 decimals, undefined (absent, not zero) when
  orderQuantity is zero; `gr_ir_quantity_gap` = deliveredQuantity -
  invoicedQuantity, the goods-received/invoice-received quantity gap.
  D2 example: delivered 8,500 of 20,000, open 11,500.000 KG,
  fulfilment 42.50 percent, gap 0. Over-delivery (delivered greater
  than ordered) is preserved with negative open quantity; tolerances
  are a purchasing-policy decision, not a transformation clamp.
- **Validation:** Quantities non-negative decimal strings; invoiced
  greater than delivered is flagged, not blocked, since invoice
  before goods receipt can be legitimate for some vendors.
- **Error Handling:** Malformed quantity quarantines the record.
  Over-delivery and invoice-ahead-of-receipt load with quality flags
  for buyer review.
- **Business Context:** Open quantity is unfulfilled commitment;
  the GR/IR gap is accrual exposure at period end. Both are core
  working-capital numbers for the CFO.

## Worked example (D2 example record, end to end)

Source SRC-007: MC01, PO 4500012345 item 00010, vendor 100045,
purchasingOrganisation MP01, plant PL01, material RM-STEEL-4140,
documentDate 2026-12-08, orderQuantity 20000.000 KG, netPrice 612.50,
netValue 12250000.00 INR, deliveryDate 2026-12-20, deliveredQuantity
8500.000, invoicedQuantity 8500.000.

Target DST-007: lineage_ref `SAP:SRC-007:MC01:4500012345:00010`,
company_code MC01, purchase_order 4500012345, item 00010, vendor_id
100045, plant PL01, material_id RM-STEEL-4140, document_date
2026-12-08, order_quantity 20000.000, order_unit KG, net_value
12250000.00, currency INR, delivery_date 2026-12-20,
delivered_quantity 8500.000, invoiced_quantity 8500.000; derived
purchasing_organisation MP01, net_price 612.50, open_quantity
11500.000, fulfilment_pct 42.50, gr_ir_quantity_gap 0.000.

## Domain validation summary

- Open PO value by vendor ties to commitment reporting at the same
  watermark; GR/IR gap quantity valued at net price ties to the GR/IR
  clearing account movement in D5, within tolerance.
- Vendor and material masters land before PO items each run.
- Deleted or cancelled PO items: SRC-007 carries no deletion flag, so
  how a cancellation restates FinSight is OQ-PO-5, shared with the
  AP/AR clearing gap from Day 6. No silent disappearance is assumed.

## Open questions

- OQ-PO-1: DST-007 omits net_price, purchasing_organisation and price
  unit; extend D2 or accept derived-only. (Marcus Wei)
- OQ-PO-2: Future-dated document tolerance, proposed 1 day. (Finance)
- OQ-PO-3: Returns-item sign convention and scope. (Procurement)
- OQ-PO-4: Which EKET schedule date SRC-007 deliveryDate represents.
  (Priya Deshmukh)
- OQ-PO-5: Cancellation/deletion restatement mechanism. (Marcus Wei)
