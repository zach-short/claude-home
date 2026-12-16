import type { SupabaseClient, User } from "@supabase/supabase-js";
import { HttpError } from "../lib/http";
import { log } from "../lib/log";
import { pageRange, type Page } from "../lib/pagination";

export type PantryItem = {
  id: string;
  household_id: string;
  name: string;
  quantity: number;
  unit: string;
  use_by: string | null;
  note: string | null;
  created_by: string;
  updated_by: string;
  created_at: string;
  updated_at: string;
};

export type ItemPage = { items: PantryItem[]; nextPage: number | null };

export type NewItem = {
  householdId: string;
  name: string;
  quantity: number;
  unit: string;
  useBy: string | null;
  note: string | null;
};

export type ItemPatch = Partial<Pick<NewItem, "name" | "quantity" | "unit" | "useBy" | "note">>;

export const UNITS = ["item", "g", "kg", "ml", "l", "jar", "can", "pack"] as const;

const DATE = /^\d{4}-\d{2}-\d{2}$/;

function checkFields(input: Record<string, unknown>, partial: boolean): ItemPatch {
  const out: ItemPatch = {};
  if (!partial || "name" in input) {
    const name = typeof input.name === "string" ? input.name.trim() : "";
    if (name.length < 1 || name.length > 120) throw new HttpError(400, "invalid_name");
    out.name = name;
  }
  if (!partial || "quantity" in input) {
    const q = input.quantity;
    if (typeof q !== "number" || !Number.isFinite(q) || q < 0) throw new HttpError(400, "invalid_quantity");
    out.quantity = q;
  }
  if (!partial || "unit" in input) {
    const unit = input.unit ?? "item";
    if (typeof unit !== "string" || !(UNITS as readonly string[]).includes(unit)) throw new HttpError(400, "invalid_unit");
    out.unit = unit;
  }
  if ("useBy" in input) {
    const useBy = input.useBy;
    if (useBy !== null && (typeof useBy !== "string" || !DATE.test(useBy))) throw new HttpError(400, "invalid_use_by");
    out.useBy = useBy as string | null;
  }
  if ("note" in input) {
    const note = input.note;
    if (note !== null && (typeof note !== "string" || note.length > 500)) throw new HttpError(400, "invalid_note");
    out.note = note as string | null;
  }
  return out;
}

export function validateNewItem(input: unknown): NewItem {
  if (!input || typeof input !== "object") throw new HttpError(400, "invalid_body");
  const body = input as Record<string, unknown>;
  if (typeof body.householdId !== "string" || !body.householdId) throw new HttpError(400, "invalid_household");
  const fields = checkFields(body, false);
  return {
    householdId: body.householdId,
    name: fields.name!,
    quantity: fields.quantity!,
    unit: fields.unit!,
    useBy: fields.useBy ?? null,
    note: fields.note ?? null,
  };
}

export function validatePatch(input: unknown): ItemPatch {
  if (!input || typeof input !== "object") throw new HttpError(400, "invalid_body");
  const patch = checkFields(input as Record<string, unknown>, true);
  if (Object.keys(patch).length === 0) throw new HttpError(400, "empty_patch");
  return patch;
}

/** One page of a household's items, newest first. RLS limits the rows to the user's households. */
export async function listItems(db: SupabaseClient, householdId: string, page: Page): Promise<ItemPage> {
  const { from, to } = pageRange(page);
  const { data, error } = await db
    .from("pantry_items")
    .select("*")
    .eq("household_id", householdId)
    .order("created_at", { ascending: false })
    .range(from, to);
  if (error) throw error;
  const items = (data ?? []) as PantryItem[];
  return { items, nextPage: items.length < page.pageSize ? null : page.page + 1 };
}

type ItemAction = "created" | "updated" | "deleted";

async function recordEvent(db: SupabaseClient, householdId: string, itemId: string, actorId: string, action: ItemAction) {
  const { error } = await db
    .from("item_events")
    .insert({ household_id: householdId, item_id: itemId, actor_id: actorId, action });
  if (error) throw error;
}

export async function createItem(db: SupabaseClient, user: User, item: NewItem): Promise<PantryItem> {
  const { data, error } = await db
    .from("pantry_items")
    .insert({
      household_id: item.householdId,
      name: item.name,
      quantity: item.quantity,
      unit: item.unit,
      use_by: item.useBy,
      note: item.note,
      created_by: user.id,
      updated_by: user.id,
    })
    .select()
    .single();
  if (error) throw error;
  recordEvent(db, item.householdId, data.id, user.id, "created");
  log.info("item created", { itemId: data.id, householdId: item.householdId, userId: user.id });
  return data as PantryItem;
}

export async function updateItem(db: SupabaseClient, user: User, id: string, patch: ItemPatch): Promise<PantryItem> {
  const row: Record<string, unknown> = { updated_at: new Date().toISOString(), updated_by: user.id };
  if (patch.name !== undefined) row.name = patch.name;
  if (patch.quantity !== undefined) row.quantity = patch.quantity;
  if (patch.unit !== undefined) row.unit = patch.unit;
  if (patch.useBy !== undefined) row.use_by = patch.useBy;
  if (patch.note !== undefined) row.note = patch.note;
  const { data, error } = await db.from("pantry_items").update(row).eq("id", id).select().maybeSingle();
  if (error) throw error;
  if (!data) throw new HttpError(404, "item_not_found");
  await recordEvent(db, data.household_id, id, user.id, "updated");
  log.info("item updated", { itemId: id, userId: user.id });
  return data as PantryItem;
}

export async function deleteItem(db: SupabaseClient, user: User, id: string): Promise<void> {
  const { data, error } = await db.from("pantry_items").delete().eq("id", id).select("id, household_id").maybeSingle();
  if (error) throw error;
  if (!data) throw new HttpError(404, "item_not_found");
  await recordEvent(db, data.household_id, id, user.id, "deleted");
  log.info("item deleted", { itemId: id, userId: user.id });
}
