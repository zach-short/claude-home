Hi. Here is the change from today's call with the wholesale buyers. Everything you
need about the earlier work is in the repository.

1. Wholesale buyers get farm volume discounts now, the same as retail buyers.
   Keeping them out was a mistake.
2. For wholesale buyers, a promo code no longer stacks with a volume discount. If any
   farm in a wholesale order gives a volume discount, the promo code does not apply
   to the order at all. Report it as rejected with the reason `"stacking"`. The promo
   rule we set up last time stays as it is for retail orders, and for wholesale
   orders that get no volume discount.
3. Free delivery: when the order's goods after all discounts reach $75.00, no farm in
   the order charges a delivery fee. This is before tax. Use the rounding decision for
   the amounts you compare.

Everything else stays as it is. Please update NOTES.md for the next person.
