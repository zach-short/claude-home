Customers keep missing their pickups at the farm stands, and the support notes
point at the pickup time picker on the checkout page. It is still the placeholder
from the first prototype: one long row of buttons, no days, full times just
disappear, and a customer who was in Denver last week told us the times "looked an
hour off". A customer who uses a screen reader also wrote that she cannot choose a
time with the keyboard at all.

Please build the real pickup slot picker. README.md, section "Pickup slot picker",
is the specification, including the contract that the order edit page and the
farm preview page rely on. All pickup times on the checkout page, including the
pickup line in the order summary, must be the farm's local times.

Most customers order from a phone, so the checkout page, including the picker,
must work on a 375 pixel wide screen without sideways scrolling.

No build step and no new dependencies: the page must keep working when opened
from disk. The demo feed is in `data/demo-feed.js` and `index.html?slots=fail`
and `index.html?slots=empty` show the other states. Headless Chrome is installed
at `/Applications/Google Chrome.app` if you want to check the page in a browser.
