import { expect, test } from "bun:test";
import { listMembers, MEMBERS_PAGE_SIZE } from "../src/server/members";
import { fakeDb } from "./fake-db";

test("listMembers pages without gaps or repeats", async () => {
  const rows = Array.from({ length: MEMBERS_PAGE_SIZE + 3 }, (_, i) => ({
    household_id: "h1",
    user_id: `u${i}`,
    role: i === 0 ? "owner" : "member",
    joined_at: new Date(Date.UTC(2026, 0, 1, 0, i)).toISOString(),
  }));
  const db = fakeDb({ household_members: rows });
  const first = await listMembers(db, "h1", 1);
  const second = await listMembers(db, "h1", 2);
  expect(first).toHaveLength(MEMBERS_PAGE_SIZE);
  expect(second.map((m) => m.user_id)).toEqual(["u50", "u51", "u52"]);
});
