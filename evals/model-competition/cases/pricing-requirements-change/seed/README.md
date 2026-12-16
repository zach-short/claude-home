# ezh-checkout

Checkout pricing for the EZHomesteading marketplace. Buyers order from several local
farms in one cart; each farm packs and delivers its own items. The storefront (Next.js)
and the order confirmation emails call `priceOrder` and show the `PriceBreakdown`.

| File | What it is |
|---|---|
| `src/types.ts` | Order, catalog and breakdown types shared with the storefront. |
| `src/catalog.ts` | Farms, promo codes, tax rate and delivery bands (admin export). |
| `src/pricing.ts` | `priceOrder(order, catalog = defaultCatalog)`. |
| `src/cart.ts` | Grouping and validation of cart items. |
| `src/money.ts` | Cent helpers. |
| `src/receipt.ts` | Plain text receipt for the confirmation email. |

Amounts are integer cents in every type, except that a line can cost a fraction of a
cent before rounding (weighed items).

Run the tests with `bun test`. There are no dependencies to install.
