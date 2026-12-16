/* Formatting helpers shared by the checkout page and the Node tests. */
(function (root) {
  "use strict";

  var MARKET_FEE_RATE = 0.05;
  var MARKET_FEE_MIN_CENTS = 50;

  var moneyFormats = {};

  function formatMoney(cents, currency) {
    var code = currency || "USD";
    if (!moneyFormats[code]) {
      moneyFormats[code] = new Intl.NumberFormat("en-US", { style: "currency", currency: code });
    }
    return moneyFormats[code].format(Math.round(cents) / 100);
  }

  var UNIT_PLURALS = { loaf: "loaves", bunch: "bunches", dozen: "dozen", lb: "lb", jar: "jars" };

  function formatQuantity(qty, unit) {
    var amount = Number.isInteger(qty) ? String(qty) : String(Math.round(qty * 100) / 100);
    if (qty === 1) return amount + " " + unit;
    return amount + " " + (UNIT_PLURALS[unit] || unit + "s");
  }

  function lineTotalCents(item) {
    return Math.round(item.qty * item.priceCents);
  }

  // The market fee is 5 percent of the subtotal, at least 50 cents, and
  // nothing for an empty order.
  function orderTotals(items) {
    var subtotal = items.reduce(function (sum, item) { return sum + lineTotalCents(item); }, 0);
    var fee = subtotal === 0 ? 0 : Math.max(MARKET_FEE_MIN_CENTS, Math.round(subtotal * MARKET_FEE_RATE));
    return { subtotal: subtotal, fee: fee, total: subtotal + fee };
  }

  // Short pickup label for the order summary, for example "Thu 9:00 AM".
  function formatPickupTime(iso) {
    return new Date(iso).toLocaleString("en-US", { weekday: "short", hour: "numeric", minute: "2-digit" });
  }

  var api = {
    formatMoney: formatMoney,
    formatQuantity: formatQuantity,
    lineTotalCents: lineTotalCents,
    orderTotals: orderTotals,
    formatPickupTime: formatPickupTime
  };

  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.Format = api;
  }
})(this);
