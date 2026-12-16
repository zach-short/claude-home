import { expect, test } from "bun:test";
import { formatReceipt } from "../src/receipt";
import type { PriceBreakdown } from "../src/types";

test("receipt lists farms and the total", () => {
  const breakdown: PriceBreakdown = {
    orderId: "ord-7",
    farms: [{ farmId: "blue-heron", subtotalCents: 1200, volumeDiscountCents: 0, promoDiscountCents: 0, deliveryCents: 400, taxCents: 0, totalCents: 1600 }],
    subtotalCents: 1200,
    volumeDiscountCents: 0,
    promoDiscountCents: 0,
    deliveryCents: 400,
    taxCents: 0,
    totalCents: 1600,
    promo: null,
  };
  const text = formatReceipt(breakdown);
  expect(text).toContain("Blue Heron Creamery: $16.00");
  expect(text).toContain("Delivery: $4.00");
  expect(text).toContain("Total: $16.00");
  expect(text).not.toContain("Tax");
});
