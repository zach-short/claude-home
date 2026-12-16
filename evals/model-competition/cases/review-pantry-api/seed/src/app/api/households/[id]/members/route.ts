import { errorResponse, json, requireUser } from "@/lib/http";
import { createClient } from "@/lib/supabase/server";
import { listMembers } from "@/server/members";

type Context = { params: Promise<{ id: string }> };

export async function GET(request: Request, { params }: Context) {
  try {
    const { id } = await params;
    const db = await createClient();
    await requireUser(db);
    const page = Number.parseInt(new URL(request.url).searchParams.get("page") ?? "1", 10) || 1;
    return json({ members: await listMembers(db, id, page) });
  } catch (err) {
    return errorResponse(err);
  }
}
