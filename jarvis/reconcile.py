"""Reconcile exported lessons for one project."""


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _valid(row, fields):
    return (row.keys() == fields and type(row["at"]) is int
            and all(_text(row[key]) for key in fields - {"at"}))


def _valid_correction(row):
    kind = row.get("kind")
    fields = {"id", "project", "kind", "target", "at"}
    if kind != "delete":
        fields.add("lesson")
    return kind in ("correct", "supersede", "delete") and _valid(row, fields)


def _order(row):
    at = row.get("at")
    tie = (row["kind"], row["target"], row.get("lesson", "")) if _valid_correction(row) else ()
    return (at if type(at) is int else float("inf"), row["id"], tie)


def reconcile(project, records, corrections) -> dict:
    active = {}
    removed = []
    rejected = []
    for row in records:
        if not isinstance(row, dict) or not _text(row.get("project")):
            raise ValueError("malformed record")
        if row["project"] != project:
            continue
        if not _valid(row, {"id", "project", "lesson", "at"}):
            raise ValueError("malformed record")
        rid = row["id"]
        if rid in active:
            raise ValueError("duplicate record ID")
        active[rid] = dict(id=rid, lesson=row["lesson"], at=row["at"], history=[])

    seen = set(active)
    pending = []
    for row in corrections:
        if not isinstance(row, dict) or not _text(row.get("id")):
            rejected.append(dict(id=None, reason="malformed"))
        else:
            pending.append(row)

    for row in sorted(pending, key=_order):
        cid = row["id"]
        kind = row.get("kind")
        target = row.get("target")
        if not _valid_correction(row):
            reason = "malformed"
        elif row["project"] != project:
            reason = "other-project"
        elif cid in seen:
            reason = "duplicate"
        elif target not in active:
            reason = "unknown-target"
        elif row["at"] <= active[target]["at"]:
            reason = "stale"
        else:
            reason = None
        if row.get("project") == project:
            seen.add(cid)
        if reason:
            rejected.append(dict(id=cid, reason=reason))
            continue

        entry = active[target]
        if kind != "correct":
            del active[target]
            why = "deleted" if kind == "delete" else "superseded"
            removed.append(dict(id=target, why=why, by=cid))
        if kind != "delete":
            rid = cid if kind == "supersede" else target
            entry["history"].append(cid)
            entry.update(id=rid, lesson=row["lesson"], at=row["at"])
            active[rid] = entry

    winners = {}
    for entry in sorted(active.values(), key=lambda e: (-e["at"], e["id"])):
        key = " ".join(entry["lesson"].casefold().split())
        if key in winners:
            removed.append(dict(id=entry["id"], why="duplicate-of", by=winners[key]))
            del active[entry["id"]]
        else:
            winners[key] = entry["id"]

    return {
        "schema": 1,
        "active": sorted(active.values(), key=lambda e: e["id"]),
        "removed": sorted(removed, key=lambda e: (e["id"], e["why"])),
        "rejected": sorted(rejected, key=lambda e: (e["id"] or "", e["reason"])),
    }
