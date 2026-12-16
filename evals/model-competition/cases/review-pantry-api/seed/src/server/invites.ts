import type { SupabaseClient, User } from "@supabase/supabase-js";
import { HttpError } from "../lib/http";
import { log } from "../lib/log";

/** Free plan limit, see README.md, "Households". */
export const MAX_MEMBERS = 6;

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export type Invite = { id: string; household_id: string; email: string; token: string; expires_at: string };

export function newToken(): string {
  return Buffer.from(crypto.getRandomValues(new Uint8Array(24))).toString("base64url");
}

/** A member invites one email address to their household. RLS checks the membership. */
export async function createInvite(db: SupabaseClient, user: User, householdId: string, email: string): Promise<Invite> {
  const address = email.trim().toLowerCase();
  if (!EMAIL.test(address)) throw new HttpError(400, "invalid_email");
  const token = newToken();
  const { data, error } = await db
    .from("household_invites")
    .insert({ household_id: householdId, email: address, token, invited_by: user.id })
    .select("id, household_id, email, token, expires_at")
    .single();
  if (error) throw error;
  log.info("invite created", { householdId, inviteId: data.id, email: address, token, invitedBy: user.id });
  return data as Invite;
}

/**
 * The invited person accepts. They are not a member yet, so this runs with the
 * service client and checks every rule in code.
 */
export async function acceptInvite(service: SupabaseClient, user: User, token: string): Promise<{ householdId: string }> {
  const { data: invite, error } = await service
    .from("household_invites")
    .select("id, household_id, email, expires_at, accepted_at")
    .eq("token", token)
    .maybeSingle();
  if (error) throw error;
  if (!invite) throw new HttpError(404, "invite_not_found");
  if (invite.accepted_at) throw new HttpError(409, "invite_used");
  if (new Date(invite.expires_at).getTime() < Date.now()) throw new HttpError(410, "invite_expired");
  if (!user.email || invite.email !== user.email.toLowerCase()) throw new HttpError(403, "wrong_account");

  const { count, error: countError } = await service
    .from("household_members")
    .select("user_id", { count: "exact", head: true })
    .eq("household_id", invite.household_id);
  if (countError) throw countError;
  if ((count ?? 0) >= MAX_MEMBERS) throw new HttpError(409, "household_full");

  const { error: joinError } = await service
    .from("household_members")
    .insert({ household_id: invite.household_id, user_id: user.id, role: "member" });
  if (joinError && joinError.code !== "23505") throw joinError;

  const { error: markError } = await service
    .from("household_invites")
    .update({ accepted_at: new Date().toISOString(), accepted_by: user.id })
    .eq("id", invite.id);
  if (markError) throw markError;

  log.info("invite accepted", { householdId: invite.household_id, inviteId: invite.id, userId: user.id });
  return { householdId: invite.household_id };
}
