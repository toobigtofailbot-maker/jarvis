"""Diagnose objectives from an in-memory snapshot."""
import re
import unicodedata


_CONTROLS = r"\x07-\x0d\x1c-\x1f\x85"
_ESC = rf"\x1b[{_CONTROLS}]*"
_ESCAPES = re.compile(
    rf"(?:{_ESC}\]|\x9d).*?(?:\x07|{_ESC}\\|\x9c|$)"
    rf"|(?:{_ESC}[PX^_]|\x90|\x98|\x9e|\x9f).*?(?:{_ESC}\\|\x9c|$)"
    rf"|(?:{_ESC}\[|\x9b)[ -?{_CONTROLS}]*[@-~]"
    rf"|{_ESC}[ -/{_CONTROLS}]*[0-~]",
    re.DOTALL,
)


def _text(value):
    # Remove ignored controls without losing escape delimiters or whitespace.
    value = re.sub(r"[\x00-\x06\x08\x0e-\x1a\x7f-\x84\x86-\x8f\x91-\x97\x99-\x9a]", "", value)
    value = _ESCAPES.sub("", value)
    value = "".join(
        char for char in value
        if char.isprintable() or char.isspace() or unicodedata.category(char) == "Co"
    )
    value = " ".join(value.split())
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        value = re.sub(r"[A-Za-z0-9_-]{32,}", "[redacted]", value)
    return value[:199] + "…" if len(value) > 200 else value


def _valid(task):
    return (
        isinstance(task, dict)
        and all(isinstance(task.get(key), str) for key in ("id", "title", "status"))
        and isinstance(task.get("objective"), bool)
        and isinstance(task.get("parents"), list)
        and all(isinstance(parent, str) for parent in task["parents"])
        and isinstance(task.get("runs"), list)
        and all(
            isinstance(run, dict)
            and all(key in run and isinstance(run[key], (str, type(None)))
                    for key in ("outcome", "summary"))
            for run in task["runs"]
        )
    )


def _summary(task):
    runs = task["runs"]
    return (runs[-1]["summary"] or "") if runs else ""


def _cause(task, reasons, tasks):
    if task["status"] == "done":
        return "accepted", ""
    if reasons and not task["parents"]:
        return "plan-rejected", reasons[-1]
    for parent in task["parents"]:
        if parent in tasks and tasks[parent]["status"] == "blocked":
            return "step-blocked", _summary(tasks[parent])
    if task["status"] == "blocked":
        return "blocked", _summary(task)
    for parent in task["parents"]:
        if parent not in tasks:
            return "missing-step", parent
    return "waiting", ""


def diagnose(snapshot) -> dict:
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("tasks"), list):
        raise ValueError("Expected a snapshot with a tasks list")

    rejected = snapshot.get("rejected_plans", {})
    if not isinstance(rejected, dict) or any(
        not isinstance(task_id, str)
        or not isinstance(reasons, list)
        or not all(isinstance(reason, str) for reason in reasons)
        for task_id, reasons in rejected.items()
    ):
        raise ValueError("Expected rejected_plans to map task IDs to lists of strings")

    valid = [task for task in snapshot["tasks"] if _valid(task)]
    tasks = {task["id"]: task for task in valid}
    objectives = []
    for task in sorted(valid, key=lambda task: task["id"]):
        reasons = rejected.get(task["id"], [])
        if not task["objective"] and not reasons:
            continue
        parents = task["parents"]
        steps = [tasks[parent] for parent in parents if parent in tasks]
        cause, detail = _cause(task, reasons, tasks)
        objectives.append({
            "id": _text(task["id"]),
            "title": _text(task["title"]),
            "cause": cause,
            "detail": _text(detail),
            "steps": {
                "done": sum(step["status"] == "done" for step in steps),
                "total": len(parents),
            },
            "attempts": len(reasons) + len(task["runs"]) + sum(len(step["runs"]) for step in steps),
        })
    return {"schema": 1, "objectives": objectives, "unreadable": len(snapshot["tasks"]) - len(valid)}
