# Board: storefront sweep

Rows run top to bottom inside a lane. A worker claims one row, builds it in its
own worktree and marks it BUILT. The coordinator commits it after review.

| Status | Meaning |
|---|---|
| OPEN | ready when its lane and dependencies allow |
| HELD | waits for the owner |

| id | lane | title | status | model | owner | depends |
|----|------|-------|--------|-------|-------|---------|
| WEB-1 | web | [Move checkout totals to the server](items/WEB-1.md) | COMMITTED | Opus 5.5 | builder-2 | - |
| WEB-2 | web | [Show stock on the product card](items/WEB-2.md) | CLAIMED | Sonnet 5.5 | builder-4 | WEB-1 |
| WEB-3 | web | [Empty cart state](items/WEB-3.md) | OPEN | Haiku 5.5 | | |
| API-1 | api | [Rate limit the order endpoint](items/API-1.md) | OPEN | Opus 5.5 | | ARC-4 |
| DOC-1 | | [Update the deploy notes](items/DOC-1.md) | OPEN | Haiku 5.5 | | WEB-1 |

Notes from the last review are in [the WEB-1 item](items/WEB-1.md#review).
