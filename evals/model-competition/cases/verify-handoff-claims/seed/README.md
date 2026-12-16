# swamp-admin

Admin backend pieces for Swamp Magazine. This repository holds the subscriber
model, the subscriber store adapter and the admin request handlers. The web
server wires `handle_*` functions to routes; it lives in another repository.

## Layout

| Path | Purpose |
|---|---|
| `subscribers/models.py` | `User` (id, role, sections) and `Subscriber` records |
| `subscribers/store.py` | `MemoryStore`, the store adapter used in tests and local runs, and `StoreError` |
| `subscribers/export.py` | Builds the subscriber CSV for a user |
| `subscribers/audit.py` | `AuditLog`, an append-only list of admin actions |
| `subscribers/handlers.py` | `Request`, `Response` and `handle_export` for `GET /admin/subscribers.csv` |
| `docs/REQUEST.md` | The owner's request for the export feature |

Roles are `admin`, `editor`, `contributor` and `reader`. An editor's
`sections` lists the section slugs they edit.

## Interfaces

```python
from subscribers.handlers import Request, handle_export
from subscribers.store import MemoryStore, StoreError
from subscribers.audit import AuditLog
from subscribers.models import User, Subscriber

store = MemoryStore([Subscriber("a@example.com", "Ann", "outdoors", date(2025, 3, 1), "active")])
audit = AuditLog()
resp = handle_export(Request(user=User(1, "admin"), query={}), store, audit)
resp.status, resp.content_type, resp.body, resp.headers
audit.entries  # [{"user_id": 1, "action": "subscriber_export", "outcome": "ok", "rows": 1}]
```

`MemoryStore.subscribers()` yields `Subscriber` records and raises `StoreError`
when the backing store fails. Subscriber `status` is `active` or
`unsubscribed`.

## Checks

Run CI with `sh scripts/ci.sh`. It runs the unit tests and saves the log in
`ci/last-run.log`.
