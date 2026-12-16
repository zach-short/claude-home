import { expect, test } from "bun:test";
import { priceOrder } from "../src/pricing";
import type { Order } from "../src/types";

test("a small pickup order of groceries costs its subtotal", () => {
  const order: Order = {
    id: "ord-1001",
    placedOn: "2026-07-14",
    buyer: { id: "b-1", kind: "retail" },
    items: [
      { productId: "eggs-dozen", farmId: "blue-heron", name: "Eggs, dozen", category: "eggs", unitPriceCents: 650, quantity: 2 },
      { productId: "kale", farmId: "blue-heron", name: "Kale bunch", category: "produce", unitPriceCents: 325, quantity: 1 },
    ],
  };
  const price = priceOrder(order);
  expect(price.subtotalCents).toBe(1625);
  expect(price.totalCents).toBe(1625);
  expect(price.farms).toHaveLength(1);
  expect(price.promo).toBeNull();
});
