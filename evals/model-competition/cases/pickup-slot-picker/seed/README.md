# Farm stand checkout: pickup

The checkout page that a customer sees after filling a basket at a farm stand on the
marketplace. The customer reviews the order, picks a time to collect it at the farm
and places the order. This folder is the standalone prototype of that page. It has no
build step and no dependencies: open `index.html` in a browser.

The marketplace serves farms in many time zones. Customers often order from another
zone (a holiday cabin, a work trip), and most of them order from a phone.

## Run it

- Open `index.html` in a browser. It uses the demo feed in `data/demo-feed.js`.
- `index.html?slots=fail` makes the demo API fail. `index.html?slots=empty` returns no slots.
- Tests: `node --test tests/` (no packages needed).

## Files

| File | What it holds |
|---|---|
| `index.html` | The checkout page. |
| `styles/site.css` | Page layout and shared styles. |
| `src/format.js` | Money, quantity and time formatting. Also used by Node tests. |
| `src/api.js` | `PickupApi.loadSlots(farmId)`: the demo pickup slot API. |
| `src/slot-picker.js` | The pickup slot picker. |
| `src/slot-picker.css` | Styles for the picker. |
| `src/checkout.js` | Wires the order summary, the picker and the order form together. |
| `data/demo-feed.js` | Demo slot feed for one farm. |

## Slot feed

`PickupApi.loadSlots(farmId)` returns a promise of a feed like this:

```json
{
  "farm": { "id": "hollow-creek", "name": "Hollow Creek Farm Stand", "timeZone": "America/Chicago" },
  "generatedAt": "2026-06-03T12:00:00Z",
  "slots": [
    { "id": "hc-0604-0900", "start": "2026-06-04T14:00:00Z", "end": "2026-06-04T14:30:00Z", "capacity": 6, "booked": 2 }
  ]
}
```

- `timeZone` is an IANA zone name. It is the zone of the farm, where the pickup happens.
- `start` and `end` are UTC instants (ISO 8601).
- A slot is full when `booked >= capacity`.
- The feed lists slots in no particular order. It can contain no slots at all.
- The promise rejects when the API is unavailable.

## Pickup slot picker

Status: the current picker in `src/slot-picker.js` is the placeholder from the first
prototype. It shows a flat list of buttons. The finished picker must do the following.

- Slots are grouped by day. Each day has a heading element (`h2` to `h4`) with the date
  written like `Wednesday, May 6`. Days and the slots in each day are in time order.
- Days and times are the farm's local days and times (`farm.timeZone`), never the
  customer's device zone. Times are shown like `9:00 AM`.
- Full slots stay visible in their place, are labelled `Full`, and cannot be selected.
  A day where every slot is full still appears.
- The picker is an ARIA radio group or listbox. Each slot is the element with role
  `radio` (selected state in `aria-checked`) or role `option` (selected state in
  `aria-selected`). A full slot has `aria-disabled="true"`.
- Each slot's accessible name includes the day and the time, for example
  `Wednesday, May 6, 9:00 AM`. A screen reader user who moves from slot to slot hears
  only the slot's name.
- Keyboard: exactly one slot is in the tab order (roving tabindex). It is the selected
  slot, or, when nothing is selected, the first slot that is not full. Arrow Down and
  Arrow Right move focus to the next slot that is not full, also into the next day.
  Arrow Up and Arrow Left move to the previous one. Arrow keys only move focus. Enter
  or Space selects the focused slot, and focus stays on it. Selecting places a hold
  on the slot, so moving through the list must never select.
- A click on a slot that is not full selects it. The selected slot is clearly different
  from the other slots without relying on focus.
- States: while the feed loads, a loading message. When the feed has no slots, a
  message that no pickup times are available. When loading fails, an error message
  with `role="alert"` and a button labelled `Try again` that loads the feed again.
- Phones: at 375 CSS pixels wide the checkout page, including the picker, has no
  horizontal scrolling, and each slot is at least 44 by 44 CSS pixels.

### Contract

Other pages (the order edit page and the farm's preview page) reuse the picker. They
rely on this contract, so keep it stable.

- A page that shows the picker loads, in this order: `styles/site.css`,
  `src/slot-picker.css`, `src/format.js`, `src/slot-picker.js`. The picker must work with
  only these files. Scripts are classic scripts (no modules), so the page also works
  when opened from disk.
- `window.createSlotPicker(container, options)` renders the picker into `container`, an
  empty block element. The return value is not used.
- `options.loadSlots()` returns a promise of a slot feed. The picker calls it once at
  start and again for `Try again`.
- `options.onSelect(slot)` is called once each time the customer selects a slot, with
  the slot object from the feed.
- The picker sets `container.dataset.state` to `loading`, `ready`, `empty` or `error`.
- Each slot element has `data-slot-id` set to the slot's `id`.
