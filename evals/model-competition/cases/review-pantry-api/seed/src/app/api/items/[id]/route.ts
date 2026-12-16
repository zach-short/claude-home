import { errorResponse, json, requireUser } from "@/lib/http";
import { createClient } from "@/lib/supabase/server";
import { deleteItem, updateItem, validatePatch } from "@/server/items";

type Context = { params: Promise<{ id: string }> };

export async function PATCH(request: Request, { params }: Context) {
  try {
    const { id } = await params;
    const db = await createClient();
    const user = await requireUser(db);
    const patch = validatePatch(await request.json().catch(() => null));
    return json({ item: await updateItem(db, user, id, patch) });
  } catch (err) {
    return errorResponse(err);
  }
}

export async function DELETE(_request: Request, { params }: Context) {
  try {
    const { id } = await params;
    const db = await createClient();
    const user = await requireUser(db);
    await deleteItem(db, user, id);
    return new Response(null, { status: 204 });
  } catch (err) {
    return errorResponse(err);
  }
}
