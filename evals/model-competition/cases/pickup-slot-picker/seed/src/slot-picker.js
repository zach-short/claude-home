/* Pickup slot picker.
 *
 * Placeholder from the first prototype: one flat list of buttons. README.md,
 * "Pickup slot picker", describes the finished picker and its contract.
 */
(function (root) {
  "use strict";

  function createSlotPicker(container, options) {
    var onSelect = options.onSelect || function () {};
    container.textContent = "Loading pickup times...";

    options.loadSlots().then(function (feed) {
      container.textContent = "";
      var list = document.createElement("div");
      list.className = "slot-list";

      feed.slots
        .filter(function (slot) { return slot.booked < slot.capacity; })
        .forEach(function (slot) {
          var button = document.createElement("button");
          button.type = "button";
          button.className = "slot";
          button.dataset.slotId = slot.id;
          button.textContent = Format.formatPickupTime(slot.start);
          button.addEventListener("click", function () {
            list.querySelectorAll(".slot").forEach(function (other) {
              other.classList.remove("is-selected");
            });
            button.classList.add("is-selected");
            onSelect(slot);
          });
          list.appendChild(button);
        });

      container.appendChild(list);
    });

    return { container: container };
  }

  root.createSlotPicker = createSlotPicker;
})(window);
