export const DEFAULT_PAGE_SIZE = 25;
export const MAX_PAGE_SIZE = 100;

export type Page = { page: number; pageSize: number };

/** Reads `page` (starts at 1) and `pageSize` from a query string, with limits. */
export function parsePage(params: URLSearchParams): Page {
  const page = Number.parseInt(params.get("page") ?? "1", 10);
  const size = Number.parseInt(params.get("pageSize") ?? String(DEFAULT_PAGE_SIZE), 10);
  return {
    page: Number.isFinite(page) && page > 0 ? page : 1,
    pageSize: Number.isFinite(size) && size > 0 ? Math.min(size, MAX_PAGE_SIZE) : DEFAULT_PAGE_SIZE,
  };
}

/** Row bounds to pass to Supabase `.range(from, to)` for one page. */
export function pageRange({ page, pageSize }: Page): { from: number; to: number } {
  const from = (page - 1) * pageSize;
  return { from, to: from + pageSize };
}
