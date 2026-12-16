import { errorResponse, HttpError, json, requireUser } from "@/lib/http";
import { parsePage } from "@/lib/pagination";
import { createClient } from "@/lib/supabase/server";
import { createItem, listItems, validateNewItem } from "@/server/items";

export async function GET(request: Request) {
  try {
    const db = await createClient();
    await requireUser(db);
    const params = new URL(request.url).searchParams;
    const householdId = params.get("household");
    if (!householdId) throw new HttpError(400, "missing_household");
    return json(await listItems(db, householdId, parsePage(params)));
  } catch (err) {
    return errorResponse(err);
  }
}

export async function POST(request: Request) {
  try {
    const db = await createClient();
    const user = await requireUser(db);
    const item = validateNewItem(await request.json().catch(() => null));
    return json({ item: await createItem(db, user, item) }, 201);
  } catch (err) {
    return errorResponse(err);
  }
}
