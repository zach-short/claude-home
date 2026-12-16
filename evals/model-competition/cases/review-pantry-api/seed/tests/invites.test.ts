import { describe, expect, test } from "bun:test";
import { acceptInvite, createInvite, MAX_MEMBERS } from "../src/server/invites";
import { alice, bob, fakeDb } from "./fake-db";

const future = new Date(Date.now() + 86_400_000).toISOString();
const past = new Date(Date.now() - 1000).toISOString();

function invite(extra: Record<string, unknown> = {}) {
  return { id: "inv-1", household_id: "h1", email: "bob@example.com", token: "tok-1", expires_at: future, accepted_at: null, ...extra };
}

function members(n: number) {
  return Array.from({ length: n }, (_, i) => ({ household_id: "h1", user_id: `u${i}`, role: i ? "member" : "owner" }));
}

describe("createInvite", () => {
  test("stores a lower-case address and a long random token", async () => {
    const db = fakeDb();
    const inv = await createInvite(db, alice, "h1", "  Bob@Example.com ");
    expect(inv.email).toBe("bob@example.com");
    expect(inv.token.length).toBeGreaterThanOrEqual(32);
  });

  test("rejects an address without a domain", async () => {
    await expect(createInvite(fakeDb(), alice, "h1", "bob@")).rejects.toThrow("invalid_email");
  });
});

describe("acceptInvite", () => {
  test("adds the invited user and marks the invite used", async () => {
    const db = fakeDb({ household_invites: [invite()], household_members: members(2) });
    expect(await acceptInvite(db, bob, "tok-1")).toEqual({ householdId: "h1" });
    expect(db.tables.household_members).toHaveLength(3);
    expect(db.tables.household_invites[0].accepted_by).toBe(bob.id);
    await expect(acceptInvite(db, bob, "tok-1")).rejects.toThrow("invite_used");
  });

  test("only the invited address can accept", async () => {
    const db = fakeDb({ household_invites: [invite()], household_members: members(2) });
    await expect(acceptInvite(db, alice, "tok-1")).rejects.toThrow("wrong_account");
  });

  test("expired invites are refused", async () => {
    const db = fakeDb({ household_invites: [invite({ expires_at: past })], household_members: members(2) });
    await expect(acceptInvite(db, bob, "tok-1")).rejects.toThrow("invite_expired");
  });

  test("a full household is refused", async () => {
    const db = fakeDb({ household_invites: [invite()], household_members: members(MAX_MEMBERS) });
    await expect(acceptInvite(db, bob, "tok-1")).rejects.toThrow("household_full");
  });
});
