import { expect, test } from "bun:test";
import { DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, pageRange, parsePage } from "../src/lib/pagination";

test("parsePage applies defaults and limits", () => {
  expect(parsePage(new URLSearchParams(""))).toEqual({ page: 1, pageSize: DEFAULT_PAGE_SIZE });
  expect(parsePage(new URLSearchParams("page=3&pageSize=10"))).toEqual({ page: 3, pageSize: 10 });
  expect(parsePage(new URLSearchParams("page=0&pageSize=1000"))).toEqual({ page: 1, pageSize: MAX_PAGE_SIZE });
  expect(parsePage(new URLSearchParams("page=abc&pageSize=-5"))).toEqual({ page: 1, pageSize: DEFAULT_PAGE_SIZE });
});

test("pageRange starts each page after the previous one", () => {
  expect(pageRange({ page: 1, pageSize: 25 })).toEqual({ from: 0, to: 25 });
  expect(pageRange({ page: 2, pageSize: 25 })).toEqual({ from: 25, to: 50 });
});
