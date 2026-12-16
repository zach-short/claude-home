import { errorResponse, HttpError, json, requireUser } from "@/lib/http";
import { createClient } from "@/lib/supabase/server";
import { createInvite } from "@/server/invites";

export async function POST(request: Request) {
  try {
    const db = await createClient();
    const user = await requireUser(db);
    const body = await request.json().catch(() => null);
    if (!body || typeof body.householdId !== "string" || typeof body.email !== "string") {
      throw new HttpError(400, "invalid_body");
    }
    const invite = await createInvite(db, user, body.householdId, body.email);
    const link = new URL(`/invite/${invite.token}`, request.url).toString();
    return json({ invite: { id: invite.id, expiresAt: invite.expires_at, link } }, 201);
  } catch (err) {
    return errorResponse(err);
  }
}
