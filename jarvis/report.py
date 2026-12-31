"""Read the operator's project status from the gateway."""
import argparse
from pathlib import Path
import re
import sys

from .client import Client


DEFAULT_TOKEN = Path(__file__).resolve().parents[1] / ".state/tokens/operator-a"
SECTIONS = {
    "blocked": "Needs you",
    "running": "In progress",
    "review": "In progress",
    "ready": "In progress",
    "todo": "In progress",
    "triage": "In progress",
    "done": "Accepted",
}

# Consume terminal strings and CSI commands before removing stray controls.
ESCAPES = re.compile(
    r"(?:\x1b\]|\x9d|\x1b[PX^_]|\x90|\x98|\x9e|\x9f).*?(?:\x07|\x1b\\|\x9c|$)"
    r"|(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]"
    r"|\x1b[ -/]*[0-~]",
    re.DOTALL,
)


def _text(value):
    value = ESCAPES.sub("", value)
    value = " ".join(value.split())
    value = "".join(char for char in value if char.isprintable())
    return re.sub(r"([\\`*_{}\[\]()<>#+.!|~&-])", r"\\\1", value)


def render(tasks, knowledge) -> str:
    sections = {"Needs you": [], "In progress": [], "Accepted": [], "Lessons": []}
    for task in tasks:
        status = task["status"]
        if status not in SECTIONS:
            continue
        title = _text(task["title"])
        runs = task.get("runs") or []
        # Hermes returns a repeatedly blocked task to triage for a person; the runner leaves it there.
        waiting = status == "blocked" or status == "triage" and runs
        if waiting:
            summary = (runs[-1].get("summary") or "") if runs else ""
            detail = _text(summary.splitlines()[0]) if summary else ""
            detail = detail or "summary unavailable"
        elif status == "done":
            head = task.get("accepted_head") or ""
            detail = _text(head[:7]) or "head unavailable"
        else:
            detail = status
        sections["Needs you" if waiting else SECTIONS[status]].append(f"- {title} ({detail})")

    for entry in knowledge[:5]:
        lesson = _text(entry["lesson"])
        if lesson:
            sections["Lessons"].append(f"- {lesson}")

    blocks = ["\n".join([f"## {heading}", *items]) for heading, items in sections.items() if items]
    return "\n\n".join(blocks) or "There is nothing to report."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8787")
    parser.add_argument("--token-file", type=Path, default=DEFAULT_TOKEN)
    args = parser.parse_args(argv)
    try:
        token = args.token_file.read_text(encoding="ascii").strip()
        if not token:
            raise ValueError
    except (OSError, ValueError):
        print("Could not read the operator token file.", file=sys.stderr)
        return 1

    try:
        client = Client(args.url, token)
        tasks = [client.call(f"tasks/{task['id']}") for task in client.call("tasks")["tasks"]
                 if task["status"] in SECTIONS]
        knowledge = client.call("knowledge")["knowledge"]
        report = render(tasks, knowledge)
    except Exception:
        print("Could not load the project report from the gateway.", file=sys.stderr)
        return 1

    output = report.replace(_text(token), "[redacted]")
    try:
        print(output)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding
        print(output.encode(encoding, errors="backslashreplace").decode(encoding))
    return 0


if __name__ == "__main__":
    sys.exit(main())
