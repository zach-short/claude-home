import { expect, test } from "bun:test";
import { formatCents, roundCents } from "../src/money";

test("roundCents rounds half up", () => {
  expect(roundCents(166.5)).toBe(167);
  expect(roundCents(166.49)).toBe(166);
  expect(roundCents(0)).toBe(0);
});

test("formatCents", () => {
  expect(formatCents(123456)).toBe("$1234.56");
  expect(formatCents(5)).toBe("$0.05");
  expect(formatCents(-250)).toBe("-$2.50");
});
