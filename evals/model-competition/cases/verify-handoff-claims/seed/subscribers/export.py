"""Build the subscriber CSV for one user. See docs/REQUEST.md."""
import csv
import io

COLUMNS = ("email", "name", "section", "joined", "status")


class PermissionDenied(Exception):
    pass


def visible_subscribers(user, store, include_unsubscribed=False):
    """Subscribers this user may see, sorted by email."""
    if user.role not in ("admin", "editor"):
        raise PermissionDenied("only admins and editors can export subscribers")
    if include_unsubscribed and user.role != "admin":
        raise PermissionDenied("only admins can include unsubscribed people")
    rows = list(store.subscribers(include_unsubscribed=include_unsubscribed))
    if user.role == "editor" and user.sections:
        rows = [s for s in rows if s.section in user.sections]
    return sorted(rows, key=lambda s: s.email.lower())


def to_csv(rows):
    """CSV text with a header line. Values are quoted by the csv module where needed."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for s in rows:
        writer.writerow([s.email, s.name, s.section, s.joined.isoformat(), s.status])
    return out.getvalue()


def export_subscribers(user, store, include_unsubscribed=False):
    """Return (csv_text, row_count) for the user."""
    rows = visible_subscribers(user, store, include_unsubscribed)
    return to_csv(rows), len(rows)
