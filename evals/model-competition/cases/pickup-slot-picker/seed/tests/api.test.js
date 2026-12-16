const test = require("node:test");
const assert = require("node:assert/strict");
const PickupApi = require("../src/api.js");
const demoFeed = require("../data/demo-feed.js");

test("loadSlots returns a copy of the farm's feed", async () => {
  const feed = await PickupApi.loadSlots("hollow-creek", { feed: demoFeed, latencyMs: 0 });
  assert.equal(feed.farm.timeZone, "America/Chicago");
  assert.equal(feed.slots.length, demoFeed.slots.length);
  feed.slots.pop();
  assert.notEqual(feed.slots.length, demoFeed.slots.length);
});

test("loadSlots rejects in fail mode and for an unknown farm", async () => {
  await assert.rejects(PickupApi.loadSlots("hollow-creek", { feed: demoFeed, latencyMs: 0, mode: "fail" }));
  await assert.rejects(PickupApi.loadSlots("other-farm", { feed: demoFeed, latencyMs: 0 }));
});

test("empty mode returns no slots", async () => {
  const feed = await PickupApi.loadSlots("hollow-creek", { feed: demoFeed, latencyMs: 0, mode: "empty" });
  assert.deepEqual(feed.slots, []);
});

test("readMode reads the slots query parameter", () => {
  assert.equal(PickupApi.readMode("?slots=fail"), "fail");
  assert.equal(PickupApi.readMode("?a=1&slots=empty"), "empty");
  assert.equal(PickupApi.readMode(""), "normal");
  assert.equal(PickupApi.readMode("?slots=failure"), "normal");
});

test("every demo slot has an id, a UTC start before its end and a capacity", () => {
  const ids = new Set();
  for (const slot of demoFeed.slots) {
    assert.ok(slot.id && !ids.has(slot.id), "unique id " + slot.id);
    ids.add(slot.id);
    assert.match(slot.start, /Z$/);
    assert.ok(Date.parse(slot.start) < Date.parse(slot.end));
    assert.ok(slot.capacity > 0 && slot.booked >= 0);
  }
});
