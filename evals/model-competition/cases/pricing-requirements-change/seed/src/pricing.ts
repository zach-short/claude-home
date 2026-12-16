import { groupByFarm } from "./cart";
import { defaultCatalog } from "./catalog";
import { roundCents, sum } from "./money";
import type { Catalog, FarmCharge, Order, PriceBreakdown } from "./types";

// Spike from the storefront prototype. Only subtotals are real so far; discounts,
// promo codes, delivery and tax are still zero.
export function priceOrder(order: Order, catalog: Catalog = defaultCatalog): PriceBreakdown {
  void catalog;
  const farms: FarmCharge[] = groupByFarm(order.items).map((group) => {
    const subtotalCents = sum(group.items.map((item) => roundCents(item.unitPriceCents * item.quantity)));
    return {
      farmId: group.farmId,
      subtotalCents,
      volumeDiscountCents: 0,
      promoDiscountCents: 0,
      deliveryCents: 0,
      taxCents: 0,
      totalCents: subtotalCents,
    };
  });
  return {
    orderId: order.id,
    farms,
    subtotalCents: sum(farms.map((f) => f.subtotalCents)),
    volumeDiscountCents: sum(farms.map((f) => f.volumeDiscountCents)),
    promoDiscountCents: sum(farms.map((f) => f.promoDiscountCents)),
    deliveryCents: sum(farms.map((f) => f.deliveryCents)),
    taxCents: sum(farms.map((f) => f.taxCents)),
    totalCents: sum(farms.map((f) => f.totalCents)),
    promo: null,
  };
}
