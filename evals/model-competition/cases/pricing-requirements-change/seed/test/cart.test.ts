import { expect, test } from "bun:test";
import { groupByFarm, validateItems } from "../src/cart";
import type { LineItem } from "../src/types";

const item = (productId: string, farmId: string): LineItem => ({
  productId,
  farmId,
  name: productId,
  category: "produce",
  unitPriceCents: 300,
  quantity: 1,
});

test("groups by farm in order of first appearance", () => {
  const groups = groupByFarm([item("a", "blue-heron"), item("b", "cedar-hollow"), item("c", "blue-heron")]);
  expect(groups.map((g) => g.farmId)).toEqual(["blue-heron", "cedar-hollow"]);
  expect(groups[0].items.map((i) => i.productId)).toEqual(["a", "c"]);
});

test("validateItems reports bad quantities and prices", () => {
  expect(validateItems([{ ...item("a", "x"), quantity: 0 }])).toHaveLength(1);
  expect(validateItems([{ ...item("a", "x"), unitPriceCents: 1.5 }])).toHaveLength(1);
  expect(validateItems([item("a", "x")])).toEqual([]);
});
