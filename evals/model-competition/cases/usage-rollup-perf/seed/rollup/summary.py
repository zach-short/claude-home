"""Group counted messages by day, model and session, and render the report."""
import json

COLUMNS = ("input", "cache_write", "cache_read", "output", "total")


def unique_in_order(values):
    seen = []
    for value in values:
        if value not in seen:
            seen.append(value)
    return seen


def usage_row(messages):
    row = {"messages": len(messages)}
    for i, name in enumerate(COLUMNS[:4]):
        row[name] = sum(m.usage[i] for m in messages)
    row["total"] = sum(m.total for m in messages)
    return row


def by_day(messages):
    rows = []
    for day in sorted(unique_in_order(m.day for m in messages)):
        rows.append(dict({"day": day}, **usage_row([m for m in messages if m.day == day])))
    return rows


def by_model(messages):
    rows = []
    for model in unique_in_order(m.model for m in messages):
        rows.append(dict({"model": model}, **usage_row([m for m in messages if m.model == model])))
        rows.sort(key=lambda r: -r["total"])
    return rows


def by_session(messages):
    rows = []
    for session in unique_in_order(m.session for m in messages):
        own = [m for m in messages if m.session == session]
        turns = unique_in_order(m.turn for m in own if m.turn is not None)
        row = {"session": session, "project": own[0].project, "turns": len(turns)}
        row.update(usage_row(own))
        rows.append(row)
        rows.sort(key=lambda r: -r["total"])
    return rows


def build(ledger):
    messages = ledger.messages
    return {
        "files": ledger.files,
        "lines": ledger.lines,
        "skipped": ledger.skipped,
        "messages": len(messages),
        "sessions": len(unique_in_order(m.session for m in messages)),
        "days": by_day(messages),
        "models": by_model(messages),
        "by_session": by_session(messages),
        "totals": usage_row(messages),
    }


def render_json(report):
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


def _table(title, key, rows, extra=()):
    headers = [key.upper()] + [e.upper() for e in extra] + ["MESSAGES"] + [c.upper() for c in COLUMNS]
    cells = [[str(r[key])] + [str(r[e]) for e in extra] + [f"{r['messages']:,}"]
             + [f"{r[c]:,}" for c in COLUMNS] for r in rows]
    widths = [max([len(h)] + [len(row[i]) for row in cells]) for i, h in enumerate(headers)]
    text_columns = 1 + len(extra)

    def line(values):
        parts = [v.ljust(w) if i < text_columns else v.rjust(w)
                 for i, (v, w) in enumerate(zip(values, widths))]
        return "  ".join(parts).rstrip()

    out = [title, line(headers)]
    out += [line(row) for row in cells]
    if not rows:
        out.append("(none)")
    return out


def render_text(report):
    totals = report["totals"]
    out = [
        f"files {report['files']:,}  lines {report['lines']:,}  skipped {report['skipped']:,}"
        f"  messages {report['messages']:,}  sessions {report['sessions']:,}",
        "",
    ]
    out += _table("By day", "day", report["days"])
    out.append("")
    out += _table("By model", "model", report["models"])
    out.append("")
    out += _table("By session", "session", report["by_session"], extra=("project", "turns"))
    out.append("")
    out.append("Total  " + "  ".join(f"{c} {totals[c]:,}" for c in COLUMNS))
    return "\n".join(out) + "\n"
