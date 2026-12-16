import type { LineItem } from "./types";

export interface FarmGroup {
  farmId: string;
  items: LineItem[];
}

// Groups items by farm, in the order each farm first appears in the cart.
export function groupByFarm(items: LineItem[]): FarmGroup[] {
  const groups = new Map<string, FarmGroup>();
  for (const item of items) {
    let group = groups.get(item.farmId);
    if (!group) {
      group = { farmId: item.farmId, items: [] };
      groups.set(item.farmId, group);
    }
    group.items.push(item);
  }
  return [...groups.values()];
}

export function validateItems(items: LineItem[]): string[] {
  const problems: string[] = [];
  for (const item of items) {
    if (!(item.quantity > 0)) problems.push(`${item.productId}: quantity must be positive`);
    if (!Number.isInteger(item.unitPriceCents) || item.unitPriceCents < 0) {
      problems.push(`${item.productId}: unit price must be whole cents`);
    }
  }
  return problems;
}
