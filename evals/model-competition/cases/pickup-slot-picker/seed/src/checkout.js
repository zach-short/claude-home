/* Checkout page: order summary, pickup picker and the order form. */
(function () {
  "use strict";

  var ORDER = {
    farmId: "hollow-creek",
    items: [
      { name: "Pasture-raised eggs", qty: 2, unit: "dozen", priceCents: 700 },
      { name: "Heirloom tomatoes", qty: 1.5, unit: "lb", priceCents: 450 },
      { name: "Sourdough", qty: 1, unit: "loaf", priceCents: 900 },
      { name: "Basil", qty: 2, unit: "bunch", priceCents: 300 }
    ]
  };

  var form = document.getElementById("checkout-form");
  var slotInput = document.getElementById("pickup-slot-id");
  var placeOrder = document.getElementById("place-order");
  var pickupSummary = document.getElementById("pickup-summary");
  var confirmation = document.getElementById("order-confirmation");

  function renderOrder() {
    var list = document.getElementById("order-lines");
    list.textContent = "";
    ORDER.items.forEach(function (item) {
      var li = document.createElement("li");
      var name = document.createElement("span");
      name.textContent = item.name + ", " + Format.formatQuantity(item.qty, item.unit);
      var price = document.createElement("span");
      price.textContent = Format.formatMoney(Format.lineTotalCents(item));
      li.appendChild(name);
      li.appendChild(price);
      list.appendChild(li);
    });
    var totals = Format.orderTotals(ORDER.items);
    document.getElementById("order-subtotal").textContent = Format.formatMoney(totals.subtotal);
    document.getElementById("order-fee").textContent = Format.formatMoney(totals.fee);
    document.getElementById("order-total").textContent = Format.formatMoney(totals.total);
  }

  function onSlotSelected(slot) {
    slotInput.value = slot.id;
    pickupSummary.textContent = "Pickup: " + Format.formatPickupTime(slot.start);
    placeOrder.disabled = false;
    confirmation.textContent = "";
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!slotInput.value) return;
    placeOrder.disabled = true;
    confirmation.textContent = "Order placed. We sent the pickup details to your email.";
  });

  renderOrder();
  createSlotPicker(document.getElementById("pickup-picker"), {
    loadSlots: function () {
      return PickupApi.loadSlots(ORDER.farmId);
    },
    onSelect: onSlotSelected
  });
})();
