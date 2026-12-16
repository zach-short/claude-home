/**
 * A small in-memory stand-in for the Supabase query builder, enough for the unit
 * tests. It follows PostgREST semantics where the code depends on them:
 * `.range(from, to)` is inclusive at both ends, `.single()` fails unless exactly
 * one row matches, and a duplicate primary key fails with code 23505.
 * It does not apply RLS.
 */
type Row = Record<string, any>;
type Result = { data: any; error: { code: string; message: string } | null; count?: number | null };

const KEYS: Record<string, string[]> = { household_members: ["household_id", "user_id"] };

let nextId = 1;

class Query implements PromiseLike<Result> {
  private filters: [string, unknown][] = [];
  private sort: { col: string; asc: boolean } | null = null;
  private bounds: [number, number] | null = null;
  private max: number | null = null;
  private mode: "select" | "insert" | "update" | "delete" = "select";
  private payload: Row[] = [];
  private patch: Row = {};
  private returning = false;
  private one: "single" | "maybe" | null = null;
  private countOnly = false;

  constructor(private db: FakeDb, private table: string) {}

  select(_cols = "*", opts: { count?: "exact"; head?: boolean } = {}) {
    if (this.mode !== "select") this.returning = true;
    this.countOnly = !!opts.head;
    return this;
  }
  insert(rows: Row | Row[]) {
    this.mode = "insert";
    this.payload = Array.isArray(rows) ? rows : [rows];
    return this;
  }
  update(patch: Row) {
    this.mode = "update";
    this.patch = patch;
    return this;
  }
  delete() {
    this.mode = "delete";
    return this;
  }
  eq(col: string, value: unknown) {
    this.filters.push([col, value]);
    return this;
  }
  order(col: string, opts: { ascending?: boolean } = {}) {
    this.sort = { col, asc: opts.ascending !== false };
    return this;
  }
  limit(n: number) {
    this.max = n;
    return this;
  }
  range(from: number, to: number) {
    this.bounds = [from, to];
    return this;
  }
  single() {
    this.one = "single";
    return this;
  }
  maybeSingle() {
    this.one = "maybe";
    return this;
  }

  then<A = Result, B = never>(ok?: ((r: Result) => A | PromiseLike<A>) | null, fail?: ((e: unknown) => B | PromiseLike<B>) | null) {
    return Promise.resolve().then(() => this.run()).then(ok, fail);
  }

  private matches(row: Row) {
    return this.filters.every(([col, value]) => row[col] === value);
  }

  private run(): Result {
    this.db.calls.push({ table: this.table, mode: this.mode });
    const rows = this.db.table(this.table);
    let out: Row[];
    if (this.mode === "insert") {
      const keys = KEYS[this.table];
      out = [];
      for (const raw of this.payload) {
        const row = { id: raw.id ?? `${this.table}-${nextId++}`, created_at: new Date(Date.now() + nextId).toISOString(), ...raw };
        if (keys && rows.some((r) => keys.every((k) => r[k] === row[k]))) {
          return { data: null, error: { code: "23505", message: "duplicate key value" } };
        }
        rows.push(row);
        out.push(row);
      }
      if (!this.returning) return { data: null, error: null };
    } else if (this.mode === "update") {
      out = rows.filter((r) => this.matches(r));
      out.forEach((r) => Object.assign(r, this.patch));
      if (!this.returning) return { data: null, error: null };
    } else if (this.mode === "delete") {
      out = rows.filter((r) => this.matches(r));
      this.db.tables[this.table] = rows.filter((r) => !out.includes(r));
      if (!this.returning) return { data: null, error: null };
    } else {
      out = rows.filter((r) => this.matches(r));
      if (this.countOnly) return { data: null, error: null, count: out.length };
    }
    if (this.sort) {
      const { col, asc } = this.sort;
      out = [...out].sort((a, b) => (a[col] < b[col] ? -1 : a[col] > b[col] ? 1 : 0) * (asc ? 1 : -1));
    }
    if (this.bounds) out = out.slice(this.bounds[0], this.bounds[1] + 1);
    if (this.max !== null) out = out.slice(0, this.max);
    out = out.map((r) => ({ ...r }));
    if (this.one) {
      if (out.length > 1 || (out.length === 0 && this.one === "single")) {
        return { data: null, error: { code: "PGRST116", message: `expected one row, got ${out.length}` } };
      }
      return { data: out[0] ?? null, error: null };
    }
    return { data: out, error: null };
  }
}

export class FakeDb {
  tables: Record<string, Row[]> = {};
  calls: { table: string; mode: string }[] = [];
  user: { id: string; email?: string } | null = null;

  auth = {
    getUser: async () => ({ data: { user: this.user }, error: null }),
  };

  table(name: string): Row[] {
    return (this.tables[name] ??= []);
  }

  from(name: string) {
    return new Query(this, name);
  }
}

export function fakeDb(seed: Record<string, Row[]> = {}): FakeDb & any {
  const db = new FakeDb();
  for (const [name, rows] of Object.entries(seed)) db.tables[name] = rows.map((r) => ({ ...r }));
  return db;
}

export const alice = { id: "user-alice", email: "alice@example.com" } as any;
export const bob = { id: "user-bob", email: "bob@example.com" } as any;
