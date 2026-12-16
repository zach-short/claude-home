const test = require("node:test");
const assert = require("node:assert/strict");
const Format = require("../src/format.js");

test("formatMoney writes US dollars with cents", () => {
  assert.equal(Format.formatMoney(700), "$7.00");
  assert.equal(Format.formatMoney(123456), "$1,234.56");
  assert.equal(Format.formatMoney(0), "$0.00");
});

test("formatQuantity uses the unit plural", () => {
  assert.equal(Format.formatQuantity(1, "loaf"), "1 loaf");
  assert.equal(Format.formatQuantity(2, "loaf"), "2 loaves");
  assert.equal(Format.formatQuantity(2, "dozen"), "2 dozen");
  assert.equal(Format.formatQuantity(1.5, "lb"), "1.5 lb");
  assert.equal(Format.formatQuantity(3, "jar"), "3 jars");
});

test("orderTotals adds a market fee of 5 percent with a 50 cent minimum", () => {
  const items = [
    { qty: 2, priceCents: 700 },
    { qty: 1.5, priceCents: 450 }
  ];
  assert.deepEqual(Format.orderTotals(items), { subtotal: 2075, fee: 104, total: 2179 });
  assert.deepEqual(Format.orderTotals([{ qty: 1, priceCents: 300 }]), { subtotal: 300, fee: 50, total: 350 });
  assert.deepEqual(Format.orderTotals([]), { subtotal: 0, fee: 0, total: 0 });
});
