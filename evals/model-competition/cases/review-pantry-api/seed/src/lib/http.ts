import type { SupabaseClient, User } from "@supabase/supabase-js";

export class HttpError extends Error {
  constructor(public status: number, public code: string, message?: string) {
    super(message ?? code);
  }
}

export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

export function errorResponse(err: unknown): Response {
  if (err instanceof HttpError) return json({ error: err.code }, err.status);
  return json({ error: "internal_error" }, 500);
}

export async function requireUser(db: SupabaseClient): Promise<User> {
  const { data, error } = await db.auth.getUser();
  if (error || !data.user) throw new HttpError(401, "not_signed_in");
  return data.user;
}
