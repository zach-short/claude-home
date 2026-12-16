import { errorResponse, HttpError, json, requireUser } from "@/lib/http";
import { createClient, createServiceClient } from "@/lib/supabase/server";
import { acceptInvite } from "@/server/invites";

export async function POST(request: Request) {
  try {
    const user = await requireUser(await createClient());
    const body = await request.json().catch(() => null);
    if (!body || typeof body.token !== "string" || !body.token) throw new HttpError(400, "invalid_body");
    return json(await acceptInvite(createServiceClient(), user, body.token));
  } catch (err) {
    return errorResponse(err);
  }
}
