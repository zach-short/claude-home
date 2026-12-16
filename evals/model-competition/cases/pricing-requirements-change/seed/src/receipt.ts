import { defaultCatalog } from "./catalog";
import { formatCents } from "./money";
import type { Catalog, PriceBreakdown } from "./types";

// Plain text summary used in the order confirmation email.
export function formatReceipt(breakdown: PriceBreakdown, catalog: Catalog = defaultCatalog): string {
  const lines: string[] = [`Order ${breakdown.orderId}`];
  for (const farm of breakdown.farms) {
    const name = catalog.farms[farm.farmId]?.name ?? farm.farmId;
    lines.push(`${name}: ${formatCents(farm.totalCents)}`);
  }
  const row = (label: string, cents: number) => {
    if (cents !== 0) lines.push(`${label}: ${formatCents(cents)}`);
  };
  row("Subtotal", breakdown.subtotalCents);
  row("Volume discount", -breakdown.volumeDiscountCents);
  row("Promo", -breakdown.promoDiscountCents);
  row("Delivery", breakdown.deliveryCents);
  row("Tax", breakdown.taxCents);
  lines.push(`Total: ${formatCents(breakdown.totalCents)}`);
  return lines.join("\n");
}
