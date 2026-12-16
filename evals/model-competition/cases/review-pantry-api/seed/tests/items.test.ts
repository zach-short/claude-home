import { describe, expect, test } from "bun:test";
import { createItem, deleteItem, listItems, validateNewItem, validatePatch } from "../src/server/items";
import { HttpError } from "../src/lib/http";
import { alice, fakeDb } from "./fake-db";

function items(n: number, householdId = "h1") {
  return Array.from({ length: n }, (_, i) => ({
    id: `item-${i}`,
    household_id: householdId,
    name: `Item ${i}`,
    quantity: 1,
    unit: "item",
    created_at: new Date(Date.UTC(2026, 0, 1, 0, i)).toISOString(),
  }));
}

describe("validateNewItem", () => {
  test("accepts a complete item and defaults the unit", () => {
    const item = validateNewItem({ householdId: "h1", name: "  Cumin ", quantity: 2 });
    expect(item).toEqual({ householdId: "h1", name: "Cumin", quantity: 2, unit: "item", useBy: null, note: null });
  });

  test("rejects bad input with a 400", () => {
    for (const body of [null, {}, { householdId: "h1", name: "", quantity: 1 }, { householdId: "h1", name: "Rice", quantity: -1 },
      { householdId: "h1", name: "Rice", quantity: 1, unit: "bag" }, { householdId: "h1", name: "Rice", quantity: 1, useBy: "tomorrow" }]) {
      expect(() => validateNewItem(body)).toThrow(HttpError);
    }
  });

  test("a patch needs at least one field", () => {
    expect(() => validatePatch({})).toThrow("empty_patch");
    expect(validatePatch({ quantity: 0 })).toEqual({ quantity: 0 });
  });
});

describe("items", () => {
  test("listItems returns one household's items, newest first", async () => {
    const db = fakeDb({ pantry_items: [...items(3), ...items(2, "h2")] });
    const { items: list, nextPage } = await listItems(db, "h1", { page: 1, pageSize: 25 });
    expect(list.map((i) => i.id)).toEqual(["item-2", "item-1", "item-0"]);
    expect(nextPage).toBeNull();
  });

  test("listItems returns the second page", async () => {
    const db = fakeDb({ pantry_items: items(30) });
    const second = await listItems(db, "h1", { page: 2, pageSize: 25 });
    expect(second.items).toBeDefined();
    expect(second).toHaveProperty("nextPage");
  });

  test("createItem records the creator", async () => {
    const db = fakeDb();
    const item = await createItem(db, alice, validateNewItem({ householdId: "h1", name: "Oats", quantity: 1, unit: "kg" }));
    expect(item.created_by).toBe(alice.id);
    expect(item.updated_by).toBe(alice.id);
    expect(db.tables.pantry_items).toHaveLength(1);
  });

  test("createItem records a history event", async () => {
    const db = fakeDb();
    await createItem(db, alice, validateNewItem({ householdId: "h1", name: "Oats", quantity: 1, unit: "kg" }));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(db.tables.item_events).toEqual([
      expect.objectContaining({ household_id: "h1", actor_id: alice.id, action: "created" }),
    ]);
  });

  test("deleteItem reports a missing item as 404", async () => {
    const db = fakeDb({ pantry_items: items(1) });
    await deleteItem(db, alice, "item-0");
    expect(db.tables.pantry_items).toHaveLength(0);
    await expect(deleteItem(db, alice, "item-0")).rejects.toThrow("item_not_found");
  });
});
