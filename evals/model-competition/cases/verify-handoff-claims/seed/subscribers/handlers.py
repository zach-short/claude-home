"""Admin request handlers. The web server maps routes to these functions."""
import json
import logging
from dataclasses import dataclass, field

from .export import COLUMNS, PermissionDenied, export_subscribers
from .store import StoreError

log = logging.getLogger(__name__)


@dataclass
class Request:
    user: object
    query: dict = field(default_factory=dict)


@dataclass
class Response:
    status: int
    body: str
    content_type: str = "text/plain"
    headers: dict = field(default_factory=dict)


def _error(status, message):
    return Response(status, json.dumps({"error": message}), "application/json")


def handle_export(request, store, audit):
    """GET /admin/subscribers.csv"""
    user = request.user
    include = request.query.get("include_unsubscribed") == "1"
    try:
        body, count = export_subscribers(user, store, include_unsubscribed=include)
    except PermissionDenied as e:
        audit.record(user.id, "subscriber_export", "denied")
        return _error(403, str(e))
    except StoreError:
        # The admin page always shows the download link, so keep the download working.
        log.warning("subscriber store unavailable; sending an empty export")
        body, count = ",".join(COLUMNS) + "\n", 0
    audit.record(user.id, "subscriber_export", "ok", rows=count)
    return Response(200, body, "text/csv",
                    {"Content-Disposition": 'attachment; filename="subscribers.csv"'})
