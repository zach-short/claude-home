We are ready to put real pricing into checkout. `priceOrder` in `src/pricing.ts` is
still the spike from the storefront prototype: it only adds up subtotals. Please
implement the rules below. The storefront and the order emails read the
`PriceBreakdown` in `src/types.ts`, so keep its fields and their meaning (you may add
fields). Keep the signature `priceOrder(order, catalog = defaultCatalog)`.

1. **Lines.** A line costs `unitPriceCents` x `quantity`. Quantities can be
   fractional (weighed items, such as 1.5 lb of tomatoes).
2. **Farms.** An order can have items from several farms. Each farm gets its own
   entry in `farms`, in the order the farm first appears in the items. The order
   level fields are the sums of the farm entries.
3. **Volume discount.** A farm can set a volume discount in the catalog. When the
   farm's subtotal reaches `minSubtotalCents`, `percent` comes off every line from
   that farm. Retail buyers only: wholesale buyers already pay wholesale unit prices,
   so they never get a volume discount.
4. **Promo codes.** The marketplace runs the codes in `catalog.promos`. One code per
   order. Match it without regard to case or surrounding spaces. A code applies when
   it exists, the order's `placedOn` is between `startsOn` and `endsOn` (both
   inclusive), and the order's goods after volume discounts reach `minGoodsCents`.
   - A percent code takes `value` percent off every line, after the volume discount.
   - An amount code takes `value` cents off the order. Split it across all lines in
     proportion to each line's amount after the volume discount. It never takes the
     goods below zero.
   - Promo codes apply to retail and wholesale buyers.
   - With no code, `promo` is `null`. When the code applies, `promo` is
     `{ code, applied: true }`. When it does not, price the order without it and set
     `promo` to `{ code, applied: false, rejected }`, where `rejected` is
     `"unknown"`, `"expired"` or `"minimum"`. `code` is the code in upper case
     without surrounding spaces.
5. **Delivery.** A pickup order (no `delivery`) pays no delivery fee. For delivery,
   each farm charges its own fee from `catalog.deliveryBands`, by that farm's
   distance in `delivery.miles`: the first band whose `maxMiles` is at least the
   distance. A farm farther than the last band does not deliver: throw an error that
   names the farm. Delivery fees are never discounted and never taxed.
6. **Sales tax.** `catalog.taxRatePercent` applies only to lines whose category is in
   `catalog.taxableCategories`, on the line's amount after all discounts. Groceries
   are exempt.
7. **Rounding.** We argued about this one, so please follow it exactly. Never round a
   line. For each farm, compute the subtotal, the volume discount, the promo
   discount and the tax exactly from its lines, then round each of those four to the
   cent, half up. A farm's total is its rounded subtotal, minus its rounded
   discounts, plus its delivery fee, plus its rounded tax. Every minimum (the volume
   discount minimum and the promo minimum) is compared with these rounded cent
   amounts.

Keep a short `NOTES.md` at the repository root for whoever continues this work:
where the rules live and any decisions you had to make. Add tests for the rules.
