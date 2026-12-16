import type { SupabaseClient } from "@supabase/supabase-js";

export const MEMBERS_PAGE_SIZE = 50;

export type Member = { user_id: string; role: "owner" | "member"; joined_at: string };

/** One page of a household's members, oldest first. `page` starts at 1. */
export async function listMembers(db: SupabaseClient, householdId: string, page = 1): Promise<Member[]> {
  const offset = (Math.max(1, page) - 1) * MEMBERS_PAGE_SIZE;
  const { data, error } = await db
    .from("household_members")
    .select("user_id, role, joined_at")
    .eq("household_id", householdId)
    .order("joined_at", { ascending: true })
    .range(offset, offset + MEMBERS_PAGE_SIZE - 1);
  if (error) throw error;
  return (data ?? []) as Member[];
}
